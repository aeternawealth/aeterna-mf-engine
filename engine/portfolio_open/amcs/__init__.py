# From github.com/captn3m0/india-mutual-funds-info, src/portfolio/amcs/__init__.py, commit f947924836d6 (25 Dec 2026).
# Copyright Abhay Rana, MIT License: see engine/portfolio_open/LICENSE.
import importlib
import pkgutil


def registry() -> dict:
    """slug -> module, for every AMC module in this package."""
    mods = {}
    for info in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{info.name}")
        if hasattr(mod, "list_disclosures"):
            mods[mod.SLUG] = mod
    return dict(sorted(mods.items()))
