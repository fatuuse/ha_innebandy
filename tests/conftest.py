"""Gör 'custom_components.innebandy.<modul>' importerbart utan aiohttp.

Testerna i den här mappen importerar endast de HA-/aiohttp-fria
modulerna (const, models, parsing, summaries). Problemet är att en
vanlig `import custom_components.innebandy.const` först kör paketets
__init__.py, som importerar aiohttp/homeassistant (krävs i produktion,
men är inte installerat i den här testmiljön).

Lösningen: registrera tomma paket-stubbar i sys.modules med rätt
__path__, så Python hittar och kör submodulerna direkt via
sys.path-sökning utan att någonsin köra det riktiga __init__.py.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

_custom_components = types.ModuleType("custom_components")
_custom_components.__path__ = [str(REPO_ROOT / "custom_components")]
sys.modules.setdefault("custom_components", _custom_components)

_innebandy = types.ModuleType("custom_components.innebandy")
_innebandy.__path__ = [str(REPO_ROOT / "custom_components" / "innebandy")]
sys.modules.setdefault("custom_components.innebandy", _innebandy)
