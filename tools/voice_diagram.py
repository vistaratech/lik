"""Draws docs/voice_wiring.png - ESP32-S3 AI voice assistant (xiaozhi-esp32 'bread-compact-wifi' pins).
   python tools/voice_diagram.py"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "voice_wiring.png"
OUT.parent.mkdir(exist_ok=True)
INK, CREAM, SAND = "#141414", "#FEF5E1", "#F4E9D0"
P33, P5, GND, MIC, SPK, OLED = "#ED7D0A", "#d62728", "#141414", "#1f6feb", "#2ca02c", "#9467bd"

fig, ax = plt.subplots(figsize=(14, 8.2), dpi=120)
fig.patch.set_facecolor(CREAM); ax.set_facecolor(CREAM)
ax.set_xlim(0, 14); ax.set_ylim(0, 8.2); ax.axis("off")


def box(x, y, w, h, t, sub="", fill=SAND, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15", fc=fill, ec=INK,
                                lw=2.2, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h - 0.32, t, ha="center", va="center", fontsize=13, weight="bold")
    if sub:
        ax.text(x + w / 2, y + h - 0.64, sub, ha="center", va="center", fontsize=9, color="#6b6457")


def pin(x, y, label, right=False):
    ax.plot([x], [y], "o", ms=6, mfc=CREAM, mec=INK, mew=1.6, zorder=5)
    ax.text(x + (-0.12 if right else 0.12), y, label, ha="right" if right else "left", va="center",
            fontsize=9.5, family="monospace")
    return (x, y)


def wire(pts, c, lw=2.6, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle="round", zorder=3)


esp = box(5.4, 0.5, 3.2, 7.0, "ESP32-S3", "N16R8 (8MB PSRAM)", fill="#dfe8f5")
box(0.4, 4.4, 2.6, 3.0, "INMP441", "I2S microphone", fill="#e3ebf7")
box(10.9, 4.0, 2.7, 3.4, "MAX98357A", "I2S amplifier", fill="#e2f2e6")
box(11.4, 1.6, 1.8, 1.4, "SPEAKER", "8 ohm", fill="#e9e2f3")
box(0.4, 0.5, 2.6, 2.6, "OLED 128x32", "SSD1306 I2C (optional)", fill="#efe6f7", dashed=True)

# ESP pins: left = mic / OLED side, right = amp side
e33 = pin(5.4, 7.0, "3V3"); eg = pin(5.4, 6.55, "GND")
e4 = pin(5.4, 5.9, "GPIO4"); e5 = pin(5.4, 5.45, "GPIO5"); e6 = pin(5.4, 5.0, "GPIO6")
e41 = pin(5.4, 2.2, "GPIO41"); e42 = pin(5.4, 1.75, "GPIO42")
e5v = pin(8.6, 7.0, "5V", True); eg2 = pin(8.6, 6.55, "GND", True)
e7 = pin(8.6, 5.9, "GPIO7", True); e15 = pin(8.6, 5.45, "GPIO15", True); e16 = pin(8.6, 5.0, "GPIO16", True)
ax.text(7.0, 0.85, "BOOT button (GPIO0) is on the board", ha="center", fontsize=8.5, color="#6b6457")

# microphone
mv = pin(3.0, 6.9, "VDD", True); mg = pin(3.0, 6.5, "GND", True); mlr = pin(3.0, 6.1, "L/R", True)
mws = pin(3.0, 5.6, "WS", True); msck = pin(3.0, 5.2, "SCK", True); msd = pin(3.0, 4.8, "SD", True)
wire([mv, (4.3, 6.9), (4.3, 7.0), e33], P33)
wire([mg, (4.1, 6.5), (4.1, 6.55), eg], GND)
wire([mlr, (3.5, 6.1), (3.5, 6.5)], GND)
ax.plot([3.5], [6.5], "o", color=GND, ms=6, zorder=4)
wire([mws, (4.5, 5.6), (4.5, 5.9), e4], MIC)
wire([msck, (4.7, 5.2), (4.7, 5.45), e5], MIC)
wire([msd, (4.9, 4.8), (4.9, 5.0), e6], MIC)
ax.text(1.7, 4.15, "L/R to GND = left channel", ha="center", fontsize=8.5, color="#6b6457")

# amplifier
av = pin(10.9, 6.9, "VIN"); ag = pin(10.9, 6.5, "GND"); adin = pin(10.9, 5.9, "DIN")
abclk = pin(10.9, 5.45, "BCLK"); alrc = pin(10.9, 5.0, "LRC")
pin(10.9, 4.55, "GAIN"); pin(10.9, 4.2, "SD")
ax.text(10.75, 4.38, "leave open", ha="right", fontsize=8.5, color="#6b6457", va="center")
wire([e5v, (9.6, 7.0), (9.6, 6.9), av], P5)
wire([eg2, (9.8, 6.55), (9.8, 6.5), ag], GND)
wire([e7, adin], SPK); wire([e15, abclk], SPK); wire([e16, alrc], SPK)
sp, sm = pin(13.6, 6.0, "+", True), pin(13.6, 5.6, "-", True)
wire([sp, (13.85, 6.0), (13.85, 2.65), (13.2, 2.65)], "#8c564b")
wire([sm, (13.75, 5.6), (13.75, 2.3), (13.2, 2.3)], "#8c564b")

# OLED (optional)
ov = pin(3.0, 2.6, "VCC", True); og = pin(3.0, 2.25, "GND", True)
osda = pin(3.0, 1.75, "SDA", True); oscl = pin(3.0, 1.35, "SCL", True)
wire([ov, (3.9, 2.6), (3.9, 7.0)], P33, ls="--", lw=2)
wire([og, (3.7, 2.25), (3.7, 6.5)], GND, ls="--", lw=2)
wire([osda, (4.6, 1.75), (4.6, 2.2), e41], OLED, ls="--", lw=2)
wire([oscl, (4.8, 1.35), (4.8, 1.75), e42], OLED, ls="--", lw=2)

ax.text(0.4, 8.1, "AI voice assistant - wiring (xiaozhi-esp32, board: bread-compact-wifi)", fontsize=15, weight="bold", va="top")
plt.savefig(OUT, facecolor=CREAM, bbox_inches="tight")
print("saved", OUT)
