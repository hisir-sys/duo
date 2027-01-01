import importlib.util
import json
from pathlib import Path

import pytest

BRIDGE_PATH = Path(__file__).parents[1] / "desktop-ui" / "electron" / "backend_bridge.py"
SPEC = importlib.util.spec_from_file_location("duo_electron_backend_bridge", BRIDGE_PATH)
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


def test_bridge_request_parser_accepts_valid_request():
    request = bridge._parse_request_line('{"id":7,"method":"health","args":{}}')
    assert request == {"id": 7, "method": "health", "args": {}}


@pytest.mark.parametrize("payload", [
    '{"id":1,"id":2,"method":"health","args":{}}',
    '{"id":1,"method":"health","args":{"mode":"safe","mode":"unsafe"}}',
])
def test_bridge_request_parser_rejects_duplicate_json_keys(payload):
    with pytest.raises(ValueError, match="duplicate JSON key"):
        bridge._parse_request_line(payload)


def test_bridge_request_parser_rejects_non_object_json():
    with pytest.raises(ValueError, match="JSON object"):
        bridge._parse_request_line('["health", {}]')


def test_bridge_request_parser_rejects_invalid_method_and_arguments():
    for payload in (
        '{"id":1,"method":"","args":{}}',
        '{"id":1,"method":7,"args":{}}',
        '{"id":1,"method":"health","args":[]}',
    ):
        with pytest.raises(ValueError):
            bridge._parse_request_line(payload)


def test_bridge_request_parser_enforces_line_size_limit():
    oversized = " " * (bridge.MAX_REQUEST_CHARS + 1)
    with pytest.raises(ValueError, match="size limit"):
        bridge._parse_request_line(oversized)



@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def test_bridge_request_parser_rejects_nonstandard_numeric_constants(constant):
    with pytest.raises(ValueError, match="not valid JSON"):
        bridge._parse_request_line('{"id":1,"method":"health","args":{"value":' + constant + '}}')

def test_bridge_response_encoder_returns_json_for_normal_response():
    import json
    encoded = bridge._encode_response({"id": "abc", "ok": True, "result": {"ready": True}})
    assert json.loads(encoded)["result"]["ready"] is True


def test_bridge_response_encoder_handles_non_serializable_result():
    import json
    encoded = bridge._encode_response({"id": 9, "ok": True, "result": object()})
    response = json.loads(encoded)
    assert response["id"] == 9
    assert response["ok"] is False
    assert "could not be serialized" in response["error"]



def test_bridge_response_encoder_rejects_non_finite_numbers():
    import json
    encoded = bridge._encode_response({"id": 3, "ok": True, "result": float("nan")})
    response = json.loads(encoded)
    assert response["ok"] is False
    assert "could not be serialized" in response["error"]


def test_bridge_response_encoder_bounds_response_size(monkeypatch):
    import json
    monkeypatch.setattr(bridge, "MAX_RESPONSE_CHARS", 32)
    encoded = bridge._encode_response({"id": 4, "ok": True, "result": "x" * 100})
    response = json.loads(encoded)
    assert response["id"] == 4
    assert response["ok"] is False
    assert "exceeds the size limit" in response["error"]

def test_bridge_response_encoder_enforces_utf8_byte_limit(monkeypatch):
    import json
    monkeypatch.setattr(bridge, "MAX_RESPONSE_CHARS", 48)
    encoded = bridge._encode_response({"id": 4, "ok": True, "result": "界" * 20})
    response = json.loads(encoded)
    assert response["id"] == 4
    assert response["ok"] is False
    assert "exceeds the size limit" in response["error"]

def test_bridge_main_writes_one_real_json_line_per_request(monkeypatch):
    import io
    monkeypatch.setattr(bridge.sys, "stdin", io.StringIO(
        '{"id":1,"method":"health","args":{}}\n'
        '{"id":2,"method":"health","args":{}}\n'
    ))
    output = io.StringIO()
    monkeypatch.setattr(bridge.sys, "stdout", output)
    monkeypatch.setattr(bridge, "dispatch", lambda method, args: {"ok": True})
    bridge.main()
    lines = output.getvalue().splitlines()
    assert len(lines) == 2
    assert [__import__("json").loads(line)["id"] for line in lines] == [1, 2]


def test_bridge_main_logs_operation_timing_without_request_payload(monkeypatch, caplog):
    import io
    import logging
    monkeypatch.setattr(bridge.sys, "stdin", io.StringIO(
        '{"id":1,"method":"health","args":{"secret":"private-value"}}\n'
    ))
    monkeypatch.setattr(bridge.sys, "stdout", io.StringIO())
    monkeypatch.setattr(bridge, "dispatch", lambda method, args: {"ok": True})
    with caplog.at_level(logging.INFO, logger="duo.backend"):
        bridge.main()
    assert "request_completed method=health" in caplog.text
    assert "duration_ms=" in caplog.text
    assert "private-value" not in caplog.text


def test_bridge_main_logs_failure_type_without_exception_details(monkeypatch, caplog):
    import io
    import logging
    monkeypatch.setattr(bridge.sys, "stdin", io.StringIO(
        '{"id":2,"method":"health","args":{}}\n'
    ))
    monkeypatch.setattr(bridge.sys, "stdout", io.StringIO())
    monkeypatch.setattr(bridge, "dispatch", lambda method, args: (_ for _ in ()).throw(RuntimeError("private-secret")))
    with caplog.at_level(logging.WARNING, logger="duo.backend"):
        bridge.main()
    assert "request_failed method=health" in caplog.text
    assert "RuntimeError" in caplog.text
    assert "private-secret" not in caplog.text


def test_bridge_request_parser_rejects_control_characters_in_method():
    with pytest.raises(ValueError, match="printable string"):
        bridge._parse_request_line('{"id":1,"method":"health\\u0001","args":{}}')

def test_bridge_request_parser_rejects_delete_control_character_in_method():
    with pytest.raises(ValueError, match="printable string"):
        bridge._parse_request_line('{"id":1,"method":"health\\u007f","args":{}}')


def test_bridge_request_parser_requires_request_id():
    with pytest.raises(ValueError, match="request id"):
        bridge._parse_request_line('{"method":"health","args":{}}')


@pytest.mark.parametrize("request_id", ["", "   ", "bad\u0001id", "bad\u007fid"])
def test_bridge_request_parser_rejects_empty_or_nonprintable_string_request_ids(request_id):
    payload = json.dumps({"id": request_id, "method": "health"})
    with pytest.raises(ValueError, match="request id"):
        bridge._parse_request_line(payload)


@pytest.mark.parametrize("request_id", [9_007_199_254_740_992, -9_007_199_254_740_992])
def test_bridge_request_parser_rejects_unsafe_numeric_request_ids(request_id):
    payload = json.dumps({"id": request_id, "method": "health"})
    with pytest.raises(ValueError, match="safe integer range"):
        bridge._parse_request_line(payload)


def test_bridge_request_parser_rejects_boolean_request_id():
    with pytest.raises(ValueError, match="request id"):
        bridge._parse_request_line('{"id":true,"method":"health","args":{}}')


def test_bridge_request_parser_bounds_string_request_id():
    payload = json.dumps({"id": "x" * (bridge.MAX_REQUEST_ID_CHARS + 1), "method": "health"})
    with pytest.raises(ValueError, match="too long"):
        bridge._parse_request_line(payload)


def test_bridge_request_parser_bounds_method_name_length():
    payload = json.dumps({"id": 1, "method": "x" * (bridge.MAX_METHOD_CHARS + 1)})
    with pytest.raises(ValueError, match="non-empty"):
        bridge._parse_request_line(payload)


def test_bridge_request_parser_rejects_invalid_json():
    with pytest.raises(ValueError, match="valid JSON"):
        bridge._parse_request_line('{"id":1,"method":')


def test_bridge_request_parser_trims_method_whitespace():
    request = bridge._parse_request_line('{"id":1,"method":"  health  "}')
    assert request["method"] == "health"


def test_bridge_request_parser_defaults_missing_arguments_to_object():
    request = bridge._parse_request_line('{"id":1,"method":"health"}')
    assert request["args"] == {}


