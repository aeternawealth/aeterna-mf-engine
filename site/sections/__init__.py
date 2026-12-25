"""Section modules: one file per part of the site (site/sections/tax.py builds /income-tax/...). build_site.py finds them by
itself; there is no list to edit.

A module has
    build(B, urls)      writes its pages: kit.put(B, urls, path, title, desc, body)   (B is build_site)
and may have
    CLOSING = (row, ...)      closing bands for its own pages, same shape as site/closings.py TABLE
    GONE = {"/old/": "/new/"} old addresses of this section that need a redirect
    ORDER = 50                lower runs first (rarely needed)
Next to it, sections/<name>.css and sections/<name>.js are loaded on the pages this module writes, and on no others.
Class names in them start with the section's own prefix (tx- for tax). The js is loaded after site/kit.js.

sections/legacy.py builds the pages of the site as it was. A page written by any other module replaces its page at the same
address, so a new section can arrive page by page. Two new modules writing the same address is an error."""
import importlib
import pkgutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find():
    """[(name, module)] in running order"""
    mods = [(m.name, importlib.import_module(f"sections.{m.name}")) for m in pkgutil.iter_modules([str(HERE)]) if not m.name.startswith("_")]
    return sorted(((n, m) for n, m in mods if hasattr(m, "build")), key=lambda x: (getattr(x[1], "ORDER", 50), x[0]))


def asset(name, ext):
    p = HERE / f"{name}.{ext}"
    return p.read_text(encoding="utf-8") if p.exists() else ""
