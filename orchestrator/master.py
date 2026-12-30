"""Master Orchestrator planning and dependency validation.

This module plans work only. Worker execution and workspace integration are
intentionally handled by later phases.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping

import provider_registry

ROLES = {"coding", "testing", "review", "research"}
MAX_TASKS = 12
MAX_TITLE = 160
MAX_INSTRUCTIONS = 12000
MAX_PLAN_RESPONSE_CHARS = 200_000
MASTER_PLAN_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class PlannedTask:
    id: str
    title: str
    role: str
    provider: str
    instructions: str
    depends_on: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    files: tuple[str, ...]


@dataclass(frozen=True)
class MasterPlan:
    goal: str
    provider: str
    tasks: tuple[PlannedTask, ...]
    stages: tuple[tuple[str, ...], ...]

    def as_dict(self) -> dict:
        return {
            "schema_version": MASTER_PLAN_SCHEMA_VERSION,
            "goal": self.goal,
            "master_provider": self.provider,
            "tasks": [
                {
                    "id": task.id,
                    "title": task.title,
                    "role": task.role,
                    "provider": task.provider,
                    "instructions": task.instructions,
                    "depends_on": list(task.depends_on),
                    "acceptance_criteria": list(task.acceptance_criteria),
                    "files": list(task.files),
                }
                for task in self.tasks
            ],
            "stages": [list(stage) for stage in self.stages],
        }


def _short_text(value, field: str, limit: int, *, required: bool = True) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{field} cannot be empty.")
    if len(value) > limit:
        raise ValueError(f"{field} exceeds {limit} characters.")
    return value


def _string_list(value, field: str, *, limit: int, item_limit: int,
                 required: bool = False) -> tuple[str, ...]:
    if value is None and not required:
        return ()
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"{field} must be a list of at most {limit} items.")
    result = tuple(_short_text(item, field, item_limit) for item in value)
    if required and not result:
        raise ValueError(f"{field} must contain at least one item.")
    return result


def _is_safe_project_path(path: str) -> bool:
    """Reject traversal, sensitive targets, and names invalid on Windows."""
    parts = path.split("/")
    sensitive = {
        ".env", ".envrc", ".env.local", ".env.production", ".npmrc", ".pypirc",
        ".netrc", ".dockercfg", ".git-credentials", "secrets.json", "credentials",
        "credentials.json", "credentials.db", "key.json", "keys.json", "token",
        "token.json", "auth.json", "service-account.json",
        "application_default_credentials.json", "service-account-key.json",
        "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "authorized_keys",
    }
    sensitive_directories = {
        ".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker",
        ".terraform", ".vercel", ".supabase", ".npm", ".pulumi",
    }
    private_suffixes = {".pem", ".key", ".p12", ".pfx", ".p8", ".jks",
                        ".keystore", ".kdbx", ".gpg", ".asc"}
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update(f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10))
    reserved.update(f"{prefix}{number}" for prefix in ("COM", "LPT") for number in "¹²³")
    invalid_windows = '<>:"|?*'
    return not (
        path.startswith("/") or "\\" in path or ":" in path
        or any(ord(char) < 32 for char in path)
        or any(
            part in ("", ".", "..")
            or any(ord(char) < 32 or char in invalid_windows for char in part)
            or part.endswith((" ", "."))
            or part.split(".", 1)[0].upper() in reserved
            or part.casefold() in sensitive
            or part.casefold() in sensitive_directories
            or part.casefold().startswith(".env.")
            or (part.casefold().startswith("firebase-adminsdk-"))
            or any(part.casefold().endswith(suffix) for suffix in private_suffixes)
            for part in parts
        )
    )


def _file_list(value, field: str) -> tuple[str, ...]:
    paths = _string_list(value, field, limit=50, item_limit=300)
    if any(not _is_safe_project_path(path) for path in paths):
        raise ValueError(f"{field} must contain safe, non-sensitive project-relative paths.")
    return paths


def _topological_stages(tasks: tuple[PlannedTask, ...]) -> tuple[tuple[str, ...], ...]:
    by_id = {task.id: task for task in tasks}
    remaining = {task.id: set(task.depends_on) for task in tasks}
    stages = []
    completed = set()

    while len(completed) < len(tasks):
        ready = [task.id for task in tasks
                 if task.id not in completed and remaining[task.id].issubset(completed)]
        if not ready:
            raise ValueError("Task dependencies contain a cycle.")
        stages.append(tuple(ready))
        completed.update(ready)
    return tuple(stages)


def validate_master_plan(payload, *, goal: str, provider: str) -> MasterPlan:
    if not isinstance(payload, list) or not 1 <= len(payload) <= MAX_TASKS:
        raise ValueError(f"The Master must return 1–{MAX_TASKS} tasks.")

    tasks = []
    seen = set()
    seen_normalized = set()
    for index, item in enumerate(payload, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Task {index} must be an object.")
        task_id = _short_text(item.get("id"), f"Task {index} id", 32)
        if not __import__("re").fullmatch(r"[A-Za-z0-9_-]+", task_id):
            raise ValueError(f"Task {index} id contains unsupported characters.")
        normalized_id = task_id.casefold()
        if normalized_id in seen_normalized:
            raise ValueError(f"Duplicate task id: {task_id}.")
        seen.add(task_id)
        seen_normalized.add(normalized_id)

        role = _short_text(item.get("role"), f"Task {index} role", 20).lower()
        if role not in ROLES:
            raise ValueError(f"Task {index} has unsupported role '{role}'.")
        task_provider = _short_text(item.get("provider"), f"Task {index} provider", 32).lower()
        provider_registry.get_spec(task_provider)

        tasks.append(PlannedTask(
            id=task_id,
            title=_short_text(item.get("title"), f"Task {index} title", MAX_TITLE),
            role=role,
            provider=task_provider,
            instructions=_short_text(item.get("instructions"), f"Task {index} instructions", MAX_INSTRUCTIONS),
            depends_on=_string_list(item.get("depends_on", []), f"Task {index} dependencies",
                                    limit=MAX_TASKS, item_limit=32),
            acceptance_criteria=_string_list(item.get("acceptance_criteria", []),
                                              f"Task {index} acceptance criteria",
                                              limit=10, item_limit=500, required=True),
            files=_file_list(item.get("files", []), f"Task {index} files"),
        ))

    titles = [task.title.casefold() for task in tasks]
    if len(titles) != len(set(titles)):
        raise ValueError("Task titles must be unique.")

    for task in tasks:
        normalized_files = [path.casefold() for path in task.files]
        if len(normalized_files) != len(set(normalized_files)):
            raise ValueError(f"Task '{task.id}' contains duplicate file paths.")
        if len(task.depends_on) != len(set(task.depends_on)):
            raise ValueError(f"Task '{task.id}' contains duplicate dependencies.")
        for dependency in task.depends_on:
            if dependency not in seen:
                raise ValueError(f"Task '{task.id}' depends on unknown task '{dependency}'.")
            if dependency == task.id:
                raise ValueError(f"Task '{task.id}' cannot depend on itself.")

    stages = _topological_stages(tuple(tasks))
    provider_registry.get_spec(provider)
    provider = provider.strip().lower()
    return MasterPlan(
        goal=_short_text(goal, "Project goal", 12000),
        provider=provider,
        tasks=tuple(tasks),
        stages=stages,
    )


class MasterOrchestrator:
    """Turn a project request into a validated, dependency-aware work plan."""

    def __init__(self, ask_fn: Callable, *, provider_names: Iterable[str]):
        self.ask_fn = ask_fn
        normalized_names = []
        for name in provider_names:
            provider_registry.get_spec(name)
            normalized = name.strip().lower()
            if normalized not in normalized_names:
                normalized_names.append(normalized)
        self.provider_names = tuple(normalized_names)
        if not self.provider_names:
            raise ValueError("At least one configured provider is required.")

    def create_plan(self, goal: str, *, provider: str, cfg: Mapping,
                    project_context: str = "") -> MasterPlan:
        provider_registry.get_spec(provider)
        provider = provider.strip().lower()
        if provider not in self.provider_names:
            raise ValueError("The selected Master provider is not configured for this orchestrator.")
        goal = _short_text(goal, "Project goal", 12000)
        context = _short_text(project_context, "Project context", 20000, required=False)
        system = (
            "You are the Master Orchestrator of DuoAI Studio. You plan software work; "
            "you do not claim to have executed code or inspected files that were not supplied. "
            "Break the user's goal into small, non-overlapping tasks. Identify dependencies, "
            "roles, concrete acceptance criteria, and likely files only when grounded in context. "
            "Use only the listed providers. Prefer coding, testing, and independent review tasks. "
            "Return ONLY a JSON array. Each object must contain: id, title, role, provider, "
            "instructions, depends_on (array of task IDs), acceptance_criteria (non-empty array), "
            "files (array, may be empty). No markdown fences or commentary.\n\n"
            f"Available providers: {', '.join(self.provider_names)}"
        )
        prompt = f"Project goal:\n{goal}\n\nProject context supplied by the user/app:\n{context or '(none)'}"
        output = self.ask_fn(provider, system, prompt, [], cfg)
        import json
        if not isinstance(output, str) or len(output) > MAX_PLAN_RESPONSE_CHARS:
            raise ValueError("The Master returned an invalid or oversized plan response. Please retry.")
        candidate = output.strip()
        if candidate.startswith("```"):
            lines = candidate.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            candidate = "\n".join(lines).strip()
        decoder = json.JSONDecoder()
        payload = None
        payload_end = None
        for index, char in enumerate(candidate):
            if char == "[":
                try:
                    payload, consumed = decoder.raw_decode(candidate[index:])
                    payload_end = index + consumed
                    break
                except json.JSONDecodeError:
                    continue
        trailing = candidate[payload_end:].strip() if payload_end is not None else ""
        if trailing == "`" * 3:
            trailing = ""
        if not isinstance(payload, list) or payload_end is None or trailing:
            raise ValueError("The Master returned invalid JSON. Please retry.")
        plan = validate_master_plan(payload, goal=goal, provider=provider)
        invalid = [task.provider for task in plan.tasks if task.provider not in self.provider_names]
        if invalid:
            raise ValueError("The Master assigned a task to an unconfigured provider.")
        return plan
