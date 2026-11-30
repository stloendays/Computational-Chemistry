#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Written (silent) group-meeting deck, 23 Nov 2026.

Base: ../组会_20261112/group_meeting_Junbo_1112_updated_20261110.pptx (24 slides, the deck prepared for the 12/13 Nov
meeting that did not take place). Kept slides are left as they are; outdated result slides are replaced and the
results obtained since then are added: A CI-NEB + frequency, B CI-NEB + frequency, C ordinary NEB (running, step 53),
D product states. Run with cfpy.
"""
import io
import json
import os
import sys
from copy import deepcopy

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                            # noqa: E402
import numpy as np                                                         # noqa: E402
from PIL import Image                                                      # noqa: E402
from pptx import Presentation                                             # noqa: E402
from pptx.enum.text import PP_ALIGN                                        # noqa: E402
from pptx.util import Inches, Pt                                           # noqa: E402

sys.path.insert(0, r"C:\Users\ASUS\.claude\skills\NUS-research-meeting\scripts")
from deckkit import core as c                                              # noqa: E402
from deckkit import slides as ks                                           # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S7 = os.path.dirname(HERE)
BASE = os.path.join(S7, "组会_20261112", "group_meeting_Junbo_1112_updated_20261110.pptx")
OUT = os.path.join(HERE, "group_meeting_Junbo_written_20261123.pptx")
IMG = os.path.join(HERE, "_img")
JPG = os.path.join(HERE, "_jpg")
BREN = os.path.join(S7, "report_20261121_B_two_step", "renders")
BSIT = os.path.join(S7, "report_20261122_B_sites", "renders")
OLD = os.path.join(S7, "组会_20261112", "_img")
LIT29 = os.path.join(S7, "组会_20261029", "lit")
os.makedirs(JPG, exist_ok=True)

NAVY_HEX, RED_HEX, INK_HEX = "#003576", "#E00000", "#1A1A1A"
COL = {"A": "#1F4E9A", "B": "#C0392B", "C": "#1E8449", "D": "#7D3C98"}
LBL = ["IS", "1", "2", "3", "4", "5", "6", "FS"]

# ---------------------------------------------------------------- data (eV; E0 sigma->0, from the Vanda outputs)
A_ORD = [0.0, 0.009, 0.0315, 0.0872, 0.2122, 0.6229, 0.3405, 0.2642]       # ordinary NEB, converged 11-11
A_CI = [0.0, 0.009, 0.030, 0.092, 0.223, 0.714, 0.303, 0.264]             # CI-NEB 1539729
B_CI = [0.0, -0.000, 0.106, 1.332, 1.309, 1.355, 1.052, 0.315]             # CI-NEB 1595539
C_NOW = [0.0, -0.0116, 0.0124, 0.3487, 1.0048, 1.0351, 0.8114, 0.5570]     # NEB C 1598834, step 53 (23 Nov 11:14)
C_FMAX = [0.019, 0.213, 0.087, 0.837, 0.360, 0.559, 0.188, 0.015]
B_D = json.load(open(os.path.join(S7, "report_20261121_B_two_step", "_in", "B_distances.json")))
A_GEO = {"CH": [1.10, 1.10, 1.11, 1.12, 1.14, 1.55, 2.31, 2.53], "CRh": [3.99, 3.67, 3.35, 2.98, 2.61, 2.20, 2.09, 2.09],
         "HRh": [2.89, 2.61, 2.44, 2.19, 1.95, 1.65, 1.80, 1.83]}
C_GEO = {"CH": [1.10, 1.10, 1.10, 1.19, 2.42, 2.79, 2.77, 3.18], "HO": [3.96, 3.75, 3.36, 1.86, 0.98, 0.99, 0.98, 0.98],
         "CCe": [3.62, 3.55, 3.49, 3.04, 2.78, 2.69, 2.93, 3.08], "CRh": [4.89, 4.48, 4.06, 3.71, 3.77, 3.27, 2.28, 2.10]}


# ---------------------------------------------------------------- helpers
def jpg(path, maxw=640):
    """PNG render -> JPEG copy (keeps the deck under the 10 MB upload limit)."""
    name = os.path.splitext(os.path.basename(path))[0] + ".jpg"
    dst = os.path.join(JPG, os.path.basename(os.path.dirname(path)) + "_" + name)
    if not os.path.exists(dst):
        im = Image.open(path).convert("RGB")
        if im.width > maxw:
            im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
        im.save(dst, quality=85, subsampling=0)
    return dst


def aspect(path):
    with Image.open(path) as im:
        return im.width / im.height


def start(prs, heading, notes):
    return ks._start(prs, heading, notes)


def conclude(s, text, size=20, top=6.3):
    return c.tag(c.para(s, [text], c.L0, Inches(top), c.BW, size=size, height=0.5), "figure-conclusion")


def text_panel(s, items, left, top, width, size=16, spacing=6):
    """items: list of paragraphs; each a list of (text, style)."""
    return c.para(s, items, Inches(left), Inches(top), Inches(width), size=size, spacing=spacing, height=3.0)


def fig_png(draw, w, h):
    plt.rcParams.update({"font.family": "Arial", "font.size": 16, "axes.linewidth": 1.0,
                         "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": False,
                         "mathtext.default": "regular"})
    fig = plt.figure(figsize=(w, h), dpi=160)
    draw(fig)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    buf.seek(0)
    return buf


def pic_stream(s, stream, left, top, w):
    return s.shapes.add_picture(stream, Inches(left), Inches(top), width=Inches(w))


def band_images_slide(prs, heading, files, heads, subs, lines, hi, conclusion, notes, conclusion2=None, notes2=None):
    """Two slides of four images each: front view of the real cell (tall), top view beside it, label above,
    energy and distances to the right of the front view."""
    out = []
    for part, idx in enumerate((range(0, 4), range(4, 8))):
        s = start(prs, heading + (" (IS–3)" if part == 0 else " (4–FS)"), notes if part == 0 else (notes2 or notes))
        cw, x0, fh, y0 = 12.27 / 4, 0.53, 4.25, 1.45
        for k, j in enumerate(idx):
            x = x0 + k * cw
            col = c.RED if j == hi else c.INK
            c.label(s, heads[j] + ("  " + subs[j] if subs[j] else ""), Inches(x), Inches(0.88), Inches(cw), size=16,
                    align=PP_ALIGN.CENTER, colour=col)
            front, top = files[j]
            fw = fh * aspect(front)
            s.shapes.add_picture(jpg(front, 460), Inches(x + 0.1), Inches(y0), height=Inches(fh))
            tw = cw - fw - 0.3
            th = tw / aspect(top)
            s.shapes.add_picture(jpg(top), Inches(x + 0.1 + fw + 0.1), Inches(y0 + fh - th), width=Inches(tw))
            for i, t in enumerate(lines[j]):
                c.label(s, t, Inches(x + 0.1 + fw + 0.1), Inches(y0 + 0.2 + i * 0.36), Inches(tw), size=16 if i == 0 else 14,
                        bold=(i == 0), align=PP_ALIGN.LEFT, colour=col if i == 0 else c.INK)
        conclude(s, conclusion if part == 0 else (conclusion2 or conclusion), size=18, top=6.25)
        out.append(s)
    return out


def states_row_slide(prs, heading, states, conclusion, notes, fh=3.0):
    """User style (10-29): label above each front+top pair, energy below in bold 15 pt (red = key value)."""
    s = start(prs, heading, notes)
    n = len(states)
    cw, x0 = 12.27 / n, 0.53
    for j, st in enumerate(states):
        x = x0 + j * cw
        c.label(s, st["label"], Inches(x), Inches(0.85), Inches(cw), size=15, align=PP_ALIGN.CENTER)
        fw = fh * aspect(st["front"])
        tw = min(cw - 0.25 - fw, 1.9)
        th = tw / aspect(st["top"])
        gx = x + (cw - fw - 0.1 - tw) / 2
        s.shapes.add_picture(jpg(st["front"], 520), Inches(gx), Inches(1.30), height=Inches(fh))
        s.shapes.add_picture(jpg(st["top"]), Inches(gx + fw + 0.1), Inches(1.30 + fh - th), width=Inches(tw))
        c.label(s, st["energy"], Inches(x), Inches(1.30 + fh + 0.12), Inches(cw), size=15, align=PP_ALIGN.CENTER,
                colour=c.RED if st.get("key") else c.INK)
        for i, t in enumerate(st.get("lines", [])):
            c.label(s, t, Inches(x), Inches(1.30 + fh + 0.45 + i * 0.3), Inches(cw), size=13, bold=False,
                    align=PP_ALIGN.CENTER)
    conclude(s, conclusion, size=18, top=6.35)
    return s


def set_text(shape, text):
    """Replace the text of a text box, keeping the first run's formatting."""
    tf = shape.text_frame
    p0 = tf.paragraphs[0]
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    runs = p0.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    runs[0].text = text


