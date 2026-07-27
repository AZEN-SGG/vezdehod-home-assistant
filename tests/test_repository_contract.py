"""Static checks that keep the custom integration package self-contained."""

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
COMPONENT = ROOT / "custom_components" / "vezdehod"


def test_manifest_and_hacs_metadata() -> None:
    manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))

    assert manifest["domain"] == "vezdehod"
    assert manifest["config_flow"] is True
    assert manifest["iot_class"] == "cloud_polling"
    assert manifest["requirements"] == []
    assert hacs["content_in_root"] is False


def test_all_translation_files_are_valid_json() -> None:
    json.loads((COMPONENT / "strings.json").read_text(encoding="utf-8"))
    for path in (COMPONENT / "translations").glob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
