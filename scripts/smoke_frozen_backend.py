"""Smoke-test the frozen Electron Python backend over its JSON-lines contract."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


def main() -> None:
    executable = Path("dist/DuoAIBackend.exe")
    if not executable.is_file():
        raise SystemExit(f"Frozen backend not found: {executable}")
    request = {"id": 1, "method": "health", "args": {}}
    result = subprocess.run(
        [str(executable.resolve())],
        input=json.dumps(request) + "\n",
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
    try:
        response = json.loads(lines[0])
    except json.JSONDecodeError as error:
        raise SystemExit(f"Frozen backend returned invalid JSON: {lines[0][:1000]}") from error
    if response.get("id") != 1 or response.get("ok") is not True:
        raise SystemExit(f"Frozen backend health check failed: {response}")
    print("Frozen DuoAI backend health check passed.")


if __name__ == "__main__":
    main()
