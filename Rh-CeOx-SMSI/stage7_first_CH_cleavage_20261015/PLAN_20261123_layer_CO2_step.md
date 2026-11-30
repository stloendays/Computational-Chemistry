# 2026-11-23 Layer (model B) second step: CO2 on the Ce4O6/Rh(111) layer

Status: plan only, nothing built or submitted. Needs the user's go-ahead (new calculations).
User 11-23 picked the "CO2 half of DRM" route; the open-hole/strip layer is on hold (user expects the
advisor may not accept it; not asked yet).

## Why the layer is slow in step 1 (B, CI-NEB converged)

- Ce4O6 is fully reduced: all 4 Ce are Ce3+ in every state of the band, so an H landing on a layer O has no
  Ce4+ to reduce. The layer covers Rh, so CH3 can only sit on a Ce.
- C-H cleavage ~ +1.34 eV = the energy of CH3-Ce + H-O itself (plateau +1.31 to +1.36; B3 +1.28).
- Compare A 0.714 (Rh takes CH3), C plateau +1.00 to +1.04 (perimeter Rh, C3 -0.12), D +0.95 (CeO2 support Ce4+
  takes the electrons).

## Thermodynamic check with existing Stage-4 energies (final SP, same 3x3 cell)

O addition energy vs 1/2 E(O2): dE = E(n+1) - E(n) - 1/2 E(O2); dG = dE - dmu_O (solid vibrations neglected,
same framework as the Stage-4 dG plot).

| step | dE (eV) | dG, 850 C 1 bar CO2 (dmu_O -1.95) | dG, DRM feed (dmu_O -3.62) |
|---|---|---|---|
| L6 -> L7i (interface O) | -1.70 | +0.25 | +1.92 |
| L6 -> L7s (surface O)   | -1.35 | +0.60 | +2.27 |
| L7i -> L8               | -1.84 | +0.11 | +1.78 |
| L7s -> L8               | -2.19 | -0.24 | +1.43 |

Consequence (corrects the 11-23 chat): CO2 does NOT easily over-oxidise L6 under the DRM feed. The CO2 step of
the cycle is healing the O vacancy that CH4 leaves behind, L5 -> L6, not L6 -> L7.

## The cycle on the layer (Mars-van Krevelen)

1. CH4 + O43(top) -> CH3O* + H*_O45                     done (B CI-NEB, ~+1.34 eV, FS B14 +0.315 / +0.20 on B11)
2. CH3O* -> CO + 2 H2(g), leaves a top-O vacancy V43     thermodynamics only for now (Ce4O5/Rh = L5)
3. CO2 + V43 -> CO + O43 (layer back to L6)             <- the "second step" to compute

## Batch 1: end states (parent B11, physics as the B end states)

PBE+U (Ce 4f 5 eV), ENCUT 450, ISPIN 2, ISMEAR 1 / SIGMA 0.10, k 4x4x1, EDIFFG -0.02, no MAGMOM, no stage A,
energy = relaxation E0 (advisor 10-29). Project CFP04-CF-046, 72 h.

| name | content | purpose |
|---|---|---|
| G_CO, G_CO2, G_H2 | gas molecules, same box/settings as G_CH4 | cycle energetics |
| B15_V43 | B11 minus top O43 (the methoxy O) | L5, vacancy left by step 2 |
| B16_V44i | B11 minus interface O44 | does the vacancy prefer the interface? |
| B17_CO2_L6 | linear CO2 above B11, no vacancy | control: CO2 on the intact layer |
| B18_CO2_V43 | bent CO2, one O pointing into V43 | IS of the healing step |
| B19_CO_L6 | B11 + CO on the Ce next to O43 | FS of the healing step (CO(g) + B11 also used) |
| (optional) B20_CO3_L6 | CO2 + top O -> carbonate | spectator / dead-end check common on ceria |

Comparison on the cluster (C0 3x3 parent, same recipe): C cluster minus its top O, and bent CO2 in that vacancy
(about 3 jobs), so layer and cluster are compared on the same step.

Read-outs:
- E_vac(L6 -> L5) vs 1/2 O2 and its dG under the DRM feed. If dG < 0, L5 is the resting state under DRM and step 1
  should also be checked on L5 (report to user).
- dE of CO2 + V43 -> CO(g) + L6, layer vs cluster.
- Overall cycle closure L6 + CH4 + CO2 -> L6 + 2CO + 2H2 against the gas-phase DFT value.
- Ce3+ count: L5 cannot hold more than 4 Ce3+, so the extra electrons go to Rh; check magnetisation stays ~4.

## Batch 2: kinetics

Ordinary NEB B18 -> B19 (dist.pl endpoint check first; only the leaving O and CO move), Ce MAGMOM 1 on the band.
CI-NEB only when the user says so.
