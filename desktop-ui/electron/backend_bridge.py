"""Restricted JSON-lines bridge from Electron to the existing DuoAI Python core.

The renderer never imports Python modules or receives provider credentials.
Requests are allow-listed and each response is a single JSON line.
"""
from __future__ import annotations

import json
import hashlib
import logging
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path, PureWindowsPath

BACKEND_PROTOCOL_VERSION = 1
logger = logging.getLogger("duo.backend")
MAX_SAFE_JSON_INTEGER = 9_007_199_254_740_991

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core
import provider_registry
from orchestrator.master import MASTER_PLAN_SCHEMA_VERSION, validate_master_plan, _is_safe_project_path


def _provider_state():
    cfg = core.get_cfg()
    result = []
    for name, spec in provider_registry.PROVIDERS.items():
        result.append({
            "id": name,
            "label": {
                "claude": "Anthropic Claude", "chatgpt": "OpenAI",
                "gemini": "Google Gemini", "mistral": "Mistral",
                "groq": "Groq", "openrouter": "OpenRouter",
                "cerebras": "Cerebras",
            }.get(name, name.title()),
            "connected": bool(core.get_key(name)),
            "model": cfg.get(core.MK[name], spec.default_model),
            "models": list(spec.models),
            "master": cfg.get("master_provider") == name,
        })
    return result


def _require_provider(args):
    """Validate provider identifiers before using them as registry keys."""
    provider = args.get("provider")
    if not isinstance(provider, str) or provider not in provider_registry.PROVIDERS:
        raise ValueError("Unsupported provider.")
    return provider


def _run_project_ids():
    """Return unique, validated project IDs for local worker-history lookup."""
    project_ids = ["adhoc"]
    seen = {"adhoc"}
    projects = core.list_projects()
    if not isinstance(projects, list):
        return project_ids
    for project in projects:
        if not isinstance(project, dict):
            continue
        project_id = project.get("id")
        if (
            isinstance(project_id, str)
            and len(project_id) == 8
            and all(char in "0123456789abcdef" for char in project_id)
            and project_id not in seen
        ):
            seen.add(project_id)
            project_ids.append(project_id)
    return project_ids


def _compact_run_history_item(item, project_id):
    """Keep dashboard history bounded and safe for renderer consumption."""
    results = item.get("results", [])
    if not isinstance(results, list):
        results = []
    compact_results = []
    for result in results[:200]:
        if not isinstance(result, dict):
            continue
        artifacts = result.get("artifacts", [])
        if not isinstance(artifacts, list):
            artifacts = []
        completed_at = result.get("completed_at")
        try:
            valid_timestamp = (
                not isinstance(completed_at, bool)
                and isinstance(completed_at, (int, float))
                and math.isfinite(completed_at)
            )
        except (OverflowError, TypeError, ValueError):
            valid_timestamp = False
        if not valid_timestamp:
            completed_at = None
        started_at = result.get("started_at")
        try:
            valid_start = (
                not isinstance(started_at, bool)
                and isinstance(started_at, (int, float))
                and math.isfinite(started_at)
            )
        except (OverflowError, TypeError, ValueError):
            valid_start = False
        if not valid_start:
            started_at = None
        duration_ms = result.get("duration_ms")
        if (isinstance(duration_ms, bool) or not isinstance(duration_ms, int)
                or not 0 <= duration_ms <= MAX_SAFE_JSON_INTEGER):
            duration_ms = None
        compact_results.append({
            "task_id": result.get("task_id", "")[:120] if isinstance(result.get("task_id", ""), str) else "",
            "title": result.get("title", "")[:160] if isinstance(result.get("title", ""), str) else "",
            "role": result.get("role", "")[:40] if isinstance(result.get("role", ""), str) else "",
            "provider": result.get("provider", "")[:60] if isinstance(result.get("provider", ""), str) else "",
            "status": result.get("status", "")[:40] if isinstance(result.get("status", ""), str) else "",
            "artifacts": [path[:500] for path in artifacts[:10] if isinstance(path, str)],
            "started_at": started_at,
            "completed_at": completed_at,
            "duration_ms": duration_ms,
        })
    def count(name):
        value = item.get(name, 0)
        return (
            value if isinstance(value, int) and not isinstance(value, bool)
            and 0 <= value <= MAX_SAFE_JSON_INTEGER else 0
        )
    goal = item.get("goal", "")
    status = item.get("status", "unknown")
    master_provider = item.get("master_provider", "")
    def timestamp(value):
        try:
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value)):
                return None
            return value
        except (OverflowError, TypeError, ValueError):
            return None

    run_created_at = timestamp(item.get("created_at", 0))
    run_started_at = timestamp(item.get("started_at"))
    run_completed_at = timestamp(item.get("completed_at"))
    run_duration_ms = item.get("duration_ms")
    if (isinstance(run_duration_ms, bool) or not isinstance(run_duration_ms, int)
            or not 0 <= run_duration_ms <= MAX_SAFE_JSON_INTEGER):
        run_duration_ms = None
    schema_version = item.get("plan_schema_version", MASTER_PLAN_SCHEMA_VERSION)
    if (isinstance(schema_version, bool) or not isinstance(schema_version, int)
            or not 0 <= schema_version <= MAX_SAFE_JSON_INTEGER):
        schema_version = MASTER_PLAN_SCHEMA_VERSION
    return {
        "run_id": item["run_id"],
        "project_id": project_id,
        "status": status[:40] if isinstance(status, str) else "unknown",
        "completed": count("completed"),
        "failed": count("failed"),
        "blocked": count("blocked"),
        "created_at": run_created_at,
        "started_at": run_started_at,
        "completed_at": run_completed_at,
        "duration_ms": run_duration_ms,
        "goal": goal[:500] if isinstance(goal, str) else "",
        "master_provider": master_provider[:60] if isinstance(master_provider, str) else "",
        "plan_schema_version": schema_version,
        "task_count": count("task_count"),
        "results": compact_results,
        "results_truncated": len(results) > 200,
    }


