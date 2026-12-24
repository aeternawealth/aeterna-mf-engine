#!/usr/bin/env bash
# Re-cut the site's fonts (Dec 2026) from the full Google Fonts files: keep only the characters the site uses and the
# weights it uses (400-600). Run with the originals in a folder: tools/subset_fonts.sh <originals-dir>. Needs
# `pip install fonttools brotli`. If a page starts using a new symbol, add it to U below (check with the scan in the
# header of this file's commit) and re-run.
# Jan 2027: the home page's Martel (700, 800), Mukta (400, 600, 700) and Kalam (400) come from the @fontsource npm
# packages (files/<family>-latin[-ext]-<weight>-normal.woff2), renamed <family>-<weight>-latin[-ext].woff2 before running this.
set -euo pipefail
src=${1:?folder with the original woff2 files}; out=site/fonts
U="U+0020-007E,U+00A0-00FF,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2022,U+2026,U+2039,U+203A,U+2190-2195,U+2212,U+25B2,U+25BC,U+25BE,U+FF0B"
for f in "$src"/*-latin.woff2; do pyftsubset "$f" --unicodes="$U" --flavor=woff2 --layout-features='kern,liga,lnum,tnum,pnum,onum' --output-file="$out/$(basename "${f%.woff2}").v2.woff2"; done
for f in "$src"/*-latin-ext.woff2; do pyftsubset "$f" --unicodes="U+20B9" --flavor=woff2 --output-file="$out/$(basename "${f%.woff2}").v2.woff2"; done
python3 - <<'PY'
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
for n in ("source-serif-4-latin", "source-serif-4-latin-ext", "libre-franklin-latin", "libre-franklin-latin-ext"):
    p = f"site/fonts/{n}.v2.woff2"; t = instancer.instantiateVariableFont(TTFont(p), {"wght": (400, 600)}); t.flavor = "woff2"; t.save(p)
PY
