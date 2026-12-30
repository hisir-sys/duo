import json

import pytest

import provider_registry
from orchestrator.master import MasterOrchestrator, validate_master_plan


def task(task_id, *, deps=None, role="coding", provider="gemini"):
    return {
        "id": task_id,
        "title": f"Task {task_id}",
        "role": role,
        "provider": provider,
        "instructions": "Complete this bounded task.",
        "depends_on": deps or [],
        "acceptance_criteria": ["The expected result is verified."],
        "files": [],
    }


def test_master_plan_builds_parallel_stages_and_dependencies():
    payload = [
        task("inspect"),
        task("implement", deps=["inspect"]),
        task("test", deps=["implement"], role="testing"),
        task("review", deps=["implement"], role="review"),
    ]
    plan = validate_master_plan(payload, goal="Build a feature", provider="gemini")
    assert plan.stages == (("inspect",), ("implement",), ("test", "review"))
    assert plan.tasks[0].provider == "gemini"
    assert plan.as_dict()["master_provider"] == "gemini"
    assert plan.as_dict()["schema_version"] == 1


@pytest.mark.parametrize("payload", [
    [],
    [task("one")] * 13,
    [task("one"), task("one")],
    [task("one", deps=["missing"])],
    [task("one", deps=["one"])],
    [task("one", deps=["two"]), task("two", deps=["one"])],
    [task("one", role="random")],
    [task("one", provider="made-up")],
    [{**task("one"), "acceptance_criteria": []}],
])
def test_master_plan_rejects_invalid_or_unsafe_structure(payload):
    with pytest.raises(ValueError):
        validate_master_plan(payload, goal="Build a feature", provider="gemini")


def test_master_plan_rejects_case_variant_duplicate_task_ids():
    first = task("Build")
    second = task("build")
    second["title"] = "A different title"
    with pytest.raises(ValueError, match="Duplicate task id"):
        validate_master_plan([first, second], goal="Build", provider="gemini")


def test_master_plan_rejects_non_ascii_task_ids():
    with pytest.raises(ValueError, match="unsupported characters"):
        validate_master_plan([task("café")], goal="Build a feature", provider="gemini")


def test_master_plan_rejects_duplicate_dependencies():
    with pytest.raises(ValueError, match="duplicate dependencies"):
        validate_master_plan([task("base"), task("next", deps=["base", "base"])], goal="Build", provider="gemini")


def test_master_plan_rejects_case_variant_duplicate_file_paths():
    item = task("inspect")
    item["files"] = ["src/App.tsx", "src/app.tsx"]
    with pytest.raises(ValueError, match="duplicate file paths"):
        validate_master_plan([item], goal="Inspect", provider="gemini")


def test_master_plan_rejects_duplicate_file_paths():
    item = task("inspect")
    item["files"] = ["src/app.py", "src/app.py"]
    with pytest.raises(ValueError, match="duplicate file paths"):
        validate_master_plan([item], goal="Inspect", provider="gemini")


@pytest.mark.parametrize("path", ["/etc/passwd", "../outside.py", "src/../outside.py", "C:/Windows/system.ini", "src\\\\secret.py", "src/file:stream.py", "src/bad<name>.py", "src/trailing. ", "src/NUL.txt", "src/COM1.log", "src/COM¹.log", "src/LPT².txt", "src/COM³", ".aws/credentials", ".ssh/authorized_keys", ".npmrc", "token.json", ".pulumi/secrets.yaml", ".terraform/terraform.tfstate", ".docker/config.json", "firebase-adminsdk-prod.json"])
def test_master_plan_rejects_unsafe_file_paths(path):
    item = task("inspect")
    item["files"] = [path]
    with pytest.raises(ValueError, match="project-relative"):
        validate_master_plan([item], goal="Inspect", provider="gemini")


def test_master_plan_rejects_sensitive_file_paths():
    for path in [".env", ".envrc", ".dockercfg", ".git-credentials", "config/credentials.json", "application_default_credentials.json", "service-account-key.json", "certs/private.PEM", "certs/signing.p8", "certs/archive.jks", "certs/key.kdbx"]:
        item = task("inspect")
        item["files"] = [path]
        with pytest.raises(ValueError, match="non-sensitive"):
            validate_master_plan([item], goal="Inspect", provider="gemini")


def test_master_plan_rejects_duplicate_titles_case_insensitively():
    first = task("one")
    second = task("two")
    second["title"] = first["title"].upper()
    with pytest.raises(ValueError, match="titles must be unique"):
        validate_master_plan([first, second], goal="Build", provider="gemini")