def test_health_reports_core_without_exposing_credentials(monkeypatch):
    monkeypatch.setattr(bridge, "_provider_state", lambda: [
        {"id": "gemini", "connected": True, "model": "gemini-test"}
    ])
    result = bridge.dispatch("health", {})
    assert result["ok"] is True
    assert result["backend"] == "python-core"
    assert result["protocol_version"] == bridge.BACKEND_PROTOCOL_VERSION
    assert "api_key" not in result
    assert "secret" not in str(result).lower()


def test_runs_list_all_sorts_across_projects(monkeypatch):
    monkeypatch.setattr(bridge.core, "list_projects", lambda: [{"id": "1234abcd"}])
    monkeypatch.setattr(bridge, "_list_runs", lambda project_id: (
        [{"run_id": "old", "created_at": 10}] if project_id == "adhoc"
        else [{"run_id": "new", "created_at": 30}, {"run_id": "middle", "created_at": 20}]
    ))
    result = bridge.dispatch("runs.list_all", {})
    assert [item["run_id"] for item in result["runs"]] == ["new", "middle", "old"]


def test_runs_list_sorts_by_creation_time_and_skips_symlink_folders(tmp_path, monkeypatch):
    import json
    import core
    work = tmp_path / "work"
    agents = work / "adhoc" / "agents"
    agents.mkdir(parents=True)
    for run_id, created_at in [("a" * 32, 10), ("b" * 32, 20)]:
        folder = agents / run_id
        folder.mkdir()
        (folder / "run.json").write_text(json.dumps({"run_id": run_id, "created_at": created_at, "results": []}), encoding="utf-8")
    outside = tmp_path / "outside-run"
    outside.mkdir()
    (outside / "run.json").write_text(json.dumps({"run_id": "c" * 32}), encoding="utf-8")
    try:
        (agents / ("c" * 32)).symlink_to(outside, target_is_directory=True)
    except OSError:
        pass
    monkeypatch.setattr(core, "WORK", work)
    result = bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"]
    assert [item["run_id"] for item in result] == ["b" * 32, "a" * 32]


def test_memory_save_persists_and_returns_normalized_text(monkeypatch):
    saved = {}
    monkeypatch.setattr(bridge.core, "set_mem", lambda value: saved.update(memory=value))
    monkeypatch.setattr(bridge.core, "get_mem", lambda: saved["memory"])
    result = bridge.dispatch("memory.save", {"memory": "# Approved context"})
    assert result == {"memory": "# Approved context"}
    assert saved["memory"] == "# Approved context"


def test_memory_save_rejects_non_text_payloads():
    for value in (None, [], {}):
        with pytest.raises(ValueError, match="Memory must be text"):
            bridge.dispatch("memory.save", {"memory": value})


def test_projects_list_uses_existing_core_storage(monkeypatch):
    expected = [{"id": "1234abcd", "name": "Test project", "tasks": [], "log": []}]
    monkeypatch.setattr(bridge.core, "list_projects", lambda: expected)
    assert bridge.dispatch("projects.list", {}) == {"projects": expected}


def test_projects_delete_dispatches_to_core(monkeypatch):
    monkeypatch.setattr(bridge.core, "delete_project", lambda project_id: {
        "id": project_id, "deleted": True
    })
    assert bridge.dispatch("projects.delete", {"project_id": "1234abcd"}) == {
        "id": "1234abcd", "deleted": True
    }


def test_projects_duplicate_dispatches_to_core(monkeypatch):
    expected = {"id": "87654321", "name": "Copy", "prompt": "Brief"}
    monkeypatch.setattr(bridge.core, "duplicate_project", lambda project_id, name: expected)
    assert bridge.dispatch("projects.duplicate", {
        "project_id": "1234abcd", "name": "Copy"
    }) == {"project": expected}


def test_projects_update_rejects_non_text_fields(monkeypatch):
    monkeypatch.setattr(bridge.core, "list_projects", lambda: [
        {"id": "1234abcd", "name": "Existing", "prompt": "", "tasks": [], "log": []}
    ])
    with pytest.raises(ValueError, match="Project name"):
        bridge.dispatch("projects.update", {"project": {"id": "1234abcd", "name": {"bad": "name"}}})
    with pytest.raises(ValueError, match="Project brief"):
        bridge.dispatch("projects.update", {"project": {"id": "1234abcd", "prompt": []}})


def test_projects_create_validates_name(monkeypatch):
    monkeypatch.setattr(bridge.core, "new_project", lambda name: {"id": "1234abcd", "name": name})
    assert bridge.dispatch("projects.create", {"name": "Bridge test"})["project"]["name"] == "Bridge test"
    with pytest.raises(ValueError):
        bridge.dispatch("projects.create", {"name": "   "})


def test_provider_remove_returns_updated_master_provider(monkeypatch):
    monkeypatch.setattr(bridge.core, "del_key", lambda provider: None)
    monkeypatch.setattr(bridge.core, "get_cfg", lambda: {"master_provider": "groq"})
    monkeypatch.setattr(bridge.core, "get_key", lambda provider: provider == "groq")
    monkeypatch.setattr(bridge.core, "set_cfg", lambda cfg: None)
    monkeypatch.setattr(bridge, "_provider_state", lambda: [])
    result = bridge.dispatch("providers.remove", {"provider": "gemini"})
    assert result["master_provider"] == "groq"


def test_provider_remove_moves_active_master_and_lead_to_configured_provider(monkeypatch):
    saved = {}
    monkeypatch.setattr(bridge.core, "del_key", lambda provider: None)
    monkeypatch.setattr(bridge.core, "get_cfg", lambda: {"master_provider": "gemini", "lead": "gemini"})
    monkeypatch.setattr(bridge.core, "get_key", lambda provider: "key" if provider == "groq" else None)
    monkeypatch.setattr(bridge.core, "set_cfg", lambda cfg: saved.update(cfg))
    monkeypatch.setattr(bridge, "_provider_state", lambda: [])
    result = bridge.dispatch("providers.remove", {"provider": "gemini"})
    assert result["master_provider"] == "groq"
    assert saved["master_provider"] == "groq"
    assert saved["lead"] == "groq"


def test_provider_operations_reject_unknown_provider():
    with pytest.raises(ValueError, match="Unsupported provider"):
        bridge.dispatch("providers.test", {"provider": "unknown"})



def test_provider_connection_errors_redact_saved_api_key(monkeypatch):
    import core
    monkeypatch.setattr(core, "test_provider_connection", lambda provider: (_ for _ in ()).throw(RuntimeError("invalid key super-secret-token")))
    monkeypatch.setattr(core, "get_key", lambda provider: "super-secret-token")
    with pytest.raises(ValueError) as error:
        bridge.dispatch("providers.test", {"provider": "gemini"})
    assert "super-secret-token" not in str(error.value)
    assert "[redacted]" in str(error.value)

def test_master_run_requires_a_plan():
    with pytest.raises(ValueError, match="Master plan"):
        bridge.dispatch("master.run", {})



@pytest.mark.parametrize("schema_version", [0, 2, "1", True, None])
def test_master_run_rejects_unsupported_schema_version(schema_version):
    with pytest.raises(ValueError, match="Unsupported Master plan schema version"):
        bridge.dispatch("master.run", {
            "plan": {"schema_version": schema_version, "master_provider": "gemini", "goal": "test", "tasks": []}
        })

def test_unknown_operations_are_rejected():
    with pytest.raises(ValueError, match="Unsupported backend operation"):
        bridge.dispatch("os.execute", {"command": "not allowed"})


def test_workspace_inspect_returns_real_files_and_context(tmp_path, monkeypatch):
    from orchestrator import context
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("print('hello')", encoding="utf-8")
    monkeypatch.setattr(context, "inspect_project", lambda root: "bounded context")
    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    assert result["root"] == str(tmp_path.resolve())
    assert {"path": "src/app.py", "size": 14, "readable": True} in result["files"]
    assert result["context"] == "bounded context"



