"""Layer second step: CO2 heals the O vacancy left by CH4 (PLAN next_steps/PLAN_20261123_layer_CO2_step.md).

User 2026-11-23 "先只建不交": build the batch-1 end states, no qsub.

Atom indices in names are 0-based (ASE), the convention of the B-series directory names (B14_CH3O43_HO45):
  B11 (46 atoms): Rh 0-35, Ce 36-39, O 40-45. Top O 40, 41, 43, 45; interface O 42, 44 (bonded to Rh).
  O43 = the methoxy O of B14 (VASP 1-based O44 in the CI-NEB log); O45 = the H acceptor (1-based O46).
  C0 (41 atoms): Rh 0-35, Ce 36-37, O 38-40. O40 = the only top O (bridges both Ce); O38, O39 at the interface.

Systems
  B15_Vs_O43_fromB11     B11 minus top O43 (L5, the vacancy CH3O* -> CO + 2H2 leaves)
  B16_Vi_O44_fromB11     B11 minus interface O44 (nearest interface O to O43, 3.0 A)
  B17_CO2lin_onB11       linear CO2 3.0 A above the top-O plane over O43, intact layer (control)
  B18_CO2bent_inVs_O43   B15 geometry + bent CO2, one O in the O43 site (IS of the healing step)
  B19_CO_Ce_onB11        B11 + CO atop the Ce next to O43, C down (FS; CO(g) + B11 is the other FS)
  B20_CO3_O43_onB11      CO2 bound to top O43 as carbonate (spectator check)
  C11_Vt_O40_fromC0      C0 minus its top O40
  C12_CO2bent_inVt_O40   C11 geometry + bent CO2, one O in the O40 site
  G_CO, G_CO2, G_H2      gas molecules, G_CH4 recipe (15.0 x 15.1 x 15.2 A box, ISMEAR 0 / 0.05)

B18 and C12 sit on the unrelaxed vacancy; rebuild them on the accepted B15 / C11 CONTCAR before submitting:
  python build_CO2_step_20261123.py --vac-B <B15 CONTCAR> --vac-C <C11 CONTCAR>

Physics = B14 / C0 stageB_relax (PBE+U Ce 4f 5 eV, ENCUT 450, ISPIN 2, ISMEAR 1 / SIGMA 0.10, k 4x4x1,
EDIFFG -0.02), no stage A, no MAGMOM. Start: parent WAVECAR, ISTART 1 / ICHARG 0 (precedent: B11 from the B5b
WAVECAR, different atom count, accepted). LDAUL/U/J rebuilt from the species of each POSCAR (lesson 11-02).
Species order Rh Ce O C: adsorbate O atoms are appended to the O block, C last.
"""
import argparse
import os

import numpy as np
from ase import Atoms
from ase.constraints import FixAtoms
from ase.io import read, write

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "next_steps", "inputs_CO2_step_20261123")
PAR = os.path.join(OUT, "_parents")

ap = argparse.ArgumentParser()
ap.add_argument("--vac-B", default=None, help="accepted B15 CONTCAR: rebuild B18 on it")
ap.add_argument("--vac-C", default=None, help="accepted C11 CONTCAR: rebuild C12 on it")
args = ap.parse_args()

B11 = read(os.path.join(PAR, "B11_CONTCAR"))
C0 = read(os.path.join(PAR, "C0_CONTCAR"))
assert B11.get_chemical_formula() == "Ce4O6Rh36" and C0.get_chemical_formula() == "Ce2O3Rh36"

R_CO2, R_CO, R_H2 = 1.176, 1.143, 0.750      # gas-phase start bond lengths (A)
VAC_MIN = 15.0


def fixed_mask(a):
    m = np.zeros(len(a), bool)
    for c in a.constraints:
        if isinstance(c, FixAtoms):
            m[c.index] = True
    return m


def assemble(sub, ads_O, ads_C):
    """substrate (Rh Ce O, keeps its fixed flags) + adsorbate O (into the O block) + adsorbate C (last)."""
    s = sub.get_chemical_symbols()
    fm = fixed_mask(sub)
    order = [i for i, x in enumerate(s) if x == "Rh"] + [i for i, x in enumerate(s) if x == "Ce"] + \
            [i for i, x in enumerate(s) if x == "O"]
    syms = [s[i] for i in order] + ["O"] * len(ads_O) + ["C"] * len(ads_C)
    pos = [sub.positions[i] for i in order] + list(ads_O) + list(ads_C)
    a = Atoms(syms, positions=pos, cell=sub.cell, pbc=True)
    a.set_constraint(FixAtoms(indices=[k for k, i in enumerate(order) if fm[i]]))
    return a