def set_notes(slide, en, cn):
    slide.notes_slide.notes_text_frame.text = en + "\n\n" + cn


# ---------------------------------------------------------------- new slides
def s_summary(prs):
    s = start(prs, "Summary: first C–H cleavage of CH₄ on four models", (
        "This is a written report, so each slide carries its own explanation. Since the last deck, the CI-NEB on "
        "Rh(111) has converged and its climbing image has one imaginary mode along the breaking C–H bond, giving "
        "0.714 eV. The CI-NEB on the Ce₄O₆ layer has converged. A layer O takes the H at about +1.34 eV, CH₃ then sits "
        "on a Ce, and in a later step CH₃ binds an O. The cluster-on-Rh band is still running and follows the same "
        "order. On Ce₂O₃/CeO₂ without Rh the CH₃ does not bind the oxide and leaves as a radical.",
        "这是一份书面汇报，每页自带说明。上次 deck 之后：Rh(111) 的 CI-NEB 收敛，爬坡像只有一个沿断裂 C–H 的虚频，"
        "能垒 0.714 eV。Ce₄O₆ 层的 CI-NEB 收敛：层上的 O 在约 +1.34 eV 处夺走 H，CH₃ 先停在 Ce 上，后一步再与 O 成键。"
        "团簇/Rh 的带还在跑，顺序相同。没有 Rh 的 Ce₂O₃/CeO₂ 上 CH₃ 接不到氧化物上，以自由基离开。"))
    items = [
        [("A  Rh(111): ", "nb"), ("CI-NEB converged. ", ""), ("Eₐ = 0.714 eV", "b"),
         (", ΔE = +0.264 eV. One imaginary mode along the breaking C–H (925i cm⁻¹).", "")],
        [("B  Ce₄O₆ layer/Rh(111): ", "nb"), ("CI-NEB converged. A layer O takes the H at ", ""), ("≈ +1.34 eV", "b"),
         (". CH₃ stays on a Ce (+1.31 to +1.36 eV), then binds an O to give CH₃O* + H*_O (+0.315 eV).", "")],
        [("C  Ce₂O₃ cluster/Rh(111): ", "nb"), ("ordinary NEB running (53 steps). A cluster O takes the H, CH₃ sits on "
                                              "a Ce (", ""), ("+1.00 to +1.04 eV", "b"),
         ("), then moves to the perimeter Rh (FS +0.557 eV).", "")],
        [("D  Ce₂O₃/CeO₂(111), no Rh: ", "nb"), ("the cluster O takes the H and CH₃ leaves as a free radical (", ""),
         ("+0.95 eV", "b"), ("). CH₃O* + H*_O lies at −1.18 eV.", "")],
        [("On every oxide-containing model the H goes to a lattice O. A Ce of the Rh-supported oxide holds the CH₃, "
          "whereas the unsupported oxide in D does not.", "n")],
    ]
    text_panel(s, items, 0.53, 0.95, 12.27, size=18, spacing=14)
    conclude(s, "Status 23 Nov 2026: A and B done (CI-NEB + frequency). C ordinary NEB running. D end states done.",
             size=18, top=6.3)


def s_params(prs):
    rows = [
        ["ENCUT (eV)", "450", "450", "450", "450"],
        ["ISPIN", "2", "2", "2", "2"],
        ["MAGMOM", "Not set", "Ce 1, others 0 (A: not set)", "As the band", "Not set"],
        ["U (LDAUU)", "5 eV on Ce 4f (B, C, D)", "5 eV on Ce 4f (B, C)", "As the band", "Not set"],
        ["ISMEAR / SIGMA", "1 / 0.10", "1 / 0.10", "1 / 0.10", "0 / 0.05"],
        ["EDIFF (eV)", "1E-5", "1E-5", "1E-7", "1E-5"],
        ["IBRION / NSW", "2 / 400", "3 (FIRE, IOPT 7) / 500", "5, NFREE 2, POTIM 0.015", "2 / 150"],
        ["EDIFFG (eV Å⁻¹)", "−0.02", "−0.05", "—", "−0.02"],
        ["Band", "—", "6 images, LCLIMB F → T", "C + 4 H displaced", "—"],
        ["k-mesh", "Γ 4 × 4 × 1", "Γ 4 × 4 × 1", "Γ 4 × 4 × 1", "Γ 1 × 1 × 1"],
    ]
    ks.table_slide(prs, "INCAR: key parameters",
                   ["Tag", "Relaxation (A–D)", "NEB / CI-NEB", "Frequency", "CH₄(g)"], rows,
                   "NEB and CI-NEB use the relaxation physics. Frequencies are taken at the climbing image.",
                   widths=[1.2, 1.45, 2.2, 1.6, 0.85], row_h=0.40, top=0.95,
                   under_table="Energies are E₀ (σ → 0) of the converged relaxations and band images.",
                   notes=("The physics is the same in every step. ENCUT is 450 eV, ISPIN is 2 and U = 5 eV acts on Ce 4f "
                          "only. Relaxations stop at 0.02 eV/Å. The bands use six images, the FIRE optimiser and stop "
                          "at 0.05 eV/Å. The ordinary NEB is run first and the climbing image is switched on only "
                          "afterwards. For the oxide bands each Ce starts with a moment of 1 μB so that every image keeps "
                          "the Ce³⁺ count of its end states. The frequency runs displace C and the four H by ±0.015 Å "
                          "with all other atoms fixed.",
                          "各步物理设置一致：ENCUT 450 eV，ISPIN 2，U = 5 eV 只加在 Ce 4f 上。弛豫收敛到 0.02 eV/Å。"
                          "NEB 用 6 个像、FIRE 优化器，收敛到 0.05 eV/Å，先跑普通 NEB，再打开爬坡像。氧化物体系的带上每个 Ce 初始磁矩 1 μB，"
                          "保证每个像的 Ce³⁺ 个数与端点一致。频率计算只位移 C 和 4 个 H（±0.015 Å），其余原子固定。"))


