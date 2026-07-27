"""Test setup that loads library modules without importing Home Assistant."""

import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).parents[1]
CUSTOM_COMPONENTS = ROOT / "custom_components"
COMPONENT = CUSTOM_COMPONENTS / "vezdehod"

custom_components = ModuleType("custom_components")
custom_components.__path__ = [str(CUSTOM_COMPONENTS)]
sys.modules.setdefault("custom_components", custom_components)

vezdehod = ModuleType("custom_components.vezdehod")
vezdehod.__path__ = [str(COMPONENT)]
sys.modules.setdefault("custom_components.vezdehod", vezdehod)