def test_workspace_inventory_bounds_directory_depth_and_hides_secrets(tmp_path, monkeypatch):
    from orchestrator import context
    monkeypatch.setattr(context, "MAX_DEPTH", 1)
    (tmp_path / "safe.py").write_text("safe", encoding="utf-8")
    deep = tmp_path / "level-one" / "level-two"
    deep.mkdir(parents=True)
    (deep / "deep.py").write_text("too deep", encoding="utf-8")
    private = tmp_path / ".aws"
    private.mkdir()
    (private / "credentials").write_text("secret", encoding="utf-8")

    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    paths = {item["path"] for item in result["files"]}
    assert "safe.py" in paths
    assert "level-one/level-two/deep.py" not in paths
    assert ".aws/credentials" not in paths
    assert result["truncated"] is True


def test_workspace_inventory_bounds_visited_directories(tmp_path, monkeypatch):
    from orchestrator import context
    monkeypatch.setattr(context, "MAX_DIRECTORIES", 2)
    for dirname in ["a", "b", "c"]:
        folder = tmp_path / dirname
        folder.mkdir()
        (folder / f"{dirname}.py").write_text(dirname, encoding="utf-8")

    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    paths = {item["path"] for item in result["files"]}
    assert "a/a.py" in paths
    assert "b/b.py" not in paths
    assert result["truncated"] is True

def test_workspace_inventory_reports_when_file_limit_is_reached(tmp_path):
    for index in range(501):
        (tmp_path / f"file_{index:03}.txt").write_text("x", encoding="utf-8")
    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    assert len(result["files"]) == 500
    assert result["truncated"] is True

def test_workspace_inventory_does_not_mark_exact_file_limit_as_truncated(tmp_path):
    for index in range(500):
        (tmp_path / f"file_{index:03}.txt").write_text("x", encoding="utf-8")
    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    assert len(result["files"]) == 500
    assert result["truncated"] is False


def test_workspace_read_rejects_path_traversal(tmp_path):
    outside = tmp_path.parent / "outside-duo-test.txt"
    outside.write_text("secret", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsafe relative"):
        bridge.dispatch("workspace.read", {
            "project_root": str(tmp_path), "path": "../outside-duo-test.txt"
        })
    outside.unlink(missing_ok=True)



@pytest.mark.parametrize("relative", ["src//app.py", "src/./app.py", "./README.md", "C:\\outside.txt", "C:/outside.txt"])
def test_workspace_read_rejects_noncanonical_or_drive_paths(tmp_path, relative):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("safe", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsafe relative"):
        bridge.dispatch("workspace.read", {"project_root": str(tmp_path), "path": relative})

def test_workspace_read_accepts_windows_separators(tmp_path):
    (tmp_path / "src").mkdir()
    target = tmp_path / "src" / "app.py"
    target.write_text("print('windows path')", encoding="utf-8")
    result = bridge.dispatch("workspace.read", {
        "project_root": str(tmp_path), "path": r"src\app.py"
    })
    assert result["content"] == "print('windows path')"


def test_workspace_read_returns_utf8_text(tmp_path):
    target = tmp_path / "README.md"
    target.write_text("# Actual project", encoding="utf-8")
    result = bridge.dispatch("workspace.read", {
        "project_root": str(tmp_path), "path": "README.md"
    })
    assert result == {"path": "README.md", "content": "# Actual project"}


def test_test_runner_uses_fixed_argv_and_timeout(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "do-not-leak")
    monkeypatch.setenv("SSH_AUTH_SOCK", "/tmp/ssh-agent.sock")
    monkeypatch.setenv("KUBECONFIG", "/tmp/kubeconfig")
    monkeypatch.setenv("DUO_TEST_SAFE_FLAG", "kept")
    from types import SimpleNamespace
    seen = {}
    def fake_run(command, **kwargs):
        seen.update(command=command, kwargs=kwargs)
        return SimpleNamespace(returncode=0, stdout="2 passed", stderr="")
    monkeypatch.setattr(bridge.subprocess, "run", fake_run)
    result = bridge.dispatch("tests.run", {
        "project_root": str(tmp_path), "command": "pytest"
    })
    assert result["passed"] is True
    assert seen["command"][-3:] == ["pytest", "-q"][-3:] or seen["command"][-2:] == ["pytest", "-q"]
    assert seen["kwargs"]["shell"] is False
    assert seen["kwargs"]["timeout"] == 180
    assert isinstance(result["duration_ms"], int)
    assert result["duration_ms"] >= 0
    assert seen["kwargs"]["env"]["CI"] == "1"
    assert "OPENAI_API_KEY" not in seen["kwargs"]["env"]
    assert "SSH_AUTH_SOCK" not in seen["kwargs"]["env"]
    assert "KUBECONFIG" not in seen["kwargs"]["env"]
    assert "do-not-leak" not in str(seen["kwargs"]["env"])
    assert seen["kwargs"]["env"]["DUO_TEST_SAFE_FLAG"] == "kept"
    with pytest.raises(ValueError, match="Unsupported test command"):
        bridge.dispatch("tests.run", {
            "project_root": str(tmp_path), "command": "arbitrary-shell"
        })


def test_test_runner_preserves_partial_output_on_timeout(tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise bridge.subprocess.TimeoutExpired(args[0], 180, output="partial stdout", stderr="partial stderr")
    monkeypatch.setattr(bridge.subprocess, "run", timeout)
    result = bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "pytest"})
    assert result["timed_out"] is True
    assert "partial stdout" in result["output"]
    assert "partial stderr" in result["output"]
    assert "Timed out after 180 seconds." in result["output"]


@pytest.mark.parametrize("command", [None, [], {}, 42])
def test_test_runner_rejects_non_string_commands(tmp_path, command):
    with pytest.raises(ValueError, match="Unsupported test command"):
        bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": command})


def test_test_runner_reports_failed_exit_status(tmp_path, monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(bridge.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(
        returncode=2, stdout="test failed", stderr="assertion details"))
    result = bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "pytest"})
    assert result["passed"] is False
    assert result["exit_code"] == 2
    assert "test failed" in result["output"]
    assert "assertion details" in result["output"]


def test_test_runner_explains_missing_test_tool(tmp_path, monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError(2, "not found", "pytest")
    monkeypatch.setattr(bridge.subprocess, "run", missing)
    with pytest.raises(ValueError, match="Required test tool is not installed: pytest"):
        bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "pytest"})


def test_test_command_uses_windows_npm_launcher():
    assert bridge._test_command("npm-build", windows=True) == ["npm.cmd", "run", "build"]


def test_test_command_keeps_posix_npm_launcher():
    assert bridge._test_command("npm-test", windows=False) == ["npm", "test", "--", "--run"]


def test_test_environment_removes_runtime_injection_variables(monkeypatch):
    monkeypatch.setattr(bridge.os, "environ", {
        "PATH": "/safe/bin",
        "PYTHONPATH": "/untrusted/python",
        "NODE_OPTIONS": "--require=inject.js",
        "QT_PLUGIN_PATH": "/untrusted/qt",
        "GEMINI_API_KEY": "secret",
        "CI": "0",
    })
    environment = bridge._test_environment()
    assert environment["PATH"] == "/safe/bin"
    assert environment["CI"] == "1"
    assert "PYTHONPATH" not in environment
    assert "NODE_OPTIONS" not in environment
    assert "QT_PLUGIN_PATH" not in environment
    assert "GEMINI_API_KEY" not in environment


def test_test_command_rejects_unlisted_commands():
    with pytest.raises(ValueError, match="Unsupported test command"):
        bridge._test_command("custom-shell")


def test_test_runner_invokes_windows_npm_without_shell(tmp_path, monkeypatch):
    captured = {}
    monkeypatch.setattr(bridge.os, "name", "nt")
    def fake_run(argv, **kwargs):
        captured.update(argv=argv, kwargs=kwargs)
        return type("Result", (), {"returncode": 0, "stdout": "built", "stderr": ""})()
    monkeypatch.setattr(bridge.subprocess, "run", fake_run)
    result = bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "npm-build"})
    assert result["passed"] is True
    assert captured["argv"][:3] == ["npm.cmd", "run", "build"]
    assert captured["kwargs"]["shell"] is False


