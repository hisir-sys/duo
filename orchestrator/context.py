"""Read-only, bounded project context collection for the Master Orchestrator."""
import os
import re
import stat
from pathlib import Path

MAX_FILES = 120
MAX_DEPTH = 12
MAX_DIRECTORIES = 2000
MAX_TOTAL_CHARS = 16000
MAX_FILE_CHARS = 3000
SENSITIVE_DIRS = {
    ".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker",
    ".terraform", ".vercel", ".supabase", ".npm", ".pulumi",
}
IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "dist", "build", "target", ".idea", ".vscode",
    ".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker",
    ".terraform", ".vercel", ".supabase", ".npm",
    ".pulumi",
}
SENSITIVE_NAMES = {
    ".env", ".envrc", ".env.local", ".env.production", ".netrc", ".npmrc", ".pypirc",
    ".dockercfg", ".git-credentials", "secrets.json", "credentials",
    "credentials.json", "credentials.db", "key.json", "keys.json",
    "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "authorized_keys",
    "token", "token.json", "auth.json", "service-account.json",
    "secrets.yaml", "secrets.yml", "credentials.yaml", "credentials.yml",
    "application_default_credentials.json", "service-account-key.json",
}
SECRET_ASSIGNMENT_RE = re.compile(
    r'''(?i)(\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|password|secret|auth[_-]?token|token|credential|private[_-]?key|secret[_-]?key)\b\s*[:=]\s*)(["'])([^"'\r\n]*)\2'''
)
BEARER_TOKEN_RE = re.compile(r'(?i)(\bBearer\s+)[A-Za-z0-9._~+/=-]{12,}')
AUTH_SCHEME_TOKEN_RE = re.compile(r'(?i)(\bAuthorization\s*:\s*(?:Token|OAuth)\s+)[A-Za-z0-9._~+/=-]{12,}')
SECRET_ASSIGNMENT_BARE_RE = re.compile(
    r'(?im)(\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|password|secret|auth[_-]?token|token|credential|private[_-]?key|secret[_-]?key)\b\s*[:=]\s*)(?![\"\'])([A-Za-z0-9_+/=-]{12,})(?![A-Za-z0-9_./-])(?!\s*\()'
)
BASIC_TOKEN_RE = re.compile(r'(?i)(\bBasic\s+)[A-Za-z0-9+/=]{16,}')
URL_CREDENTIAL_RE = re.compile(
    r'(?i)((?:https?|ftp|ssh|postgres(?:ql)?|mongodb(?:\+srv)?|redis)://[^:/\s@]+:)[^@\s/]+(@)'
)
JWT_RE = re.compile(r'\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b')
COMMON_TOKEN_RE = re.compile(
    r'\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|'
    r'github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{20,}|'
    r'sk_(?:live|test)_[A-Za-z0-9]{16,}|rk_(?:live|test)_[A-Za-z0-9]{16,}|' +
    r'npm_[A-Za-z0-9]{30,}|AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|' +
    r'xox[baprs]-[A-Za-z0-9-]{10,})\b'
)
PRIVATE_KEY_BLOCK_RE = re.compile(
    r'-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----',
    re.DOTALL,
)


def redact_sensitive_text(value: str) -> str:
    """Redact common credential literals before project excerpts reach an AI provider."""
    value = PRIVATE_KEY_BLOCK_RE.sub("[REDACTED PRIVATE KEY]", value)
    value = SECRET_ASSIGNMENT_RE.sub(r'\1[REDACTED]', value)
    value = SECRET_ASSIGNMENT_BARE_RE.sub(r'\1[REDACTED]', value)
    value = BEARER_TOKEN_RE.sub(r'\1[REDACTED]', value)
    value = AUTH_SCHEME_TOKEN_RE.sub(r'\1[REDACTED]', value)
    value = URL_CREDENTIAL_RE.sub(r'\1[REDACTED]\2', value)
    value = BASIC_TOKEN_RE.sub(r'\1[REDACTED]', value)
    value = JWT_RE.sub("[REDACTED JWT]", value)
    return COMMON_TOKEN_RE.sub("[REDACTED TOKEN]", value)


PRIVATE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".p8", ".jks", ".keystore", ".kdbx", ".gpg", ".asc"}

