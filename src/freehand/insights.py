"""Read-only Freehand usage and context history for the browser and ACP clients."""
from __future__ import annotations

import json
import math
import re
import time
from collections import deque
from pathlib import Path
from typing import Any, Iterable, Iterator

from freehand.runtime.calltrace import trace_dir

FIELDS = ("model_calls", "input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens", "reasoning_tokens")
EDIT_LIMIT = 40
ITEM_LIMIT = 20


def session_dir(root: Path, session_id: str) -> Path | None:
    """Resolve an existing direct child session without opening a controller."""
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", session_id) or session_id.endswith("."):
        return None
    try:
        root = Path(root).resolve()
        path = root / session_id
        if path.resolve() == path and (path / "session.json").is_file():
            return path
    except (OSError, RuntimeError):
        pass
    return None


def _object(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _read(path: Path) -> dict:
    try:
        return _object(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}


def _lines(path: Path) -> Iterator[dict]:
    try:
        with path.open(encoding="utf-8", errors="replace") as file:
            for line in file:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    yield row
    except OSError:
        return


def _number(value: Any) -> float | None:
    if type(value) in (float, int) and 0 <= value <= 1e18 and math.isfinite(value):
        return value
    return None


def _count(value: Any) -> int:
    return int(_number(value) or 0)


def _ratio(value: float, total: float) -> float | None:
    return round(value / total, 4) if total else None


def _usage(row: dict) -> dict:
    return {key: _count(row.get(key)) for key in FIELDS}


def _calls(path: Path, since: float, until: float) -> Iterator[dict]:
    for row in _lines(path / "log" / "journal.jsonl"):
        if row.get("kind") == "model_call" and since <= (_number(row.get("ts")) or 0) <= until:
            yield row


def _metrics(usage: dict, calls: Iterable[dict], meta: dict | None = None) -> dict:
    priced = timed_calls = timed_tokens = 0
    cost = seconds = 0.0
    last = None
    for row in calls:
        charge = _number(row.get("cost_usd"))
        if charge is not None:
            priced += 1
            cost += charge
        if meta is None:
            usage["model_calls"] += 1
            for key in FIELDS[1:]:
                usage[key] += _count(row.get(key))
        elapsed = _number(row.get("latency_s"))
        tokens = _count(row.get("output_tokens"))
        if elapsed and tokens and row.get("purpose") != "compaction":
            last = _ratio(tokens, elapsed)
            timed_calls += 1
            timed_tokens += tokens
            seconds += elapsed
    count = usage["model_calls"]
    recorded = _number(meta.get("cost_usd")) if meta is not None else None
    complete = bool(count and priced == count)
    if recorded is not None:
        known_flag = meta.get("cost_known")
        complete = bool(count and (known_flag is True or (known_flag is None and complete)))
        if complete or recorded:
            cost = recorded
    known = complete or bool(priced or (recorded and count))
    return {**usage, "cost_usd": round(cost, 6) if known else None, "cost_complete": complete,
            "cache_hit_rate": _ratio(min(usage["cached_tokens"], usage["input_tokens"]), usage["input_tokens"]),
            "output_tokens_per_second": _ratio(timed_tokens, seconds), "last_output_tokens_per_second": last,
            "timed_calls": timed_calls, "timed_output_tokens": timed_tokens, "timed_seconds": round(seconds, 4)}


def _hashes(value: Any) -> list[str]:
    return [h for h in value if isinstance(h, str)] if isinstance(value, list) else []


def _preview(value: Any) -> dict:
    item = _object(value)
    # Never include image bytes, reasoning, frames, or tool arguments in the viewer.
    content = item.get("content")
    parts = []
    if isinstance(content, str):
        parts = [content]
    elif isinstance(content, list):
        parts = [row.get("text") for row in map(_object, content)
                 if row.get("type") in ("text", "input_text", "output_text")]
    kind = item.get("role") or item.get("type")
    kind = kind if kind in ("user", "assistant", "system", "developer", "message", "tool", "tool_use",
                            "tool_result", "function_call", "function_call_output", "reasoning") else "Item"
    text = "\n".join(t[:601] for t in parts if isinstance(t, str))[:601] if kind != "reasoning" else ""
    return {"kind": kind, "text": text[:600], "clipped": len(text) > 600}


def _edits(path: Path, selected: Any) -> dict:
    trace = trace_dir(path)
    recent: deque[dict] = deque(maxlen=EDIT_LIMIT)
    detail = None
    try:
        wanted = int(selected)
    except (TypeError, ValueError):
        wanted = None
    count = 0
    phases = ("mid-turn", "before-turn", "after-turn", "startup", "external", "compaction", "manual", "between turns")
    for row in _lines(trace / "requests.jsonl"):
        if row.get("kind") != "edit":
            continue
        count += 1
        removed, added = _hashes(row.get("removed")), _hashes(row.get("added"))
        phase = row.get("when")
        item = {"id": count, "at": _number(row.get("ts")), "turn": _count(row.get("turn")),
                "phase": phase if phase in phases else None,
                "removed": len(removed), "added": len(added), "after": len(_hashes(row.get("after")))}
        recent.append(item)
        if count == wanted:
            detail = {**item, "removed_items": removed[:ITEM_LIMIT], "added_items": added[:ITEM_LIMIT]}
    if detail is not None:
        keys = set(detail["removed_items"] + detail["added_items"])
        previews = {}
        for row in _lines(trace / "blobs.jsonl") if keys else ():
            key = row.get("h")
            if isinstance(key, str) and key in keys:
                previews[key] = _preview(row.get("v"))
                keys.remove(key)
                if not keys:
                    break
        for key in ("removed_items", "added_items"):
            detail[key] = [previews.get(h, {"kind": "Unavailable", "text": ""}) for h in detail[key]]
    return {"edit_count": count, "edits": list(reversed(recent)), "edit": detail}


def summarize(path: Path, *, edit: Any = None) -> dict:
    """Persisted session metrics and edit metadata; previews are opt-in by 1-based edit id."""
    path = Path(path)
    cfg, meta = _read(path / "config.json"), _read(path / ".state" / "meta.json")
    used, window = _count(meta.get("last_context_tokens")), _count(cfg.get("context_window"))
    from freehand.context_report import breakdown
    recorded = meta if _count(meta.get("model_calls")) else None
    items = _read(path / "transcript.json").get("items", [])
    return {"breakdown": breakdown(items) if isinstance(items, list) else {},
            "model": cfg.get("model") if isinstance(cfg.get("model"), str) else None,
            "context": {"used_tokens": used or None, "window_tokens": window or None,
                        "share": _ratio(used, window) if used else None},
            "usage": _metrics(_usage(meta), _calls(path, 0, math.inf), recorded), **_edits(path, edit)}


def dashboard(root: Path, *, days: Any = 7, now: float | None = None) -> dict:
    """Aggregate recorded Freehand calls over a rolling period, without reading other clients' histories."""
    days = {"7": 7, "30": 30, "90": 90, "0": 0}.get(str(days), 7)
    now = time.time() if now is None else now
    since = max(0.0, now - days * 86400) if days else 0.0
    root = Path(root)
    rows = []
    for child in root.iterdir() if root.is_dir() else ():
        path = session_dir(root, child.name)
        if path is None:
            continue
        meta = _read(path / ".state" / "meta.json") if not days else {}
        recorded = meta if _count(meta.get("model_calls")) else None
        usage = _metrics(_usage(meta), _calls(path, since, now), recorded)
        if usage["model_calls"]:
            model = _read(path / "config.json").get("model")
            rows.append({"id": path.name, "model": model if isinstance(model, str) else None, **usage})
    totals = {key: sum(row[key] for row in rows) for key in (*FIELDS, "timed_calls", "timed_output_tokens")}
    costs = [row["cost_usd"] for row in rows if row["cost_usd"] is not None]
    totals.update(cost_usd=round(sum(costs), 6) if costs else None,
                  cost_complete=bool(rows) and all(row["cost_complete"] for row in rows),
                  cache_hit_rate=_ratio(min(totals["cached_tokens"], totals["input_tokens"]), totals["input_tokens"]),
                  output_tokens_per_second=_ratio(totals["timed_output_tokens"], sum(r["timed_seconds"] for r in rows)))
    rows.sort(key=lambda row: (-row["input_tokens"] - row["output_tokens"], row["id"]))
    return {"days": days, "sessions": len(rows), "usage": totals, "rows": rows[:50]}


def format_summary(data: dict) -> str:
    """Plain text for a local /insights command; includes no transcript content."""
    ctx, usage = data["context"], data["usage"]
    used, window = (f"{ctx[key]:,}" if ctx[key] is not None else "unknown"
                    for key in ("used_tokens", "window_tokens"))
    cost, cached, speed = (usage[key] for key in ("cost_usd", "cache_hit_rate", "output_tokens_per_second"))
    return "\n".join(("Session insights", f"Context: {used} / {window} tokens",
                      f"Usage: {usage['model_calls']:,} calls · {usage['input_tokens']:,} input · "
                      f"{usage['output_tokens']:,} output tokens",
                      "Cost estimate: " + ("unavailable" if cost is None else
                                           f"{cost:,.6f} USD" + (" (partial)" if not usage["cost_complete"] else "")),
                      "Input cache hit: " + ("unavailable" if cached is None else f"{cached:.1%}"),
                      "Observed output rate: " + ("unavailable" if speed is None else f"{speed:,.1f} tok/s"),
                      f"Recorded context edits: {data['edit_count']:,}"))
