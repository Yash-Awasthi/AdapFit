"""The API starts without the repository root being injected into sys.path.

`app/main.py` used to append the repo root so `src.*` imports resolved. That made
the app depend on the working tree's shape: an installed package, a container, or
a test runner with a different cwd broke in ways nobody saw locally. `src/` is now
an installed path dependency (`adapfit-src` in backend/pyproject.toml), so the
import has to work from a directory that is not the repo root (plan m3.2.1).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def _run(code: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=120,
        env={"PATH": "", "PYTHONPATH": "", "PYTHONIOENCODING": "utf-8", "SYSTEMROOT": "C:\\Windows"},
    )


def test_src_imports_from_a_foreign_working_directory(tmp_path: Path) -> None:
    result = _run("import src.rppg; print('ok')", tmp_path)
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout


def test_the_app_starts_without_the_repo_root_on_sys_path(tmp_path: Path) -> None:
    # cwd is the backend directory (as in production) but the repo root is not on
    # sys.path and PYTHONPATH is empty; the only route to `src` is the install.
    code = (
        "import sys;"
        "assert str(sys.path[0] or '').endswith('backend') or sys.path[0] == '', sys.path[:3];"
        "from app.main import app;"
        "print(len(app.routes))"
    )
    result = _run(code, BACKEND)
    assert result.returncode == 0, result.stderr
    assert int(result.stdout.strip().splitlines()[-1]) > 100


def test_main_has_no_sys_path_mutation() -> None:
    source = (BACKEND / "app" / "main.py").read_text(encoding="utf-8")
    assert "sys.path.insert" not in source
    assert "sys.path.append" not in source