def test_test_runner_rejects_unknown_command_before_spawning(tmp_path, monkeypatch):
    monkeypatch.setattr(bridge.subprocess, "run", lambda *args, **kwargs: pytest.fail("must not spawn"))
    with pytest.raises(ValueError, match="Unsupported test command"):
        bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "powershell"})


def test_test_command_preserves_python_test_runner_arguments():
    assert bridge._test_command("pytest", windows=True) == [
        bridge.sys.executable, "-m", "pytest", "-q"
    ]
    assert bridge._test_command("unittest", windows=False) == [
        bridge.sys.executable, "-m", "unittest", "discover", "-v"
    ]


def test_test_runner_decodes_byte_output_on_timeout(tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise bridge.subprocess.TimeoutExpired(args[0], 180, output=b"partial bytes", stderr=b"stderr bytes")
    monkeypatch.setattr(bridge.subprocess, "run", timeout)
    result = bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "pytest"})
    assert "partial bytes" in result["output"]
    assert "stderr bytes" in result["output"]
    assert isinstance(result["duration_ms"], int)


def test_test_runner_reports_truncated_output(tmp_path, monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(bridge.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(
        returncode=0, stdout="x" * 25000, stderr=""))
    result = bridge.dispatch("tests.run", {"project_root": str(tmp_path), "command": "pytest"})
    assert result["passed"] is True
    assert result["output_truncated"] is True
    assert len(result["output"]) == 24000


def test_proposal_apply_creates_backup_and_writes_only_selected_project(tmp_path, monkeypatch):
    import json
    import core
    run_id = "a" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "src" / "app.py"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("print('new')", encoding="utf-8")
    task_dir.mkdir(exist_ok=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "proposals" / "src" / "app.py").write_text("print('new')", encoding="utf-8")
    record = {
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "status": "completed",
            "workspace": str(task_dir), "artifacts": ["proposals/src/app.py"]
        }]
    }
    (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    (project / "src").mkdir(parents=True)
    target = project / "src" / "app.py"
    target.write_text("print('old')", encoding="utf-8")
    result = bridge.dispatch("proposals.apply", {
        "run_id": run_id, "task_id": task_id, "project_root": str(project)
    })
    assert target.read_text(encoding="utf-8") == "print('new')"
    assert (task_dir / "backups" / "src" / "app.py").read_text(encoding="utf-8") == "print('old')"
    assert result["applied"][0]["path"] == "src/app.py"
    assert result["applied"][0]["overwrote_existing"] is True
    rollback = bridge.dispatch("proposals.rollback", {
        "run_id": run_id, "task_id": task_id, "project_root": str(project)
    })
    assert rollback["rolled_back"] == ["src/app.py"]
    assert target.read_text(encoding="utf-8") == "print('old')"


def test_workspace_inventory_marks_oversized_files_unreadable(tmp_path):
    (tmp_path / "small.txt").write_text("small", encoding="utf-8")
    (tmp_path / "large.txt").write_bytes(b"x" * 1_000_001)
    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    by_path = {item["path"]: item for item in result["files"]}
    assert by_path["small.txt"]["readable"] is True
    assert by_path["large.txt"]["readable"] is False


def test_proposal_apply_rolls_back_when_a_later_write_fails(tmp_path, monkeypatch):
    import json
    import core
    run_id = "e" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal_dir = task_dir / "proposals"
    proposal_dir.mkdir(parents=True)
    (proposal_dir / "first.py").write_text("new first", encoding="utf-8")
    (proposal_dir / "second.py").write_text("new second", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/first.py", "proposals/second.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    first = project / "first.py"
    first.write_text("old first", encoding="utf-8")
    original_replace = bridge.os.replace
    def fail_second(source, destination):
        if Path(destination).name == "second.py":
            raise OSError("simulated disk failure")
        return original_replace(source, destination)
    monkeypatch.setattr(bridge.os, "replace", fail_second)
    with pytest.raises(OSError, match="simulated disk failure"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert first.read_text(encoding="utf-8") == "old first"
    assert not (project / "second.py").exists()


def test_proposal_apply_rejects_directory_target_before_writing(tmp_path, monkeypatch):
    import json
    import core
    run_id = "b" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "src"
    proposal.mkdir(parents=True)
    (proposal / "app.py").write_text("new", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/src/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    (project / "src" / "app.py").mkdir(parents=True)
    with pytest.raises(ValueError, match="regular file"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})


def test_proposal_apply_preflights_all_paths_before_writing(tmp_path, monkeypatch):
    import json
    import core
    run_id = "d" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal_dir = task_dir / "proposals"
    proposal_dir.mkdir(parents=True)
    (proposal_dir / "first.py").write_text("new", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/first.py", "proposals/../escape.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    with pytest.raises(ValueError, match="Unsafe proposed file path"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert not (project / "first.py").exists()


def test_proposal_apply_rejects_duplicate_artifact_paths(tmp_path, monkeypatch):
    import json
    import core
    run_id = "c" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "app.py"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("new", encoding="utf-8")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/App.py", "proposals/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    with pytest.raises(ValueError, match="duplicate paths"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert not (project / "app.py").exists()


def test_proposal_apply_rejects_symlinked_run_record(tmp_path, monkeypatch):
    import json
    import core
    run_id = "7" * 32
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    run_dir.mkdir(parents=True)
    outside = tmp_path / "outside-run.json"
    outside.write_text(json.dumps({"run_id": run_id, "results": []}), encoding="utf-8")
    try:
        (run_dir / "run.json").symlink_to(outside)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    project.mkdir()
    with pytest.raises(ValueError, match="run record cannot be a symlink"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": "coding", "project_root": str(project)})


def test_proposal_apply_rejects_symlinked_proposal_parent(tmp_path, monkeypatch):
    import json
    import core
    run_id = "8" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    outside = tmp_path / "outside-proposals"
    outside.mkdir()
    (outside / "app.py").write_text("external", encoding="utf-8")
    try:
        (task_dir / "proposals").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    project.mkdir()
    with pytest.raises(ValueError, match="Proposal source path contains a symlink"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert not (project / "app.py").exists()


def test_proposal_apply_rejects_sensitive_target(tmp_path, monkeypatch):
    import json
    import core
    run_id = "b" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    task_dir = work / "adhoc" / "agents" / run_id / task_id
    proposal = task_dir / "proposals" / ".env"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("API_KEY=not-for-apply", encoding="utf-8")
    (task_dir.parent / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/.env"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    with pytest.raises(ValueError, match="sensitive project files"):
        bridge.dispatch("proposals.apply", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert not (project / ".env").exists()


def test_proposal_rollback_rejects_modified_backup(tmp_path, monkeypatch):
    import hashlib
    import json
    import core
    run_id = "a" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    backup = task_dir / "backups" / "app.py"
    backup.parent.mkdir(parents=True)
    backup.write_text("tampered", encoding="utf-8")
    original_hash = hashlib.sha256(b"original").hexdigest()
    (task_dir / "applied.json").write_text(json.dumps({
        "project_root": str(tmp_path / "project"),
        "files": [{"path": "app.py", "existed_before": True,
                   "backup": "backups/app.py", "backup_sha256": original_hash}]
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="integrity check"):
        bridge.dispatch("proposals.rollback", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert target.read_text(encoding="utf-8") == "changed"


def test_proposal_rollback_rejects_case_variant_duplicate_paths(tmp_path, monkeypatch):
    import json
    import core
    run_id = "c" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    (task_dir / "applied.json").write_text(json.dumps({
        "project_root": str(tmp_path / "project"),
        "files": [
            {"path": "src/App.py", "existed_before": False},
            {"path": "src/app.py", "existed_before": False},
        ]
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    project.mkdir()
    with pytest.raises(ValueError, match="duplicate file paths"):
        bridge.dispatch("proposals.rollback", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})


def test_proposal_rollback_preflights_all_backups_before_restoring(tmp_path, monkeypatch):
    import json
    import core
    run_id = "9" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    backup = task_dir / "backups" / "second.py"
    backup.parent.mkdir(parents=True)
    backup.write_text("old second", encoding="utf-8")
    (task_dir / "applied.json").write_text(json.dumps({
        "project_root": str(tmp_path / "project"),
        "files": [
            {"path": "first.py", "existed_before": True, "backup": "../../outside.py"},
            {"path": "second.py", "existed_before": True, "backup": "backups/second.py"}
        ]
    }), encoding="utf-8")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    project.mkdir()
    (project / "first.py").write_text("changed first", encoding="utf-8")
    (project / "second.py").write_text("changed second", encoding="utf-8")
    with pytest.raises(ValueError, match="backup path escapes"):
        bridge.dispatch("proposals.rollback", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert (project / "first.py").read_text(encoding="utf-8") == "changed first"
    assert (project / "second.py").read_text(encoding="utf-8") == "changed second"


def test_proposal_rollback_rejects_backup_path_escape(tmp_path, monkeypatch):
    import json
    import core
    run_id = "f" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    (task_dir / "applied.json").write_text(json.dumps({
        "project_root": str(tmp_path / "project"),
        "files": [{"path": "app.py", "existed_before": True, "backup": "../../outside.py"}]
    }), encoding="utf-8")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run.json").write_text(json.dumps({"run_id": run_id, "results": [{
        "task_id": task_id, "role": "coding", "status": "completed",
        "workspace": str(task_dir), "artifacts": ["proposals/app.py"]
    }]}), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="backup path escapes"):
        bridge.dispatch("proposals.rollback", {"run_id": run_id, "task_id": task_id, "project_root": str(project)})
    assert target.read_text(encoding="utf-8") == "changed"


def test_workspace_inventory_hides_sensitive_files(tmp_path):
    (tmp_path / "app.py").write_text("print('safe')", encoding="utf-8")
    (tmp_path / ".env").write_text("API_KEY=secret", encoding="utf-8")
    (tmp_path / "private.pem").write_text("private key", encoding="utf-8")
    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    paths = {item["path"] for item in result["files"]}
    assert "app.py" in paths
    assert ".env" not in paths
    assert "private.pem" not in paths


def test_workspace_inventory_hides_case_variant_secrets(tmp_path):
    (tmp_path / ".ENV.production").write_text("secret", encoding="utf-8")
    (tmp_path / "private.PEM").write_text("secret", encoding="utf-8")
    result = bridge.dispatch("workspace.inspect", {"project_root": str(tmp_path)})
    assert result["files"] == []
    with pytest.raises(ValueError, match="Sensitive files"):
        bridge.dispatch("workspace.read", {"project_root": str(tmp_path), "path": ".ENV.production"})


def test_workspace_read_rejects_sensitive_files(tmp_path):
    secret = tmp_path / ".env"
    secret.write_text("API_KEY=secret", encoding="utf-8")
    with pytest.raises(ValueError, match="Sensitive files"):
        bridge.dispatch("workspace.read", {
            "project_root": str(tmp_path), "path": ".env"
        })


def test_runs_list_skips_invalid_records_and_normalizes_timestamps_and_results(tmp_path, monkeypatch):
    import core

    agents = tmp_path / "work" / "adhoc" / "agents"
    agents.mkdir(parents=True)
    records = {
        "a" * 32: {"run_id": "a" * 32, "created_at": 10, "results": []},
        "b" * 32: {"run_id": "b" * 32, "created_at": "not-a-timestamp", "results": []},
        "c" * 32: {"run_id": "c" * 32, "created_at": float("nan"), "results": []},
        "d" * 32: {"run_id": "d" * 32, "created_at": 40, "results": "invalid"},
    }
    for run_id, payload in records.items():
        folder = agents / run_id
        folder.mkdir()
        (folder / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    monkeypatch.setattr(core, "WORK", tmp_path / "work")
    result = bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"]

    assert {item["run_id"] for item in result} == {"a" * 32, "b" * 32, "c" * 32, "d" * 32}
    normalized = next(item for item in result if item["run_id"] == "d" * 32)
    assert normalized["results"] == []
    timestamps = [item["created_at"] for item in result]
    assert all(isinstance(value, (int, float)) for value in timestamps)
    assert all(value == value for value in timestamps)
    assert timestamps == sorted(timestamps, reverse=True)


def test_runs_list_skips_unreadable_json_records(tmp_path, monkeypatch):
    import core

    agents = tmp_path / "work" / "adhoc" / "agents"
    agents.mkdir(parents=True)
    folder = agents / ("e" * 32)
    folder.mkdir()
    (folder / "run.json").write_text("{not valid json", encoding="utf-8")

    monkeypatch.setattr(core, "WORK", tmp_path / "work")
    assert bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"] == []


def test_runs_list_rejects_symlinked_agents_directory(tmp_path, monkeypatch):
    import core

    work = tmp_path / "work"
    project_agents = work / "adhoc" / "agents"
    project_agents.parent.mkdir(parents=True)
    outside = tmp_path / "outside-agents"
    outside.mkdir()
    external_run = outside / ("f" * 32)
    external_run.mkdir()
    (external_run / "run.json").write_text(json.dumps({
        "run_id": "f" * 32, "created_at": 100, "results": []
    }), encoding="utf-8")
    try:
        project_agents.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are not available on this platform.")

    monkeypatch.setattr(core, "WORK", work)
    assert bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"] == []


@pytest.mark.parametrize("project_id", [None, 7, [], {}])
def test_runs_list_rejects_non_string_project_identifiers(project_id):
    with pytest.raises(ValueError, match="Invalid project identifier"):
        bridge.dispatch("runs.list", {"project_id": project_id})


@pytest.mark.parametrize("provider", [None, 7, [], {}, "unknown-provider"])
@pytest.mark.parametrize("method", ["providers.save", "providers.remove", "providers.test"])
def test_provider_operations_reject_malformed_provider_identifiers(method, provider):
    with pytest.raises(ValueError, match="Unsupported provider"):
        bridge.dispatch(method, {"provider": provider})


@pytest.mark.parametrize("provider", [None, 7, [], {}, "unknown-provider"])
def test_master_run_rejects_malformed_master_provider(provider):
    with pytest.raises(ValueError, match="Connect the selected Master provider"):
        bridge.dispatch("master.run", {
            "plan": {"master_provider": provider, "goal": "test", "tasks": []}
        })



def test_runs_get_sanitizes_malformed_details_for_renderer(monkeypatch):
    import core
    run_id = "e" * 32
    saved = {
        "run_id": run_id, "status": [], "goal": ["not text"],
        "master_provider": {}, "created_at": float("nan"),
        "started_at": float("inf"), "completed_at": "invalid",
        "duration_ms": True, "task_count": -1, "max_parallel": True,
        "attempts": ["invalid"], "results": [None, {
            "task_id": {}, "title": [], "role": 7, "provider": None,
            "status": {}, "output": "x" * 150_000, "artifacts": "invalid",
            "started_at": float("nan"), "completed_at": "invalid", "duration_ms": True,
        }],
    }
    monkeypatch.setattr(core, "list_projects", lambda: [])
    monkeypatch.setattr(bridge, "_list_runs", lambda project_id: [saved] if project_id == "adhoc" else [])

    run = bridge.dispatch("runs.get", {"run_id": run_id})["run"]
    assert run["status"] == "unknown"
    assert run["goal"] == ""
    assert run["master_provider"] == ""
    assert run["created_at"] is None
    assert run["started_at"] is None
    assert run["completed_at"] is None
    assert run["duration_ms"] is None
    assert run["task_count"] == 0
    assert run["max_parallel"] == 1
    assert run["attempts"] == {}
    assert run["results_truncated"] is True
    assert len(run["results"][0]["output"]) == 100_000
    assert run["results"][0]["artifacts"] == []

def test_runs_list_all_returns_compact_history_summaries(monkeypatch):
    import core

    run_id = "a" * 32
    monkeypatch.setattr(core, "list_projects", lambda: [{"id": "1234abcd"}])
    monkeypatch.setattr(bridge, "_list_runs", lambda project_id: [{
        "run_id": run_id, "status": "completed", "completed": 2,
        "failed": 0, "blocked": 0, "created_at": 10,
        "goal": "Build a feature", "master_provider": "gemini", "plan_schema_version": 1, "task_count": 2, "results": [{
            "task_id": "coding_1", "title": "Implement application", "role": "coding", "provider": "claude",
            "status": "completed", "artifacts": ["proposals/app.py"],
            "started_at": 11, "completed_at": 12, "duration_ms": 1000, "output": "x" * 100_000,
        }],
    }] if project_id == "adhoc" else [])
    result = bridge.dispatch("runs.list_all", {})
    assert result["runs"] == [{
        "run_id": run_id, "project_id": "adhoc", "status": "completed",
        "completed": 2, "failed": 0, "blocked": 0, "created_at": 10,
        "started_at": None, "completed_at": None, "duration_ms": None,
        "goal": "Build a feature", "master_provider": "gemini",
        "plan_schema_version": 1, "task_count": 2,
        "results": [{
            "task_id": "coding_1", "title": "Implement application", "role": "coding", "provider": "claude",
            "status": "completed", "artifacts": ["proposals/app.py"],
            "started_at": 11, "completed_at": 12, "duration_ms": 1000,
        }],
        "results_truncated": False,
    }]


def test_runs_get_returns_the_full_saved_run(monkeypatch):
    import core

    run_id = "b" * 32
    saved = {"run_id": run_id, "status": "completed", "results": [{"output": "worker output"}]}
    monkeypatch.setattr(core, "list_projects", lambda: [{"id": "1234abcd"}])
    monkeypatch.setattr(bridge, "_list_runs", lambda project_id: [saved] if project_id == "1234abcd" else [])
    result = bridge.dispatch("runs.get", {"run_id": run_id})
    assert result["run"]["project_id"] == "1234abcd"
    assert result["run"]["results"][0]["output"] == "worker output"


@pytest.mark.parametrize("run_id", [None, 7, [], {}, "not-a-run-id"])
def test_runs_get_rejects_invalid_identifiers(run_id):
    with pytest.raises(ValueError, match="Invalid run identifier"):
        bridge.dispatch("runs.get", {"run_id": run_id})


def test_run_project_ids_skips_malformed_and_duplicate_project_records(monkeypatch):
    monkeypatch.setattr(bridge.core, "list_projects", lambda: [
        None, [], {"id": None}, {"id": 7}, {"id": "../etc"},
        {"id": "ABCDEF12"}, {"id": "1234abcd"},
        {"id": "1234abcd"}, {"id": "87654321"},
    ])
    assert bridge._run_project_ids() == ["adhoc", "1234abcd", "87654321"]


def test_run_project_ids_handles_non_list_project_index(monkeypatch):
    monkeypatch.setattr(bridge.core, "list_projects", lambda: {"bad": "shape"})
    assert bridge._run_project_ids() == ["adhoc"]


def test_runs_list_all_ignores_malformed_project_records(monkeypatch):
    monkeypatch.setattr(bridge.core, "list_projects", lambda: [None, {"id": 7}, {"id": "1234abcd"}])
    seen = []
    monkeypatch.setattr(bridge, "_list_runs", lambda project_id: seen.append(project_id) or [])
    assert bridge.dispatch("runs.list_all", {}) == {"runs": []}
    assert seen == ["adhoc", "1234abcd"]


def test_compact_run_history_normalizes_malformed_metadata():
    run = {
        "run_id": "c" * 32, "status": {"unexpected": True},
        "completed": True, "failed": -3, "blocked": "2",
        "created_at": 1, "started_at": float("nan"), "completed_at": "bad", "duration_ms": True, "goal": ["not", "text"],
        "results": [
            None,
            {
                "task_id": ["bad"], "role": 4, "provider": None,
                "status": {}, "artifacts": ["safe.py", None, "x" * 600],
                "completed_at": float("nan"),
            },
        ],
    }
    result = bridge._compact_run_history_item(run, "adhoc")
    assert result["status"] == "unknown"
    assert result["completed"] == 0
    assert result["failed"] == 0
    assert result["blocked"] == 0
    assert result["goal"] == ""
    assert result["started_at"] is None
    assert result["completed_at"] is None
    assert result["duration_ms"] is None
    assert result["results"] == [{
        "task_id": "", "title": "", "role": "", "provider": "", "status": "",
        "artifacts": ["safe.py", "x" * 500], "started_at": None, "completed_at": None, "duration_ms": None,
    }]


def test_compact_run_history_limits_artifact_count_and_text_fields():
    run = {
        "run_id": "d" * 32, "status": "s" * 100,
        "completed": 3, "failed": 0, "blocked": 1,
        "created_at": 2, "goal": "g" * 800,
        "results": [{
            "task_id": "t" * 200, "title": "t" * 200, "role": "r" * 80,
            "provider": "p" * 100, "status": "s" * 80,
            "artifacts": [f"file_{index}.py" for index in range(15)],
            "completed_at": 5,
        }],
    }
    result = bridge._compact_run_history_item(run, "adhoc")
    summary = result["results"][0]
    assert len(result["status"]) == 40
    assert len(result["goal"]) == 500
    assert len(summary["task_id"]) == 120
    assert len(summary["title"]) == 160
    assert len(summary["role"]) == 40
    assert len(summary["provider"]) == 60
    assert len(summary["status"]) == 40
    assert len(summary["artifacts"]) == 10


def test_compact_run_history_handles_integer_timestamp_overflow():
    run = {
        "run_id": "e" * 32, "created_at": 1, "results": [{
            "task_id": "task", "completed_at": 10 ** 10000,
        }],
    }
    result = bridge._compact_run_history_item(run, "adhoc")
    assert result["results"][0]["completed_at"] is None


def test_compact_run_history_caps_task_metadata():
    run = {
        "run_id": "f" * 32, "created_at": 1,
        "results": [{"task_id": f"task_{index}"} for index in range(250)],
    }
    result = bridge._compact_run_history_item(run, "adhoc")
    assert len(result["results"]) == 200
    assert result["results_truncated"] is True
    assert result["results"][-1]["task_id"] == "task_199"


def test_compact_run_history_marks_complete_task_metadata():
    run = {"run_id": "0" * 32, "created_at": 1, "results": [{"task_id": "one"}]}
    result = bridge._compact_run_history_item(run, "adhoc")
    assert result["results_truncated"] is False


def test_runs_get_rejects_ambiguous_duplicate_run_ids(monkeypatch):
    import core

    run_id = "9" * 32
    monkeypatch.setattr(core, "list_projects", lambda: [{"id": "1234abcd"}])
    monkeypatch.setattr(bridge, "_list_runs", lambda project_id: [
        {"run_id": run_id, "results": []}
    ])
    with pytest.raises(ValueError, match="Saved worker run was not found"):
        bridge.dispatch("runs.get", {"run_id": run_id})


@pytest.mark.parametrize("api_key", [None, [], {}, 0, False, "x" * 4097])
def test_provider_save_rejects_malformed_api_key_values(api_key):
    with pytest.raises(ValueError, match="Invalid API key value"):
        bridge.dispatch("providers.save", {"provider": "gemini", "api_key": api_key})



@pytest.mark.parametrize("model", ["bad model", "../outside", "x" * 201])
def test_provider_save_validates_model_before_storing_key(monkeypatch, model):
    monkeypatch.setattr(bridge.core, "set_key", lambda *args: pytest.fail("invalid model must be rejected before key storage"))
    with pytest.raises(ValueError, match="Invalid model name"):
        bridge.dispatch("providers.save", {"provider": "gemini", "api_key": "valid-key", "model": model})

def test_provider_save_allows_omitted_or_empty_key_without_replacing_secret(monkeypatch):
    saved = {}
    monkeypatch.setattr(bridge.core, "get_cfg", lambda: {"master_provider": "gemini"})
    monkeypatch.setattr(bridge.core, "set_cfg", lambda cfg: saved.update(cfg))
    monkeypatch.setattr(bridge.core, "set_key", lambda *args: pytest.fail("empty key must not overwrite credentials"))
    monkeypatch.setattr(bridge, "_provider_state", lambda: [])
    result = bridge.dispatch("providers.save", {"provider": "gemini", "api_key": ""})
    assert result["master_provider"] == "gemini"
    assert saved["master_provider"] == "gemini"


def test_runs_list_skips_noncanonical_run_directory_names(tmp_path, monkeypatch):
    import core

    agents = tmp_path / "work" / "adhoc" / "agents"
    malformed = agents / "not-a-run-id"
    malformed.mkdir(parents=True)
    (malformed / "run.json").write_text(json.dumps({
        "run_id": "not-a-run-id", "created_at": 1, "results": []
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", tmp_path / "work")
    assert bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"] == []


def test_runs_list_skips_oversized_history_records(tmp_path, monkeypatch):
    import core

    agents = tmp_path / "work" / "adhoc" / "agents"
    run_dir = agents / ("a" * 32)
    run_dir.mkdir(parents=True)
    record = run_dir / "run.json"
    with record.open("wb") as handle:
        handle.truncate(10_000_001)
    monkeypatch.setattr(core, "WORK", tmp_path / "work")
    assert bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"] == []


def test_proposal_apply_rejects_symlinked_agents_root(tmp_path, monkeypatch):
    import json
    import core

    run_id = "6" * 32
    work = tmp_path / "duo-work"
    project_agents = work / "adhoc" / "agents"
    project_agents.parent.mkdir(parents=True)
    outside = tmp_path / "outside-agents"
    run_dir = outside / run_id
    task_dir = run_dir / "coding_task"
    (task_dir / "proposals").mkdir(parents=True)
    (task_dir / "proposals" / "app.py").write_text("external", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": "coding_task", "role": "coding", "status": "completed",
            "workspace": str(task_dir), "artifacts": ["proposals/app.py"],
        }],
    }), encoding="utf-8")
    try:
        project_agents.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Saved worker run was not found"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": "coding_task", "project_root": str(target),
        })
    assert not (target / "app.py").exists()


def test_proposal_apply_rejects_symlinked_project_storage_root(tmp_path, monkeypatch):
    import core

    run_id = "5" * 32
    work = tmp_path / "duo-work"
    project_root = work / "adhoc"
    project_root.parent.mkdir(parents=True)
    outside = tmp_path / "outside-project-storage"
    outside.mkdir()
    try:
        project_root.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Saved worker run was not found"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": "coding_task", "project_root": str(target),
        })


def test_proposal_rollback_rejects_symlinked_agents_root(tmp_path, monkeypatch):
    import json
    import core

    run_id = "4" * 32
    work = tmp_path / "duo-work"
    project_agents = work / "adhoc" / "agents"
    project_agents.parent.mkdir(parents=True)
    outside = tmp_path / "outside-agents"
    run_dir = outside / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id, "results": [],
    }), encoding="utf-8")
    try:
        project_agents.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Saved worker run was not found"):
        bridge.dispatch("proposals.rollback", {
            "run_id": run_id, "task_id": "coding_task", "project_root": str(target),
        })


def test_proposal_rollback_rejects_file_as_target_root(tmp_path):
    target = tmp_path / "not-a-project-directory"
    target.write_text("not a directory", encoding="utf-8")
    with pytest.raises(ValueError, match="Target project is not a directory"):
        bridge.dispatch("proposals.rollback", {
            "run_id": "3" * 32, "task_id": "coding_task", "project_root": str(target),
        })


@pytest.mark.parametrize("method", ["proposals.apply", "proposals.rollback"])
def test_proposal_operations_skip_oversized_run_records(tmp_path, monkeypatch, method):
    import core

    run_id = "2" * 32
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    run_dir.mkdir(parents=True)
    with (run_dir / "run.json").open("wb") as handle:
        handle.truncate(10_000_001)
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Saved worker run was not found"):
        bridge.dispatch(method, {
            "run_id": run_id, "task_id": "coding_task", "project_root": str(target),
        })


@pytest.mark.parametrize("method", ["proposals.apply", "proposals.rollback"])
@pytest.mark.parametrize("record_data", [[], {"run_id": "1" * 32, "results": "not-a-list"}])
def test_proposal_operations_reject_malformed_saved_run_records(tmp_path, monkeypatch, method, record_data):
    import core

    run_id = "1" * 32
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps(record_data), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Saved worker run record is invalid"):
        bridge.dispatch(method, {
            "run_id": run_id, "task_id": "coding_task", "project_root": str(target),
        })


def test_proposal_rollback_rejects_non_object_manifest(tmp_path, monkeypatch):
    import core

    run_id = "0" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding",
            "workspace": str(task_dir),
        }],
    }), encoding="utf-8")
    (task_dir / "applied.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Rollback manifest must be an object"):
        bridge.dispatch("proposals.rollback", {
            "run_id": run_id, "task_id": task_id, "project_root": str(target),
        })


