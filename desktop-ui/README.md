# DuoAI Studio — Electron desktop interface

DuoAI Studio is the Electron + React desktop client for the existing Python core. The Python core remains the source of truth for provider credentials, configuration, projects, Master planning and worker execution.

## Run on Fedora / Linux

Requires Node.js 22+ and the Python dependencies from the repository root.

```bash
# From the repository root
python3 -m pip install -r requirements.txt

cd desktop-ui
npm install
npm run build
npm run dev:linux
```

If Node is installed through the VS Code Flatpak NVM directory, add that Node binary directory to PATH before running npm.

## Provider integrations

The shared provider registry currently supports Anthropic Claude, OpenAI, Google Gemini, Mistral, Groq, OpenRouter and Cerebras. Credentials are saved by the Python core through the operating system credential manager. Model discovery validates returned model IDs and uses provider defaults only when fallback is allowed.

## Backend bridge

Electron starts `electron/backend_bridge.py` as a child Python process. Renderer calls go through a narrow preload API and Electron IPC; the renderer cannot import Node or Python modules directly.

The bridge uses a versioned JSON-lines contract: one request object and one response object per line. Request envelopes require an ID and method; arguments must be an object. Duplicate JSON keys and non-finite JSON numbers are rejected rather than interpreted ambiguously. String IDs must be non-empty, printable and at most 128 characters; numeric IDs must stay within JavaScript's safe-integer range. Requests are limited to 1 MB and serialized responses to 8 MB. Keep renderer-side request IDs compatible with these limits when adding bridge operations.

The bridge exposes an allow-list of operations, including:
- Health and provider status
- Save, remove and test provider credentials
- List and create local projects
- Inspect a selected project folder and read bounded UTF-8 source files
- Apply coding proposals to the selected project with per-file backups and rollback
- Run explicitly requested, fixed test/build commands with a hard timeout
- Read and save shared memory
- Create validated Master Orchestrator plans
- Run the proposal-only worker team
- List saved worker runs and retrieve run details

Provider secrets are never returned to the renderer. Do not add API keys to local storage, renderer state persistence, logs, or project records.

## Worker safety boundary

The Master Orchestrator creates dependency-aware plans using configured providers. Specialist workers run in isolated folders below `~/.duoai/workspaces`. Coding workers save proposed files; testing, review and research workers return reports. Worker agents do not execute shell commands or modify the selected source project. Human inspection and explicit application of coding proposals remain required; applying proposals creates backups and supports rollback.

Project-context collection is bounded and redacts common credential literals before excerpts are sent to a provider. Automated redaction is not guaranteed to catch every secret, so inspect project context and attachments before sending confidential material.

## Current functional scope

- Live Python backend connection status in the app shell
- Provider settings connected to the secure credential vault, with connection tests and model discovery
- Project list and project creation backed by `~/.duoai/projects`
- Master Orchestrator planning through the Python implementation
- Bounded parallel worker execution through isolated proposal workspaces
- Worker result, retry and proposed-artifact inspection in the Master Control Room
- Persisted Review Center run history, status/role filtering, task details and saved worker output
- Explicit proposal application with backup and rollback safeguards
- Light/dark themes, reduced-motion support and frosted-glass navigation

Some areas remain preview-only or incomplete: activity feed and throughput chart, detailed agent telemetry, and full workspace file editing. The Electron desktop has its own Windows NSIS installer pipeline. CI freezes the Python JSON-lines backend into `DuoAIBackend.exe`, then packages it as an Electron resource so the installed app does not depend on a separately installed Python interpreter. The older PySide6 desktop application continues to have its separate installer pipeline.

## Build the Electron Windows installer locally

Run these commands from the repository root in a Windows Python 3.11 environment:

```powershell
python -m pip install -r requirements-lock.txt
pyinstaller --noconfirm --clean --onefile --console --name DuoAIBackend --paths . --collect-all anthropic --collect-all openai --collect-all keyring --hidden-import keyring.backends.Windows desktop-ui/electron/backend_bridge.py
cd desktop-ui
npm install
npm run dist:win
```

The setup executable is written to `desktop-ui/release/`. The installer contains the Electron UI and frozen Python backend; provider API keys remain in the Windows credential vault and are not bundled.

## Build and verification

`npm run build` checks TypeScript and builds the renderer. From the repository root, run `pytest -q` for the Python test suite, including bridge contract tests.

Never treat a successful UI build as proof that an external provider is connected. Provider connection tests make a real request to the selected official provider API.
