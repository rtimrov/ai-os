"""Create and check a Markdown vault. No messenger or agent SDK is involved."""

from __future__ import annotations

import re
from importlib.resources import files
from pathlib import Path

from workos.checks import duplicate_event_problems, follow_up_problems, frontmatter_problems

VAULT_DIRECTORIES = (
    "00_Inbox",
    "01_Daily",
    "02_Clients",
    "03_Projects",
    "04_Domains",
    "05_Prompts",
    "06_Templates",
    "07_Decisions",
    "08_Research",
    "09_Assets",
    "10_Dashboards",
    "99_Archive",
)

REQUIRED_FRONTMATTER = ("type", "status", "date", "tags")
_LINK_RE = re.compile(r"\[\[([^\]|#]+)")


class VaultError(ValueError):
    """The vault could not be created or does not match the knowledge model."""


def packaged_templates() -> list[tuple[str, str]]:
    root = files("workos.templates")
    loaded = [
        (item.name, item.read_text(encoding="utf-8"))
        for item in root.iterdir()
        if item.name.endswith(".md")
    ]
    if not loaded:
        raise VaultError("package templates are missing")
    return sorted(loaded)


def _dashboard(day: str) -> str:
    return (
        "---\n"
        "type: dashboard\n"
        "status: active\n"
        "client:\n"
        "project:\n"
        "domain:\n"
        f"date: {day}\n"
        f"updated: {day}\n"
        "tags: [dashboard]\n"
        "---\n\n"
        "# Work Dashboard\n\n"
        "## Active projects\n\n"
        "## Open follow-ups\n\n"
        "## Recent decisions\n"
    )


def init_vault(root: Path, template_dir: Path | None = None, *, today: str) -> None:
    vault = Path(root)
    if template_dir is None:
        template_files = packaged_templates()
    else:
        templates = Path(template_dir)
        if not templates.is_dir():
            raise VaultError(f"template directory is missing: {templates}")
        template_files = [
            (path.name, path.read_text(encoding="utf-8"))
            for path in sorted(templates.glob("*.md"))
        ]
        if not template_files:
            raise VaultError(f"template directory has no Markdown files: {templates}")

    vault.mkdir(parents=True, exist_ok=True)
    if any(vault.iterdir()):
        raise VaultError("vault directory is not empty")
    for name in VAULT_DIRECTORIES:
        target = vault / name
        if target.exists():
            raise VaultError(f"refusing to overwrite {name}")
        target.mkdir()
        (target / ".gitkeep").write_text("", encoding="utf-8")

    for name, text in template_files:
        (vault / "06_Templates" / name).write_text(text, encoding="utf-8")
    (vault / ".gitignore").write_text("00_Inbox/.capture.lock\n", encoding="utf-8")
    (vault / "10_Dashboards" / "Work Dashboard.md").write_text(
        _dashboard(today),
        encoding="utf-8",
    )


def _frontmatter(text: str, path: Path) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise VaultError(f"{path}: missing frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise VaultError(f"{path}: frontmatter is not closed")
    keys: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        if line[:1].isspace():
            raise VaultError(f"{path}: frontmatter is not flat YAML")
        if ":" not in line:
            raise VaultError(f"{path}: frontmatter line is not key: value")
        key, value = line.split(":", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", key):
            raise VaultError(f"{path}: invalid frontmatter key {key or '(empty)'}")
        if key in keys:
            raise VaultError(f"{path}: duplicate frontmatter key {key}")
        keys[key] = value.strip()
    return keys


def validate_vault(root: Path) -> list[str]:
    vault = Path(root)
    problems: list[str] = []
    if not vault.is_dir():
        return [f"vault is not a directory: {vault}"]

    for name in VAULT_DIRECTORIES:
        if not (vault / name).is_dir():
            problems.append(f"missing directory: {name}")

    notes = [path for path in vault.rglob("*.md") if path.is_file()]
    stems = {path.stem for path in notes}
    for path in notes:
        relative = path.relative_to(vault).as_posix()
        try:
            keys = _frontmatter(path.read_text(encoding="utf-8"), path)
        except VaultError as exc:
            problems.append(str(exc))
            continue
        for key in REQUIRED_FRONTMATTER:
            if key not in keys:
                problems.append(f"{relative}: missing frontmatter key {key}")
        problems.extend(frontmatter_problems(relative, keys))
        text = path.read_text(encoding="utf-8")
        for link in _LINK_RE.findall(text):
            target = link.strip()
            if target not in stems:
                problems.append(f"{relative}: unresolved link [[{target}]]")
    problems.extend(duplicate_event_problems(vault))
    problems.extend(follow_up_problems(vault))
    return problems