def test_proposal_apply_refuses_to_replace_existing_rollback_manifest(tmp_path, monkeypatch):
    import core

    run_id = "a" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "app.py"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("new proposal", encoding="utf-8")
    manifest = task_dir / "applied.json"
    manifest.write_text('{"original":"rollback data"}', encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "status": "completed",
            "workspace": str(task_dir), "artifacts": ["proposals/app.py"],
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("current project content", encoding="utf-8")

    with pytest.raises(ValueError, match="already been applied"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": task_id, "project_root": str(project),
        })
    assert target.read_text(encoding="utf-8") == "current project content"
    assert manifest.read_text(encoding="utf-8") == '{"original":"rollback data"}'


def test_proposal_apply_rejects_symlinked_backup_directory(tmp_path, monkeypatch):
    import core

    run_id = "d" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "app.py"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("new", encoding="utf-8")
    outside = tmp_path / "outside-backups"
    outside.mkdir()
    try:
        (task_dir / "backups").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "status": "completed",
            "workspace": str(task_dir), "artifacts": ["proposals/app.py"],
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("old", encoding="utf-8")
    with pytest.raises(ValueError, match="Backup destination path contains a symlink"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": task_id, "project_root": str(project),
        })
    assert target.read_text(encoding="utf-8") == "old"
    assert list(outside.iterdir()) == []