def _full_run_for_renderer(item, project_id):
    """Return a bounded, typed run detail object for the Electron renderer."""
    def text_value(value, limit):
        return value[:limit] if isinstance(value, str) else ""

    def timestamp(value):
        try:
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value)):
                return None
            return value
        except (OverflowError, TypeError, ValueError):
            return None

    def nonnegative_int(value):
        return (
            value if isinstance(value, int) and not isinstance(value, bool)
            and 0 <= value <= MAX_SAFE_JSON_INTEGER else 0
        )

    raw_results = item.get("results", [])
    if not isinstance(raw_results, list):
        raw_results = []
    results = []
    for result in raw_results[:12]:
        if not isinstance(result, dict):
            continue
        artifacts = result.get("artifacts", [])
        if not isinstance(artifacts, list):
            artifacts = []
        duration = result.get("duration_ms")
        if (isinstance(duration, bool) or not isinstance(duration, int)
                or not 0 <= duration <= MAX_SAFE_JSON_INTEGER):
            duration = None
        task_id = text_value(result.get("task_id"), 120)
        proposal_applied = False
        applied_project_root = ""
        run_workspace = item.get("workspace")
        task_workspace = result.get("workspace")
        if task_id and isinstance(run_workspace, str) and isinstance(task_workspace, str):
            try:
                run_root = Path(run_workspace).resolve(strict=True)
                task_root = Path(task_workspace).resolve(strict=True)
                manifest_path = task_root / "applied.json"
                if (task_root.parent == run_root and task_root.name == task_id
                        and not manifest_path.is_symlink() and manifest_path.is_file()
                        and manifest_path.stat().st_size <= 10_000_000):
                    manifest = json.loads(manifest_path.read_text("utf-8"))
                    if (isinstance(manifest, dict)
                            and isinstance(manifest.get("project_root"), str)
                            and isinstance(manifest.get("files"), list)):
                        proposal_applied = True
                        applied_project_root = manifest["project_root"]
            except (OSError, ValueError, RuntimeError):
                pass
        results.append({
            "task_id": task_id,
            "title": text_value(result.get("title"), 160),
            "role": text_value(result.get("role"), 40),
            "provider": text_value(result.get("provider"), 60),
            "status": text_value(result.get("status"), 40) or "unknown",
            "output": text_value(result.get("output"), 100_000),
            "error": text_value(result.get("error"), 2_000),
            "workspace": text_value(result.get("workspace"), 2_048),
            "artifacts": [path[:500] for path in artifacts[:30] if isinstance(path, str)],
            "started_at": timestamp(result.get("started_at")),
            "completed_at": timestamp(result.get("completed_at")),
            "duration_ms": duration,
            "proposal_applied": proposal_applied,
            "applied_project_root": applied_project_root,
        })
    attempts = item.get("attempts", {})
    if not isinstance(attempts, dict):
        attempts = {}
    attempts = {
        key[:120]: value for key, value in list(attempts.items())[:12]
        if isinstance(key, str) and isinstance(value, int)
        and not isinstance(value, bool) and 0 <= value <= 5
    }
    schema_version = item.get("plan_schema_version", MASTER_PLAN_SCHEMA_VERSION)
    if (isinstance(schema_version, bool) or not isinstance(schema_version, int)
            or not 0 <= schema_version <= MAX_SAFE_JSON_INTEGER):
        schema_version = MASTER_PLAN_SCHEMA_VERSION
    duration = item.get("duration_ms")
    if (isinstance(duration, bool) or not isinstance(duration, int)
            or not 0 <= duration <= MAX_SAFE_JSON_INTEGER):
        duration = None
    max_parallel = item.get("max_parallel", 1)
    if isinstance(max_parallel, bool) or not isinstance(max_parallel, int) or not 1 <= max_parallel <= 3:
        max_parallel = 1
    return {
        "run_id": item.get("run_id", ""),
        "project_id": project_id,
        "status": text_value(item.get("status"), 40) or "unknown",
        "created_at": timestamp(item.get("created_at")),
        "started_at": timestamp(item.get("started_at")),
        "updated_at": timestamp(item.get("updated_at")),
        "completed_at": timestamp(item.get("completed_at")),
        "duration_ms": duration,
        "goal": text_value(item.get("goal"), 12_000),
        "master_provider": text_value(item.get("master_provider"), 60),
        "plan_schema_version": schema_version,
        "task_count": nonnegative_int(item.get("task_count")),
        "max_parallel": max_parallel,
        "completed": nonnegative_int(item.get("completed")),
        "failed": nonnegative_int(item.get("failed")),
        "blocked": nonnegative_int(item.get("blocked")),
        "pending": nonnegative_int(item.get("pending")),
        "workspace": text_value(item.get("workspace"), 2_048),
        "attempts": attempts,
        "results": results,
        "results_truncated": len(raw_results) > len(results),
        "source_project_modified": item.get("source_project_modified") is True,
        "commands_executed": item.get("commands_executed") is True,
    }


