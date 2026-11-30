#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""MS-style side views of the converged CI-NEB A images on Rh(111) (A1 CH4 -> A2 CH3* + H*, job 1539729), same renderer and view
rules as ../组会_20261112/render_3x3_ms.py. The adsorbate (C + 4 H) is moved laterally to the cell centre by an
in-plane origin shift (no change of structure), so it is not cut by the cell boundary.
Run with D:/Tools/render-venv/Scripts/python.exe"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
S7 = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(S7), "DynSMSI_stage3_units_CH4_20260924", "figures"))
import render_stage3_ms as r3                                      # noqa: E402

SRC = os.path.join(HERE, "_in")
OUT = os.path.join(HERE, "renders")
IMAGES = ["A00", "A01", "A02", "A03", "A04", "A05", "A06", "A07"]


def centre_on_adsorbate(src, dst, ref):
    """Shift every structure by the same in-plane vector (the one that centres the C of `ref`), so all images keep
    one common frame and the reader sees atoms move, not the frame."""
    def load(p):
        L = open(p).read().splitlines()
        spec, cnt = L[5].split(), [int(x) for x in L[6].split()]
        k = 7 + (L[7].strip()[:1] in "sS")
        assert L[k].strip()[:1] in "dD"
        n = sum(cnt)
        rows = [L[k + 1 + i].split() for i in range(n)]
        f = np.array([[float(x) for x in r[:3]] for r in rows])
        sym = [s for s, c in zip(spec, cnt) for _ in range(c)]
        return L, k, rows, f, sym
    _, _, _, fr, sr = load(ref)
    shift = 0.5 - fr[sr.index("C"), :2]
    L, k, rows, f, sym = load(src)
    f[:, :2] = (f[:, :2] + shift) % 1.0
    out = L[:k + 1] + ["  %.16f  %.16f  %.16f %s" % (a, b, c_, " ".join(r[3:])) for (a, b, c_), r in zip(f, rows)]
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    tmpin = os.path.join(OUT, "_in")
    ref = os.path.join(SRC, "A03.vasp")              # common frame: the C of image 03 at the cell centre
    for n in IMAGES:
        centre_on_adsorbate(os.path.join(SRC, n + ".vasp"), os.path.join(tmpin, n, "POSCAR"), ref)
    r3.INPUTS = tmpin
    z = np.array([0.0, 0.0, 1.0])
    man = {}
    for n in IMAGES:
        cell, sym, pos, tmp, info = r3.prepare(n, "slab", OUT)
        pl = r3.build(tmp, sym, "slab")
        pl.add_to_scene()
        try:
            pts = np.vstack([pos, r3.cell_corners(cell)])
            v = {}
            for tag, d, up in [("front", r3.side_direction(cell), z),
                               ("top", np.array([0.0, 0.0, -1.0]), np.array([0.0, 1.0, 0.0]))]:
                fn = os.path.join(OUT, "%s_%s.png" % (n, tag))
                v[tag] = {"file": os.path.basename(fn), "size": r3.shoot(pl, pts, d, up, fn, 60.0)}
        finally:
            pl.remove_from_scene()
        man[n] = {"views": v, **info}
        print(n, {k: x["size"] for k, x in v.items()})
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
