"""Both installers fetch the release asset, whose downloads GitHub counts.

GitHub publishes no download count for `archive/refs/tags/...` URLs, so an
accidental revert would silently stop the count (ADR-0015 amendment). The asset
name must also match what docs/development.md "Releasing" uploads, and the tag
must match the package version, or installs 404.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_ASSETS = "https://github.com/JohnJohn4/dictatem/releases/download"
_VERSION = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
    "version"
]


def test_windows_installer_uses_this_versions_release_asset() -> None:
    script = (_ROOT / "install.ps1").read_text(encoding="utf-8")
    match = re.search(r"^\$source = '([^']+)'", script, re.MULTILINE)
    assert match is not None
    assert match.group(1) == f"{_ASSETS}/v{_VERSION}/dictatem-{_VERSION}.tar.gz"


def test_macos_installer_uses_this_versions_release_asset() -> None:
    script = (_ROOT / "install.sh").read_text(encoding="utf-8")
    assert f'DICTATEM_TAG="v{_VERSION}"' in script
    expected = _ASSETS + "/${DICTATEM_TAG}/dictatem-${DICTATEM_TAG#v}.tar.gz"
    assert f'source_url="{expected}"' in script


def test_releasing_docs_attach_the_asset_the_installers_fetch() -> None:
    docs = (_ROOT / "docs" / "development.md").read_text(encoding="utf-8")
    assert 'gh release create "v$V" "/tmp/dictatem-$V.tar.gz"' in docs