def drop(a, idx):
    b = a.copy()
    fm = fixed_mask(a)
    keep = [i for i in range(len(a)) if i != idx]
    b = b[keep]
    b.set_constraint(FixAtoms(indices=[k for k, i in enumerate(keep) if fm[i]]))
    return b


def rot_xz(v, ang):
    """rotate v about the axis perpendicular to v and z (keeps the azimuth plane)."""
    h = np.array([v[0], v[1], 0.0])
    h = h / np.linalg.norm(h) if np.linalg.norm(h) > 1e-8 else np.array([1.0, 0, 0])
    z = np.array([0, 0, 1.0])
    vn = v / np.linalg.norm(v)
    # in the plane spanned by h and z, v = cos(t) h + sin(t) z
    t = np.arctan2(vn @ z, vn @ h) + ang
    return np.cos(t) * h + np.sin(t) * z


def min_dist(sub, pts, skip=()):
    best = 99.0
    for p in pts:
        for j in range(len(sub)):
            if j in skip:
                continue
            d = sub.positions[j] - p
            d = d - sub.cell.T @ np.round(np.linalg.solve(sub.cell.T, d))
            best = min(best, np.linalg.norm(d))
    return best


def bent_co2(sub, site, skip):
    """Oa at site (+0.2 A), C 1.27 A from Oa tilted 40 deg from vertical, Ob 1.21 A with O-C-O 133 deg.
    The azimuth is chosen to maximise the shortest C/Ob distance to the substrate."""
    Oa = site + np.array([0, 0, 0.2])
    best = None
    for az in np.radians(np.arange(0, 360, 10)):
        d1 = np.array([np.sin(np.radians(40)) * np.cos(az), np.sin(np.radians(40)) * np.sin(az),
                       np.cos(np.radians(40))])
        C = Oa + 1.27 * d1
        # C->Ob: rotate C->Oa (= -d1) by 133 deg away from the surface, same vertical plane
        u = -d1
        h = np.array([d1[0], d1[1], 0]) / np.linalg.norm(d1[:2])
        z = np.array([0, 0, 1.0])
        t = np.arctan2(u @ z, u @ h)
        cand = []
        for sgn in (1, -1):
            tt = t + sgn * np.radians(133)
            w = np.cos(tt) * h + np.sin(tt) * z
            cand.append(C + 1.21 * w)
        Ob = max(cand, key=lambda p: p[2])
        m = min_dist(sub, [C, Ob], skip)
        if best is None or m > best[0]:
            best = (m, Oa, Ob, C, np.degrees(az))
    return best


def co2_lin(center, axis):
    axis = axis / np.linalg.norm(axis)
    return [center - R_CO2 * axis, center + R_CO2 * axis], [center]


ldau_par = {"Rh": (-1, 0.0), "Ce": (3, 5.0), "O": (-1, 0.0), "C": (-1, 0.0), "H": (-1, 0.0)}


def species(a):
    out = []
    for x in a.get_chemical_symbols():
        if not out or out[-1] != x:
            out.append(x)
    assert len(out) == len(set(out)), out
    return out


def incar_slab(tmpl, name, a):
    sp = species(a)
    lines = []
    for ln in open(tmpl).read().splitlines():
        k = ln.split("=")[0].strip()
        if k == "SYSTEM":
            ln = ln.split("|")[0] + "| " + name + " | stageB_relax"
        elif k in ("ISTART",):
            ln = "ISTART = 1"
        elif k in ("ICHARG",):
            ln = "ICHARG = 0"
        elif k == "LDAUL":
            ln = "LDAUL = " + " ".join(str(ldau_par[x][0]) for x in sp)
        elif k == "LDAUU":
            ln = "LDAUU = " + " ".join("%.1f" % ldau_par[x][1] for x in sp)
        elif k == "LDAUJ":
            ln = "LDAUJ = " + " ".join("0.0" for _ in sp)
        lines.append(ln)
    txt = "\n".join(lines) + "\n"
    assert "MAGMOM" not in txt and "NBANDS" not in txt
    return txt


def job(tmpl, short, gas=False):
    t = open(tmpl).read()
    t = "\n".join(("#PBS -N " + short) if ln.startswith("#PBS -N") else ln for ln in t.splitlines()) + "\n"
    if gas:
        t = t.replace("INCAR_stageA_spinSP INCAR_stageB_relax", "INCAR_stageB_relax")
        t = t.replace("run_stage stageA_spinSP LABORT scf\n", "")
        assert "stageA" not in t.split("run_stage ()")[1].split("}")[-1]
    assert "-P CFP04-CF-046" in t and "walltime=72:00:00" in t and "250200" in t
    return t


report = []


