# Stage 7 short reports (2026-11-21 to 2026-11-30)

Each folder holds the figures (PNG, PDF), the scripts that made them and the small inputs they read
(image POSCARs, NEB profiles, distance tables). OVITO renders (`renders/`) and SVG copies are kept locally only.
Structure renders: `render_*.py` with the OVITO venv; figures: `make_*.py` with the CatalystForge venv.

| Folder | Content |
|---|---|
| `report_20261121_B_two_step/` | Ce4O6 layer/Rh(111): converged CI-NEB holds two steps (C-H cleavage to CH3-Ce + OH, then CH3 onto O); Rh(111) reference; image-5 frequency check |
| `report_20261122_B_sites/` | Ce4O6 layer: adsorption sites and views |
| `report_20261122_progress/` | Progress figure and the Ce2O3 cluster NEB images at step 26 of round 3 |
| `report_20261123_A_images/` | Clean Rh(111): eight CI-NEB images, CH4* -> CH3* + H*, climbing image +0.714 eV |
| `report_20261130_C_nonconv/` | Ce2O3 cluster/Rh(111): why the ordinary NEB stayed unconverged after rounds 3-6 (394 steps); advisor note `给老师_C未收敛说明.md` |

`../group_meeting_20261123/`: written group-meeting deck of 2026-11-23 and its build script.