TEXT_SUFFIXES = {
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".json", ".toml",
    ".yaml", ".yml", ".md", ".rst", ".txt", ".ini", ".cfg", ".css",
    ".html", ".xml", ".sql", ".sh", ".bat", ".ps1", ".cs", ".cpp",
    ".h", ".java", ".go", ".rs", ".swift", ".kt", ".dart",
}


def inspect_project(root) -> str:
    """Return a bounded file tree and selected text files; never execute or modify files."""
    base = Path(root).expanduser().resolve(strict=True)
    if not base.is_dir():
        raise ValueError("The selected project path must be a directory.")

    lines = [f"Project root: {base.name}", "File inventory:"]
    selected = []
    count = 0
    total_chars = 0
    visited_directories = 0
    traversal_truncated = False
    ignored = {item.casefold() for item in IGNORED_DIRS}

    for current, dirs, files in os.walk(base, followlinks=False):
        visited_directories += 1
        if visited_directories > MAX_DIRECTORIES:
            traversal_truncated = True
            break
        current_path = Path(current)
        depth = len(current_path.relative_to(base).parts)
        traversable_dirs = sorted(
            name for name in dirs
            if name.casefold() not in ignored
            and not (current_path / name).is_symlink()
        )
        if depth >= MAX_DEPTH:
            traversal_truncated = traversal_truncated or bool(traversable_dirs)
            dirs[:] = []
        else:
            dirs[:] = traversable_dirs
        for filename in sorted(files):
            path = current_path / filename
            if (path.is_symlink() or filename.casefold() in SENSITIVE_NAMES
                    or filename.casefold().startswith("firebase-adminsdk-")):
                continue
            lowered_name = filename.casefold()
            if (lowered_name.startswith(".env.")
                    or lowered_name.endswith(".tfstate")
                    or lowered_name.endswith(".tfstate.backup")
                    or (lowered_name.startswith("pulumi.") and lowered_name.endswith(".yaml"))
                    or path.suffix.casefold() in PRIVATE_SUFFIXES):
                continue
            try:
                relative = path.relative_to(base).as_posix()
                file_stat = path.stat(follow_symlinks=False)
                size = file_stat.st_size
            except (OSError, ValueError):
                continue
            # Only ordinary, single-link files are safe to inventory. In particular,
            # opening a FIFO can otherwise block the entire context scan indefinitely.
            if not stat.S_ISREG(file_stat.st_mode) or file_stat.st_nlink > 1:
                continue
            if size > 2_000_000:
                continue
            lines.append(f"- {relative} ({size} bytes)")
            count += 1
            if path.suffix.lower() not in TEXT_SUFFIXES or total_chars >= MAX_TOTAL_CHARS:
                continue
            try:
                # O_NOFOLLOW closes the symlink-swap window between the lstat above
                # and opening the file. O_NONBLOCK prevents special-file hangs on
                # platforms that expose it; fstat below still requires a regular file.
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
                descriptor = os.open(path, flags)
                with os.fdopen(descriptor, "r", encoding="utf-8") as handle:
                    opened_stat = os.fstat(handle.fileno())
                    if not stat.S_ISREG(opened_stat.st_mode) or opened_stat.st_nlink > 1:
                        continue
                    text = redact_sensitive_text(handle.read(MAX_FILE_CHARS + 1))
            except (OSError, UnicodeError):
                continue
            remaining = MAX_TOTAL_CHARS - total_chars
            snippet_limit = min(MAX_FILE_CHARS, remaining)
            snippet = text[:snippet_limit]
            if not snippet:
                continue
            truncated = len(text) > len(snippet) or size > len(text)
            suffix = "\n[excerpt truncated]" if truncated and len(snippet) + 20 <= remaining else ""
            selected.append(f"\n--- {relative} ---\n{snippet}{suffix}")
            total_chars += len(snippet)
            if count >= MAX_FILES or total_chars >= MAX_TOTAL_CHARS:
                traversal_truncated = True
                break
        if count >= MAX_FILES or total_chars >= MAX_TOTAL_CHARS:
            traversal_truncated = True
            break

    if count == 0:
        lines.append("(No readable project files found.)")
    lines.append(f"\nIncluded text excerpts: {len(selected)}")
    if traversal_truncated:
        lines.append("[Project context truncated by safety limits; inventory is incomplete.]")
    result = "\n".join(lines) + "".join(selected)
    if len(result) > 20000:
        result = result[:19900].rstrip() + (
            "\n[Project context truncated by the 20,000-character response limit; inventory is incomplete.]"
        )
    return result
