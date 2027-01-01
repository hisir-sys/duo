import os
from pathlib import Path

import pytest

import orchestrator.context as context_module
from orchestrator.context import inspect_project


def test_inspect_project_collects_tree_and_text_without_modifying(tmp_path):
    (tmp_path / "src").mkdir()
    source = tmp_path / "src" / "app.py"
    source.write_text("print('hello')\n", encoding="utf-8")
    before = source.read_bytes()
    context = inspect_project(tmp_path)
    assert "src/app.py" in context
    assert "print('hello')" in context
    assert source.read_bytes() == before


def test_inspect_project_excludes_credentials_and_generated_folders(tmp_path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "package.json").write_text("{}", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=do-not-send", encoding="utf-8")
    (tmp_path / "credentials.json").write_text("secret", encoding="utf-8")
    (tmp_path / "safe.py").write_text("print('safe')", encoding="utf-8")
    context = inspect_project(tmp_path)
    assert "safe.py" in context
    assert "node_modules" not in context
    assert "do-not-send" not in context
    assert "secret" not in context


def test_inspect_project_ignores_case_variant_generated_directories(tmp_path):
    generated = tmp_path / "NODE_MODULES"
    generated.mkdir()
    (generated / "secret-package.py").write_text("must not be included", encoding="utf-8")
    (tmp_path / "safe.py").write_text("safe", encoding="utf-8")
    context = inspect_project(tmp_path)
    assert "safe.py" in context
    assert "NODE_MODULES" not in context
    assert "must not be included" not in context


def test_inspect_project_excludes_uppercase_private_key_files(tmp_path):
    (tmp_path / "server.PEM").write_text("PRIVATE KEY", encoding="utf-8")
    (tmp_path / "backup.KEY").write_text("PRIVATE KEY", encoding="utf-8")
    for name in ["store.p12", "signing.p8", "release.jks", "vault.keystore", "archive.kdbx", "backup.gpg", "identity.asc"]:
        (tmp_path / name).write_text("PRIVATE MATERIAL", encoding="utf-8")
    (tmp_path / "safe.py").write_text("print('safe')", encoding="utf-8")
    context = inspect_project(tmp_path)
    assert "safe.py" in context
    for name in ["server.PEM", "backup.KEY", "store.p12", "signing.p8", "release.jks", "vault.keystore", "archive.kdbx", "backup.gpg", "identity.asc"]:
        assert name not in context
    assert "PRIVATE KEY" not in context
    assert "PRIVATE MATERIAL" not in context


def test_inspect_project_ignores_symlinked_files(tmp_path):
    outside = tmp_path.parent / "outside-context.py"
    outside.write_text("external content", encoding="utf-8")
    try:
        (tmp_path / "linked.py").symlink_to(outside)
    except OSError:
        pytest.skip("File symlinks are unavailable on this platform.")
    (tmp_path / "safe.py").write_text("local content", encoding="utf-8")
    context = inspect_project(tmp_path)
    assert "safe.py" in context
    assert "linked.py" not in context
    assert "external content" not in context




def test_inspect_project_skips_fifo_without_blocking(tmp_path):
    if not hasattr(os, "mkfifo"):
        pytest.skip("Named pipes are unavailable on this platform.")
    fifo = tmp_path / "stream.py"
    try:
        os.mkfifo(fifo)
    except OSError:
        pytest.skip("Named pipes cannot be created in this environment.")
    (tmp_path / "safe.py").write_text("local source", encoding="utf-8")

    context = inspect_project(tmp_path)

    assert "safe.py" in context
    assert "stream.py" not in context
    assert "local source" in context

def test_inspect_project_rejects_non_directory(tmp_path):
    file_path = tmp_path / "file.txt"
    file_path.write_text("text", encoding="utf-8")
    with pytest.raises(ValueError, match="directory"):
        inspect_project(file_path)


def test_inspect_project_limits_each_file_excerpt(tmp_path):
    (tmp_path / "large.py").write_text("A" * 100_000, encoding="utf-8")
    context = inspect_project(tmp_path)
    excerpt = context.split("--- large.py ---", 1)[1]
    assert len(excerpt.strip()) <= 3025  # 3,000 excerpt chars plus truncation marker


def test_inspect_project_marks_truncated_file_excerpts(tmp_path):
    (tmp_path / "long.py").write_text("x" * 5000, encoding="utf-8")
    context = inspect_project(tmp_path)
    assert "[excerpt truncated]" in context


def test_inspect_project_orders_file_inventory_deterministically(tmp_path):
    (tmp_path / "zeta.py").write_text("z", encoding="utf-8")
    (tmp_path / "alpha.py").write_text("a", encoding="utf-8")
    context = inspect_project(tmp_path)
    assert context.index("alpha.py") < context.index("zeta.py")


def test_inspect_project_bounds_context_size(tmp_path):
    for index in range(130):
        (tmp_path / f"file_{index:03}.py").write_text("x" * 1000, encoding="utf-8")
    context = inspect_project(tmp_path)
    assert len(context) < 25000
    assert context.count("\n- ") <= 120


def test_inspect_project_excludes_common_credential_directories(tmp_path):
    for dirname in [".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker", ".terraform", ".vercel", ".supabase", ".npm", ".pulumi"]:
        folder = tmp_path / dirname
        folder.mkdir()
        (folder / "config.json").write_text("credential-value", encoding="utf-8")
    (tmp_path / "src.py").write_text("safe source", encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "src.py" in context
    assert "credential-value" not in context
    for dirname in [".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker", ".terraform", ".vercel", ".supabase", ".npm"]:
        assert dirname not in context


def test_inspect_project_does_not_traverse_symlinked_directories(tmp_path):
    outside = tmp_path.parent / "outside-project-context"
    outside.mkdir(exist_ok=True)
    (outside / "secret.py").write_text("external-secret", encoding="utf-8")
    link = tmp_path / "linked-folder"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable on this platform.")
    (tmp_path / "local.py").write_text("local-source", encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "local.py" in context
    assert "linked-folder" not in context
    assert "external-secret" not in context


def test_inspect_project_bounds_directory_depth(tmp_path, monkeypatch):
    monkeypatch.setattr(context_module, "MAX_DEPTH", 2)
    deep = tmp_path / "level-one" / "level-two" / "level-three"
    deep.mkdir(parents=True)
    (tmp_path / "level-one" / "at-limit.py").write_text("included", encoding="utf-8")
    (deep / "too-deep.py").write_text("excluded", encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "at-limit.py" in context
    assert "too-deep.py" not in context
    assert "excluded" not in context
    assert "inventory is incomplete" in context


def test_inspect_project_bounds_number_of_visited_directories(tmp_path, monkeypatch):
    monkeypatch.setattr(context_module, "MAX_DIRECTORIES", 2)
    for dirname in ["a", "b", "c"]:
        folder = tmp_path / dirname
        folder.mkdir()
        (folder / f"{dirname}.py").write_text(dirname, encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "a.py" in context
    assert "b.py" not in context
    assert "c.py" not in context
    assert "inventory is incomplete" in context


def test_inspect_project_keeps_truncation_notice_at_response_limit(tmp_path):
    for index in range(120):
        name = f"{index:03d}-" + "x" * 200 + ".py"
        (tmp_path / name).write_text("", encoding="utf-8")

    context = inspect_project(tmp_path)
    assert len(context) <= 20000
    assert "20,000-character response limit" in context
    assert "inventory is incomplete" in context


def test_inspect_project_excludes_common_secret_files(tmp_path):
    private_names = [".envrc", ".npmrc", ".pypirc", ".netrc", ".git-credentials", "token", "token.json", "auth.json", "service-account.json", "secrets.yaml", "credentials", "credentials.db", "credentials.yml", "authorized_keys", "id_ecdsa"]
    for name in private_names:
        (tmp_path / name).write_text("secret-value", encoding="utf-8")
    (tmp_path / "firebase-adminsdk-test.json").write_text("firebase-secret", encoding="utf-8")
    (tmp_path / "safe.py").write_text("safe source", encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "safe.py" in context
    assert "secret-value" not in context
    assert "firebase-secret" not in context
    for name in private_names:
        assert name not in context
    assert "firebase-adminsdk-test.json" not in context


def test_project_context_redacts_embedded_credential_literals():
    source = """api_key = 'sk-1234567890abcdefghijklmnop'\nAuthorization: Bearer abcdefghijklmnopqrstuvwxyz123456\npassword = "local-secret-value"\ntoken = "token-value-long-enough"\nACCESS_TOKEN=bare-token-value-12345\nAuthorization: Basic abcdefghijklmnop1234\neyJabcdefghijk.abcdefghijk.abcdefghijk\ngithub_pat_abcdefghijklmnopqrstuvwxyz1234567890\n""" + "sk_" + "live_" + "abcdefghijklmnop1234567890" + "\n" + "rk_" + "test_" + "abcdefghijklmnop1234567890" + "\n" + "npm_" + "abcdefghijklmnopqrstuvwxyz123456789012" + "\n" + "AIza" + "12345678901234567890123456789012345" + """\nglpat-abcdefghijklmnopqrstuvwxyz123456\n-----BEGIN RSA PRIVATE KEY-----\nprivate-material\n-----END RSA PRIVATE KEY-----\n"""
    redacted = context_module.redact_sensitive_text(source)
    for secret in ("sk_" + "live_" + "abcdefghijklmnop1234567890", "rk_" + "test_" + "abcdefghijklmnop1234567890", "npm_" + "abcdefghijklmnopqrstuvwxyz123456789012", "AIza" + "12345678901234567890123456789012345", "glpat-abcdefghijklmnopqrstuvwxyz123456", "sk-1234567890abcdefghijklmnop", "abcdefghijklmnopqrstuvwxyz123456", "local-secret-value", "token-value-long-enough", "bare-token-value-12345", "abcdefghijklmnop1234", "eyJabcdefghijk.abcdefghijk.abcdefghijk", "github_pat_abcdefghijklmnopqrstuvwxyz1234567890", "private-material"):
        assert secret not in redacted
    assert "api_key = [REDACTED]" in redacted
    assert "Authorization: Bearer [REDACTED]" in redacted


def test_project_context_redacts_token_and_oauth_authorization_schemes():
    token = "opaque-" + "token-value-123456"
    source = "Authorization: Token " + token + "\nAuthorization: OAuth " + token
    redacted = context_module.redact_sensitive_text(source)
    assert token not in redacted
    assert redacted.count("[REDACTED]") == 2


def test_project_context_redacts_credentials_embedded_in_urls():
    source = "registry = https://build:" + "url-secret-value" + "@packages.example.test/simple"
    redacted = context_module.redact_sensitive_text(source)
    assert "url-secret-value" not in redacted
    assert "https://build:[REDACTED]@packages.example.test/simple" in redacted


def test_project_context_redacts_database_connection_url_credentials():
    source = "DATABASE_URL=postgresql://app:" + "db-password" + "@db.example.test:5432/app"
    redacted = context_module.redact_sensitive_text(source)
    assert "db-password" not in redacted
    assert "postgresql://app:[REDACTED]@db.example.test:5432/app" in redacted


def test_project_context_redacts_mongodb_srv_credentials():
    source = "MONGO_URL=mongodb+srv://service:" + "mongo-password" + "@cluster.example.test/db"
    redacted = context_module.redact_sensitive_text(source)
    assert "mongo-password" not in redacted
    assert "mongodb+srv://service:[REDACTED]@cluster.example.test/db" in redacted


def test_project_context_redacts_ssh_url_credentials():
    source = "REMOTE=ssh://deploy:" + "ssh-password" + "@host.example.test/repo"
    redacted = context_module.redact_sensitive_text(source)
    assert "ssh-password" not in redacted
    assert "ssh://deploy:[REDACTED]@host.example.test/repo" in redacted


def test_project_context_preserves_nonsecret_environment_lookups():
    source = 'api_key = os.environ.get("API_KEY")\npassword = load_password()\n'
    assert context_module.redact_sensitive_text(source) == source


def test_inspect_project_redacts_credentials_before_including_source(tmp_path):
    secret = "sk-1234567890abcdefghijklmnop"
    (tmp_path / "settings.py").write_text(f'API_KEY = "{secret}"\nprint("safe")', encoding="utf-8")
    context = inspect_project(tmp_path)
    assert secret not in context
    assert "API_KEY = [REDACTED]" in context
    assert 'print("safe")' in context


def test_inspect_project_excludes_hard_linked_files(tmp_path):
    outside = tmp_path.parent / "outside-hardlink-context.txt"
    outside.write_text("external credential material", encoding="utf-8")
    linked = tmp_path / "ordinary-notes.txt"
    try:
        linked.hardlink_to(outside)
    except OSError:
        pytest.skip("Hard links are unavailable on this platform.")
    (tmp_path / "safe.py").write_text("local source", encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "safe.py" in context
    assert "ordinary-notes.txt" not in context
    assert "external credential material" not in context


def test_inspect_project_excludes_infrastructure_state_files(tmp_path):
    private_files = ["terraform.tfstate", "prod.tfstate", "terraform.tfstate.backup", "Pulumi.production.yaml"]
    for name in private_files:
        (tmp_path / name).write_text("infrastructure-secret-value", encoding="utf-8")
    (tmp_path / "main.tf").write_text('resource "example" "safe" {}', encoding="utf-8")

    context = inspect_project(tmp_path)
    assert "main.tf" in context
    for name in private_files:
        assert name not in context
    assert "infrastructure-secret-value" not in context