def _list_runs(project_id):
    if not isinstance(project_id, str):
        raise ValueError("Invalid project identifier.")
    if project_id != "adhoc" and (len(project_id) != 8 or any(c not in "0123456789abcdef" for c in project_id)):
        raise ValueError("Invalid project identifier.")
    project_root = core.WORK / project_id
    root = project_root / "agents"
    runs = []
    # Do not follow a replaced project or agents directory outside the local
    # workspace, even when the final run folders themselves look ordinary.
    if project_root.is_symlink() or root.is_symlink():
        return runs
    if root.exists():
        for folder in root.iterdir():
            if (
                folder.is_symlink()
                or not folder.is_dir()
                or not re.fullmatch(r"[a-f0-9]{32}", folder.name)
            ):
                continue
            record = folder / "run.json"
            if record.is_symlink() or not record.is_file():
                continue
            try:
                if record.stat().st_size > 10_000_000:
                    continue
                data = json.loads(record.read_text("utf-8"))
                if not isinstance(data, dict) or data.get("run_id") != folder.name:
                    continue
                results = data.get("results", [])
                if not isinstance(results, list):
                    data["results"] = []
                created_at = data.get("created_at")
                if (
                    isinstance(created_at, bool)
                    or not isinstance(created_at, (int, float))
                    or not math.isfinite(created_at)
                ):
                    created_at = record.stat().st_mtime
                data["created_at"] = created_at
                runs.append(data)
            except (OSError, ValueError, TypeError, OverflowError):
                continue
    return sorted(runs, key=lambda item: item["created_at"], reverse=True)[:30]



def _apply_proposals(run_id, task_id, project_root):
    import re
    import tempfile
    import shutil
    if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
        raise ValueError("Invalid run identifier.")
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", task_id):
        raise ValueError("Invalid task identifier.")
    if not isinstance(project_root, str) or not project_root.strip():
        raise ValueError("Choose the target project folder first.")
    root = Path(project_root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Target project is not a directory.")
    found = []
    for project_id in _run_project_ids():
        project_root = core.WORK / project_id
        agents_root = project_root / "agents"
        run_dir_candidate = agents_root / run_id
        if project_root.is_symlink() or agents_root.is_symlink() or run_dir_candidate.is_symlink():
            continue
        record = run_dir_candidate / "run.json"
        if record.is_symlink():
            raise ValueError("Saved worker run record cannot be a symlink.")
        if record.is_file() and record.stat().st_size <= 10_000_000:
            found.append((project_id, record))
    if len(found) != 1:
        raise ValueError("Saved worker run was not found.")
    project_id, record = found[0]
    run_dir = record.parent.resolve(strict=True)
    if run_dir.parent != (core.WORK / project_id / "agents").resolve():
        raise ValueError("Invalid worker run location.")
    data = json.loads(record.read_text("utf-8"))
    if not isinstance(data, dict) or data.get("run_id") != run_id or not isinstance(data.get("results"), list):
        raise ValueError("Saved worker run record is invalid.")
    item = next((r for r in data["results"] if isinstance(r, dict) and r.get("task_id") == task_id and r.get("role") == "coding"), None)
    if not item or item.get("status") != "completed" or not item.get("artifacts"):
        raise ValueError("This task has no completed coding proposals.")
    task_dir = Path(item.get("workspace", "")).resolve(strict=True)
    if task_dir.parent != run_dir or task_dir.name != task_id:
        raise ValueError("Invalid proposal workspace.")
    manifest_path = task_dir / "applied.json"
    if manifest_path.is_symlink():
        raise ValueError("Proposal application manifest cannot be a symlink.")
    if manifest_path.exists():
        raise ValueError("Proposal has already been applied; roll it back before applying again.")
    prepared = []
    seen_artifacts = set()
    for artifact in item["artifacts"]:
        if not isinstance(artifact, str) or not artifact.startswith("proposals/"):
            raise ValueError("Invalid proposal artifact.")
        relative = artifact[len("proposals/"):]
        if "\\" in relative:
            raise ValueError("Proposed file paths must use forward slashes.")
        rel = Path(relative)
        if rel.is_absolute() or rel.drive or not rel.parts or any(p in ("", ".", "..") for p in rel.parts):
            raise ValueError("Unsafe proposed file path.")
        sensitive = {".env", ".env.local", ".env.production", "secrets.json", "credentials.json", "key.json", "keys.json", "id_rsa", "id_ed25519"}
        if any(part.casefold() in sensitive or part.casefold().startswith(".env.")
               or part.casefold().endswith((".pem", ".key", ".p12", ".pfx")) for part in rel.parts):
            raise ValueError("Proposals cannot target sensitive project files.")
        if not _is_safe_project_path(rel.as_posix()):
            raise ValueError("Unsafe proposed file path.")
        normalized = rel.as_posix().casefold()
        if normalized in seen_artifacts:
            raise ValueError("Proposal artifact list contains duplicate paths.")
        seen_artifacts.add(normalized)
        proposal = task_dir
        for part in ("proposals", *rel.parts):
            proposal = proposal / part
            if proposal.is_symlink():
                raise ValueError("Proposal source path contains a symlink.")
        if not proposal.is_file() or proposal.stat().st_size > 1000000:
            raise ValueError("Proposal file is missing, unsafe, or too large.")
        current = root
        for part in rel.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Target path contains a symlink.")
        target = current
        if root not in target.parent.resolve().parents and target.parent.resolve() != root:
            raise ValueError("Target path escapes the project.")
        if target.is_symlink():
            raise ValueError("Target file cannot be a symlink.")
        if target.exists() and not target.is_file():
            raise ValueError("Proposal target must be a regular file.")
        prepared.append((rel, proposal, target, target.exists()))

    applied = []
    manifest = []
    try:
        for rel, proposal, target, existed_before in prepared:
            target.parent.mkdir(parents=True, exist_ok=True)
            backup_relative = None
            if existed_before:
                backup = task_dir / "backups" / rel
                current_backup = task_dir
                for part in ("backups", *rel.parts):
                    current_backup = current_backup / part
                    if current_backup.is_symlink():
                        raise ValueError("Backup destination path contains a symlink.")
                if backup.exists():
                    raise ValueError("Backup destination already exists.")
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, backup)
                backup_relative = backup.relative_to(task_dir).as_posix()
                backup_sha256 = hashlib.sha256(backup.read_bytes()).hexdigest()
            else:
                backup_sha256 = None
            entry = {"path": rel.as_posix(), "existed_before": existed_before,
                     "backup": backup_relative, "backup_sha256": backup_sha256}
            manifest.append(entry)
            fd, temporary = tempfile.mkstemp(prefix="." + target.name + ".", suffix=".duo-tmp", dir=target.parent)
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(proposal.read_bytes())
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, target)
            except Exception:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
                raise
            applied.append({"path": rel.as_posix(), "overwrote_existing": existed_before})
    except Exception as apply_error:
        rollback_errors = []
        for entry in reversed(manifest):
            target = root / Path(entry["path"])
            try:
                if entry["existed_before"]:
                    backup = task_dir / entry["backup"]
                    if not backup.is_file() or backup.is_symlink():
                        raise ValueError("A required transaction backup is missing.")
                    shutil.copy2(backup, target)
                else:
                    target.unlink(missing_ok=True)
            except Exception as rollback_error:
                rollback_errors.append(str(rollback_error))
        if rollback_errors:
            raise RuntimeError("Proposal application failed and automatic rollback was incomplete: " + "; ".join(rollback_errors)) from apply_error
        raise
    manifest_path = task_dir / "applied.json"
    fd, temporary_manifest = tempfile.mkstemp(prefix=".applied.", suffix=".tmp", dir=task_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"project_root": str(root), "files": manifest}, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_manifest, manifest_path)
    except Exception as manifest_error:
        try:
            os.unlink(temporary_manifest)
        except OSError:
            pass
        rollback_errors = []
        for entry in reversed(manifest):
            target = root / Path(entry["path"])
            try:
                if entry["existed_before"]:
                    backup = task_dir / entry["backup"]
                    if not backup.is_file() or backup.is_symlink():
                        raise ValueError("A required transaction backup is missing.")
                    shutil.copy2(backup, target)
                else:
                    target.unlink(missing_ok=True)
            except Exception as rollback_error:
                rollback_errors.append(str(rollback_error))
        if rollback_errors:
            raise RuntimeError("Writing the proposal manifest failed and automatic rollback was incomplete: " + "; ".join(rollback_errors)) from manifest_error
        raise
    return {"applied": applied, "backup_folder": str(task_dir / "backups")}


