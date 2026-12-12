"""Local context accounting. Report counts, never excerpts, credentials or model input."""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

from freehand import __version__, mcp, providercatalog, session
from freehand.runtime import compaction

CATEGORIES = {"skills": "Skills", "saved_notes": "Memória", "mcp_servers": "MCP", "environment": "Ambiente",
              "project_instructions": "Projeto", "user_instructions": "Instruções pessoais"}
BLOCKS = re.compile(r"<(" + "|".join(CATEGORIES) + r")(?: [^>]*)?>.*?</\1>", re.DOTALL)


def breakdown(items, prompt=None, tools=None):
    """Split the same character estimate used by compaction, including provider-specific tool items."""
    counts = {key: 0 for key in ("Mensagens", "Ferramentas", "Skills", "Memória", "MCP", "Instruções")}
    if prompt is not None:
        counts["Instruções"] = compaction.estimate(prompt)
    if tools is not None:
        counts["Ferramentas"] = compaction.estimate(tools)

    def charge(part):
        if not isinstance(part, (dict, str)):
            return
        if isinstance(part, dict):
            kind = part.get("type")
            if (part.get("role") == "tool" or part.get("tool_calls") or
                    kind in ("tool_use", "tool_result", "function_call", "function_call_output")):
                counts["Ferramentas"] += compaction.estimate(part)
                return
            if isinstance(part.get("content"), list):
                for child in part["content"]:
                    charge(child)
                return
            text = part.get("text") or part.get("content")
        else:
            text = part
        if not isinstance(text, str):
            counts["Mensagens"] += compaction.estimate(part)
            return
        if text.startswith("<context>"):
            context, end, rest = text.partition("</context>")
            if end:
                for match in BLOCKS.finditer(context):
                    label = CATEGORIES[match[1]]
                    counts[label] = counts.get(label, 0) + compaction.estimate(match[0])
                text = BLOCKS.sub("", context) + end + rest
        label = "Skills" if text.lstrip().startswith("Use the `") and "skill: read " in text else "Mensagens"
        counts[label] += compaction.estimate(text)

    for item in items:
        charge(item)
    return counts


def budget(agent):
    rows = breakdown(agent.items, agent.prompt, agent.tools)
    measured = agent.meta.get("last_context_tokens") or "—"
    window = agent.cfg.get("context_window") or "—"
    return "\n".join([f"Última chamada · {measured} tokens · janela {window}",
                      f"Estimativa local atual · ≈ {sum(rows.values())} tokens",
                      *(f"- {key} · ≈ {value}" for key, value in rows.items()),
                      "Arquivos lidos por comandos contam como ferramentas. Use /compact para resumir."])


def compact(ctl, args):
    if args:
        raise ValueError("Use /compact sem argumentos para resumir o histórico com o modelo atual.")
    with ctl.agent._session_lock():
        ctl.agent.sync()
        before = compaction.context_tokens(ctl.agent)
        if not ctl.agent.compact_context(force=True):
            return "Sem compactação. Confira o tamanho do histórico recente ou o aviso do provedor."
        after = compaction.context_tokens(ctl.agent)
        return f"Contexto resumido · ≈ {before} → {after} tokens. Histórico original arquivado na sessão."


def doctor(ctl, args):
    if args not in ("", "--live"):
        raise ValueError("Use /doctor ou /doctor --live para consultar o catálogo da conexão atual.")
    cfg = ctl.agent.cfg
    problem = session.credentials_problem(cfg)
    acp = Path(sys.executable).with_name("freehand-acp.exe").is_file() if getattr(sys, "frozen", False) else None
    rows = [f"Freehand {__version__} · {sys.platform}",
            "Pasta de trabalho · " + ("OK" if ctl.cwd.is_dir() else "indisponível"),
            "Git · " + ("OK" if shutil.which("git") else "ausente"),
            "ACP · " + ("integrado à CLI" if acp is None else "instalado" if acp else "verifique o instalador"),
            "Conexão · " + ("verifique as credenciais" if problem else "configurada"),
            "Modelo · " + ("selecionado" if cfg.get("model") else "ausente")]
    specs = mcp.servers(session.load_settings())
    ready = 0
    for spec in specs.values():
        try:
            if spec.get("url"):
                url = urlsplit(str(spec["url"]))
                ready += int(url.scheme in ("http", "https") and bool(url.hostname))
            else:
                ready += int(bool(shutil.which(str(spec["command"]))))
        except (OSError, ValueError):
            pass
    rows.append(f"MCP · {ready}/{len(specs)} com executável ou URL reconhecida (sem iniciar servidores)")
    if not providercatalog.endpoint(cfg):
        rows.append("Catálogo dinâmico · indisponível nesta conexão")
    elif args:
        snapshot = providercatalog.discover(cfg, refresh=True)
        if snapshot and snapshot[1] == "live":
            rows.append(f"Catálogo · online · {len(snapshot[0])} modelos")
        else:
            rows.append("Catálogo · sem resposta válida agora")
    else:
        cached = providercatalog.cached_models(cfg) or {}
        rows.append(f"Catálogo · {len(cached)} em cache · /doctor --live para verificar a conexão")
    if not getattr(ctl, "closed", False):
        rows.append("Controlador da sessão · ativo")
    return "\n".join(rows)
