import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import agents.workers as workers
from agents.workers import MasterWorkerTeam, WorkerAgent, _safe_artifact_path
from orchestrator.master import PlannedTask, MasterPlan


def planned(task_id, role="coding", deps=(), provider="gemini"):
    return PlannedTask(
        id=task_id, title=f"{role.title()} {task_id}", role=role, provider=provider,
        instructions="Complete the bounded task.", depends_on=tuple(deps),
        acceptance_criteria=("The result meets the requirement.",), files=("src/example.py",),
    )


def plan(*tasks):
    stages = tuple((task.id,) for task in tasks)
    return MasterPlan("Build a feature", "gemini", tuple(tasks), stages)


def test_team_uses_separate_workspaces_and_saves_coding_proposals(tmp_path):
    calls = []
    def ask(provider, system, prompt, attachments, cfg):
        calls.append((provider, system, prompt))
        if "You are the Coding Agent." in system:
            return "Proposed file:\n```python path=src/example.py\nprint('proposal')\n```"
        return "Independent review complete."

    team = MasterWorkerTeam(ask, tmp_path / "workspaces")
    result = team.run(plan(planned("code"), planned("review", "review", ("code",))),
                      cfg={}, project_id="1234abcd", project_context="read-only context")
    first, second = result["results"]
    assert result["completed"] == 2
    assert result["goal"] == "Build a feature"
    assert result["master_provider"] == "gemini"
    assert result["plan_schema_version"] == 1
    assert result["task_count"] == 2
    assert isinstance(result["started_at"], float)
    assert isinstance(result["completed_at"], float)
    assert result["completed_at"] >= result["started_at"]
    assert isinstance(result["duration_ms"], int) and result["duration_ms"] >= 0
    run_record = json.loads((Path(first["workspace"]).parent / "run.json").read_text("utf-8"))
    assert run_record["goal"] == "Build a feature"
    assert first["title"] == "Coding code"
    assert second["title"] == "Review review"
    assert first["workspace"] != second["workspace"]
    assert first["artifacts"] == ("proposals/src/example.py",)
    proposed = Path(first["workspace"]) / "proposals" / "src" / "example.py"
    assert proposed.read_text() == "print('proposal')"
    assert "Independent review complete." in second["output"]
    assert "read-only context" in calls[0][2]
    assert result["source_project_modified"] is False
    assert result["commands_executed"] is False


def test_failed_worker_blocks_dependent_but_not_independent_task(tmp_path):
    def ask(provider, system, prompt, attachments, cfg):
        if "Coding Agent" in system:
            raise RuntimeError("provider unavailable")
        return "Done."

    tasks = (planned("code"), planned("dependent", "review", ("code",)),
             planned("independent", "testing"))
    # Independent tasks are placed in the same stage; dependent follows.
    p = MasterPlan("Goal", "gemini", tasks, (("code", "independent"), ("dependent",)))
    result = MasterWorkerTeam(ask, tmp_path).run(p, cfg={})
    statuses = {item["task_id"]: item["status"] for item in result["results"]}
    assert statuses == {"code": "failed", "dependent": "blocked", "independent": "completed"}
    assert all(item.get("completed_at", 0) > 0 for item in result["results"])


def test_worker_rejects_case_variant_duplicate_artifact_paths(tmp_path):
    output = (
        "```python path=src/App.py\nprint('first')\n```\n"
        "```python path=src/app.py\nprint('second')\n```"
    )
    agent = WorkerAgent("coding", lambda *args: output)
    with pytest.raises(ValueError, match="duplicate proposed file paths"):
        agent.run(planned("code"), goal="Goal", provider="gemini", cfg={},
                  project_context="", prior_results=(), workspace=tmp_path)


@pytest.mark.parametrize("path", ["CON", "src/NUL.txt", "src/trailing. ", "src/invalid\x00name.py", "src/file:stream.py", "src/bad<name>.py", "src/question?.py"])
def test_artifact_path_rejects_invalid_windows_names(tmp_path, path):
    with pytest.raises(ValueError, match="invalid Windows filename"):
        _safe_artifact_path(tmp_path, path)


@pytest.mark.parametrize("path", ["../outside.py", "/absolute.py", "C:/outside.py", "", "src//file.py", "src/./file.py", "./file.py", "src/"])
def test_artifact_path_rejects_escape(tmp_path, path):
    with pytest.raises(ValueError):
        _safe_artifact_path(tmp_path, path)



def test_worker_rejects_provider_mismatch():
    task = planned("code", provider="gemini")
    agent = WorkerAgent("coding", lambda *args: "Done")
    with pytest.raises(ValueError, match="provider does not match"):
        agent.run(task, goal="Goal", provider="groq", cfg={}, project_context="",
                  prior_results=(), workspace=Path("unused"))