def emit(name, a, title, incar, short, kp, seed, gas=False, note=""):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    a = a.copy()
    a.wrap()
    f = os.path.join(d, "POSCAR")
    write(f, a, format="vasp", direct=True, sort=False)
    L = open(f).read().split("\n")
    L[0] = title
    LF = "\n"
    open(f, "w", newline=LF).write("\n".join(L))
    open(os.path.join(d, "INCAR_stageB_relax"), "w", newline=LF).write(incar)
    open(os.path.join(d, "KPOINTS"), "w", newline=LF).write(kp)
    open(os.path.join(d, "POTCAR.spec"), "w", newline=LF).write("\n".join(species(a)) + "\n")
    open(os.path.join(d, "job.pbs"), "w", newline=LF).write(job(
        os.path.join(PAR, "G_CH4_job.pbs" if gas else "B14_job.pbs"), short, gas))
    open(os.path.join(d, "SEED.txt"), "w", newline=LF).write(seed + "\n")
    z = a.positions[:, 2]
    vac = a.cell[2, 2] - z.max()
    ads = [i for i, x in enumerate(a.get_chemical_symbols()) if x == "C"]
    line = "%-24s %-10s N=%3d  zmin %.2f  vac %.2f  fixed %2d  seed %s %s" % (
        name, a.get_chemical_formula(), len(a), z.min(), vac, int(fixed_mask(a).sum()), seed, note)
    if not gas:
        assert vac >= VAC_MIN, line
        assert abs(z.min()) < 1e-6, line
    report.append(line)
    print(line)


KP_SLAB = open(os.path.join(PAR, "B14_KPOINTS")).read()
KP_GAS = "%s\n0\nGamma\n1 1 1\n0 0 0\n"
TB = os.path.join(PAR, "B14_INCAR_stageB_relax")
TC = os.path.join(PAR, "C0_INCAR_stageB_relax")
SEED_B = "inputs_3x3/B11_ref_fromB5b/WAVECAR (ISTART 1 / ICHARG 0)"
SEED_C = "inputs_3x3/C0_ref/WAVECAR (ISTART 1 / ICHARG 0)"

# ---------------------------------------------------------------- model B, parent B11
sB = B11.get_chemical_symbols()
assert sB[43] == "O" and sB[44] == "O"
O43 = B11.positions[43].copy()
top_O = max(B11.positions[i, 2] for i in (40, 41, 43, 45))

b15 = drop(B11, 43)
emit("B15_Vs_O43_fromB11", b15, "B15 B11 minus top O43 (methoxy O of B14): Ce4O5/Rh", incar_slab(TB, "B15_Vs_O43_fromB11", b15),
     "s73_B15_VsO43", KP_SLAB, SEED_B)

b16 = drop(B11, 44)
emit("B16_Vi_O44_fromB11", b16, "B16 B11 minus interface O44: Ce4O5/Rh", incar_slab(TB, "B16_Vi_O44_fromB11", b16),
     "s73_B16_ViO44", KP_SLAB, SEED_B)

cen = np.array([O43[0], O43[1], top_O + 3.0])
Os, Cs = co2_lin(cen, np.array([1.0, 0, 0]))
b17 = assemble(B11, Os, Cs)
emit("B17_CO2lin_onB11", b17, "B17 linear CO2 3.0 A above top-O plane over O43, intact B11",
     incar_slab(TB, "B17_CO2lin_onB11", b17), "s73_B17_CO2lin", KP_SLAB, SEED_B,
     note="min CO2-slab %.2f" % min_dist(B11, Os + Cs))

vacB = read(args.vac_B) if args.vac_B else b15
siteB = O43 if not args.vac_B else O43  # the O43 site; on a relaxed B15 the site moves little (check printed dist)
m, Oa, Ob, C, az = bent_co2(vacB, siteB, skip=())
b18 = assemble(vacB, [Oa, Ob], [C])
emit("B18_CO2bent_inVs_O43", b18, "B18 bent CO2 with Oa in the O43 vacancy site (%s)" % (
    "relaxed B15" if args.vac_B else "unrelaxed B15"), incar_slab(TB, "B18_CO2bent_inVs_O43", b18),
     "s73_B18_CO2Vs", KP_SLAB, SEED_B if not args.vac_B else "inputs_3x3/B15_Vs_O43_fromB11/WAVECAR (ISTART 1 / ICHARG 0)",
     note="az %.0f, min C/Ob-slab %.2f%s" % (az, m, "" if args.vac_B else "; REBUILD on B15 CONTCAR before qsub"))

# CO atop the Ce neighbour of O43 that leaves the most room
best = None
for ce in (36, 37, 38, 39):
    if B11.get_distance(ce, 43, mic=True) > 2.7:
        continue
    Cpos = B11.positions[ce] + np.array([0, 0, 2.75])
    Opos = Cpos + np.array([0, 0, R_CO])
    mm = min_dist(B11, [Cpos], skip=(ce,))
    if best is None or mm > best[0]:
        best = (mm, ce, Cpos, Opos)