def _test_command(command: str, *, windows: bool | None = None) -> list[str]:
    """Return an allow-listed command with the correct platform executable."""
    commands = {
        "pytest": [sys.executable, "-m", "pytest", "-q"],
        "unittest": [sys.executable, "-m", "unittest", "discover", "-v"],
        "npm-build": ["npm", "run", "build"],
        "npm-test": ["npm", "test", "--", "--run"],
    }
    if command not in commands:
        raise ValueError("Unsupported test command.")
    selected = list(commands[command])
    use_windows = os.name == "nt" if windows is None else windows
    if use_windows and selected[0] == "npm":
        selected[0] = "npm.cmd"
    return selected


def _test_environment():
    """Keep ordinary runtime settings but do not expose credential-like variables to project tests."""
    sensitive_tokens = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "AUTH")
    unsafe_runtime_names = {
        "PYTHONPATH", "PYTHONHOME", "NODE_OPTIONS", "NODE_PATH",
        "ELECTRON_RUN_AS_NODE", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
        "SSH_AUTH_SOCK", "GPG_AGENT_INFO", "KUBECONFIG", "DOCKER_CONFIG",
        "CLOUDSDK_CONFIG", "AWS_CONFIG_FILE", "BOTO_CONFIG",
        "GIT_ASKPASS", "SSH_ASKPASS", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
    }
    environment = {
        name: value for name, value in os.environ.items()
        if name.upper() not in unsafe_runtime_names
        and not any(token in name.upper() for token in sensitive_tokens)
    }
    environment["CI"] = "1"
    return environment


def _redact_provider_error(provider, error):
    message = str(error)
    try:
        secret = core.get_key(provider)
    except Exception:
        secret = None
    if isinstance(secret, str) and secret:
        message = message.replace(secret, "[redacted]")
    return message[:1000] or "Provider connection failed."


