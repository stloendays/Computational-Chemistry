#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""MS-style renders for the 23 Nov 2026 written report: current NEB C images (step 53), converged CI-NEB A images,
and the D product states D11/D12/D13 (+ D9 IS). Same renderer and view rules as ../组会_20261112/render_3x3_ms.py.
Run with D:/Tools/render-venv/Scripts/python.exe"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
S7 = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(S7), "DynSMSI_stage3_units_CH4_20260924", "figures"))
sys.path.insert(0, os.path.join(S7, "组会_20261112"))
import render_stage3_ms as r3                                      # noqa: E402
import render_3x3_ms as r33                                        # noqa: E402

OUT = os.path.join(HERE, "_img")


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


def shift_to(src, dst, shift):
    L, k, rows, f, sym = load(src)
    f[:, :2] = (f[:, :2] + shift) % 1.0
    out = L[:k + 1] + ["  %.16f  %.16f  %.16f %s" % (a, b, c_, " ".join(r[3:])) for (a, b, c_), r in zip(f, rows)]
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "w", newline="\n").write("\n".join(out) + "\n")


def shoot_all(names, tmpin, man):
    r3.INPUTS = tmpin
    z = np.array([0.0, 0.0, 1.0])
    for n in names:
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
        print(n, {k: x["size"] for k, x in v.items()}, info.get("vacuum_above_top_atom_A"))


def main():
    os.makedirs(OUT, exist_ok=True)
    tmpin = os.path.join(OUT, "_in")
    man = {}
    # band images: one common in-plane shift per band (C of a middle image at the cell centre)
    for tag, src, ref in [("C", os.path.join(HERE, "_in", "Cneb"), "C04"), ("A", os.path.join(HERE, "_in", "A"), "A05")]:
        _, _, _, fr, sr = load(os.path.join(src, ref + ".vasp"))
        if tag == "C":   # cluster + adsorbate centred as in the 1112 deck, the same shift for every image
            tmp = os.path.join(tmpin, "_ref.vasp")
            r33.centre_adsorbate(os.path.join(src, ref + ".vasp"), tmp)
            _, _, _, fc, _ = load(tmp)
            shift = (fc[0, :2] - fr[0, :2]) % 1.0
        else:
            shift = 0.5 - fr[sr.index("C"), :2]
        names = ["%s%02d" % (tag, i) for i in range(8)]
        for n in names:
            shift_to(os.path.join(src, n + ".vasp"), os.path.join(tmpin, n, "POSCAR"), shift)
        shoot_all(names, tmpin, man)
    # D states: adsorbate centred (same rule as the 1112 deck)
    names = ["D9", "D11", "D13", "D12"]
    for n in names:
        os.makedirs(os.path.join(tmpin, n), exist_ok=True)
        r33.centre_adsorbate(os.path.join(HERE, "_in", "raw", n + ".vasp"), os.path.join(tmpin, n, "POSCAR"))
    shoot_all(names, tmpin, man)
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
