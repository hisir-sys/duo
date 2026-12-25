import json
from pathlib import Path

import pytest
import core


def test_get_cfg_builds_all_provider_model_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "CFG", tmp_path / "config.json")
    cfg = core.get_cfg()
    assert cfg["claude_model"] == core.MODELS["claude"][0]
    assert cfg["openai_model"] == core.MODELS["chatgpt"][0]
    assert cfg["gemini_model"] == core.MODELS["gemini"][0]
    assert cfg["master_provider"] == "gemini"


def test_get_cfg_ignores_unknown_saved_settings(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    target.write_text(json.dumps({"unknown_setting": "ignored", "gemini_model": "custom-model"}), encoding="utf-8")
    monkeypatch.setattr(core, "CFG", target)
    cfg = core.get_cfg()
    assert cfg["gemini_model"] == "custom-model"
    assert "unknown_setting" not in cfg


def test_get_cfg_repairs_invalid_provider_and_model_values(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    target.write_text(json.dumps({
        "lead": [],
        "master_provider": {},
        "coding": 0,
        "claude_model": "   ",
        "gemini_model": "  custom-model  ",
    }), encoding="utf-8")
    monkeypatch.setattr(core, "CFG", target)
    cfg = core.get_cfg()
    assert cfg["lead"] == "claude"
    assert cfg["master_provider"] == "gemini"
    assert cfg["coding"] is False
    assert cfg["claude_model"] == core.MODELS["claude"][0]
    assert cfg["gemini_model"] == "custom-model"


def test_set_cfg_rejects_non_object_values():
    for value in (None, [], "settings"):
        with pytest.raises(ValueError, match="Configuration must be an object"):
            core.set_cfg(value)


def test_set_cfg_filters_unknown_keys(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    monkeypatch.setattr(core, "CFG", target)
    core.set_cfg({"gemini_model": "custom", "coding": False, "unexpected": "discard"})
    assert json.loads(target.read_text("utf-8")) == {
        "gemini_model": "custom", "coding": False
    }



def test_get_cfg_repairs_unsafe_saved_model_identifier(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    target.write_text(json.dumps({"gemini_model": "../outside"}), encoding="utf-8")
    monkeypatch.setattr(core, "CFG", target)
    assert core.get_cfg()["gemini_model"] == core.MODELS["gemini"][0]


def test_set_cfg_rejects_unsafe_model_identifier(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    monkeypatch.setattr(core, "CFG", target)
    with pytest.raises(ValueError, match="Invalid model identifier"):
        core.set_cfg({"gemini_model": "model\\nname"})
    assert not target.exists()

def test_get_cfg_recovers_from_malformed_json(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    target.write_text("{broken", encoding="utf-8")
    monkeypatch.setattr(core, "CFG", target)
    cfg = core.get_cfg()
    assert cfg["master_provider"] == "gemini"
    assert cfg["claude_model"] == core.MODELS["claude"][0]


def test_get_cfg_uses_legacy_openai_model_key(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    target.write_text(json.dumps({"openai_model": "gpt-custom"}), encoding="utf-8")
    monkeypatch.setattr(core, "CFG", target)
    cfg = core.get_cfg()
    assert cfg["openai_model"] == "gpt-custom"
    assert cfg["chatgpt"] if "chatgpt" in cfg else True


def test_get_cfg_ignores_non_object_json_root(tmp_path, monkeypatch):
    target = tmp_path / "config.json"
    target.write_text(json.dumps(["not", "a", "settings", "object"]), encoding="utf-8")
    monkeypatch.setattr(core, "CFG", target)
    cfg = core.get_cfg()
    assert cfg["lead"] == "claude"
    assert cfg["master_provider"] == "gemini"
    assert cfg["openai_model"] == core.MODELS["chatgpt"][0]


def test_load_att_rejects_symlinked_files(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("external", encoding="utf-8")
    link = tmp_path / "linked.txt"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    with pytest.raises(ValueError, match="regular, non-symlink"):
        core.load_att(link)


def test_load_att_rejects_non_file_paths(tmp_path):
    with pytest.raises(ValueError, match="regular, non-symlink"):
        core.load_att(tmp_path)


def test_load_att_rejects_oversized_file(tmp_path):
    path = tmp_path / "large.txt"
    path.write_bytes(b"x" * (core.MAX_ATTACHMENT_BYTES + 1))
    with pytest.raises(ValueError, match="15 MB"):
        core.load_att(path)


def test_load_att_rejects_unsupported_image_mime(tmp_path):
    path = tmp_path / "graphic.svg"
    path.write_text("<svg></svg>", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported image"):
        core.load_att(path)


def test_load_att_bounds_plain_text_extraction(tmp_path):
    path = tmp_path / "long.txt"
    path.write_text("x" * (core.MAX_ATTACHMENT_TEXT_CHARS + 500), encoding="utf-8")
    result = core.load_att(path)
    assert len(result["text"]) == core.MAX_ATTACHMENT_TEXT_CHARS
    assert result["truncated"] is True


def test_load_att_reports_untruncated_text(tmp_path):
    path = tmp_path / "short.txt"
    path.write_text("small attachment", encoding="utf-8")
    result = core.load_att(path)
    assert result["text"] == "small attachment"
    assert result["truncated"] is False


def test_load_att_encodes_supported_image_bytes(tmp_path):
    import base64
    path = tmp_path / "sample.png"
    payload = b"\x89PNG\r\n\x1a\nsmall-image"
    path.write_bytes(payload)
    result = core.load_att(path)
    assert result["kind"] == "image"
    assert result["mime"] == "image/png"
    assert base64.b64decode(result["b64"]) == payload


def test_load_att_truncates_unknown_text_extensions(tmp_path):
    path = tmp_path / "notes.log"
    path.write_text("z" * (core.MAX_ATTACHMENT_TEXT_CHARS + 1), encoding="utf-8")
    result = core.load_att(path)
    assert result["truncated"] is True
    assert len(result["text"]) == core.MAX_ATTACHMENT_TEXT_CHARS


def test_atomic_save_round_trips_json(tmp_path, monkeypatch):
    target = tmp_path / "nested" / "config.json"
    core._save(target, {"name": "DuoAI", "enabled": True})
    assert json.loads(target.read_text("utf-8")) == {"name": "DuoAI", "enabled": True}
    assert list(target.parent.glob("*.tmp")) == []


def test_parse_json_from_fenced_response():
    raw = 'Here is the plan:\n\x60\x60\x60json\n[{"title":"Build","assignee":"claude","instructions":"Implement it"},{"title":"Test","assignee":"chatgpt","instructions":"Test it"}]\n\x60\x60\x60'
    assert len(core.parse_json_payload(raw)) == 2


def test_parse_json_rejects_invalid_output():
    with pytest.raises(ValueError):
        core.parse_json_payload("No JSON was returned")


def test_validate_plan_normalizes_provider():
    result = core.validate_plan([
        {"title": "Build", "assignee": "claude", "instructions": "Implement the feature"},
        {"title": "Review", "assignee": "openai", "instructions": "Review the feature"},
    ])
    assert result[1]["assignee"] == "chatgpt"
    assert result[0]["output"] == ""


@pytest.mark.parametrize("payload", [
    [],
    [{"title": "", "assignee": "claude", "instructions": "x"}, {"title": "B", "assignee": "claude", "instructions": "y"}],
    [{"title": "A", "assignee": "unknown", "instructions": "x"}, {"title": "B", "assignee": "claude", "instructions": "y"}],
    [{"title": "A", "assignee": "claude", "instructions": ""}, {"title": "B", "assignee": "claude", "instructions": "y"}],
])
def test_validate_plan_rejects_bad_tasks(payload):
    with pytest.raises(ValueError):
        core.validate_plan(payload)


def test_list_projects_skips_symlinks_and_invalid_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROJ", tmp_path)
    (tmp_path / "1234abcd.json").write_text(json.dumps({
        "id": "1234abcd", "name": " Valid ", "prompt": "Brief", "tasks": [], "log": []
    }), encoding="utf-8")
    (tmp_path / "2345abcd.json").write_text(json.dumps({
        "id": "2345abcd", "name": "Bad", "prompt": [], "tasks": [], "log": []
    }), encoding="utf-8")
    outside = tmp_path.parent / "outside-project.json"
    outside.write_text(json.dumps({"id": "3456abcd", "name": "Linked", "tasks": [], "log": []}), encoding="utf-8")
    try:
        (tmp_path / "3456abcd.json").symlink_to(outside)
    except OSError:
        pass
    projects = core.list_projects()
    assert [item["id"] for item in projects] == ["1234abcd"]


def test_save_project_normalizes_and_bounds_project_fields(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROJ", tmp_path)
    project = {"id": "1234abcd", "name": "  Demo  ", "prompt": "Brief", "tasks": [], "log": []}
    core.save_project(project)
    assert project["name"] == "Demo"
    assert json.loads((tmp_path / "1234abcd.json").read_text("utf-8"))["name"] == "Demo"
    with pytest.raises(ValueError, match="1–100"):
        core.save_project({**project, "name": "x" * 101})
    with pytest.raises(ValueError, match="12,000"):
        core.save_project({**project, "prompt": "x" * 12001})


def test_add_mem_deduplicates_entries_and_preserves_existing_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "MEM", tmp_path / "memory.md")
    core.set_mem("# Shared memory\n- Keep tests fast\n")
    core.add_mem(["Keep tests fast", "Prefer explicit errors", "  Prefer explicit errors  "])
    content = core.get_mem()
    assert content.count("Keep tests fast") == 1
    assert content.count("Prefer explicit errors") == 1


def test_add_mem_rejects_invalid_payloads(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "MEM", tmp_path / "memory.md")
    for invalid in ("not a list", None, {"entry": "value"}):
        with pytest.raises(ValueError, match="list or tuple"):
            core.add_mem(invalid)
    with pytest.raises(ValueError, match="must be text"):
        core.add_mem(["valid", 123])


def test_add_mem_enforces_entry_size_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "MEM", tmp_path / "memory.md")
    with pytest.raises(ValueError, match="2,000 characters"):
        core.add_mem(["x" * 2001])


def test_add_mem_concurrent_updates_do_not_overwrite_each_other(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    monkeypatch.setattr(core, "MEM", tmp_path / "memory.md")
    core.set_mem("# Shared memory\n")
    entries = [f"concurrent entry {index}" for index in range(12)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda entry: core.add_mem([entry]), entries))
    content = core.get_mem()
    assert all(content.splitlines().count(f"- {entry}") == 1 for entry in entries)


def test_delete_project_removes_only_project_record(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROJ", tmp_path / "projects")
    monkeypatch.setattr(core, "WORK", tmp_path / "workspaces")
    project = core.new_project("Delete me")
    work = core.WORK / project["id"]
    work.mkdir(parents=True)
    result = core.delete_project(project["id"])
    assert result == {"id": project["id"], "deleted": True}
    assert not (core.PROJ / f"{project['id']}.json").exists()
    assert work.is_dir()


def test_delete_project_rejects_symlinked_record(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROJ", tmp_path)
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"id": "1234abcd", "name": "external"}), encoding="utf-8")
    link = tmp_path / "1234abcd.json"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    with pytest.raises(ValueError, match="cannot be a symlink"):
        core.delete_project("1234abcd")
    assert outside.exists()


def test_duplicate_project_copies_brief_but_not_run_history(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROJ", tmp_path)
    source = core.new_project("Original")
    source["prompt"] = "Build a desktop app"
    source["tasks"] = [{"title": "old task", "output": "old output"}]
    source["log"] = ["old run"]
    core.save_project(source)
    duplicate = core.duplicate_project(source["id"])
    assert duplicate["id"] != source["id"]
    assert duplicate["name"] == "Copy of Original"
    assert duplicate["prompt"] == "Build a desktop app"
    assert duplicate["tasks"] == []
    assert duplicate["log"] == []


def test_duplicate_project_rejects_missing_source(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROJ", tmp_path)
    with pytest.raises(ValueError, match="Project not found"):
        core.duplicate_project("1234abcd")


def test_memory_read_rejects_symlinked_file(tmp_path, monkeypatch):
    memory = tmp_path / "memory.md"
    outside = tmp_path / "outside.md"
    outside.write_text("external data", encoding="utf-8")
    try:
        memory.symlink_to(outside)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    monkeypatch.setattr(core, "MEM", memory)
    with pytest.raises(RuntimeError, match="cannot be a symlink"):
        core.get_mem()


def test_memory_write_is_atomic_and_size_limited(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "MEM", tmp_path / "memory.md")
    core.set_mem("# Shared memory\n")
    assert core.get_mem() == "# Shared memory\n"
    with pytest.raises(ValueError):
        core.set_mem("x" * 100001)
    for invalid in (None, [], {}):
        with pytest.raises(ValueError, match="Memory must be text"):
            core.set_mem(invalid)


def test_safe_export_path_rejects_traversal():
    with pytest.raises(ValueError):
        core.safe_export_path("1234abcd", "../outside.txt")


def test_safe_export_path_accepts_relative_file(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "WORK", tmp_path)
    result = core.safe_export_path("1234abcd", "src/main.py")
    assert result == (tmp_path / "1234abcd" / "src" / "main.py").resolve()


def test_removing_master_provider_selects_another_connected_provider(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "KEYS", tmp_path / "keys.json")
    saved = {}
    monkeypatch.setattr(core, "get_cfg", lambda: {"master_provider": "gemini", "lead": "claude"})
    monkeypatch.setattr(core, "set_cfg", lambda value: saved.update(value))
    monkeypatch.setattr(core, "get_key", lambda provider: "available" if provider == "groq" else None)
    core.del_key("gemini")
    assert saved["master_provider"] == "groq"


def test_del_key_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unknown provider"):
        core.del_key("unknown")


def test_environment_credentials_are_trimmed_and_blank_values_ignored(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace
    monkeypatch.setattr(core, "KEYS", tmp_path / "keys.json")
    monkeypatch.setattr(core.os, "environ", {"GEMINI_API_KEY": "  env-secret  "})
    class DisabledKeyring:
        @staticmethod
        def get_keyring():
            return SimpleNamespace(priority=0)
    monkeypatch.setitem(sys.modules, "keyring", DisabledKeyring)
    assert core.get_key("gemini") == "env-secret"
    monkeypatch.setattr(core.os, "environ", {"GEMINI_API_KEY": "   "})
    assert core.get_key("gemini") is None


def test_set_key_validates_and_trims_credentials(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace
    captured = {}
    class Keyring:
        @staticmethod
        def get_keyring():
            return SimpleNamespace(priority=1)
        @staticmethod
        def set_password(service, username, password):
            captured.update(service=service, username=username, password=password)
    monkeypatch.setitem(sys.modules, "keyring", Keyring)
    monkeypatch.setattr(core, "KEYS", tmp_path / "keys.json")
    core.set_key("gemini", "  test-secret  ")
    assert captured["password"] == "test-secret"
    for invalid in (None, [], "", " "):
        with pytest.raises(ValueError, match="API keys"):
            core.set_key("gemini", invalid)
    with pytest.raises(ValueError, match="4096"):
        core.set_key("gemini", "x" * 4097)


def test_plaintext_legacy_key_is_not_used(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "KEYS", tmp_path / "keys.json")
    monkeypatch.setattr(core.os, "environ", {})
    (tmp_path / "keys.json").write_text('{"claude":"plaintext-secret"}', encoding="utf-8")
    class DisabledKeyring:
        @staticmethod
        def get_keyring():
            class Backend:
                priority = 0
            return Backend()
    monkeypatch.setitem(__import__("sys").modules, "keyring", DisabledKeyring)
    assert core.get_key("claude") is None



def test_create_master_plan_uses_configured_master_provider(monkeypatch):
    payload = [{
        "id": "inspect",
        "title": "Inspect project",
        "role": "research",
        "provider": "gemini",
        "instructions": "Inspect only the supplied project context.",
        "depends_on": [],
        "acceptance_criteria": ["A concise project summary is returned."],
        "files": [],
    }]
    monkeypatch.setattr(core, "get_cfg", lambda: {
        "master_provider": "gemini", "lead": "claude", "coding": True,
        "gemini_model": "gemini-test",
    })
    monkeypatch.setattr(core, "get_key", lambda provider: "test-key" if provider == "gemini" else None)
    monkeypatch.setattr(core, "ask", lambda *args: json.dumps(payload))
    result = core.create_master_plan("Inspect my project", "Python application")
    assert result.provider == "gemini"
    assert result.tasks[0].role == "research"


def test_create_master_plan_requires_a_configured_provider(monkeypatch):
    monkeypatch.setattr(core, "get_cfg", lambda: {"master_provider": "gemini", "lead": "claude"})
    monkeypatch.setattr(core, "get_key", lambda provider: None)
    with pytest.raises(RuntimeError, match="Connect at least one"):
        core.create_master_plan("Inspect my project")