def dispatch(method, args):
    if not isinstance(args, dict):
        raise ValueError("Request arguments must be an object.")

    if method == "health":
        return {
            "ok": True,
            "app": "DuoAI Studio",
            "backend": "python-core",
            "protocol_version": BACKEND_PROTOCOL_VERSION,
            "providers": len(provider_registry.PROVIDERS),
            "provider_status": _provider_state(),
        }

    if method == "providers.list":
        cfg = core.get_cfg()
        return {
            "providers": _provider_state(),
            "master_provider": cfg.get("master_provider", "gemini"),
            "lead_provider": cfg.get("lead", "claude"),
            "coding_mode": bool(cfg.get("coding", True)),
        }

    if method == "providers.save":
        provider = _require_provider(args)
        api_key = args.get("api_key", "")
        if not isinstance(api_key, str) or len(api_key) > 4096:
            raise ValueError("Invalid API key value.")
        model = args.get("model")
        if model is not None:
            if not isinstance(model, str) or not provider_registry.is_valid_model_id(model.strip()):
                raise ValueError("Invalid model name.")
            model = model.strip()
        if api_key:
            core.set_key(provider, api_key)
        cfg = core.get_cfg()
        if model is not None:
            cfg[core.MK[provider]] = model
        if args.get("make_master") is True:
            cfg["master_provider"] = provider
        core.set_cfg(cfg)
        return {"providers": _provider_state(), "master_provider": cfg["master_provider"]}

    if method == "providers.remove":
        provider = _require_provider(args)
        core.del_key(provider)
        cfg = core.get_cfg()
        if cfg.get("master_provider", "gemini") == provider:
            cfg["master_provider"] = next(
                (name for name in provider_registry.PROVIDERS if name != provider and core.get_key(name)),
                "gemini",
            )
        if cfg.get("lead", "claude") == provider:
            cfg["lead"] = next(
                (name for name in provider_registry.PROVIDERS if name != provider and core.get_key(name)),
                "claude",
            )
        core.set_cfg(cfg)
        return {"providers": _provider_state(), "master_provider": cfg.get("master_provider", "gemini")}

    if method == "providers.test":
        provider = _require_provider(args)
        try:
            models = core.test_provider_connection(provider)
        except Exception as exc:
            raise ValueError(_redact_provider_error(provider, exc)) from exc
        return {"provider": provider, "connected": True, "models": models}

    if method == "projects.list":
        return {"projects": core.list_projects()}

    if method == "projects.create":
        name = args.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
            raise ValueError("Project name must be 1–100 characters.")
        return {"project": core.new_project(name.strip())}

    if method == "projects.delete":
        return core.delete_project(args.get("project_id"))

    if method == "projects.duplicate":
        return {"project": core.duplicate_project(args.get("project_id"), args.get("name"))}

    if method == "projects.get":
        project_id = args.get("project_id")
        project = next((p for p in core.list_projects() if p["id"] == project_id), None)
        if project is None:
            raise ValueError("Project not found.")
        return {"project": project}

    if method == "projects.update":
        project = args.get("project")
        if not isinstance(project, dict):
            raise ValueError("Project must be an object.")
        existing = next((p for p in core.list_projects() if p["id"] == project.get("id")), None)
        if existing is None:
            raise ValueError("Project not found.")
        # The renderer may update only these user-editable fields.
        name = project.get("name", existing["name"])
        prompt = project.get("prompt", existing.get("prompt", ""))
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
            raise ValueError("Project name must contain 1–100 characters.")
        if not isinstance(prompt, str) or len(prompt) > 12000:
            raise ValueError("Project brief must be text of at most 12,000 characters.")
        existing["name"] = name.strip()
        existing["prompt"] = prompt
        core.save_project(existing)
        return {"project": existing}

    if method == "memory.get":
        return {"memory": core.get_mem()}

    if method == "memory.save":
        value = args.get("memory")
        if not isinstance(value, str):
            raise ValueError("Memory must be text.")
        core.set_mem(value)
        return {"memory": core.get_mem()}


    if method == "workspace.inspect":
        from orchestrator.context import IGNORED_DIRS, MAX_DEPTH, MAX_DIRECTORIES, SENSITIVE_NAMES, inspect_project
        value = args.get("project_root")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Choose a project folder first.")
        root = Path(value).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Project folder is not a directory.")
        files = []
        truncated = False
        visited_directories = 0
        ignored = {name.casefold() for name in IGNORED_DIRS}
        for current, dirs, names in os.walk(root, followlinks=False):
            visited_directories += 1
            if visited_directories > MAX_DIRECTORIES:
                truncated = True
                break
            current_path = Path(current)
            depth = len(current_path.relative_to(root).parts)
            traversable = sorted(
                name for name in dirs
                if name.casefold() not in ignored and not (current_path / name).is_symlink()
            )
            if depth >= MAX_DEPTH:
                truncated = truncated or bool(traversable)
                dirs[:] = []
            else:
                dirs[:] = traversable
            for name in sorted(names):
                path = current_path / name
                folded_name = name.casefold()
                if (path.is_symlink() or folded_name in SENSITIVE_NAMES
                        or folded_name.startswith((".env.", "firebase-adminsdk-"))
                        or path.suffix.casefold() in {".pem", ".key", ".p12", ".pfx"}):
                    continue
                try:
                    size = path.stat().st_size
                except OSError:
                    continue
                if len(files) >= 500:
                    truncated = True
                    break
                files.append({"path": path.relative_to(root).as_posix(), "size": size, "readable": size <= 1_000_000})
        return {"root": str(root), "files": files, "truncated": truncated, "context": inspect_project(str(root))}

    if method == "workspace.read":
        value, relative = args.get("project_root"), args.get("path")
        if not isinstance(value, str) or not isinstance(relative, str):
            raise ValueError("Project folder and relative file path are required.")
        root = Path(value).expanduser().resolve(strict=True)
        normalized = relative.replace("\\", "/")
        raw_parts = normalized.split("/")
        if any(part in ("", ".", "..") for part in raw_parts):
            raise ValueError("Unsafe relative file path.")
        rel = Path(*raw_parts)
        if (rel.is_absolute() or rel.drive or PureWindowsPath(normalized).drive
                or PureWindowsPath(normalized).is_absolute() or not rel.parts):
            raise ValueError("Unsafe relative file path.")
        current = root
        for part in rel.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Symlinks are not allowed.")
        target = current.resolve(strict=True)
        if root not in target.parents or not target.is_file() or target.stat().st_size > 1000000:
            raise ValueError("File is outside the project, missing, or too large.")
        from orchestrator.context import SENSITIVE_DIRS, SENSITIVE_NAMES
        if (any(part.casefold() in SENSITIVE_DIRS for part in rel.parts)
                or target.name.casefold() in SENSITIVE_NAMES
                or target.name.casefold().startswith((".env.", "firebase-adminsdk-"))
                or target.suffix.casefold() in {".pem", ".key", ".p12", ".pfx"}):
            raise ValueError("Sensitive files cannot be opened in the workspace viewer.")
        try:
            return {"path": relative, "content": target.read_text("utf-8")}
        except UnicodeError as exc:
            raise ValueError("This file is not UTF-8 text.") from exc

    if method == "proposals.apply":
        return _apply_proposals(args.get("run_id"), args.get("task_id"), args.get("project_root"))


    if method == "proposals.rollback":
        import tempfile
        run_id, task_id, project_root = args.get("run_id"), args.get("task_id"), args.get("project_root")
        if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
            raise ValueError("Invalid run identifier.")
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", task_id):
            raise ValueError("Invalid task identifier.")
        if not isinstance(project_root, str) or not project_root.strip():
            raise ValueError("Choose the target project folder first.")
        root = Path(project_root).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Target project is not a directory.")
        found = []
        for project_id in _run_project_ids():
            project_root = core.WORK / project_id
            agents_root = project_root / "agents"
            run_dir_candidate = agents_root / run_id
            if project_root.is_symlink() or agents_root.is_symlink() or run_dir_candidate.is_symlink():
                continue
            record = run_dir_candidate / "run.json"
            if record.is_symlink():
                raise ValueError("Saved worker run record cannot be a symlink.")
            if record.is_file() and record.stat().st_size <= 10_000_000:
                found.append((project_id, record))
        if len(found) != 1:
            raise ValueError("Saved worker run was not found.")
        project_id, record = found[0]
        run_dir = record.parent.resolve(strict=True)
        if run_dir.parent != (core.WORK / project_id / "agents").resolve():
            raise ValueError("Invalid worker run location.")
        data = json.loads(record.read_text("utf-8"))
        if not isinstance(data, dict) or data.get("run_id") != run_id or not isinstance(data.get("results"), list):
            raise ValueError("Saved worker run record is invalid.")
        item = next((r for r in data["results"] if isinstance(r, dict) and r.get("task_id") == task_id and r.get("role") == "coding"), None)
        if not item:
            raise ValueError("Coding task was not found.")
        task_dir = Path(item.get("workspace", "")).resolve(strict=True)
        if task_dir.parent != run_dir or task_dir.name != task_id:
            raise ValueError("Invalid proposal workspace.")
        manifest_path = task_dir / "applied.json"
        if manifest_path.is_symlink():
            raise ValueError("Rollback manifest cannot be a symlink.")
        if not manifest_path.is_file():
            raise ValueError("No applied change set is available to roll back.")
        if manifest_path.stat().st_size > 10_000_000:
            raise ValueError("Rollback manifest is too large.")
        manifest = json.loads(manifest_path.read_text("utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("Rollback manifest must be an object.")
        if manifest.get("project_root") != str(root):
            raise ValueError("Rollback must target the same project folder used for applying.")
        entries = manifest.get("files")
        if not isinstance(entries, list):
            raise ValueError("Rollback manifest has an invalid file list.")
        prepared = []
        seen_paths = set()
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
                raise ValueError("Rollback manifest contains an invalid file entry.")
            relative = entry["path"]
            if "\\" in relative:
                raise ValueError("Rollback paths must use forward slashes.")
            rel = Path(relative)
            if rel.is_absolute() or rel.drive or not rel.parts or any(p in ("", ".", "..") for p in rel.parts):
                raise ValueError("Unsafe rollback path.")
            sensitive = {".env", ".env.local", ".env.production", "secrets.json", "credentials.json", "key.json", "keys.json", "id_rsa", "id_ed25519"}
            if any(part.casefold() in sensitive or part.casefold().startswith(".env.")
                   or part.casefold().endswith((".pem", ".key", ".p12", ".pfx")) for part in rel.parts):
                raise ValueError("Rollback cannot target sensitive project files.")
            if not _is_safe_project_path(rel.as_posix()):
                raise ValueError("Unsafe rollback path.")
            normalized = rel.as_posix().casefold()
            if normalized in seen_paths:
                raise ValueError("Rollback manifest contains duplicate file paths.")
            seen_paths.add(normalized)
            current = root
            for part in rel.parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError("Rollback path contains a symlink.")
            target = current
            if root not in target.parent.resolve().parents and target.parent.resolve() != root:
                raise ValueError("Rollback path escapes the project.")
            existed_before = entry.get("existed_before")
            if not isinstance(existed_before, bool):
                raise ValueError("Rollback manifest has an invalid original-file flag.")
            backup = None
            if existed_before:
                backup_relative = entry.get("backup")
                if not isinstance(backup_relative, str):
                    raise ValueError("Rollback backup path is invalid.")
                backup_rel = Path(backup_relative)
                if (backup_rel.is_absolute() or backup_rel.drive or not backup_rel.parts
                        or backup_rel.parts[0] != "backups"
                        or any(part in ("", ".", "..") for part in backup_rel.parts)):
                    raise ValueError("Rollback backup path escapes the saved backup folder.")
                backup = task_dir / backup_rel
                current_backup = task_dir
                for part in backup_rel.parts:
                    current_backup = current_backup / part
                    if current_backup.is_symlink():
                        raise ValueError("Rollback backup path contains a symlink.")
                resolved_backup = backup.resolve(strict=True)
                if task_dir not in resolved_backup.parents or not resolved_backup.is_file():
                    raise ValueError("A required backup is missing or outside the saved run.")
                expected_hash = entry.get("backup_sha256")
                if expected_hash is not None:
                    if not isinstance(expected_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_hash):
                        raise ValueError("Rollback manifest contains an invalid backup hash.")
                    actual_hash = hashlib.sha256(backup.read_bytes()).hexdigest()
                    if actual_hash != expected_hash:
                        raise ValueError("A required backup failed its integrity check.")
            prepared.append((rel, target, existed_before, backup))

        restored = []
        for rel, target, existed_before, backup in reversed(prepared):
            if existed_before:
                target.parent.mkdir(parents=True, exist_ok=True)
                fd, temporary = tempfile.mkstemp(prefix="." + target.name + ".", suffix=".duo-rollback", dir=target.parent)
                try:
                    with os.fdopen(fd, "wb") as handle:
                        handle.write(backup.read_bytes())
                        handle.flush()
                        os.fsync(handle.fileno())
                    os.replace(temporary, target)
                except Exception:
                    try:
                        os.unlink(temporary)
                    except OSError:
                        pass
                    raise
            elif target.exists():
                target.unlink()
            restored.append(rel.as_posix())
        manifest_path.unlink(missing_ok=True)
        return {"rolled_back": restored}

    if method == "tests.run":
        value, command = args.get("project_root"), args.get("command")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Choose a project folder first.")
        root = Path(value).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Project folder is not a directory.")
        if not isinstance(command, str):
            raise ValueError("Unsupported test command.")
        argv = _test_command(command)
        started = time.monotonic()
        try:
            result = subprocess.run(argv, cwd=root, capture_output=True, text=True,
                                    timeout=180, shell=False, env=_test_environment())
            combined_output = result.stdout + "\n" + result.stderr
            return {"command": command, "exit_code": result.returncode,
                    "passed": result.returncode == 0,
                    "output": combined_output[-24000:],
                    "output_truncated": len(combined_output) > 24000,
                    "duration_ms": round((time.monotonic() - started) * 1000)}
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            combined_output = str(stdout) + "\n" + str(stderr)
            return {"command": command, "exit_code": None, "passed": False, "timed_out": True,
                    "output": combined_output[-24000:] + "\nTimed out after 180 seconds.",
                    "output_truncated": len(combined_output) > 24000,
                    "duration_ms": round((time.monotonic() - started) * 1000)}
        except FileNotFoundError as exc:
            raise ValueError("Required test tool is not installed: " + str(exc.filename)) from exc

    if method == "master.plan":
        goal = args.get("goal")
        if not isinstance(goal, str) or not goal.strip() or len(goal) > 12000:
            raise ValueError("Describe the work first (maximum 12,000 characters).")
        project_root = args.get("project_root")
        if project_root is not None and (not isinstance(project_root, str) or len(project_root) > 2048):
            raise ValueError("Invalid project folder.")
        plan = core.create_master_plan(goal.strip(), project_root=project_root)
        context = ""
        resolved_root = None
        if project_root:
            resolved_root = str(Path(project_root).expanduser().resolve(strict=True))
            from orchestrator.context import inspect_project
            context = inspect_project(resolved_root)
        return {"plan": plan.as_dict(), "project_context": context, "project_root": resolved_root}

    if method == "master.run":
        payload = args.get("plan")
        if not isinstance(payload, dict):
            raise ValueError("A Master plan is required.")
        schema_version = payload.get("schema_version", MASTER_PLAN_SCHEMA_VERSION)
        if (isinstance(schema_version, bool) or not isinstance(schema_version, int)
                or schema_version != MASTER_PLAN_SCHEMA_VERSION):
            raise ValueError("Unsupported Master plan schema version.")
        provider = payload.get("master_provider")
        if not isinstance(provider, str) or provider not in provider_registry.PROVIDERS or not core.get_key(provider):
            raise ValueError("Connect the selected Master provider before running workers.")
        plan = validate_master_plan(payload.get("tasks"), goal=payload.get("goal", ""), provider=provider)
        project_id = args.get("project_id", "adhoc")
        project_context = args.get("project_context", "")
        if not isinstance(project_context, str) or len(project_context) > 20000:
            raise ValueError("Project context is too large.")
        result = core.run_master_workers(plan, project_id=project_id, project_context=project_context)
        return {"run": result}

    if method == "runs.list":
        project_id = args.get("project_id", "adhoc")
        if not isinstance(project_id, str):
            raise ValueError("Invalid project identifier.")
        return {"runs": _list_runs(project_id)}

    if method == "runs.list_all":
        project_ids = _run_project_ids()
        runs = []
        for project_id in project_ids:
            for item in _list_runs(project_id):
                runs.append(_compact_run_history_item(item, project_id))
        runs.sort(key=lambda item: item.get("created_at", 0), reverse=True)
        return {"runs": runs[:60]}

    if method == "runs.get":
        run_id = args.get("run_id")
        if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
            raise ValueError("Invalid run identifier.")
        project_ids = _run_project_ids()
        matches = [
            {**item, "project_id": project_id}
            for project_id in project_ids
            for item in _list_runs(project_id)
            if item.get("run_id") == run_id
        ]
        if len(matches) != 1:
            raise ValueError("Saved worker run was not found.")
        return {"run": _full_run_for_renderer(matches[0], matches[0]["project_id"])}

    raise ValueError("Unsupported backend operation.")


MAX_REQUEST_CHARS = 1_000_000
MAX_RESPONSE_CHARS = 8_000_000
MAX_REQUEST_ID_CHARS = 128
MAX_METHOD_CHARS = 128


def _reject_nonfinite_json_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def _reject_duplicate_json_keys(pairs):
    """Reject ambiguous JSON objects instead of silently keeping the last value."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Backend request contains a duplicate JSON key.")
        result[key] = value
    return result


def _parse_request_line(line):
    if not isinstance(line, str):
        raise ValueError("Backend request exceeds the size limit.")
    try:
        request_size = len(line.encode("utf-8"))
    except UnicodeEncodeError as exc:
        raise ValueError("Backend request is not valid UTF-8 text.") from exc
    if request_size > MAX_REQUEST_CHARS:
        raise ValueError("Backend request exceeds the size limit.")
    try:
        request = json.loads(
            line,
            parse_constant=_reject_nonfinite_json_constant,
            object_pairs_hook=_reject_duplicate_json_keys,
        )
    except ValueError as exc:
        if "duplicate JSON key" in str(exc):
            raise
        raise ValueError("Backend request is not valid JSON.") from exc
    except json.JSONDecodeError as exc:
        raise ValueError("Backend request is not valid JSON.") from exc
    if not isinstance(request, dict):
        raise ValueError("Backend request must be a JSON object.")
    request_id = request.get("id")
    if isinstance(request_id, bool) or not isinstance(request_id, (str, int)):
        raise ValueError("Backend request id must be a string or integer.")
    if isinstance(request_id, str):
        if not request_id.strip():
            raise ValueError("Backend request id must not be empty.")
        if len(request_id) > MAX_REQUEST_ID_CHARS:
            raise ValueError("Backend request id is too long.")
        if any(ord(char) < 32 or ord(char) == 127 for char in request_id):
            raise ValueError("Backend request id must contain printable characters.")
    elif abs(request_id) > 9_007_199_254_740_991:
        raise ValueError("Numeric backend request id exceeds JavaScript's safe integer range.")
    method = request.get("method")
    if (not isinstance(method, str) or not method.strip() or len(method) > MAX_METHOD_CHARS
            or any(ord(char) < 32 or ord(char) == 127 for char in method)):
        raise ValueError("Backend method must be a non-empty, printable string.")
    args = request.get("args", {})
    if not isinstance(args, dict):
        raise ValueError("Request arguments must be an object.")
    return {"id": request_id, "method": method.strip(), "args": args}


def _encode_response(response):
    try:
        encoded = json.dumps(
            response, ensure_ascii=True, separators=(",", ":"), allow_nan=False
        )
        if len(encoded.encode("utf-8")) > MAX_RESPONSE_CHARS:
            raise ValueError("Backend response exceeds the size limit.")
        return encoded
    except (TypeError, ValueError) as exc:
        message = (
            "Backend response exceeds the size limit."
            if isinstance(exc, ValueError) and "size limit" in str(exc)
            else "Backend response could not be serialized."
        )
        fallback = {
            "id": response.get("id") if isinstance(response, dict) else None,
            "ok": False,
            "error": message,
        }
        return json.dumps(fallback, ensure_ascii=True, separators=(",", ":"))


def main():
    logging.basicConfig(
        stream=sys.stderr,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    for line in sys.stdin:
        request_id = None
        method_name = "invalid"
        started = time.monotonic()
        try:
            request = _parse_request_line(line)
            request_id = request["id"]
            method_name = request["method"]
            result = dispatch(method_name, request["args"])
            response = {"id": request_id, "ok": True, "result": result}
            logger.info("request_completed method=%s duration_ms=%d",
                        method_name, round((time.monotonic() - started) * 1000))
        except Exception as exc:
            response = {
                "id": request_id,
                "ok": False,
                "error": str(exc)[:2000],
            }
            logger.warning("request_failed method=%s duration_ms=%d error_type=%s",
                           method_name, round((time.monotonic() - started) * 1000),
                           type(exc).__name__)
        sys.stdout.write(_encode_response(response) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