def test_proposal_rollback_rejects_oversized_manifest(tmp_path, monkeypatch):
    import core

    run_id = "c" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "workspace": str(task_dir),
        }],
    }), encoding="utf-8")
    with (task_dir / "applied.json").open("wb") as handle:
        handle.truncate(10_000_001)
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    target = tmp_path / "target-project"
    target.mkdir()
    with pytest.raises(ValueError, match="Rollback manifest is too large"):
        bridge.dispatch("proposals.rollback", {
            "run_id": run_id, "task_id": task_id, "project_root": str(target),
        })


def test_proposal_apply_rolls_back_if_manifest_persistence_fails(tmp_path, monkeypatch):
    import core

    run_id = "b" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "app.py"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("new", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "status": "completed",
            "workspace": str(task_dir), "artifacts": ["proposals/app.py"],
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("old", encoding="utf-8")
    real_replace = bridge.os.replace

    def fail_manifest_replace(source, destination):
        if Path(destination).name == "applied.json":
            raise OSError("simulated manifest persistence failure")
        return real_replace(source, destination)

    monkeypatch.setattr(bridge.os, "replace", fail_manifest_replace)
    with pytest.raises(OSError, match="manifest persistence failure"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": task_id, "project_root": str(project),
        })
    assert target.read_text(encoding="utf-8") == "old"


