"""Honor reasoning controls published by an OpenAI-compatible catalog."""
from __future__ import annotations

from typing import Any

if __package__:
    from . import providers
else:
    import providers


class Responses(providers.Responses):
    def body(self, agent: Any, plan: bool) -> dict[str, Any]:
        body = super().body(agent, plan)
        if agent.cfg.get("catalog_efforts") == []:
            body.pop("reasoning", None)
            body.pop("include", None)
        return body


class Chat(providers.Chat):
    def body(self, agent: Any) -> dict[str, Any]:
        body = super().body(agent)
        levels = agent.cfg.get("catalog_efforts")
        extra = agent.cfg.get("request_extra") or {}
        if levels is not None and "reasoning_effort" not in extra:
            effort = agent.cfg.get("reasoning_effort")
            if effort in levels:
                body.setdefault("reasoning_effort", effort)
            else:
                body.pop("reasoning_effort", None)
        return body


def get(name: str | None) -> Any:
    if name in (None, providers.RESPONSES):
        return Responses()
    if name == providers.CHAT:
        return Chat()
    return providers.get(name)
