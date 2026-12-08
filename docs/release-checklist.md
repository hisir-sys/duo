# DuoAI Studio Windows release checklist

Use this checklist when preparing a Windows desktop release.

## Before packaging

- [ ] Confirm the Python test job passes, including `pip check` and `pytest`.
- [ ] Confirm the Electron + React TypeScript/Vite build passes.
- [ ] Confirm the Python dependency lock is current and reviewed.
- [ ] Confirm provider credentials are never included in build artifacts or logs.

## Frozen backend

- [ ] Build `DuoAIBackend.exe` from `desktop-ui/electron/backend_bridge.py`.
- [ ] Run `scripts/smoke_frozen_backend.py` against the frozen executable.
- [ ] Verify health, provider settings, projects, run history and shared memory operations.
- [ ] Verify the backend returns one valid JSON response per request.

## Electron installer

- [ ] Build the Windows NSIS installer from the Electron application.
- [ ] Verify `resources/app.asar` exists and is non-empty.
- [ ] Verify `resources/backend/DuoAIBackend.exe` exists and is non-empty.
- [ ] Install into a clean temporary directory and launch the installed app.
- [ ] Run the uninstall smoke test and verify the application executable is removed.

## Release approval

- [ ] Review the Actions logs and uploaded installer artifact.
- [ ] Test the installer on a clean Windows account or VM.
- [ ] Confirm local project records and worker runs survive an application upgrade.
- [ ] Publish only after the installer and backend smoke checks are green.