def test_worker_rejects_role_mismatch():
    task = planned("review", role="review")
    agent = WorkerAgent("coding", lambda *args: "Done")
    with pytest.raises(ValueError, match="does not match"):
        agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
                  prior_results=(), workspace=Path("unused"))


@pytest.mark.parametrize("path", [".env", ".envrc", ".env.staging", ".dockercfg", ".git-credentials", "config/credentials.json", "application_default_credentials.json", "service-account-key.json", "certs/server.PEM", "certs/signing.p8", "certs/archive.jks", "certs/key.kdbx", ".aws/credentials", ".ssh/authorized_keys", ".docker/config.json", ".terraform/terraform.tfstate", ".pulumi/secrets.yaml", ".vercel/project.json", ".supabase/access-token", ".npmrc", "credentials.db", "firebase-adminsdk-prod.json"])
def test_artifact_path_rejects_sensitive_targets(tmp_path, path):
    with pytest.raises(ValueError, match="sensitive"):
        _safe_artifact_path(tmp_path, path)


def test_artifact_path_rejects_leaf_symlink(tmp_path):
    target = tmp_path / "real.py"
    target.write_text("safe", encoding="utf-8")
    alias = tmp_path / "alias.py"
    try:
        alias.symlink_to(target)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    with pytest.raises(ValueError, match="symlink"):
        _safe_artifact_path(tmp_path, "alias.py")


def test_worker_bounds_prior_result_context():
    seen = {}
    prior = SimpleNamespace(task_id="previous", role="research", status="completed", output="x" * 50000)
    agent = WorkerAgent("coding", lambda provider, system, prompt, attachments, cfg: seen.setdefault("prompt", prompt) or "Done")
    task = planned("code")
    agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
              prior_results=(prior,), workspace=Path("unused"))
    assert len(seen["prompt"]) < 26000
    assert "prior result truncated" in seen["prompt"]


@pytest.mark.parametrize("context", [None, "x" * 20001])
def test_worker_rejects_invalid_or_oversized_project_context(context):
    agent = WorkerAgent("research", lambda *args: "Done")
    with pytest.raises(ValueError, match="project context"):
        agent.run(planned("research_task", role="research"), goal="Goal",
                  provider="gemini", cfg={}, project_context=context,
                  prior_results=(), workspace=Path("unused"))


def test_worker_accepts_project_context_at_size_limit():
    from agents.workers import MAX_PRIOR_CONTEXT_CHARS
    context = "x" * 20000
    agent = WorkerAgent("research", lambda *args: "Done")
    result = agent.run(planned("research_task", role="research"), goal="Goal",
                       provider="gemini", cfg={}, project_context=context,
                       prior_results=(), workspace=Path("unused"))
    assert result.status == "completed"


def test_worker_records_completion_timestamp():
    agent = WorkerAgent("research", lambda *args: "Done")
    result = agent.run(planned("research_task", role="research"), goal="Goal",
                       provider="gemini", cfg={}, project_context="",
                       prior_results=(), workspace=Path("unused"))
    assert isinstance(result.started_at, float)
    assert isinstance(result.completed_at, float)
    assert result.completed_at >= result.started_at
    assert isinstance(result.duration_ms, int)
    assert result.duration_ms >= 0


def test_worker_rejects_empty_response():
    task = planned("code")
    agent = WorkerAgent("coding", lambda *args: " ")
    with pytest.raises(ValueError, match="empty"):
        agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
                  prior_results=(), workspace=Path("unused"))


def test_worker_rejects_oversized_response():
    task = planned("research_task", role="research")
    agent = WorkerAgent("research", lambda *args: "x" * 100_001)
    with pytest.raises(ValueError, match="exceeds"):
        agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
                  prior_results=(), workspace=Path("unused"))

    
def test_worker_accepts_response_at_size_limit():
    from agents.workers import MAX_OUTPUT_CHARS
    task = planned("research_task", role="research")
    output = "x" * MAX_OUTPUT_CHARS
    agent = WorkerAgent("research", lambda *args: output)
    result = agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
                       prior_results=(), workspace=Path("unused"))
    assert result.output == output


def test_team_rejects_symlinked_workspace_parent(tmp_path):
    workspace = tmp_path / "workspaces"
    parent = workspace / "adhoc"
    parent.mkdir(parents=True)
    outside = tmp_path / "outside"
    try:
        (parent / "agents").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    with pytest.raises(ValueError, match="escaped"):
        MasterWorkerTeam(lambda *args: "Done", workspace).run(plan(planned("code")), cfg={})
    assert not outside.exists()


