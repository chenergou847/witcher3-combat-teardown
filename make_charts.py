# -*- coding: utf-8 -*-
"""Charts for the Witcher 3 combat teardown.
Transparent backgrounds, no baked-in titles: the HTML section headings and
figure captions carry that text.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 200
plt.rcParams["savefig.dpi"] = 200

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
os.makedirs(OUT, exist_ok=True)

INK = "#121718"
MUTED = "#5d6562"
LINE = "#b9b8ae"
GRID = "#cfcec4"
VERD = "#3f7d70"
BRASS = "#b08a3e"
BLOOD = "#7a2f2f"


def style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(LINE)
    ax.spines["bottom"].set_color(LINE)
    ax.grid(axis="y", color=GRID, linewidth=0.7, alpha=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8.5, length=3)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), transparent=True,
                bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


# ---------------------------------------------------------------- 01 growth
levels = np.array([1, 5, 10, 15, 20, 25, 30, 35, 40])
player_hp = np.array([3500, 3900, 4300, 4600, 4890, 5140, 5370, 5520, 5665])
player_ap = np.array([0, 16, 31, 45, 50, 55, 60, 65, 70])
weapon = np.array([125, 150, 200, 260, 300, 350, 400, 430, 454])
monster_hp = 300 + 270 * levels
monster_ap = 150 + 40 * levels
armor = np.array([50, 70, 90, 110, 130, 150, 170, 185, 200])

hits_kill = monster_hp / (weapon + player_ap)
monster_hit = np.maximum(0, (monster_ap + 250) * 1.4 - armor) * 0.8
hits_die = player_hp / monster_hit

fig, ax = plt.subplots(figsize=(8.2, 4.6))
fig.patch.set_alpha(0)
ax.set_facecolor("none")

ax.plot(levels, hits_kill, color=BLOOD, lw=2.2, marker="o", ms=4.5,
        mec="#e4e3dc", mew=1.2, label="击杀所需命中")
ax.plot(levels, hits_die, color=VERD, lw=2.2, marker="s", ms=4.5,
        mec="#e4e3dc", mew=1.2, label="被击杀所需命中")
ax.axvline(2.9, color=MUTED, ls=(0, (3, 3)), lw=1, alpha=0.8)
ax.annotate("约 3 级交叉", xy=(2.9, 7.0), xytext=(5.2, 15.5),
            color=MUTED, fontsize=8.5,
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))

for x, y in zip(levels, hits_kill):
    dx, dy = (0, 8)
    if x == 1:
        dx, dy = (-13, -12)
    ax.annotate("%.1f" % y, (x, y), textcoords="offset points",
                xytext=(dx, dy), ha="center", fontsize=7.2, color=BLOOD)
for x, y in zip(levels, hits_die):
    dx, dy = (0, -14)
    if x == 1:
        dx, dy = (14, 9)
    ax.annotate("%.1f" % y, (x, y), textcoords="offset points",
                xytext=(dx, dy), ha="center", fontsize=7.2, color=VERD)

ax.set_xlabel("等级", fontsize=9, color=MUTED)
ax.set_ylabel("命中次数", fontsize=9, color=MUTED)
ax.set_xticks(levels)
ax.set_ylim(0, 24)
ax.legend(frameon=False, loc="upper left", fontsize=8.5, labelcolor=INK,
          handlelength=1.8)
style(ax)
save(fig, "01_等级攻防剪刀差.png")


# ---------------------------------------------------------------- 02 dumbbell
light_raw = 1 / 0.6
heavy_raw = 1.314 / 1.1
rows = ["木桩", "妖灵", "食尸鬼", "水鬼"]
light = np.array([light_raw, light_raw * 0.67, light_raw * 1.00, light_raw * 0.60])
heavy = np.array([heavy_raw, heavy_raw * 0.18, heavy_raw * 0.20, heavy_raw * 0.40])
y = np.arange(len(rows))

fig, ax = plt.subplots(figsize=(8.2, 4.0))
fig.patch.set_alpha(0)
ax.set_facecolor("none")

for i in range(len(rows)):
    ax.plot([light[i], heavy[i]], [y[i], y[i]], color=LINE, lw=2.2, zorder=1)
ax.scatter(light, y, s=64, color=VERD, zorder=3, edgecolor="#e4e3dc", linewidth=1.2,
           label="轻击")
ax.scatter(heavy, y, s=64, color=BRASS, zorder=3, edgecolor="#e4e3dc", linewidth=1.2,
           label="重击")

for i in range(len(rows)):
    ax.annotate("%.2f" % light[i], (light[i], y[i]), textcoords="offset points",
                xytext=(0, 11), ha="center", fontsize=7.6, color=VERD)
    ax.annotate("%.2f" % heavy[i], (heavy[i], y[i]), textcoords="offset points",
                xytext=(0, -16), ha="center", fontsize=7.6, color=BRASS)

ax.set_yticks(y)
ax.set_yticklabels(rows, fontsize=9.5, color=INK)
ax.set_xlabel("有效 DPS（武器伤害倍数 / 秒）", fontsize=9, color=MUTED)
ax.set_xlim(0, 1.92)
ax.set_ylim(-0.55, len(rows) - 0.45)
ax.grid(axis="x", color=GRID, linewidth=0.7, alpha=0.7)
ax.grid(axis="y", visible=False)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0, colors=INK)
ax.legend(frameon=False, loc="lower right", fontsize=8.5, labelcolor=INK,
          handletextpad=0.4, borderpad=0.2)
style(ax)
save(fig, "02_轻重击有效DPS.png")


# ---------------------------------------------------------------- 03 oil
charges = np.arange(60, 0, -1)
frac = charges / 60.0

fig, ax = plt.subplots(figsize=(8.2, 4.2))
fig.patch.set_alpha(0)
ax.set_facecolor("none")

ax.plot(charges, frac * 100, color=BLOOD, lw=2.2, label="破甲覆盖率（剩余次数 / 60）")
ax.plot(charges, np.full_like(charges, 50.0), color=BRASS, lw=1.6,
        ls=(0, (4, 3)), label="攻击强度 +50%（常驻，直到油尽）")
ax.scatter([60], [100], s=28, color=BLOOD, zorder=4)
ax.scatter([1], [0], s=28, color=BLOOD, zorder=4)
ax.annotate("油尽", (1, 0), textcoords="offset points", xytext=(8, 10),
            ha="left", fontsize=8, color=BLOOD)

ax.set_xlabel("剑油剩余次数（每命中一次 -1）", fontsize=9, color=MUTED)
ax.set_ylabel("百分比（%）", fontsize=9, color=MUTED)
ax.set_xlim(60, 0)
ax.set_ylim(-5, 108)
ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.02),
          fontsize=8.2, labelcolor=INK, handlelength=2.0)
style(ax)
save(fig, "03_三级剑油衰减.png")


# ---------------------------------------------------------------- 04 difficulty
hp_mult = np.array([0.5, 1.1, 1.2, 1.8])
dmg_mult = np.array([1.0, 1.4, 2.3, 3.3])
names = ["轻松", "中等", "困难", "死而无憾"]
offsets = [(8, -14), (8, 8), (8, 8), (-8, 8)]

fig, ax = plt.subplots(figsize=(7.4, 4.6))
fig.patch.set_alpha(0)
ax.set_facecolor("none")

ax.plot([0, 3.6], [0, 3.6], color=MUTED, lw=1, ls=(0, (3, 3)), alpha=0.55,
        label="生命与伤害同步")
ax.scatter(hp_mult, dmg_mult, s=[55, 55, 55, 85], color=[BRASS, BRASS, BRASS, BLOOD],
           edgecolor="#e4e3dc", linewidth=1.4, zorder=4)
for i, name in enumerate(names):
    ax.annotate(name, (hp_mult[i], dmg_mult[i]), textcoords="offset points",
                xytext=offsets[i], ha="left" if offsets[i][0] > 0 else "right",
                fontsize=8.5, color=INK)

ax.set_xlabel("敌人生命倍率", fontsize=9, color=MUTED)
ax.set_ylabel("敌人伤害倍率", fontsize=9, color=MUTED)
ax.set_xlim(0, 3.6)
ax.set_ylim(0, 3.7)
ax.legend(frameon=False, loc="upper left", fontsize=8.2, labelcolor=INK)
style(ax)
save(fig, "04_难度倍率.png")


# ---------------------------------------------------------------- 05 pipeline
fig, ax = plt.subplots(figsize=(8.4, 7.0))
fig.patch.set_alpha(0)
ax.set_facecolor("none")
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")

rows = [
    ("01", "原始伤害", "dmgVal", "武器 / 法印 / 炸弹，可多段多类型"),
    ("02", "强度乘区", "(raw + base) × mult + add", "攻击强度 / 法强 / 剑油 / 雷霆 / 技能"),
    ("03", "重击修正", "mult − 0.433", "结算末尾再 × 1.833"),
    ("04", "暴击", "mult += critBonus", "背刺 +50% 暴率；爆头 +50% 暴率"),
    ("05", "护甲点", "final − armor", "火 / 冰 / 元素跳过；重击可削甲"),
    ("06", "抗性 %", "final × (1 − r)", "上限 100%；可为负，反向增伤"),
    ("07", "最终伤害", "final", "难度 / 钳制 / NG+"),
]

top = 8.9
gap = 1.18
box_w = 0.62
box_h = 0.62
line_x = 1.02

# connector
ax.plot([line_x, line_x], [top + 0.3, top - gap * 6 - 0.1],
        color=LINE, lw=1.2, zorder=1)

for i, (num, label, formula, note) in enumerate(rows):
    y = top - i * gap
    accent = VERD if i == 1 else INK
    box = Rectangle((line_x - box_w / 2, y - box_h / 2), box_w, box_h,
                    facecolor=accent, edgecolor="none", zorder=3)
    ax.add_patch(box)
    ax.text(line_x, y - 0.01, num, ha="center", va="center", fontsize=8.2,
            color="#e4e3dc", fontfamily="Consolas", zorder=4)
    ax.text(1.55, y + 0.16, label, ha="left", va="center", fontsize=10.2,
            color=accent, fontweight="bold")
    ax.text(1.55, y - 0.17, formula, ha="left", va="center", fontsize=8.6,
            color=INK, fontfamily="Consolas")
    ax.text(5.45, y - 0.01, note, ha="left", va="center", fontsize=8.0,
            color=MUTED)

# arrowheads between stages
for i in range(len(rows) - 1):
    y1 = top - i * gap - 0.36
    y2 = top - (i + 1) * gap + 0.36
    ax.annotate("", xy=(line_x, y2), xytext=(line_x, y1),
                arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=0.9,
                                mutation_scale=8))

save(fig, "05_伤害管线.png")
print("done", OUT)
