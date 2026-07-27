"""Verify installation in a clean Home Assistant custom-components tree."""

from __future__ import annotations

import argparse
import importlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "dist" / "release" / "vezdehod.zip"
DOMAIN = "vezdehod"
REQUIRED_FILES = {
    "__init__.py",
    "api.py",
    "button.py",
    "brand/icon.png",
    "brand/logo.png",
    "camera.py",
    "config_flow.py",
    "coordinator.py",
    "diagnostics.py",
    "manifest.json",
    "strings.json",
    "translations/en.json",
    "translations/ru.json",
}


def main() -> None:
    """Extract and validate the release archive."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--structure-only",
        action="store_true",
        help="Do not import Home Assistant modules",
    )
    args = parser.parse_args()

    if not ARCHIVE.is_file():
        raise SystemExit("release archive does not exist")

    with tempfile.TemporaryDirectory() as directory:
        config = Path(directory)
        component = config / "custom_components" / DOMAIN
        component.mkdir(parents=True)
        with zipfile.ZipFile(ARCHIVE) as release:
            names = set(release.namelist())
            missing = REQUIRED_FILES - names
            if missing:
                raise SystemExit(f"release is missing: {sorted(missing)}")
            if any(name.startswith("/") or ".." in Path(name).parts for name in names):
                raise SystemExit("release contains an unsafe path")
            release.extractall(component)

        manifest = json.loads((component / "manifest.json").read_text(encoding="utf-8"))
        if manifest["domain"] != DOMAIN or not manifest.get("version"):
            raise SystemExit("installed manifest is invalid")

        if not args.structure_only:
            sys.path.insert(0, str(config))
            importlib.import_module(f"custom_components.{DOMAIN}")
            importlib.import_module(f"custom_components.{DOMAIN}.config_flow")
            importlib.import_module(f"custom_components.{DOMAIN}.diagnostics")

        print(f"smoke install ok: {manifest['version']}")


if __name__ == "__main__":
    main()