def test_team_rejects_malformed_dependency_container(tmp_path):
    invalid_task = SimpleNamespace(
        id="code", role="coding", provider="gemini", depends_on=None,
        title="Coding code", instructions="Complete the bounded task.",
        acceptance_criteria=("The result meets the requirement.",), files=("src/example.py",),
    )
    invalid = MasterPlan("Goal", "gemini", (invalid_task,), (("code",),))
    with pytest.raises(ValueError, match="invalid dependencies"):
        MasterWorkerTeam(lambda *args: "Done", tmp_path).run(invalid, cfg={})


def test_team_rejects_case_variant_task_id_collisions(tmp_path):
    first = planned("Task")
    second = planned("task", role="review")
    invalid = MasterPlan("Goal", "gemini", (first, second), (("Task",), ("task",)))
    with pytest.raises(ValueError, match="duplicate task identifiers"):
        MasterWorkerTeam(lambda *args: "Done", tmp_path).run(invalid, cfg={})


def test_team_rejects_incomplete_execution_stages(tmp_path):
    invalid = MasterPlan("Goal", "gemini", (planned("code"),), ())
    with pytest.raises(ValueError, match="no execution stages"):
        MasterWorkerTeam(lambda *args: "Done", tmp_path).run(invalid, cfg={})


def test_team_rejects_dependency_in_same_stage(tmp_path):
    tasks = (planned("first"), planned("second", role="review", deps=("first",)))
    invalid = MasterPlan("Goal", "gemini", tasks, (("first", "second"),))
    with pytest.raises(ValueError, match="dependency outside an earlier stage"):
        MasterWorkerTeam(lambda *args: "Done", tmp_path).run(invalid, cfg={})


def test_team_rejects_plans_over_master_task_limit(tmp_path):
    tasks = tuple(planned(f"task_{index}") for index in range(13))
    stages = tuple((item.id,) for item in tasks)
    invalid = MasterPlan("Goal", "gemini", tasks, stages)
    with pytest.raises(ValueError, match="12-task execution limit"):
        MasterWorkerTeam(lambda *args: "Done", tmp_path).run(invalid, cfg={})



def test_team_rejects_non_string_project_id_before_workspace_creation(tmp_path):
    workspace = tmp_path / "workspaces"
    with pytest.raises(ValueError, match="project identifier"):
        MasterWorkerTeam(lambda *args: "Done", workspace).run(
            plan(planned("code")), cfg={}, project_id=12345678
        )
    assert not workspace.exists()


@pytest.mark.parametrize("context", [None, "x" * 20001])
def test_team_rejects_invalid_project_context_before_workspace_creation(tmp_path, context):
    workspace = tmp_path / "workspaces"
    with pytest.raises(ValueError, match="project context"):
        MasterWorkerTeam(lambda *args: "Done", workspace).run(
            plan(planned("code")), cfg={}, project_context=context
        )
    assert not workspace.exists()

def test_team_rejects_invalid_project_id(tmp_path):
    with pytest.raises(ValueError, match="project identifier"):
        MasterWorkerTeam(lambda *args: "Done", tmp_path).run(plan(planned("code")),
                                                               cfg={}, project_id="../outside")


def test_artifact_save_rolls_back_prior_files_when_a_write_fails(tmp_path, monkeypatch):
    real_write = workers._atomic_write
    calls = 0

    def fail_second_write(path, content):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated disk failure")
        real_write(path, content)

    monkeypatch.setattr(workers, "_atomic_write", fail_second_write)
    output = (
        "```python path=src/first.py\nprint('first')\n```\n"
        "```python path=src/second.py\nprint('second')\n```"
    )
    with pytest.raises(OSError, match="simulated disk failure"):
        workers._save_artifacts(output, tmp_path)
    assert not (tmp_path / "proposals" / "src" / "first.py").exists()


def test_team_rejects_invalid_plan_goal_before_workspace_creation(tmp_path):
    workspace = tmp_path / "workspaces"
    invalid = MasterPlan("", "gemini", (planned("code"),), (("code",),))
    with pytest.raises(ValueError, match="invalid project goal"):
        MasterWorkerTeam(lambda *args: "Done", workspace).run(invalid, cfg={})
    assert not workspace.exists()


@pytest.mark.parametrize("field,value", [("title", ""), ("instructions", ""), ("acceptance_criteria", ()), ("files", None)])
def test_team_rejects_invalid_task_metadata_before_workspace_creation(tmp_path, field, value):
    valid = planned("code")
    task = SimpleNamespace(
        id=valid.id, role=valid.role, provider=valid.provider,
        depends_on=valid.depends_on, title=valid.title,
        instructions=valid.instructions, acceptance_criteria=valid.acceptance_criteria,
        files=valid.files,
    )
    setattr(task, field, value)
    invalid = MasterPlan("Goal", "gemini", (task,), (("code",),))
    workspace = tmp_path / "workspaces"
    with pytest.raises(ValueError, match="invalid"):
        MasterWorkerTeam(lambda *args: "Done", workspace).run(invalid, cfg={})
    assert not workspace.exists()


