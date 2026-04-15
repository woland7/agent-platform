from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
SRC_APP_DIR = BACKEND_DIR / "src" / "app"


def test_backend_uses_src_layout() -> None:
    assert SRC_APP_DIR.is_dir(), "ADR-0005 requires importable backend code under backend/src/app."
    assert not (BACKEND_DIR / "app").exists(), "Legacy backend/app path should not exist after src-layout migration."


def test_backend_uses_uv_project_files() -> None:
    assert (BACKEND_DIR / "pyproject.toml").is_file(), "ADR-0002/0003 require pyproject.toml."
    assert (BACKEND_DIR / "uv.lock").is_file(), "ADR-0002 requires uv.lock for the Python project."
    assert not (BACKEND_DIR / "requirements.txt").exists(), "requirements.txt should not be the canonical dependency entrypoint."
    assert not (BACKEND_DIR / "setup.py").exists(), "Legacy setup.py should not be used."
    assert not (BACKEND_DIR / "setup.cfg").exists(), "Legacy setup.cfg should not be used."


def test_shared_runtime_assets_use_active_app_names_only() -> None:
    assert not (REPO_ROOT / "shared" / "crewai" / "telegram").exists(), (
        "Use shared/crewai/telegram_deals instead of stale telegram assets."
    )
    assert not (REPO_ROOT / "shared" / "prompts" / "telegram").exists(), (
        "Use shared/prompts/telegram_deals instead of stale telegram assets."
    )