mm, ce, Cpos, Opos = best
b19 = assemble(B11, [Opos], [Cpos])
emit("B19_CO_Ce_onB11", b19, "B19 CO atop Ce%d (neighbour of O43), C-Ce 2.75 A, intact B11" % ce,
     incar_slab(TB, "B19_CO_Ce_onB11", b19), "s73_B19_COCe", KP_SLAB, SEED_B,
     note="Ce%d, min C-other %.2f" % (ce, mm))

# carbonate on O43: C 1.30 A above O43, two O at 120 deg in a vertical plane, azimuth with most room
best = None
for az in np.radians(np.arange(0, 180, 10)):
    h = np.array([np.cos(az), np.sin(az), 0])
    Cc = O43 + np.array([0, 0, 1.30])
    Ob1 = Cc + 1.27 * (np.cos(np.radians(30)) * h + np.sin(np.radians(30)) * np.array([0, 0, 1]))
    Ob2 = Cc + 1.27 * (-np.cos(np.radians(30)) * h + np.sin(np.radians(30)) * np.array([0, 0, 1]))
    mm = min_dist(B11, [Cc, Ob1, Ob2], skip=(43,))
    if best is None or mm > best[0]:
        best = (mm, Cc, Ob1, Ob2, np.degrees(az))
mm, Cc, Ob1, Ob2, az = best
b20 = assemble(B11, [Ob1, Ob2], [Cc])
emit("B20_CO3_O43_onB11", b20, "B20 CO2 on top O43 as carbonate (C-O43 1.30 A), intact B11",
     incar_slab(TB, "B20_CO3_O43_onB11", b20), "s73_B20_CO3", KP_SLAB, SEED_B,
     note="az %.0f, min C/O-other %.2f (optional)" % (az, mm))

# ---------------------------------------------------------------- model C, parent C0
sC = C0.get_chemical_symbols()
assert sC[40] == "O" and C0.positions[40, 2] == max(C0.positions[38:41, 2])
O40 = C0.positions[40].copy()
c11 = drop(C0, 40)
emit("C11_Vt_O40_fromC0", c11, "C11 C0 minus top O40: Ce2O2/Rh", incar_slab(TC, "C11_Vt_O40_fromC0", c11),
     "s73_C11_VtO40", KP_SLAB, SEED_C)

vacC = read(args.vac_C) if args.vac_C else c11
m, Oa, Ob, C, az = bent_co2(vacC, O40, skip=())
c12 = assemble(vacC, [Oa, Ob], [C])
emit("C12_CO2bent_inVt_O40", c12, "C12 bent CO2 with Oa in the O40 vacancy site (%s)" % (
    "relaxed C11" if args.vac_C else "unrelaxed C11"), incar_slab(TC, "C12_CO2bent_inVt_O40", c12),
     "s73_C12_CO2Vt", KP_SLAB, SEED_C if not args.vac_C else "inputs_3x3/C11_Vt_O40_fromC0/WAVECAR (ISTART 1 / ICHARG 0)",
     note="az %.0f, min C/Ob-slab %.2f%s" % (az, m, "" if args.vac_C else "; REBUILD on C11 CONTCAR before qsub"))

# ---------------------------------------------------------------- gas
box = np.diag([15.0, 15.1, 15.2])
mid = np.array([7.5, 7.55, 7.6])
gas_incar = open(os.path.join(PAR, "G_CH4_INCAR_stageB_relax")).read()
gas_incar = gas_incar.replace("ISTART = 1", "ISTART = 0").replace("ICHARG = 1", "ICHARG = 2")
assert "ISTART = 0" in gas_incar and "ICHARG = 2" in gas_incar and "LDAU" not in gas_incar
for name, syms, pos in [
        ("G_CO", "CO", [mid, mid + [0, 0, R_CO]]),
        ("G_CO2", "OCO", [mid - [0, 0, R_CO2], mid, mid + [0, 0, R_CO2]]),
        ("G_H2", "HH", [mid, mid + [0, 0, R_H2]])]:
    g = Atoms(syms, positions=pos, cell=box, pbc=True)
    # species blocks for POSCAR: C before O for CO2 keeps one block per species
    order = np.argsort([{"C": 0, "O": 1, "H": 0}[x] for x in g.get_chemical_symbols()], kind="stable")
    g = g[order]
    emit(name, g, name + " in a 15 A box", gas_incar.replace("G_CH4", name), "s7_" + name, KP_GAS % (name + " in a 15 A box"),
         "none (ISTART 0 / ICHARG 2)", gas=True)

open(os.path.join(OUT, "BUILD_REPORT.txt"), "w", newline="\n").write(
    "build_CO2_step_20261123.py (%s)\n" % ("rebuild" if (args.vac_B or args.vac_C) else "first build") +
    "\n".join(report) + "\n")
