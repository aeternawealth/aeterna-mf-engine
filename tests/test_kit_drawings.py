"""No word in a drawing may sit on a line, on another word, or outside the drawing."""
import json
import re
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import kit as K                                                            # noqa: E402


def parts(svg):
    """[(width, height, [(words, left, top, right, bottom)], [points of the data line])] for the three sizes"""
    for w, h, body in re.findall(r'<svg[^>]*viewBox="0 0 (\d+) (\d+)"[^>]*>(.*?)</svg>', svg, re.S):
        tx = []
        for x, y, a, z, s in re.findall(r'<text x="([\d.-]+)" y="([\d.-]+)" text-anchor="(\w+)"[^>]*font-size="(\d+)"[^>]*>(.*?)</text>', body):
            x, y, z = float(x), float(y), int(z)
            wd = len(s) * z * .47
            left = {"start": x, "middle": x - wd / 2, "end": x - wd}[a]
            tx.append((s, left, y - z * .72, left + wd, y + z * .2))
        ln = [[tuple(map(float, q.split())) for q in p.split("L")] for p in re.findall(r'<path d="M([\d. L-]+)" fill="none"', body)]
        yield int(w), int(h), tx, ln


def crossed(box, pts):
    _, l, t, r, b = box
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for k in range(9):
            x, y = x0 + (x1 - x0) * k / 8, y0 + (y1 - y0) * k / 8
            if l < x < r and t < y < b:
                return True
    return False


def paths():
    r = random.Random(7)
    for drift, swing in ((.012, .045), (.02, .05), (.004, .06), (0, .05), (.03, .08)):
        for _ in range(60):
            v = [10.0]
            for _ in range(120):
                v.append(v[-1] * (1 + r.gauss(drift, swing)))
            yield v


def test_the_words_of_a_fall_touch_nothing():
    named = 0
    for v in paths():
        big = K.deep_falls(v, .1)
        svg = K.falls(v, [(i, str(2017 + i // 12)) for i in range(0, 121, 24)], lambda z: f"₹{z:.0f} lakh", "This fund", .1, {l: "Feb 2025" for _, l, _, _ in big})
        for w, h, tx, ln in parts(svg):
            deep = [x for x in tx if x[0].startswith("−") or x[0].startswith("Feb")]
            named += len(deep)
            for x in deep:
                assert not any(crossed(x, p) for p in ln), (w, x)
                assert 0 <= x[1] and x[3] <= w and x[4] <= h, (w, x)
                assert not [o for o in tx if o is not x and x[1] < o[3] and o[1] < x[3] and x[2] < o[4] and o[2] < x[4]], (w, x)
    assert named > 1000


def test_end_labels_stay_inside_and_apart():
    for a, b in ((20, 20.1), (20, 19.9), (10, 10.02), (12, 30)):
        n = 60
        svg = K.lines([("This fund", [10 + (a - 10) * i / n for i in range(n + 1)], "main"), ("Middle fund", [10 + (b - 10) * i / n for i in range(n + 1)], "quiet")], [(0, "2021"), (n, "2026")], lambda z: f"{z:.2f}")
        for w, h, tx, _ in parts(svg):
            for x in tx:
                assert x[2] >= 0 and x[4] <= h, (w, x)
            ends = tx[-4:]
            assert not [1 for i, p in enumerate(ends) for q in ends[i + 1:] if p[2] < q[4] and q[2] < p[4]], ends
