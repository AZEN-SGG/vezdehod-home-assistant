"""Build a deterministic HACS release archive and checksum."""

from __future__ import annotations

import hashlib
import json
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "vezdehod"
RELEASE = ROOT / "dist" / "release"
ARCHIVE_NAME = "vezdehod.zip"


def main() -> None:
    """Build the release files."""
    manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = manifest["version"]
    if version != project["project"]["version"]:
        raise SystemExit("manifest and project versions differ")

    RELEASE.mkdir(parents=True, exist_ok=True)
    archive = RELEASE / ARCHIVE_NAME
    with zipfile.ZipFile(
        archive,
        "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as output:
        for path in sorted(COMPONENT.rglob("*")):
            if not _is_release_file(path):
                continue
            info = zipfile.ZipInfo(path.relative_to(COMPONENT).as_posix())
            info.date_time = (2026, 1, 1, 0, 0, 0)
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, path.read_bytes())

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (RELEASE / "SHA256SUMS").write_text(
        f"{digest}  {archive.name}\n",
        encoding="ascii",
    )
    (RELEASE / "RELEASE_NOTES.md").write_text(
        f"# Вездеход для Home Assistant {version}\n\n"
        "- Авторизация по номеру телефона и SMS с отдельным ключом устройства.\n"
        "- Кнопки открытия для доступных КПУ.\n"
        "- Камеры с обновляемыми снимками.\n"
        "- Исправлена ложная ошибка после успешного открытия КПУ.\n"
        "- Поле телефона с форматом ввода и локальная иконка интеграции.\n"
        "- Автоматическая SMS-переавторизация при завершении сессии.\n"
        "- Диагностика без номера телефона, ключей и приватных URL.\n"
        "- Поддерживаемая версия Home Assistant: 2026.7.4 или новее.\n",
        encoding="utf-8",
    )
    print(f"{archive} {digest}")


def _is_release_file(path: Path) -> bool:
    return (
        path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix not in {".pyc", ".pyo"}
    )


if __name__ == "__main__":
    main()