def s_A_profile(prs):
    def draw(fig):
        ax = fig.add_axes([0.13, 0.15, 0.84, 0.80])
        x = np.arange(8)
        ax.plot(x, A_ORD, "--o", color="#7F8C8D", mfc="white", ms=8, lw=1.6, label="Ordinary NEB")
        ax.plot(x, A_CI, "-o", color=COL["A"], ms=9, mec="k", mew=0.6, lw=2.2, label="CI-NEB")
        ax.annotate("+0.714", (5, 0.714), (5.25, 0.74), color=c_hex("r"), fontsize=16, fontweight="bold")
        ax.annotate("+0.623", (5, 0.623), (4.15, 0.60), color="#555555", fontsize=15)
        ax.annotate("+0.264", (7, 0.264), (6.55, 0.33), color=COL["A"], fontsize=15)
        ax.axhline(0, color="#888888", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(LBL)
        ax.set_xlim(-0.4, 7.6)
        ax.set_ylim(-0.08, 0.86)
        ax.set_xlabel("Image")
        ax.set_ylabel("E − E(IS) (eV)")
        ax.legend(loc="upper left")
    s = start(prs, "Model A, Rh(111): CI-NEB of CH₄* → CH₃* + H*", (
        "The grey line is the converged ordinary NEB and the blue line the CI-NEB started from it. Switching on the "
        "climbing image moves image five to the saddle and raises it from 0.623 to 0.714 eV. The reaction energy stays "
        "at +0.264 eV. At the transition state the breaking C–H is stretched to 1.55 Å. C sits 2.20 Å above the Rh "
        "top atom and the leaving H is 1.65 Å from the same Rh. This is the classic oxidative insertion of one Rh atom "
        "into the C–H bond. Every image is non-magnetic and the largest force is 0.049 eV/Å.",
        "灰线是已收敛的普通 NEB，蓝线是由它出发的 CI-NEB。打开爬坡像后第 5 像移到鞍点，能量从 0.623 升到 0.714 eV，"
        "反应能仍为 +0.264 eV。过渡态里断裂的 C–H 拉长到 1.55 Å，C 在 Rh 顶位上方 2.20 Å，离去的 H 与同一个 Rh 相距 1.65 Å，"
        "即单个 Rh 原子插入 C–H 键的典型构型。所有像无磁性，最大力 0.049 eV/Å。"))
    pic_stream(s, fig_png(draw, 7.2, 4.9), 0.45, 0.95, 7.2)
    text_panel(s, [
        [("CI-NEB", "nb")],
        [("Eₐ = ", ""), ("0.714 eV", "rb"), (" (image 5)", "")],
        [("ΔE = +0.264 eV", "")],
        [("Fₘₐₓ = 0.049 eV/Å on all images", "")],
        [("Transition state", "nb")],
        [("C–H 1.55 Å (IS 1.10 Å)", "")],
        [("C–Rh 2.20 Å, H–Rh 1.65 Å", "")],
        [("Same Rh atom binds C and H", "")],
    ], 7.95, 1.05, 4.9, size=17, spacing=6)
    conclude(s, "The first C–H cleavage on Rh(111) has a barrier of 0.714 eV at a single-Rh insertion state.")


def c_hex(k):
    return {"r": RED_HEX, "n": NAVY_HEX}[k]


def s_A_images(prs):
    files = [(os.path.join(IMG, "A%02d_front.png" % j), os.path.join(IMG, "A%02d_top.png" % j)) for j in range(8)]
    heads = ["IS", "Image 1", "Image 2", "Image 3", "Image 4", "Image 5", "Image 6", "FS"]
    subs = ["CH₄*", "", "", "", "", "TS", "", "CH₃* + H*"]
    lines = [["%+.3f eV" % e, "C–H %.2f Å" % a, "C–Rh %.2f Å" % b, "H–Rh %.2f Å" % h]
             for e, a, b, h in zip(A_CI, A_GEO["CH"], A_GEO["CRh"], A_GEO["HRh"])]
    lines[0][0] = "0.000 eV"
    band_images_slide(prs, "Model A, Rh(111): CI-NEB images", files, heads, subs, lines, 5,
                      "CH₄ approaches one Rh top atom. C–H stays at 1.10–1.14 Å up to image 4.", (
                          "The eight panels show the CI-NEB band, each with the front view of the real cell and the "
                          "top view. Methane approaches one Rh top atom from 3.99 Å, and the C–H bond stays at 1.10 to "
                          "1.14 Å up to image four. At image five, the transition state, C–H is 1.55 Å and both C and "
                          "H bind the same Rh. After the saddle the H moves into the neighbouring fcc hollow and CH₃ "
                          "stays on the top site at 2.09 Å. The band is smooth, with no jumps between images.",
                          "八列是 CI-NEB 各像，上面是真实晶胞的正视图，下面是俯视图。甲烷从 3.99 Å 处靠近一个 Rh 顶位原子，"
                          "到第 4 像 C–H 仍为 1.10–1.14 Å。第 5 像即过渡态，C–H 1.55 Å，C 和 H 都与同一个 Rh 成键。"
                          "越过鞍点后 H 进入相邻 fcc 空位，CH₃ 留在顶位（2.09 Å）。整条带平滑，像与像之间没有跳变。"),
                      conclusion2="Image 5 is the saddle, C–H 1.55 Å. H then moves to the fcc hollow and CH₃ stays on top.",
                      notes2=("The second half of the band starts at image four, where C is 2.61 Å above the Rh top atom. "
                              "Image five is the climbing image and the transition state, 0.714 eV above methane, with "
                              "C–H 1.55 Å and H 1.65 Å from the same Rh. In image six the bond is broken, C–H 2.31 Å, and "
                              "the H moves toward the fcc hollow. The final state has CH₃ on the top site at 2.09 Å and H in "
                              "the fcc hollow, 0.264 eV above methane.",
                              "带的后半段从第 4 像开始，C 在 Rh 顶位原子上方 2.61 Å。第 5 像是爬坡像也是过渡态，比甲烷高 0.714 eV，"
                              "C–H 1.55 Å，H 离同一个 Rh 1.65 Å。第 6 像键已断开（C–H 2.31 Å），H 向 fcc 空位移动。末态 CH₃ 在顶位（2.09 Å），"
                              "H 在 fcc 空位，比甲烷高 0.264 eV。"))


def s_A_freq(prs):
    rows = [["1–3", "3093, 3055, 2971", "C–H stretches of CH₃"],
            ["4–10", "1749 to 417", "CH₃ deformations, Rh–H modes"],
            ["11–12", "104, 97", "CH₃ frustrated translations"],
            ["13–14", "42i, 85i", "CH₃ rotation against the fixed Rh"],
            ["15", "925i", "Breaking C–H: H moves along C → H, C moves back"]]
    ks.table_slide(prs, "Model A: frequencies at the climbing image",
                   ["Modes", "ν (cm⁻¹)", "Character"], rows,
                   "The 925i cm⁻¹ mode is the reaction coordinate. The climbing image is the C–H cleavage saddle.",
                   widths=[0.8, 1.3, 2.6], highlight=("15", "ν (cm⁻¹)"), top=1.0,
                   under_table="C and 4 H displaced by ±0.015 Å (IBRION 5, NFREE 2), 36 Rh fixed, EDIFF 1E-7.",
                   notes=("The finite-difference frequencies use only C and the four H, with all 36 Rh fixed. Of the "
                          "fifteen modes, one large imaginary mode at 925i cm⁻¹ moves the transferring H along the C to "
                          "H direction while C moves back. This is the reaction coordinate of the C–H cleavage. The two "
                          "small imaginary modes, 42i and 85i cm⁻¹, are rotations of the CH₃ group against the frozen "
                          "metal. Modes this soft are common in partial Hessians and do not belong to the reaction "
                          "coordinate. The climbing image is therefore the saddle of the first C–H cleavage.",
                          "有限差分频率只位移 C 和 4 个 H，36 个 Rh 全部固定。15 个模式中，925i cm⁻¹ 这个大虚频让转移的 H "
                          "沿 C→H 方向运动、C 反向运动，就是 C–H 断裂的反应坐标。42i 和 85i cm⁻¹ 两个小虚频是 CH₃ 相对固定金属的转动，"
                          "部分 Hessian 中常见这类软模，不属于反应坐标。因此爬坡像就是首次 C–H 断裂的鞍点。"))


def s_A_lit(prs):
    entry = {"file": "wang12_fig11.png", "reference": "B. Wang, L. Song, R. Zhang, Appl. Surf. Sci. 258, 3714 (2012), Fig. 11"}
    s = start(prs, "Literature: CH₄ → CH₃ + H on Rh(111)", (
        "Wang and co-workers computed methane dehydrogenation on three Rh surfaces. On Rh(111) the first transition "
        "state is 79.4 kJ/mol, which is 0.82 eV, and CH₃ + H lies 11.3 kJ/mol, 0.12 eV, above methane. Our CI-NEB "
        "gives 0.714 eV and +0.264 eV on the same surface. The barrier agrees within about 0.1 eV. Our reaction energy "
        "is higher because CH₃ and H are in neighbouring sites of one p(3×3) cell rather than separated.",
        "Wang 等人计算了三种 Rh 表面上的甲烷脱氢。Rh(111) 上第一个过渡态为 79.4 kJ/mol 即 0.82 eV，CH₃ + H 比甲烷高 "
        "11.3 kJ/mol 即 0.12 eV。我们在同一表面上的 CI-NEB 给出 0.714 eV 和 +0.264 eV，能垒相差约 0.1 eV。"
        "我们的反应能偏高，是因为 CH₃ 和 H 在同一个 p(3×3) 胞的相邻位点，而不是分开的。"))
    path = os.path.join(LIT29, entry["file"])
    h = 4.6
    s.shapes.add_picture(path, Inches(0.53), Inches(0.95), height=Inches(h))
    c.source(s, entry["reference"], top=Inches(5.65))
    text_panel(s, [
        [("Rh(111), TS1", "nb")],
        [("Wang 2012: 79.4 kJ/mol = ", ""), ("0.82 eV", "b")],
        [("This work: ", ""), ("0.714 eV", "rb")],
        [("CH₃ + H", "nb")],
        [("Wang 2012: +0.12 eV", "")],
        [("This work: +0.264 eV", "")],
    ], 7.0, 1.2, 5.6, size=18, spacing=8)
    conclude(s, "The Rh(111) barrier agrees with the literature value within 0.1 eV.", top=6.2)


def s_B_states(prs):
    st = [
        {"label": "IS: CH₄* over the layer", "front": os.path.join(BSIT, "B5b_CH4_toB4_fromB2_front.png"),
         "top": os.path.join(BSIT, "B5b_CH4_toB4_fromB2_top.png"), "energy": "E_ads −0.11 eV",
         "lines": ["C–Ce 4.21 Å", "4 Ce³⁺"]},
        {"label": "FS: CH₃O* + H*_O (adjacent O)", "front": os.path.join(BSIT, "B14_CH3O43_HO45_fromB5b_front.png"),
         "top": os.path.join(BSIT, "B14_CH3O43_HO45_fromB5b_top.png"), "energy": "ΔE +0.315 eV", "key": True,
         "lines": ["C–O 1.42 Å", "4 Ce³⁺"]},
        {"label": "CH₃O* + H*_O (second O)", "front": os.path.join(BSIT, "B12_CH3Os_HOs_fromB5b_front.png"),
         "top": os.path.join(BSIT, "B12_CH3Os_HOs_fromB5b_top.png"), "energy": "ΔE +0.611 eV",
         "lines": ["C–O 1.43 Å", "4 Ce³⁺"]},
    ]
    states_row_slide(prs, "Model B, Ce₄O₆ layer/Rh(111): end states", st,
                     "On the layer, CH₃ ends on a lattice O as methoxy, +0.315 eV above CH₄*.", (
                         "All three states are on the lower layer registry and keep four Ce³⁺. Methane adsorbs above the "
                         "layer with −0.11 eV relative to the clean layer and gas-phase methane. The NEB final state puts "
                         "the H on the O next to the methane and the CH₃ on the neighbouring O as methoxy, with C–O 1.42 Å. "
                         "It is 0.315 eV above the initial state. Methoxy on the second O is 0.611 eV above. No state with "
                         "CH₃ on Rh is accessible, because the layer covers the Rh surface.",
                         "三个态都在较低的层位置上，均为 4 个 Ce³⁺。甲烷在层上方吸附，相对干净层加气相甲烷为 −0.11 eV。"
                         "NEB 末态里 H 在甲烷旁边的 O 上，CH₃ 落在相邻 O 上成甲氧基，C–O 1.42 Å，比初态高 0.315 eV。"
                         "甲氧基在第二个 O 上时高 0.611 eV。层覆盖了 Rh 表面，所以没有 CH₃ 落到 Rh 上的态。"))


def s_B_profile(prs):
    def draw(fig):
        x = np.arange(8)
        ax = fig.add_axes([0.085, 0.15, 0.40, 0.80])
        ax.plot(x, B_CI, "-s", color=COL["B"], ms=9, mec="k", mew=0.6, lw=2.2)
        for j, dx, dy, ha in [(2, -0.15, 0.05, "right"), (3, 0, 0.07, "center"), (5, 0, 0.07, "center"),
                              (7, -0.18, 0.0, "right")]:
            ax.text(j + dx, B_CI[j] + dy, "%+.3f" % B_CI[j], ha=ha, fontsize=14, color=RED_HEX if j == 3 else INK_HEX)
        ax.axhline(0, color="#888888", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(LBL)
        ax.set_xlim(-0.4, 7.4)
        ax.set_ylim(-0.1, 1.6)
        ax.set_xlabel("Image")
        ax.set_ylabel("E − E(IS) (eV)")
        bx = fig.add_axes([0.585, 0.15, 0.40, 0.80])
        for key, lab, col, mk in [("CH", "C–H (breaking)", "#2C2C2C", "o"), ("HO", "H–O (acceptor)", "#7D3C98", "s"),
                                  ("CCe", "C–Ce", "#B7950B", "^"), ("CO", "C–O (methoxy)", "#C0392B", "D")]:
            bx.plot(x, [B_D["%02d" % j][key] for j in range(8)], "-" + mk, color=col, ms=8, mec="k", mew=0.5, lw=1.8,
                    label=lab)
        bx.set_xticks(x)
        bx.set_xticklabels(LBL)
        bx.set_xlim(-0.4, 7.4)
        bx.set_ylim(0.7, 5.2)
        bx.set_xlabel("Image")
        bx.set_ylabel("Distance (Å)")
        bx.legend(loc="upper left", fontsize=13, ncol=2)
    s = start(prs, "Model B, Ce₄O₆ layer/Rh(111): CI-NEB", (
        "The left panel is the converged CI-NEB energy and the right panel the key distances on the same images. "
        "Between images two and three the C–H bond goes from 1.11 to 1.93 Å and the H binds the acceptor O at 1.02 Å. "
        "The energy rises from +0.106 to +1.332 eV in this step. From image three to five CH₃ stays on a Ce at 2.62 to "
        "2.67 Å with the energy flat at +1.31 to +1.36 eV. Between images five and six CH₃ leaves the Ce and binds an O, "
        "C–O 1.53 Å, and the energy drops to the methoxy final state at +0.315 eV. The band therefore contains two "
        "elementary steps.",
        "左图是收敛的 CI-NEB 能量，右图是同一批像上的关键距离。第 2→3 像之间 C–H 从 1.11 Å 拉到 1.93 Å，H 以 1.02 Å 接到受体 O 上，"
        "能量从 +0.106 升到 +1.332 eV。第 3–5 像 CH₃ 停在一个 Ce 上（2.62–2.67 Å），能量平台 +1.31 至 +1.36 eV。"
        "第 5→6 像 CH₃ 离开 Ce 与 O 成键（C–O 1.53 Å），能量降到甲氧基末态 +0.315 eV。这条带包含两个基元步骤。"))
    pic_stream(s, fig_png(draw, 12.3, 4.6), 0.5, 0.95, 12.3)
    text_panel(s, [[("Step 1 (images 2 → 3): ", "nb"), ("C–H breaks, H → O, CH₃ on Ce, ", ""), ("≈ +1.34 eV", "rb"),
                    (".  ", ""), ("Step 2 (5 → 6): ", "nb"), ("CH₃ moves Ce → O.", "")]],
               0.53, 5.62, 12.27, size=16)
    conclude(s, "On the layer, C–H cleavage costs about 1.34 eV. CH₃O* forms in a separate second step.", top=6.3)


def s_B_images(prs):
    files = [(os.path.join(BREN, "B%02d_front.png" % j), os.path.join(BREN, "B%02d_top.png" % j)) for j in range(8)]
    heads = ["IS", "Image 1", "Image 2", "Image 3", "Image 4", "Image 5", "Image 6", "FS"]
    subs = ["CH₄*", "", "", "CH₃–Ce + H*_O", "", "climbing", "", "CH₃O* + H*_O"]
    lines = []
    for j in range(8):
        d = B_D["%02d" % j]
        lines.append(["%+.3f eV" % B_CI[j] if j else "0.000 eV", "C–H %.2f Å" % d["CH"], "H–O %.2f Å" % d["HO"],
                      "C–Ce %.2f Å" % d["CCe"], "C–O %.2f Å" % d["CO"]])
    lines[1][0] = "0.000 eV"
    band_images_slide(prs, "Model B, Ce₄O₆ layer/Rh(111): CI-NEB images", files, heads, subs, lines, 3,
                      "Between images 2 and 3 the C–H breaks: H binds the O and CH₃ binds a Ce.", (
                          "These are the images of the converged CI-NEB on the layer. Methane approaches a Ce of the "
                          "layer from 4.21 Å. At image three the breaking H already sits on the acceptor O, at 1.02 Å, "
                          "and CH₃ binds the Ce at 2.63 Å. Images three to five keep this CH₃–Ce plus H*_O "
                          "configuration. At image six CH₃ leaves the Ce and binds a neighbouring O at 1.53 Å, and the "
                          "final state is methoxy plus a hydroxyl H. The image spacing is 1.44 to 1.46 Å, so the C–H "
                          "breaking step lies between two images.",
                          "这是层上收敛 CI-NEB 的各像。甲烷从 4.21 Å 处靠近层上的一个 Ce。第 3 像时断开的 H 已经在受体 O 上（1.02 Å），"
                          "CH₃ 与 Ce 成键（2.63 Å）。第 3–5 像保持 CH₃–Ce 加 H*_O 的构型。第 6 像 CH₃ 离开 Ce，以 1.53 Å 接到相邻 O 上，"
                          "末态为甲氧基加羟基 H。像间距 1.44–1.46 Å，所以 C–H 断裂这一步落在两个像之间。"),
                      conclusion2="CH₃ stays on the Ce up to image 5 and binds a lattice O from image 6 (C–O 1.53 Å).",
                      notes2=("In images four and five the H is already on the O at 0.97 to 0.98 Å and the CH₃ stays on "
                              "the Ce at 2.62 to 2.67 Å. The energy stays at +1.31 to +1.36 eV. Image five is the climbing "
                              "image. Between images five and six the CH₃ leaves the Ce and binds a neighbouring O, C–O "
                              "1.53 Å, and the energy falls to +1.05 eV. The final state is methoxy, C–O 1.42 Å, at +0.315 eV.",
                              "第 4、5 像中 H 已在 O 上（0.97–0.98 Å），CH₃ 停在 Ce 上（2.62–2.67 Å），能量维持在 +1.31 至 +1.36 eV。"
                              "第 5 像是爬坡像。第 5→6 像之间 CH₃ 离开 Ce 与相邻 O 成键（C–O 1.53 Å），能量降到 +1.05 eV。"
                              "末态为甲氧基（C–O 1.42 Å），+0.315 eV。"))


def s_B_freq(prs):
    rows = [["Climbing image (5)", "CH₃–Ce + H*_O, +1.355 eV", "No imaginary mode, lowest 28.5 cm⁻¹"],
            ["Step 1, images 2 → 3", "C–H 1.11 → 1.93 Å, H–O 2.16 → 1.02 Å", "Spline maximum +1.343 eV"],
            ["Plateau, images 3–5", "C–Ce 2.62–2.67 Å", "+1.31 to +1.36 eV"],
            ["Step 2, images 5 → 6", "C–O 3.00 → 1.53 Å", "Energy falls to +1.05 eV"],
            ["All images", "4 Ce³⁺, |m(C, H)| ≤ 0.01 μB", "Fₘₐₓ ≤ 0.041 eV/Å"]]
    ks.table_slide(prs, "Model B: climbing image and reading of the band",
                   ["Part of the band", "Geometry", "Result"], rows,
                   "The climbing image is a CH₃–Ce + H*_O intermediate. The C–H barrier is ≈ 1.34 eV from step 1.",
                   widths=[1.4, 2.2, 2.0], highlight=("Step 1, images 2 → 3", "Result"), top=1.0,
                   under_table="Frequency of image 5: C + 4 H displaced, all O, Ce and Rh fixed (IBRION 5, NFREE 2).",
                   notes=("The climbing image of B sits on the CH₃–Ce plateau. Its frequencies, with C and the four H "
                          "displaced, are all real, the lowest at 28.5 cm⁻¹. So in the C and H coordinates image five "
                          "is a minimum, an intermediate, and not the C–H saddle. The C–H bond breaks between images two "
                          "and three, where the spline of the band peaks at +1.343 eV. Because the O that binds CH₃ in "
                          "step two was fixed in the frequency run, this run does not test the methoxy-forming step. "
                          "Every image keeps four Ce³⁺ and the C and H carry no moment.",
                          "B 的爬坡像落在 CH₃–Ce 平台上。只位移 C 和 4 个 H 的频率全为实频，最低 28.5 cm⁻¹，"
                          "所以在 C、H 坐标上第 5 像是极小点，是中间体，不是 C–H 断裂的鞍点。C–H 断在第 2 和第 3 像之间，"
                          "带的样条在那里取极大 +1.343 eV。第二步中与 CH₃ 成键的 O 在频率计算里是固定的，所以这次计算不检验甲氧基生成这一步。"
                          "每个像都保持 4 个 Ce³⁺，C 和 H 上没有磁矩。"))


def s_C_profile(prs):
    def draw(fig):
        x = np.arange(8)
        ax = fig.add_axes([0.085, 0.15, 0.40, 0.80])
        ax.plot(x, A_CI, "-o", color=COL["A"], ms=7, lw=1.4, alpha=0.55, label="A, CI-NEB")
        ax.plot(x, C_NOW, "--^", color=COL["C"], ms=10, mfc="white", mec=COL["C"], mew=1.8, lw=2.2,
                label="C, NEB step 53")
        for j in (3, 5, 7):
            ax.text(j, C_NOW[j] + 0.06, "%+.2f" % C_NOW[j], ha="center", fontsize=14,
                    color=RED_HEX if j == 5 else INK_HEX)
        ax.axhline(0, color="#888888", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(LBL)
        ax.set_xlim(-0.4, 7.4)
        ax.set_ylim(-0.1, 1.35)
        ax.set_xlabel("Image")
        ax.set_ylabel("E − E(IS) (eV)")
        ax.legend(loc="upper left", fontsize=14)
        bx = fig.add_axes([0.585, 0.15, 0.40, 0.80])
        for key, lab, col, mk in [("CH", "C–H (breaking)", "#2C2C2C", "o"), ("HO", "H–O (cluster O)", "#7D3C98", "s"),
                                  ("CCe", "C–Ce", "#B7950B", "^"), ("CRh", "C–Rh", "#1F4E9A", "D")]:
            bx.plot(x, C_GEO[key], "-" + mk, color=col, ms=8, mec="k", mew=0.5, lw=1.8, label=lab)
        bx.set_xticks(x)
        bx.set_xticklabels(LBL)
        bx.set_xlim(-0.4, 7.4)
        bx.set_ylim(0.6, 6.2)
        bx.set_xlabel("Image")
        bx.set_ylabel("Distance (Å)")
        bx.legend(loc="upper left", fontsize=13, ncol=2)
    s = start(prs, "Model C, Ce₂O₃ cluster/Rh(111): ordinary NEB (running)", (
        "This is the ordinary NEB on the cluster model at step 53, read on 23 November. It is not yet converged. The "
        "largest force is 0.84 eV/Å on image three, where C–H is 1.19 Å and the H is 1.86 Å from the cluster O. By image "
        "four the H is on the O and CH₃ binds a Ce at 2.78 Å, at +1.00 eV. Image five is the highest at +1.04 eV. CH₃ "
        "then moves to the perimeter Rh, C–Rh 2.28 Å at image six, and the final state is +0.557 eV. All six images keep "
        "two Ce³⁺, the same as both end states. The order of events is the same as on the layer.",
        "这是团簇模型普通 NEB 在 11 月 23 日第 53 步的读数，尚未收敛。最大力 0.84 eV/Å 在第 3 像，那里 C–H 1.19 Å，"
        "H 离团簇 O 1.86 Å。到第 4 像 H 已在 O 上，CH₃ 以 2.78 Å 与 Ce 成键，能量 +1.00 eV。第 5 像最高，+1.04 eV。"
        "随后 CH₃ 移到周界 Rh（第 6 像 C–Rh 2.28 Å），末态 +0.557 eV。六个像都保持 2 个 Ce³⁺，与两个端点一致。"
        "事件顺序与层上相同。"))
    pic_stream(s, fig_png(draw, 12.3, 4.6), 0.5, 0.95, 12.3)
    text_panel(s, [[("Step 53, not converged: ", "nb"), ("Fₘₐₓ 0.84 eV/Å (image 3). Highest image ", ""),
                    ("+1.04 eV", "rb"), (". 2 Ce³⁺ on every image (|m| 2.02–2.04 μB).", "")]],
               0.53, 5.62, 12.27, size=17)
    conclude(s, "On the cluster, H goes to O and CH₃ passes over a Ce before it reaches the perimeter Rh.", top=6.3)


def s_C_images(prs):
    files = [(os.path.join(IMG, "C%02d_front.png" % j), os.path.join(IMG, "C%02d_top.png" % j)) for j in range(8)]
    heads = ["IS", "Image 1", "Image 2", "Image 3", "Image 4", "Image 5", "Image 6", "FS"]
    subs = ["CH₄*", "", "", "", "CH₃–Ce + H*_O", "", "", "CH₃*(Rh) + H*_O"]
    lines = [["%+.3f eV" % e if j else "0.000 eV", "C–H %.2f Å" % a, "H–O %.2f Å" % b, "C–Ce %.2f Å" % ce,
              "C–Rh %.2f Å" % rh]
             for j, (e, a, b, ce, rh) in enumerate(zip(C_NOW, C_GEO["CH"], C_GEO["HO"], C_GEO["CCe"], C_GEO["CRh"]))]
    band_images_slide(prs, "Model C, Ce₂O₃ cluster/Rh(111): NEB images", files, heads, subs, lines, 5,
                      "CH₄ at the perimeter turns one C–H toward the cluster O. Image 3 is at C–H 1.19 Å.", (
                          "The panels show the current images of the cluster band. Methane starts at the cluster "
                          "perimeter with one C–H pointing at the cluster O. The H transfers to that O between images "
                          "three and four. CH₃ first binds a Ce of the cluster at 2.69 to 2.78 Å in images four and five. "
                          "It then drops onto the perimeter Rh, C–Rh 2.28 Å at image six and 2.10 Å in the final state. "
                          "The band is still relaxing, so the image energies and positions will change.",
                          "这是团簇带当前各像。甲烷起始在团簇周界，一根 C–H 指向团簇 O。H 在第 3 和第 4 像之间转移到这个 O 上。"
                          "第 4、5 像中 CH₃ 先与团簇的 Ce 成键（2.69–2.78 Å），随后落到周界 Rh 上：第 6 像 C–Rh 2.28 Å，末态 2.10 Å。"
                          "带还在弛豫，各像的能量和位置还会变。"),
                      conclusion2="The H is on the cluster O from image 4. CH₃ goes from Ce to the perimeter Rh at image 6.",
                      notes2=("From image four the H sits on the cluster O at 0.98 Å. CH₃ binds a Ce of the cluster at 2.78 "
                              "and 2.69 Å in images four and five, the highest part of the current band at +1.00 and +1.04 eV. "
                              "In image six CH₃ moves onto the perimeter Rh, 2.28 Å, and the energy falls to +0.81 eV. The "
                              "final state is CH₃ on the perimeter Rh at 2.10 Å, +0.557 eV.",
                              "从第 4 像起 H 以 0.98 Å 停在团簇 O 上。第 4、5 像中 CH₃ 与团簇的 Ce 成键（2.78、2.69 Å），"
                              "是当前带的最高段，+1.00 和 +1.04 eV。第 6 像 CH₃ 移到周界 Rh 上（2.28 Å），能量降到 +0.81 eV。"
                              "末态 CH₃ 在周界 Rh 上（2.10 Å），+0.557 eV。"))


def s_D_states(prs):
    st = [
        {"label": "IS: CH₄*", "front": os.path.join(IMG, "D9_front.png"), "top": os.path.join(IMG, "D9_top.png"),
         "energy": "E_ads −0.06 eV", "lines": ["C–Ce 3.81 Å", "2 Ce³⁺"]},
        {"label": "CH₃• + H*_O", "front": os.path.join(IMG, "D11_front.png"), "top": os.path.join(IMG, "D11_top.png"),
         "energy": "ΔE +0.95 eV", "key": True, "lines": ["C–Ce 4.04 Å, planar CH₃", "3 Ce³⁺"]},
        {"label": "CH₃ placed on Ce + H*_O", "front": os.path.join(IMG, "D13_front.png"),
         "top": os.path.join(IMG, "D13_top.png"), "energy": "ΔE +0.94 eV",
         "lines": ["C–Ce 2.55 → 3.18 Å", "3 Ce³⁺"]},
        {"label": "CH₃O* + H*_O", "front": os.path.join(IMG, "D12_front.png"), "top": os.path.join(IMG, "D12_top.png"),
         "energy": "ΔE −1.18 eV", "lines": ["C–O 1.42 Å", "4 Ce³⁺"]},
    ]
    states_row_slide(prs, "Model D, Ce₂O₃/CeO₂(111): first C–H cleavage products", st,
                     "Without Rh, CH₃ does not bind Ce and leaves as a radical, +0.95 eV above CH₄*.", (
                         "All states are on the D10 cluster and energies are relative to the methane state. When the "
                         "cluster O takes one H, the CH₃ relaxes away from the Ce to 4.04 Å and becomes a planar radical. "
                         "This state is 0.95 eV above methane and carries three Ce³⁺, one more than the parent. Starting "
                         "the CH₃ on the Ce at 2.55 Å gives the same result, 3.18 Å and +0.94 eV. Only methoxy on the "
                         "cluster O is lower, at −1.18 eV, and reaching it needs a second step. On B the Ce of the "
                         "Rh-supported layer holds CH₃ at 2.63 Å.",
                         "所有态都在 D10 团簇上，能量相对甲烷态。团簇 O 拿走一个 H 后，CH₃ 弛豫离开 Ce 到 4.04 Å，成为平面自由基。"
                         "这个态比甲烷高 0.95 eV，有 3 个 Ce³⁺，比母体多一个。把 CH₃ 起始放在 Ce 上（2.55 Å）结果相同，3.18 Å、+0.94 eV。"
                         "只有甲氧基在团簇 O 上更低，−1.18 eV，但要第二步才能到达。B 上 Rh 负载的层中 Ce 以 2.63 Å 接住 CH₃。"), fh=3.6)


def s_endpoints(prs):
    rows = [["A: Rh(111)", "−0.017", "CH₃*(top) + H*(fcc)", "+0.264"],
            ["B: layer/Rh", "−0.112", "CH₃O* + H*_O", "+0.315"],
            ["C: cluster/Rh", "−0.088", "CH₃*(perimeter Rh) + H*_O", "+0.557"],
            ["D: cluster/CeO₂", "−0.061", "CH₃• + H*_O", "+0.945"],
            ["D: second step", "−0.061", "CH₃O* + H*_O", "−1.179"]]
    ks.table_slide(prs, "First C–H cleavage: end-state energies",
                   ["Model", "CH₄* E_ads (eV)", "Product", "ΔE (eV)"], rows,
                   "CH₄ is physisorbed on all four models. Only D reaches an exothermic product, after a second step.",
                   widths=[1.3, 1.2, 2.4, 0.9], top=1.0,
                   under_table="E_ads = E(CH₄*) − E(parent) − E(CH₄,g).  ΔE = E(product) − E(CH₄*), same parent and registry.",
                   notes=("This table collects the relaxed end states used for the bands. Methane is physisorbed "
                          "everywhere, between −0.02 and −0.11 eV. The first-cleavage products are endothermic: +0.264 eV "
                          "on Rh, +0.315 eV for methoxy on the layer, +0.557 eV for CH₃ on the perimeter Rh of the "
                          "cluster, and +0.945 eV for the methyl radical on D. Methoxy on D is −1.18 eV, because forming "
                          "the C–O bond reduces two more Ce. It is the product of a second step after the radical forms.",
                          "这张表汇总了各条带所用的弛豫端点。甲烷在所有模型上都是物理吸附，−0.02 到 −0.11 eV。首次断裂的产物都吸热："
                          "Rh 上 +0.264 eV，层上甲氧基 +0.315 eV，团簇周界 Rh 上的 CH₃ +0.557 eV，D 上甲基自由基 +0.945 eV。"
                          "D 上的甲氧基为 −1.18 eV，因为生成 C–O 键又还原了两个 Ce；它是自由基生成之后第二步的产物。"))


def s_kinetics(prs):
    rows = [["A: Rh(111)", "CI-NEB + frequency", "0.714", "+0.264", "TS verified (925i cm⁻¹)"],
            ["B: layer/Rh", "CI-NEB + frequency", "≈ 1.34", "+0.315", "C–H step 2 → 3. CH₃O* forms later"],
            ["C: cluster/Rh", "Ordinary NEB, step 53", "≈ 1.04", "+0.557", "Running, Fₘₐₓ 0.84 eV/Å"],
            ["D: cluster/CeO₂", "End states only", "—", "+0.945", "CH₃ leaves as a radical"]]
    ks.table_slide(prs, "First C–H cleavage: barriers",
                   ["Model", "Method", "Barrier (eV)", "ΔE (eV)", "Status"], rows,
                   "Rh(111) has the lowest C–H barrier. On the oxide models the H goes to lattice O.",
                   widths=[1.3, 1.6, 1.0, 0.8, 2.3], highlight=("A: Rh(111)", "Barrier (eV)"), top=1.0,
                   under_table="Energies relative to each CH₄* initial state. B: spline maximum of the C–H step. C: highest image now.",
                   notes=("On Rh(111) the barrier is 0.714 eV and the saddle is verified by one imaginary mode along the "
                          "C–H bond. On the layer the C–H step costs about 1.34 eV, from the spline maximum between images "
                          "two and three. The climbing image there is an intermediate, so this value is an estimate from "
                          "the band. On the cluster the highest image is now +1.04 eV, while the band is still "
                          "converging. On D there is no band, because the product is a gas-phase methyl radical.",
                          "Rh(111) 上能垒 0.714 eV，鞍点由沿 C–H 的唯一虚频确认。层上 C–H 断裂一步约 1.34 eV，取第 2、3 像之间样条的极大值；"
                          "那里的爬坡像是中间体，所以这个值是由带估计的。团簇上目前最高像 +1.04 eV，带还在收敛。D 上没有做带，因为产物是气相甲基自由基。"))


def s_compare(prs):
    def draw(fig):
        ax = fig.add_axes([0.08, 0.14, 0.56, 0.82])
        x = np.arange(8)
        ax.plot(x, A_CI, "-o", color=COL["A"], ms=9, mec="k", mew=0.6, lw=2.2, label="A  Rh(111), CI-NEB")
        ax.plot(x, B_CI, "-s", color=COL["B"], ms=9, mec="k", mew=0.6, lw=2.2, label="B  Ce$_4$O$_6$/Rh(111), CI-NEB")
        ax.plot(x, C_NOW, "--^", color=COL["C"], ms=10, mfc="white", mec=COL["C"], mew=1.8, lw=2.0,
                label="C  Ce$_2$O$_3$/Rh(111),\n     NEB step 53")
        ax.plot([0, 7], [0, 0.945], "D", color=COL["D"], ms=10, mec="k", mew=0.6,
                label="D  Ce$_2$O$_3$/CeO$_2$(111),\n     end states")
        ax.axhline(0, color="#888888", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(LBL)
        ax.set_xlim(-0.4, 7.4)
        ax.set_ylim(-0.15, 1.55)
        ax.set_xlabel("Image")
        ax.set_ylabel("E − E(IS) (eV)")
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=15, handlelength=1.6)
    s = start(prs, "First C–H cleavage: energy along the four paths", (
        "All four paths are drawn on one energy scale, each relative to its own methane state. Rh(111) has the lowest "
        "barrier, 0.714 eV. On the layer the energy jumps when the H reaches the O, to about 1.33 eV, and stays on a "
        "plateau while CH₃ sits on Ce. The cluster band, still converging, follows the same pattern at about 1.0 eV. "
        "D has only end states, the radical product at +0.95 eV. The oxide-containing models do not lower the C–H "
        "barrier below that of clean Rh in these cells.",
        "四条路径画在同一能量标尺上，各自以甲烷态为零点。Rh(111) 能垒最低，0.714 eV。层上 H 到达 O 时能量跳到约 1.33 eV，"
        "CH₃ 停在 Ce 上时维持平台。团簇的带还在收敛，形状相同，约 1.0 eV。D 只有端点，自由基产物 +0.95 eV。"
        "在这些晶胞里，含氧化物的模型没有把 C–H 能垒降到干净 Rh 以下。"))
    pic_stream(s, fig_png(draw, 12.3, 5.0), 0.5, 0.95, 12.3)
    conclude(s, "Clean Rh(111) gives the lowest first C–H barrier among the computed paths.", top=6.2)


def s_next(prs):
    rows = [["C: cluster/Rh", "Converge the ordinary NEB (running, auto-resume)\nthen path review → CI-NEB → frequency",
             "Running"],
            ["B: layer/Rh", "Separate the two steps: CH₄* → CH₃–Ce + H*_O (relax image 4)\nand CH₃–Ce → CH₃O*, each with CI-NEB",
             "Proposed"],
            ["A: Rh(111)", "First cleavage complete. Next: CH₃* → CH₂* + H*", "Proposed"],
            ["D: cluster/CeO₂", "First cleavage complete (radical). No band", "Done"],
            ["Second stage", "H₂ and H₂O release from the first-cleavage products", "After C"]]
    ks.table_slide(prs, "Next plan", ["Model / task", "Work", "Status"], rows,
                   "Finish the cluster band, then resolve the C–H saddle on the layer as its own elementary step.",
                   widths=[1.3, 4.2, 0.9], top=1.0, row_h=0.62,
                   notes=("The cluster band is the only first-cleavage calculation still running. The server-side "
                          "monitor resumes it automatically at the walltime. After it converges, the path is reviewed "
                          "before the climbing image is switched on, and the saddle is checked by frequencies. For the "
                          "layer, the climbing image is an intermediate. I propose relaxing image four as the CH₃–Ce plus "
                          "H*_O intermediate and running two short bands, so that the C–H saddle itself is located and "
                          "verified. Both proposals need your confirmation.",
                          "团簇的带是首次断裂中唯一还在跑的计算，服务器端监控会在墙时到达时自动续算。收敛后先审路径，再开爬坡像，"
                          "最后用频率验证鞍点。层上的爬坡像是中间体。我建议把第 4 像弛豫成 CH₃–Ce 加 H*_O 中间体，分两段短带计算，"
                          "这样能定位并验证 C–H 断裂鞍点本身。这两项都需要老师确认。"))


# ---------------------------------------------------------------- assemble
def main():
    prs = Presentation(BASE)
    old = list(prs.slides)
    # slide 1: title
    t = {sh.name: sh for sh in old[0].shapes}
    set_text(t["TextBox 8"], "Written progress report: CI-NEB on Rh(111) and the Ce₄O₆ layer")
    set_text(t["TextBox 9"], "Junbo TONG | 23 November 2026")
    set_notes(old[0], (
        "This written report replaces the 12 November meeting, which did not take place. It covers the first C–H "
        "cleavage of methane on four models: Rh(111), a Ce₄O₆ layer on Rh(111), a Ce₂O₃ cluster on Rh(111), and the "
        "same cluster on CeO₂(111). The CI-NEB and frequency checks on Rh(111) and on the layer are complete. The "
        "cluster band is still running, and the cluster-on-ceria model has its end states."),
        "这份书面汇报替代没有开成的 11 月 12 日组会，内容是甲烷在四个模型上的首次 C–H 断裂：Rh(111)、Rh(111) 上的 Ce₄O₆ 层、"
        "Rh(111) 上的 Ce₂O₃ 团簇、CeO₂(111) 上的同一团簇。Rh(111) 和层上的 CI-NEB 与频率验证已完成，团簇的带还在跑，"
        "团簇/CeO₂ 模型已有端点。")
    # slide 15 (Zuo): update the 'this work' text
    t15 = {sh.name: sh for sh in old[14].shapes}
    set_text(t15["TextBox 9"], "This work: CH₃O* + H*_O is the lowest product on B (+0.315 eV, C–O 1.42 Å) and on D "
                               "(−1.18 eV, C–O 1.42 Å).")
    set_notes(old[14], (
        "Zuo and co-workers report methane activation at an interfacial oxygen of ceria supported on Cu₂O/Cu(111). "
        "Methyl binds an oxide O and the hydrogen forms a hydroxyl. Our layer and cluster-on-ceria models reach the same "
        "methoxy plus hydroxyl motif. On the layer it is +0.315 eV above methane and on D it is −1.18 eV, both with a "
        "C–O bond of 1.42 Å."),
        "Zuo 等人报道了 Cu₂O/Cu(111) 负载氧化铈界面 O 上的甲烷活化：甲基接到氧化物 O 上，氢形成羟基。"
        "我们的层模型和团簇/CeO₂ 模型得到同样的甲氧基加羟基构型：层上比甲烷高 0.315 eV，D 上为 −1.18 eV，C–O 键都是 1.42 Å。")
    # references: add Wang 2012
    t24 = {sh.name: sh for sh in old[23].shapes}
    tf = t24["TextBox 7"].text_frame
    p = deepcopy(tf.paragraphs[-1]._p)
    tf._txBody.append(p)
    tf.paragraphs[-1].runs[0].text = "6. B. Wang, L. Song, R. Zhang, Appl. Surf. Sci. 258, 3714 (2012)."
    for r in tf.paragraphs[-1].runs[1:]:
        r._r.getparent().remove(r._r)

    num_el = next(sh._element for sh in old[1].shapes if sh.name.startswith("Slide Number"))
    c.sldnum_element = lambda _prs: num_el                               # template layout lacks the slidenum field
    n0 = len(old)
    builders = [s_summary, s_params, s_A_profile, s_A_images, s_A_freq, s_A_lit, s_B_states, s_B_profile, s_B_images,
                s_B_freq, s_C_profile, s_C_images, s_D_states, s_endpoints, s_kinetics, s_compare, s_next]
    new = {}
    for b in builders:
        k0 = len(prs.slides)
        b(prs)
        made = list(prs.slides)[k0:]
        new[b.__name__] = made[0]
        for m, sl in enumerate(made[1:], 2):
            new[b.__name__ + str(m)] = sl
    O = lambda k: old[k - 1]                                             # noqa: E731
    order = [O(1), new["s_summary"], O(2), O(3), O(4), new["s_params"], O(6), O(7), new["s_A_profile"],
             new["s_A_images"], new["s_A_images2"], new["s_A_freq"], new["s_A_lit"], O(9), new["s_B_states"], new["s_B_profile"],
             new["s_B_images"], new["s_B_images2"], new["s_B_freq"], O(10), O(11), new["s_C_profile"], new["s_C_images"], new["s_C_images2"], O(12), O(13),
             new["s_D_states"], O(15), new["s_endpoints"], new["s_kinetics"], new["s_compare"], new["s_next"], O(20),
             O(21), O(22), O(23), O(24)]
    drop = [O(k) for k in (5, 8, 14, 16, 17, 18, 19)]
    lst = prs.slides._sldIdLst
    ids = {s.slide_id: el for s in prs.slides for el in lst if int(el.get("id")) == s.slide_id}
    for s in drop:
        el = ids[s.slide_id]
        prs.part.drop_rel(el.rId)
        lst.remove(el)
    for s in order:
        el = ids[s.slide_id]
        lst.remove(el)
        lst.append(el)
    c.renumber(prs)
    prs.save(OUT)
    print("saved", OUT, len(prs.slides), "slides", "%.1f MB" % (os.path.getsize(OUT) / 1e6))


if __name__ == "__main__":
    main()