def test_proposal_apply_refuses_preexisting_backup_files(tmp_path, monkeypatch):
    import core

    run_id = "a" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    proposal = task_dir / "proposals" / "app.py"
    proposal.parent.mkdir(parents=True)
    proposal.write_text("new", encoding="utf-8")
    backup = task_dir / "backups" / "app.py"
    backup.parent.mkdir(parents=True)
    backup.write_text("preserve this", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "status": "completed",
            "workspace": str(task_dir), "artifacts": ["proposals/app.py"],
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("old", encoding="utf-8")
    with pytest.raises(ValueError, match="Backup destination already exists"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": task_id, "project_root": str(project),
        })
    assert backup.read_text(encoding="utf-8") == "preserve this"
    assert target.read_text(encoding="utf-8") == "old"


def test_workspace_read_rejects_credential_directories_and_files(tmp_path):
    private = tmp_path / ".aws"
    private.mkdir()
    (private / "credentials").write_text("aws-secret", encoding="utf-8")
    (tmp_path / ".npmrc").write_text("npm-token", encoding="utf-8")
    (tmp_path / "token.json").write_text("token-secret", encoding="utf-8")
    (tmp_path / "credentials.db").write_text("credential-database", encoding="utf-8")
    (tmp_path / "authorized_keys").write_text("ssh-key-list", encoding="utf-8")
    (tmp_path / "firebase-adminsdk-test.json").write_text("firebase-secret", encoding="utf-8")

    for relative in [".aws/credentials", ".npmrc", "token.json", "credentials.db", "authorized_keys", "firebase-adminsdk-test.json"]:
        with pytest.raises(ValueError, match="Sensitive files"):
            bridge.dispatch("workspace.read", {"project_root": str(tmp_path), "path": relative})