def test_master_plan_rejects_unknown_top_level_provider():
    with pytest.raises(ValueError):
        validate_master_plan([task("one")], goal="Build a feature", provider="made-up")


def test_master_orchestrator_asks_selected_master_provider_and_validates():
    seen = {}
    response = json.dumps([task("inspect"), task("build", deps=["inspect"])])
    def fake_ask(provider, system, prompt, attachments, cfg):
        seen.update(provider=provider, system=system, prompt=prompt, attachments=attachments)
        return response

    master = MasterOrchestrator(fake_ask, provider_names=["gemini", "groq"])
    plan = master.create_plan("Build a safe feature", provider="gemini", cfg={},
                              project_context="Python desktop application")
    assert seen["provider"] == "gemini"
    assert "Available providers: gemini, groq" in seen["system"]
    assert plan.stages == (("inspect",), ("build",))


def test_master_orchestrator_rejects_unconfigured_master_provider():
    master = MasterOrchestrator(lambda *args: "[]", provider_names=["groq"])
    with pytest.raises(ValueError, match="Master provider is not configured"):
        master.create_plan("Build a feature", provider="gemini", cfg={})


def test_master_orchestrator_rejects_unconfigured_task_provider():
    response = json.dumps([task("inspect", provider="cerebras")])
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    with pytest.raises(ValueError, match="unconfigured"):
        master.create_plan("Build a feature", provider="gemini", cfg={})


def test_master_orchestrator_rejects_invalid_json():
    master = MasterOrchestrator(lambda *args: "not json", provider_names=["gemini"])
    with pytest.raises(ValueError, match="invalid JSON"):
        master.create_plan("Build a feature", provider="gemini", cfg={})


def test_master_requires_at_least_one_provider():
    with pytest.raises(ValueError):
        MasterOrchestrator(lambda *args: "[]", provider_names=[])



def test_master_orchestrator_accepts_fenced_json_with_crlf():
    response = "```json\r\n" + json.dumps([task("inspect")]) + "\r\n```"
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    assert master.create_plan("Inspect", provider="gemini", cfg={}).tasks[0].id == "inspect"


def test_master_orchestrator_accepts_multiline_fenced_json():
    payload = json.dumps([task("inspect")], indent=2)
    response = "Plan follows:\n```json\n" + payload + "\n```"
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    assert master.create_plan("Inspect", provider="gemini", cfg={}).tasks[0].id == "inspect"



def test_master_orchestrator_rejects_trailing_non_json_content():
    response = json.dumps([task("inspect")]) + "\nextra commentary"
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    with pytest.raises(ValueError, match="invalid JSON"):
        master.create_plan("Inspect", provider="gemini", cfg={})


def test_master_orchestrator_rejects_second_json_document():
    response = json.dumps([task("inspect")]) + " " + json.dumps([])
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    with pytest.raises(ValueError, match="invalid JSON"):
        master.create_plan("Inspect", provider="gemini", cfg={})

def test_master_orchestrator_rejects_oversized_response():
    response = " " * 200_001
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    with pytest.raises(ValueError, match="oversized"):
        master.create_plan("Inspect", provider="gemini", cfg={})


def test_master_orchestrator_accepts_fenced_json():
    response = "Here is the plan:\n```json\n" + json.dumps([task("inspect")]) + "\n```"
    master = MasterOrchestrator(lambda *args: response, provider_names=["gemini"])
    plan = master.create_plan("Inspect the project", provider="gemini", cfg={})
    assert plan.tasks[0].id == "inspect"

def test_master_orchestrator_normalizes_configured_provider_names():
    response = json.dumps([task("inspect", provider=" GEMINI ")])
    seen = {}
    def fake_ask(provider, system, prompt, attachments, cfg):
        seen["provider"] = provider
        return response

    master = MasterOrchestrator(fake_ask, provider_names=[" Gemini ", "GEMINI", " GROQ "])
    plan = master.create_plan("Inspect", provider=" GEMINI ", cfg={})
    assert master.provider_names == ("gemini", "groq")
    assert seen["provider"] == "gemini"
    assert plan.provider == "gemini"
    assert plan.tasks[0].provider == "gemini"


def test_master_plan_canonicalizes_master_provider_identifier():
    plan = validate_master_plan(
        [task("inspect")], goal="Inspect", provider="  GeMiNi  "
    )
    assert plan.provider == "gemini"


def test_master_orchestrator_rejects_non_string_provider_configuration():
    with pytest.raises(ValueError, match="Unsupported AI provider"):
        MasterOrchestrator(lambda *args: "[]", provider_names=[None])

