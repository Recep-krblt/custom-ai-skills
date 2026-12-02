"""Shared test utilities for custom-ai-skills helper scripts."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SCRIPT_MAP = {
    "validate_skills": (
        "verimlilik-ve-otomasyon/skill-and-mcp-tools/scripts/validate_skills.py",
        "skill-and-mcp-tools/scripts/validate_skills.py",
    ),
    "generate_repo_map": (
        "verimlilik-ve-otomasyon/token-and-context-ops/scripts/generate_repo_map.py",
        "token-and-context-ops/scripts/generate_repo_map.py",
    ),
    "sdd_helper": (
        "kalite-guvenlik-ve-mimari/workflow-planning-execution/scripts/sdd_helper.py",
        "workflow-planning-execution/scripts/sdd_helper.py",
    ),
    "audit_repo_layout": (
        "kalite-guvenlik-ve-mimari/workflow-planning-execution/scripts/audit_repo_layout.py",
        "workflow-planning-execution/scripts/audit_repo_layout.py",
    ),
    "audit_hardcoded": (
        "yazilim-gelistirme/web-frontend-suite/scripts/audit_hardcoded.py",
        "web-frontend-suite/scripts/audit_hardcoded.py",
    ),
    "run_with_timeout": (
        "kalite-guvenlik-ve-mimari/quality-testing-review/scripts/run_with_timeout.py",
        "quality-testing-review/scripts/run_with_timeout.py",
    ),
}


def script_path(name: str) -> Path:
    repo_rel, flat_rel = SCRIPT_MAP[name]
    override = os.environ.get("SKILLS_ROOT")
    if override:
        cand = Path(override) / flat_rel
        if cand.is_file():
            return cand.resolve()
    return (REPO_ROOT / repo_rel).resolve()


def run_py(script_key: str, *args: str, cwd: Path | None = None, timeout: float = 20.0) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, str(script_path(script_key)), *args],
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )


def init_git_repo(repo_dir: Path, files: dict[str, str] | None = None) -> None:
    subprocess.run(["git", "init", "-q"], cwd=str(repo_dir), check=True)
    if files:
        for rel, content in files.items():
            p = repo_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=str(repo_dir), check=True)
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-q", "-m", "init"],
            cwd=str(repo_dir),
            check=True,
        )
