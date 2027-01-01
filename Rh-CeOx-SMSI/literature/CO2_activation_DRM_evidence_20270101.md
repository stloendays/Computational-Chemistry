# Rh–CeOₓ | CO₂ 活化、补氧与除碳的计算依据
2027-01-01 · Literature evidence and calculation guide · [计算目录](../)

研究问题：相对 A 裸 Rh(111)，B Ce₄O₆ 层/Rh 与 C Ce₂O₃ 团簇/Rh 能否在提高首次 C–H 断裂能垒的同时降低 CO₂ 解离能垒？若可以，氧是否到达能氧化碳的位点？本页整理公开论文，未生成新 DFT 数据。沿用 p(3×3)。B 是完整覆盖模型，尚不能等同于实验双层。

## 逐篇对应 | Evidence map

### 1 · A 的定量参照
[How Rh surface breaks CO₂ molecules under ambient pressure](https://doi.org/10.1038/s41467-020-19398-1) · Nature Communications 11, 5649 (2020) · [正文 Fig. 4c](https://pmc.ncbi.nlm.nih.gov/articles/PMC7648795/#Fig4)

Rh(111) 表面实验结合 DFT。论文给出的弯曲 CO₂ 吸附能 −0.39 eV，解离能垒 0.58 eV，解离反应能 −0.82 eV。终态 Rh–C 1.834 Å、Rh–O 1.987 Å。可从 C、O 同时接触 Rh 的弯曲构型出发，另保留平行线性初猜。终态尝试顶位 CO 和邻近吸附 O。距离只供优化后比对。先核对图中能量零点、覆盖度、泛函、色散和超胞，勿把文献数值设为收敛目标或 850 °C 自由能。

### 2 · A 的反应网络
[CO₂ activation dominating the dry reforming of methane catalyzed by Rh(111) based on multiscale modelling](https://doi.org/10.1039/D3CY01546G) · Catalysis Science & Technology 13, 7162–7171 (2023) · 摘要

周期 DFT + kMC，38 个基元步骤，考虑侧向相互作用。直接解离供氧，速率控制分析指向 CO₂ 活化。第二个 CO 优先经 CH* 氧化生成。53 kJ/mol 是整体表观活化能，不能与单条 NEB 比较。该模型未显示失活，不能预设 A 必然积碳。保留 C* + O* 作为清除已有碳的探针，另列 CH* + O* 为竞争路径。

### 3 · Rh/CeO₂ 实验与竞争解释
[Operando induced strong metal-support interaction of Rh/CeO₂ catalyst in dry reforming of methane](https://doi.org/10.1016/j.apcatb.2023.123503) · Applied Catalysis B · 摘要及正文预览

作者将 DRM 活性与 Rhδ+/Rh⁰ 共存及包覆层通透性联系起来。记录 B、C 优化后能否接触 Rh。若仅 C 周界有效，优先讨论界面几何和 Rh 可达性。该研究不能单独证明完整 L6 或指定 V43 具有补氧优势。

### 4 · 抗积碳实验依据
[Role of redox couples of Rh⁰/Rhδ+ and Ce⁴⁺/Ce³⁺ in CH₄/CO₂ reforming over Rh–CeO₂/Al₂O₃ catalyst](https://doi.org/10.1016/j.apcata.2006.03.021) · Applied Catalysis A (2006) · 摘要

在 Rh/Al₂O₃ 中加入 CeO₂ 后活性和抗积碳能力改善。载体与覆盖形态不同，支持研究除碳，但不能判定氧来自晶格。建议对照反应前后局域磁矩、电荷变化及 O 原子编号，避免仅由 Bader 电荷指定整数价态。

### 5 · 缺陷构型筛选
[Cheng, Sherman & Lo, Carbon dioxide activation and dissociation on ceria (110): A density functional theory study](https://doi.org/10.1063/1.4773248) · J. Chem. Phys. 138, 014702 (2013) · [摘要](https://pubmed.ncbi.nlm.nih.gov/23298052/)

GGA+U 下，不同空位几何导致不同碳酸盐配位及解离倾向。建议为 B、C 各比较完整结构、缺氧结构及优化后的重构，尝试平行、弯曲指向空位和碳酸盐初猜。CeO₂(110) 与 Rh 支撑的 Ce₄O₅ 还原程度、配位及电子来源不同，无法移植绝对能垒。

### 6 · 吸附与补氧的区别
[Elucidating the Role of the Metal Catalyst and Oxide Support in the Ru/CeO₂-Catalyzed CO₂ Methanation Mechanism](https://doi.org/10.1021/acs.jpcc.1c07537) · J. Phys. Chem. C (2021) · 摘要

NAP-XPS、DRIFTS 与 DFT 区分表面碳酸盐和空位附近带部分负电的 CO₂ 物种。用于设计物种鉴别对照。Ru 甲烷化与 Rh 干重整条件不同，不能据此宣称 C–O 已断裂或 CO 已脱附。

## 计算顺序 | Decision points

1. A/B/C 先优化分子吸附与 CO* + O* 端态。记录两个 C–O 距离、O–C–O 角、位点、最近邻与是否重构。若无分子局部极小值，记录自发解离或脱附，勿把未优化初猜当作 IS，也勿直接填零能垒。
2. 完整 B 与预制 V43 分开。先验证 L5 去 O 后能否保持目标空位，检查其他氧是否迁入。C 选局部配位明确的缺氧对照。若预制空位上解离容易，仍需检验生成空位的代价。
3. CI-NEB 端态保持原子映射、晶胞、自旋约束与固定层一致。检查力收敛、爬坡像沿断键方向的振动模式和两侧连接。分别保存 CO* 与 CO(g) 终态能量。确认补回的氧来自 CO₂。
4. 若供氧结果支持假设，再比较吸附氧与晶格氧氧化 C*。晶格路径需验证 C* + O_latt → CO* + V_O 与 CO₂ + V_O → CO* + O_latt 在同一位点闭合。若氧与碳分隔，另查迁移。缺少闭合证据时只报告单步结果。

## 能量口径 | Energy references

- Eads = E(S + CO₂) − E(S) − E(CO₂,g)。S 与吸附模型使用同一缺氧程度。
- Ea = E(TS) − E(IS)，ΔE = E(FS) − E(IS)。同一条路径另报 E(TS) − E(S) − E(CO₂,g) = Ea + Eads，检查强吸附对排名的影响。
- 补氧净反应 L5 + CO₂(g) → L6 + CO(g)，ΔE = E(L6) + E(CO,g) − E(L5) − E(CO₂,g)。该值不含造空位代价。L6 → L7 描述额外氧化，不能替代 L5 → L6。
- 统一记录 U、色散、ENCUT、k 网格、电子与离子收敛、覆盖度。区分电子能、自由能与表观活化能。850 °C 下判断总体活性还需气相化学势、可用位点及动力学。

| 模型 | IS / FS 位点 | Eads (eV) | Ea (eV) | ΔE (eV) | 氧来源与落位 | TS 核验 / 作业号 |
|---|---|---|---|---|---|---|
| A | | | | | | |
| B 完整层 | | | | | | |
| C 团簇 | | | | | | |
| B 缺氧 | | | | | | |
| C 缺氧 | | | | | | |
