"""Smoke-test the frozen Electron Python backend over its JSON-lines contract."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


def main() -> None:
    executable = Path("dist/DuoAIBackend.exe")
    if not executable.is_file():
        raise SystemExit(f"Frozen backend not found: {executable}")
    requests = [
        {"id": 1, "method": "health", "args": {}},
        {"id": 2, "method": "providers.list", "args": {}},
        {"id": 3, "method": "projects.list", "args": {}},
        {"id": 4, "method": "runs.list_all", "args": {}},
        {"id": 5, "method": "memory.get", "args": {}},
    ]
    result = subprocess.run(
        [str(executable.resolve())],
        input="".join(json.dumps(request) + "\n" for request in requests),
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"Frozen backend exited {result.returncode}.\n"
            f"stdout:\n{result.stdout[-4000:]}\n"
            f"stderr:\n{result.stderr[-4000:]}"
        )
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        raise SystemExit(f"Frozen backend returned no JSON response.\n{result.stderr[-4000:]}")
    if len(lines) != len(requests):
        raise SystemExit(f"Frozen backend returned {len(lines)} responses for {len(requests)} requests.")
    responses = []
    for expected, line in zip(requests, lines):
        try:
            response = json.loads(line)
        except json.JSONDecodeError as error:
            raise SystemExit(f"Frozen backend returned invalid JSON: {line[:1000]}") from error
        if response.get("id") != expected["id"] or response.get("ok") is not True:
            raise SystemExit(f"Frozen backend {expected['method']} check failed: {response}")
        responses.append(response.get("result"))

    health, providers, projects, runs, memory = responses
    if health.get("backend") != "python-core" or not health.get("provider_status"):
        raise SystemExit(f"Frozen backend health payload is incomplete: {health}")
    provider_items = providers.get("providers")
    if not isinstance(provider_items, list) or not provider_items or not isinstance(providers.get("master_provider"), str):
        raise SystemExit(f"Frozen backend provider payload is incomplete: {providers}")
    if any(not isinstance(item.get("id"), str) or not isinstance(item.get("model"), str)
           or "api_key" in item for item in provider_items):
        raise SystemExit(f"Frozen backend provider metadata is invalid or exposes credentials: {provider_items}")
    if not isinstance(projects.get("projects"), list):
        raise SystemExit(f"Frozen backend project payload is invalid: {projects}")
    if not isinstance(runs.get("runs"), list):
        raise SystemExit(f"Frozen backend run payload is invalid: {runs}")
    if not isinstance(memory.get("memory"), str):
        raise SystemExit(f"Frozen backend memory payload is invalid: {memory}")
    print("Frozen DuoAI backend multi-operation smoke check passed.")


if __name__ == "__main__":
    main()