@pytest.mark.parametrize("character", ["é", "界", "😀"])
def test_bridge_request_parser_enforces_utf8_byte_size_limit(monkeypatch, character):
    # The wire limit is measured in UTF-8 bytes, not Python Unicode code points.
    payload = json.dumps({
        "id": 1,
        "method": "health",
        "args": {"value": character * 12},
    }, ensure_ascii=False)
    assert len(payload) < len(payload.encode("utf-8"))
    monkeypatch.setattr(bridge, "MAX_REQUEST_CHARS", len(payload) + 1)
    with pytest.raises(ValueError, match="size limit"):
        bridge._parse_request_line(payload)



def test_bridge_response_encoder_escapes_lone_surrogates():
    import json

    value = "\\ud800"
    encoded = bridge._encode_response({
        "id": value, "ok": True, "result": value,
    })
    assert encoded.isascii()
    response = json.loads(encoded)
    assert response["id"] == value
    assert response["result"] == value


def test_bridge_response_fallback_escapes_lone_surrogate_request_id():
    import json

    value = "\\ud800"
    encoded = bridge._encode_response({
        "id": value, "ok": True, "result": object(),
    })
    assert encoded.isascii()
    response = json.loads(encoded)
    assert response["id"] == value
    assert response["ok"] is False



@pytest.mark.parametrize("relative", ["CON.txt", "src/bad:name.py", "src/trailing./file.py", "src/COM¹.log", ".aws/credentials", ".ssh/authorized_keys"])
def test_proposal_apply_rejects_cross_platform_invalid_paths(tmp_path, monkeypatch, relative):
    import core

    run_id = "e" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding", "status": "completed",
            "workspace": str(task_dir),
            "artifacts": ["proposals/" + relative],
        }],
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()

    with pytest.raises(ValueError, match="Unsafe proposed file path"):
        bridge.dispatch("proposals.apply", {
            "run_id": run_id, "task_id": task_id, "project_root": str(project),
        })
    assert not (project / Path(relative)).exists()


@pytest.mark.parametrize("relative", ["NUL.log", "src/bad?name.py", "src/trailing./file.py", "src/LPT².txt", ".aws/credentials", ".ssh/authorized_keys"])
def test_proposal_rollback_rejects_cross_platform_invalid_paths(tmp_path, monkeypatch, relative):
    import core

    run_id = "f" * 32
    task_id = "coding_task"
    work = tmp_path / "duo-work"
    run_dir = work / "adhoc" / "agents" / run_id
    task_dir = run_dir / task_id
    task_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "results": [{
            "task_id": task_id, "role": "coding",
            "workspace": str(task_dir),
        }],
    }), encoding="utf-8")
    (task_dir / "applied.json").write_text(json.dumps({
        "project_root": str(tmp_path / "selected-project"),
        "files": [{"path": relative, "existed_before": False, "backup": None}],
    }), encoding="utf-8")
    monkeypatch.setattr(core, "WORK", work)
    monkeypatch.setattr(core, "list_projects", lambda: [])
    project = tmp_path / "selected-project"
    project.mkdir()

    with pytest.raises(ValueError, match="Unsafe rollback path"):
        bridge.dispatch("proposals.rollback", {
            "run_id": run_id, "task_id": task_id, "project_root": str(project),
        })



def test_run_history_rejects_integers_outside_javascript_safe_range():
    huge = 10 ** 10000
    run = {
        "run_id": "a" * 32,
        "created_at": huge,
        "completed": huge,
        "failed": huge,
        "blocked": huge,
        "task_count": huge,
        "duration_ms": huge,
        "plan_schema_version": huge,
        "results": [{"duration_ms": huge}],
    }
    compact = bridge._compact_run_history_item(run, "adhoc")
    assert compact["created_at"] is None
    assert compact["completed"] == 0
    assert compact["failed"] == 0
    assert compact["blocked"] == 0
    assert compact["task_count"] == 0
    assert compact["duration_ms"] is None
    assert compact["plan_schema_version"] == bridge.MASTER_PLAN_SCHEMA_VERSION
    assert compact["results"][0]["duration_ms"] is None

    full = bridge._full_run_for_renderer(run, "adhoc")
    assert full["completed"] == 0
    assert full["failed"] == 0
    assert full["blocked"] == 0
    assert full["task_count"] == 0
    assert full["duration_ms"] is None
    assert full["results"][0]["duration_ms"] is None
    assert full["plan_schema_version"] == bridge.MASTER_PLAN_SCHEMA_VERSION


def test_full_run_restores_applied_proposal_state(tmp_path):
    run_root = tmp_path / "adhoc" / "agents" / ("a" * 32)
    task_root = run_root / "coding_task"
    task_root.mkdir(parents=True)
    project_root = tmp_path / "project"
    project_root.mkdir()
    (task_root / "applied.json").write_text(json.dumps({
        "project_root": str(project_root),
        "files": [{"path": "app.py", "existed_before": False, "backup": None}],
    }), encoding="utf-8")
    run = {
        "run_id": "a" * 32,
        "workspace": str(run_root),
        "results": [{
            "task_id": "coding_task", "role": "coding", "provider": "gemini",
            "status": "completed", "workspace": str(task_root),
            "artifacts": ["proposals/app.py"], "output": "proposal",
        }],
    }

    restored = bridge._full_run_for_renderer(run, "adhoc")

    assert restored["results"][0]["proposal_applied"] is True
    assert restored["results"][0]["applied_project_root"] == str(project_root)


def test_full_run_ignores_symlinked_applied_manifest(tmp_path):
    run_root = tmp_path / "adhoc" / "agents" / ("b" * 32)
    task_root = run_root / "coding_task"
    task_root.mkdir(parents=True)
    outside = tmp_path / "outside-manifest.json"
    outside.write_text(json.dumps({"project_root": str(tmp_path), "files": []}), encoding="utf-8")
    try:
        (task_root / "applied.json").symlink_to(outside)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    run = {
        "run_id": "b" * 32,
        "workspace": str(run_root),
        "results": [{
            "task_id": "coding_task", "role": "coding", "status": "completed",
            "workspace": str(task_root), "artifacts": ["proposals/app.py"],
        }],
    }

    restored = bridge._full_run_for_renderer(run, "adhoc")

    assert restored["results"][0]["proposal_applied"] is False
    assert restored["results"][0]["applied_project_root"] == ""



@pytest.mark.parametrize("malformed_results", [None, 7, {"task": "value"}])
def test_runs_list_normalizes_non_list_results(tmp_path, monkeypatch, malformed_results):
    import core

    run_id = "9" * 32
    agents = tmp_path / "work" / "adhoc" / "agents"
    run_dir = agents / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "created_at": 100,
        "results": malformed_results,
    }), encoding="utf-8")

    monkeypatch.setattr(core, "WORK", tmp_path / "work")
    runs = bridge.dispatch("runs.list", {"project_id": "adhoc"})["runs"]

    assert len(runs) == 1
    assert runs[0]["run_id"] == run_id
    assert runs[0]["results"] == []



def test_compact_run_history_skips_non_object_result_entries():
    run = {
        "run_id": "b" * 32,
        "created_at": 1,
        "results": [None, "invalid", {"task_id": "valid_task"}, 7],
    }

    compact = bridge._compact_run_history_item(run, "adhoc")

    assert [item["task_id"] for item in compact["results"]] == ["valid_task"]
    assert compact["results_truncated"] is False