def test_team_rejects_unsafe_task_file_references_before_workspace_creation(tmp_path):
    valid = planned("code")
    task = SimpleNamespace(
        id=valid.id, role=valid.role, provider=valid.provider,
        depends_on=valid.depends_on, title=valid.title,
        instructions=valid.instructions, acceptance_criteria=valid.acceptance_criteria,
        files=("src/../outside.py",),
    )
    workspace = tmp_path / "workspaces"
    invalid = MasterPlan("Goal", "gemini", (task,), (("code",),))
    with pytest.raises(ValueError, match="unsafe file path"):
        MasterWorkerTeam(lambda *args: "Done", workspace).run(invalid, cfg={})
    assert not workspace.exists()


@pytest.mark.parametrize("field,value", [("title", ""), ("instructions", ""), ("acceptance_criteria", ()), ("files", None)])
def test_worker_rejects_invalid_task_metadata_before_provider_call(tmp_path, field, value):
    valid = planned("direct")
    task = SimpleNamespace(
        id=valid.id, role=valid.role, provider=valid.provider,
        title=valid.title, instructions=valid.instructions,
        acceptance_criteria=valid.acceptance_criteria, files=valid.files,
    )
    setattr(task, field, value)
    agent = WorkerAgent("coding", lambda *args: pytest.fail("invalid task must not call provider"))
    with pytest.raises(ValueError, match="invalid"):
        agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
                  prior_results=(), workspace=tmp_path)


def test_team_caps_concurrent_workers_per_provider(tmp_path, monkeypatch):
    import time
    from threading import Lock

    monkeypatch.setattr(workers, "MAX_PARALLEL_PER_PROVIDER", 1)
    lock = Lock()
    active = 0
    peak = 0

    def ask(provider, *args):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        time.sleep(0.03)
        with lock:
            active -= 1
        return "Completed"

    tasks = tuple(planned(f"code_{index}", provider="gemini") for index in range(3))
    plan = MasterPlan("Build a feature", "gemini", tasks, (tuple(task.id for task in tasks),))
    result = MasterWorkerTeam(ask, tmp_path).run(plan, cfg={}, max_parallel=3)
    assert result["completed"] == 3
    assert peak == 1


@pytest.mark.parametrize("path", ["src/file:stream.py", "src/bad<name>.py", "src/trailing. ", "src/NUL.txt", "src/COM¹.log", "src/LPT².txt", ".aws/credentials", ".ssh/authorized_keys", ".npmrc"])
def test_worker_rejects_windows_invalid_file_references(tmp_path, path):
    task = planned("research_task", role="research")
    task = SimpleNamespace(
        id=task.id, role=task.role, provider=task.provider, title=task.title,
        instructions=task.instructions, acceptance_criteria=task.acceptance_criteria,
        files=(path,),
    )
    agent = WorkerAgent("research", lambda *args: pytest.fail("unsafe paths must fail before provider call"))
    with pytest.raises(ValueError, match="file references are invalid or unsafe"):
        agent.run(task, goal="Goal", provider="gemini", cfg={}, project_context="",
                  prior_results=(), workspace=tmp_path)


def test_artifact_limit_uses_utf8_bytes_not_character_count(tmp_path):
    fence = chr(96) * 3
    output = fence + "python path=src/emoji.py\n" + ("😀" * 250_001) + "\n" + fence
    with pytest.raises(ValueError, match="UTF-8 byte limit"):
        workers._save_artifacts(output, tmp_path)
    assert not (tmp_path / "proposals" / "src" / "emoji.py").exists()


def test_artifact_total_limit_uses_utf8_bytes(tmp_path):
    fence = chr(96) * 3
    body = "😀" * 250_000
    output = "\n".join(
        fence + f"python path=src/file_{index}.py\n" + body + "\n" + fence
        for index in range(6)
    )
    with pytest.raises(ValueError, match="total UTF-8 byte limit"):
        workers._save_artifacts(output, tmp_path)
    assert not (tmp_path / "proposals" / "src").exists()


def test_artifact_rejects_unpaired_surrogate_before_writing(tmp_path):
    fence = chr(96) * 3
    output = fence + "python path=src/bad.py\n" + chr(0xD800) + "\n" + fence
    with pytest.raises(ValueError, match="cannot be encoded as UTF-8"):
        workers._save_artifacts(output, tmp_path)
    assert not (tmp_path / "proposals" / "src" / "bad.py").exists()
