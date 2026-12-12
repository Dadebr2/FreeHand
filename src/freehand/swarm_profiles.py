"""Validation for the serializable, capability-free parts of a swarm job."""
from __future__ import annotations

import re
from collections.abc import Mapping

MAX_ROLES = 4
MAX_INSTRUCTIONS = 4000
MAX_SKILL_TEXT = 8000
MAX_SKILLS = 4
MAX_MESSAGES = 32
MAX_MESSAGE = 2000
_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z")


def identifier(value, label):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"Invalid {label}: use 1–64 letters, digits, dots, underscores or hyphens.")
    return value


def string(value, label, limit, *, optional=False):
    if not isinstance(value, str) or len(value) > limit or "\x00" in value or (not optional and not value.strip()):
        raise ValueError(f"Invalid {label}: expected text of at most {limit} characters.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"Invalid {label}: expected valid UTF-8 text.") from None
    return value.strip()


def role(value, *, reviewer=False):
    keys = {"id", "instructions", "model", "effort", "skills"}
    if not isinstance(value, Mapping) or set(value) - keys:
        raise ValueError("A swarm role may contain only id, instructions, model, effort and skills.")
    skills = value.get("skills", [])
    if not isinstance(skills, (list, tuple)) or len(skills) > MAX_SKILLS:
        raise ValueError(f"Select at most {MAX_SKILLS} skill names per role.")
    skills = [string(name, "skill name", 128) for name in skills]
    if len(set(skills)) != len(skills):
        raise ValueError("Select each skill only once per role.")
    return {
        "id": identifier(value.get("id", "review" if reviewer else None), "role ID"),
        "instructions": string(value.get("instructions", ""), "role instructions", MAX_INSTRUCTIONS, optional=True),
        "model": string(value["model"], "model selector", 256) if value.get("model") is not None else None,
        "effort": identifier(value["effort"], "model effort") if value.get("effort") is not None else None,
        "skills": skills,
    }


def profile(value):
    if not isinstance(value, Mapping) or set(value) - {"roles", "reviewer"}:
        raise ValueError("A swarm team profile may contain only roles and reviewer.")
    roles = value.get("roles")
    if not isinstance(roles, (tuple, list)) or not 1 <= len(roles) <= MAX_ROLES:
        raise ValueError(f"A swarm team needs 1–{MAX_ROLES} roles.")
    roles = [role(spec) for spec in roles]
    reviewer = None if value.get("reviewer") is None else role(value["reviewer"], reviewer=True)
    ids = [member["id"].casefold() for member in roles + ([reviewer] if reviewer else [])]
    if len(ids) != len(set(ids)):
        raise ValueError("Swarm role IDs must be distinct.")
    return {"roles": roles, "reviewer": reviewer}


def default_profile(count, review):
    if type(count) is not int or not 1 <= count <= MAX_ROLES:
        raise ValueError(f"A swarm team needs 1–{MAX_ROLES} workers.")
    return profile({"roles": [{"id": f"worker-{i}"} for i in range(1, count + 1)],
                    "reviewer": {} if review else None})
