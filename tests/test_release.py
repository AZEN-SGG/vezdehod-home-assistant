"""Tests for deterministic release packaging."""

from __future__ import annotations

import hashlib
import runpy
import zipfile
from pathlib import Path

ROOT = Path(__file__).parents[1]
RELEASE = ROOT / "dist" / "release"


def test_release_archive_is_safe_and_deterministic() -> None:
    runpy.run_path(
        str(ROOT / "scripts" / "build_release.py"),
        run_name="__main__",
    )
    archive = RELEASE / "vezdehod.zip"
    first_digest = hashlib.sha256(archive.read_bytes()).hexdigest()

    runpy.run_path(
        str(ROOT / "scripts" / "build_release.py"),
        run_name="__main__",
    )
    second_digest = hashlib.sha256(archive.read_bytes()).hexdigest()

    assert first_digest == second_digest
    with zipfile.ZipFile(archive) as release:
        names = set(release.namelist())
        assert "manifest.json" in names
        assert "config_flow.py" in names
        assert "brand/icon.png" in names
        assert "brand/logo.png" in names
        assert "translations/ru.json" in names
        assert all(
            not name.startswith("/") and ".." not in Path(name).parts for name in names
        )
