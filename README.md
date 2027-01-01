# DuoAI

[![DuoAI CI](https://github.com/hisir-sys/duo/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/hisir-sys/duo/actions/workflows/build.yml)

DuoAI is a desktop workspace for coordinating AI-assisted project work. The repository contains the Python desktop application and the newer Electron-based **DuoAI Studio** client.

## Applications

### DuoAI Python desktop app

- Python 3.11
- Windows 10/11 (64-bit)
- Install dependencies with `python -m pip install -r requirements.txt`. For the pinned Windows x64 / Python 3.11 build environment, use `python -m pip install -r requirements-lock.txt`.
- Start with `python main.py`.

Provider credentials are stored through Python Keyring in the operating system credential manager. The application does not intentionally fall back to plaintext key files.

### DuoAI Studio (Electron)

The Studio client lives in `desktop-ui` and uses Electron, React, TypeScript and Vite.

```bash
cd desktop-ui
npm install
npm run dev
```

On Linux environments where Electron needs the no-sandbox development flag, use `npm run dev:linux`. To run the production renderer build, use `npm run build`.

## Provider support

DuoAI Studio's provider registry currently includes:

- Anthropic Claude
- OpenAI
- Google Gemini
- Mistral
- Groq
- OpenRouter
- Cerebras

Each provider uses its official API endpoint or SDK integration. Configure a key for the provider you want to use; available models are discovered from the provider where supported, with a validated provider-specific fallback list.

## DuoAI Studio capabilities

- Master Orchestrator planning with specialist coding, testing, review and research worker roles.
- Bounded parallel worker execution, including per-provider concurrency limits and retry tracking.
- Project-context inspection with bounded traversal and credential redaction before excerpts are sent to a provider.
- Read-only local workspace browsing with symlink exclusion, sensitive-file filtering, UTF-8 text previews, and a clearly reported 500-file inventory cap.
- Isolated worker workspaces that produce proposed artifacts rather than modifying the selected source project.
- Review Center run history, task status, artifacts and proposal review.
- Explicit user approval for applying proposals, with guarded apply/rollback operations.
- Project and run history, provider configuration, and shared-memory suggestions.
- Light and dark appearance modes.

Worker testing and review roles generate proposed tests and findings; they do not claim to have executed commands or tests. Review the generated artifacts before applying them.

## Data, credentials and privacy

Projects, configuration and shared-memory data are stored locally under `~/.duoai`. Provider credentials are stored in the operating system credential manager. Memory suggestions are not written until approved.

Project context and prompts selected for an AI operation are sent to the configured provider so it can respond. Context collection is bounded and excludes common sensitive paths and credential literals, but automated redaction cannot guarantee detection of every secret. Review the context and attachments before sending confidential material to an external provider.

## Tests and validation

Run the Python test suite from the repository root:

```bash
pytest -q
python -m compileall -q .
```

Build the Studio renderer:

```bash
cd desktop-ui
npm ci
npm run build
```

The Electron/Python bridge uses JSON-lines protocol version 1. Each request is one UTF-8 JSON object per line with an `id`, an allow-listed `method`, and an optional object-valued `args`. The bridge rejects malformed JSON, duplicate object keys, non-finite numeric constants, control characters in method names or string IDs, unsafe numeric IDs, and requests larger than 1 MB. Responses are also bounded to 8 MB in UTF-8 bytes. Electron limits outstanding requests to 128 and applies a 15-minute operation timeout. Backend diagnostics record operation names, duration and error types; request arguments and credential values are not written to the operation log.

For Windows packaging and release validation, follow the [desktop release checklist](docs/release-checklist.md). The GitHub Actions workflow builds the Windows installers and publishes downloadable workflow artifacts. Push a version tag only when a release is intentionally approved; a successful CI build is not itself a release.

## Development roadmap

The Studio implementation plan is tracked in [`docs/DUOAI_420_COMMIT_ROADMAP.md`](docs/DUOAI_420_COMMIT_ROADMAP.md). It contains 21 parts with 20 meaningful implementation milestones each. It is a plan, not a claim that all 420 milestones have been completed.
