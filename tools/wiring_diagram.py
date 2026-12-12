"""Draws firmware/wiring.png - LIK wiring.   python tools/wiring_diagram.py"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parent.parent / "firmware" / "wiring.png"
INK, CREAM, SAND, RED, BLUE = "#141414", "#FEF5E1", "#F4E9D0", "#ED4027", "#154586"
C = dict(vbat="#d62728", gnd="#141414", v33="#ff7f0e", sig="#1f6feb", led="#2ca02c", i2c="#9467bd", mot="#8c564b")

fig, ax = plt.subplots(figsize=(17, 10.5), dpi=110)
fig.patch.set_facecolor(CREAM)
ax.set_facecolor(CREAM)
ax.set_xlim(0, 17); ax.set_ylim(-0.3, 10.6); ax.axis("off")


class Box:
    def __init__(self, x, y, w, h, title, sub="", fill=SAND, dashed=False):
        self.x, self.y, self.w, self.h = x, y, w, h
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.18", fc=fill, ec=INK,
                                    lw=2.2, ls="--" if dashed else "-"))
        ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="center", fontsize=13, weight="bold", color=INK)
        if sub:
            ax.text(x + w / 2, y + h - 0.66, sub, ha="center", va="center", fontsize=9, color="#6b6457")

    def pin(self, side, frac, label):
        x = self.x if side == "L" else self.x + self.w
        y = self.y + self.h * frac
        ax.plot([x], [y], "o", ms=6, mfc=CREAM, mec=INK, mew=1.6, zorder=5)
        ax.text(x + (0.14 if side == "L" else -0.14), y, label, ha="left" if side == "L" else "right",
                va="center", fontsize=9.5, family="monospace", color=INK)
        return (x, y)


def wire(pts, col, label=None, at=0, dy=0.13, dashed=False):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=col, lw=2.6, ls="--" if dashed else "-", solid_capstyle="round", zorder=3)
    if label:
        (x0, y0), (x1, y1) = pts[at], pts[at + 1]
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + dy, label, ha="center", va="bottom", fontsize=8.5, color=col, weight="bold")


# ---------------- parts
bat = Box(0.4, 7.4, 2.6, 2.2, "18650 cell", "3.7 V 2000 mAh", fill="#f7d9cf")
tp = Box(0.4, 3.2, 2.6, 3.3, "TP4056", "USB-C charger")
sw = Box(3.75, 4.55, 1.1, 0.9, "SW", fill="#e7e1d3")
esp = Box(6.1, 1.6, 3.4, 7.4, "ESP32-C3", "Super Mini", fill="#dfe8f5")
drv = Box(11.4, 5.6, 2.9, 4.0, "DRV8833", "motor driver")
mL = Box(15.0, 8.0, 1.75, 1.4, "N20 LEFT", "robot's left", fill="#e9e2f3")
mR = Box(15.0, 5.7, 1.75, 1.4, "N20 RIGHT", "robot's right", fill="#e9e2f3")
leds = [Box(11.4 + i * 1.95, 2.7, 1.6, 1.85, n, "2-pin LED", fill="#dff3e4") for i, n in enumerate(("Eye L", "Eye R", "Mouth"))]
mpu = Box(11.4, -0.15, 2.9, 2.0, "MPU6050", "optional: Compass mode", fill="#efe6f7", dashed=True)

# battery -> charger
bp, bn = bat.pin("R", 0.62, "+"), bat.pin("R", 0.3, "-")
tbp, tbn = tp.pin("L", 0.60, "B+"), tp.pin("L", 0.46, "B-")
top, ton = tp.pin("R", 0.62, "OUT+"), tp.pin("R", 0.28, "OUT-")
wire([bp, (3.35, bp[1]), (3.35, 7.0), (0.15, 7.0), (0.15, tbp[1]), tbp], C["vbat"])
wire([bn, (3.2, bn[1]), (3.2, 6.85), (0.28, 6.85), (0.28, tbn[1]), tbn], C["gnd"])
ax.text(1.7, 7.17, "battery wires", ha="center", fontsize=8.5, color="#6b6457")
s_in, s_out = (sw.x, sw.y + sw.h / 2), (sw.x + sw.w, sw.y + sw.h / 2)
wire([top, (3.4, top[1]), (3.4, s_in[1]), s_in], C["vbat"])

# VBAT rail (after switch) and GND rail
RAIL, GRAIL = 10.15, 0.2
wire([s_out, (5.3, s_out[1]), (5.3, RAIL), (16.9, RAIL)], C["vbat"])
ax.text(13.2, RAIL + 0.1, "VBAT 3.0-4.2 V (after the switch)", ha="center", va="bottom", fontsize=9, color=C["vbat"], weight="bold")
wire([ton, (3.55, ton[1]), (3.55, GRAIL), (10.9, GRAIL)], C["gnd"], "GND (all grounds joined)", at=2, dy=0.06)

# ESP32-C3 pins
e5 = esp.pin("L", 0.86, "5V"); eg = esp.pin("L", 0.72, "GND"); e33 = esp.pin("L", 0.58, "3V3")
eg0 = esp.pin("L", 0.30, "GPIO0")
g3 = esp.pin("R", 0.86, "GPIO3"); g4 = esp.pin("R", 0.78, "GPIO4"); g5 = esp.pin("R", 0.70, "GPIO5")
g6 = esp.pin("R", 0.62, "GPIO6"); g7 = esp.pin("R", 0.44, "GPIO7"); g8 = esp.pin("R", 0.24, "GPIO8")
g9 = esp.pin("R", 0.16, "GPIO9"); g10 = esp.pin("R", 0.34, "GPIO10")
wire([e5, (5.3, e5[1])], C["vbat"])
wire([eg, (5.0, eg[1]), (5.0, GRAIL)], C["gnd"])
ax.plot([5.3], [e5[1]], "o", color=C["vbat"], ms=7, zorder=4)

# DRV8833
dvm = drv.pin("L", 0.92, "VM"); dg = drv.pin("L", 0.81, "GND"); dslp = drv.pin("L", 0.70, "EEP/nSLEEP")
d1 = drv.pin("L", 0.56, "IN1"); d2 = drv.pin("L", 0.44, "IN2"); d3 = drv.pin("L", 0.32, "IN3"); d4 = drv.pin("L", 0.20, "IN4")
o1 = drv.pin("R", 0.86, "OUT1"); o2 = drv.pin("R", 0.72, "OUT2"); o3 = drv.pin("R", 0.36, "OUT3"); o4 = drv.pin("R", 0.22, "OUT4")
wire([dvm, (11.0, dvm[1]), (11.0, RAIL)], C["vbat"])
wire([dg, (10.9, dg[1]), (10.9, GRAIL)], C["gnd"])
for (gx, gy), (dx, dy_), xm in ((g3, d1, 10.0), (g4, d2, 10.2), (g5, d3, 10.4), (g6, d4, 10.6)):
    wire([(gx, gy), (xm, gy), (xm, dy_), (dx, dy_)], C["sig"])
wire([e33, (5.6, e33[1]), (5.6, 9.75), (10.75, 9.75), (10.75, dslp[1]), dslp], C["v33"], "3V3 -> EEP (keeps the DRV8833 awake)", at=2, dy=0.04)
mL1, mL2 = mL.pin("L", 0.62, "+"), mL.pin("L", 0.32, "-")
mR1, mR2 = mR.pin("L", 0.62, "+"), mR.pin("L", 0.32, "-")
wire([o1, (14.65, o1[1]), (14.65, mL1[1]), mL1], C["mot"])
wire([o2, (14.5, o2[1]), (14.5, mL2[1]), mL2], C["mot"])
wire([o3, (14.65, o3[1]), (14.65, mR1[1]), mR1], C["mot"])
wire([o4, (14.5, o4[1]), (14.5, mR2[1]), mR2], C["mot"])

# plain 2-pin LEDs: GPIO -> resistor -> LED + (long leg), LED - (short leg) -> GND
def resistor(x, y):
    ax.add_patch(FancyBboxPatch((x - 0.13, y - 0.28), 0.26, 0.56, boxstyle="round,pad=0.01,rounding_size=0.05",
                                fc=CREAM, ec=C["led"], lw=2.2, zorder=4))
    ax.text(x + 0.2, y, "R", fontsize=9, color=C["led"], weight="bold", va="center")

plus = [bx.pin("L", 0.55, "+") for bx in leds]
for bx in leds:
    vx = bx.x + bx.w * 0.5
    wire([(vx, bx.y), (vx, 2.3)], C["gnd"])
    ax.text(vx + 0.08, bx.y - 0.12, "-", ha="left", va="top", fontsize=11, color=INK, weight="bold")
wire([(leds[0].x + 0.8, 2.3), (leds[-1].x + 0.8, 2.3), (16.85, 2.3), (16.85, GRAIL), (10.9, GRAIL)], C["gnd"])
# GPIO7 -> both eyes (one resistor each), GPIO10 -> mouth
wire([g7, (10.8, g7[1]), (10.8, plus[0][1]), plus[0]], C["led"])
resistor(10.8, (g7[1] + plus[0][1]) / 2)
wire([(10.8, 4.95), (13.1, 4.95), (13.1, plus[1][1]), plus[1]], C["led"])
ax.plot([10.8], [4.95], "o", color=C["led"], ms=7, zorder=4)
resistor(13.1, (4.95 + plus[1][1]) / 2)
wire([g10, (10.6, g10[1]), (10.6, 5.25), (15.05, 5.25), (15.05, plus[2][1]), plus[2]], C["led"])
resistor(15.05, (5.25 + plus[2][1]) / 2)
ax.text(11.4, 2.05, "R = 150 ohm for red/yellow LEDs, 47 ohm for blue/white/green.  + = long leg", fontsize=8.5,
        color=C["led"], weight="bold", va="top")

# MPU6050 (optional)
mv = mpu.pin("L", 0.78, "VCC"); mg = mpu.pin("L", 0.56, "GND"); msda = mpu.pin("L", 0.36, "SDA"); mscl = mpu.pin("L", 0.16, "SCL")
wire([g8, (10.35, g8[1]), (10.35, msda[1]), msda], C["i2c"], dashed=True)
wire([g9, (10.15, g9[1]), (10.15, mscl[1]), mscl], C["i2c"], dashed=True)
wire([e33, (5.75, e33[1]), (5.75, 1.25), (10.55, 1.25), (10.55, mv[1]), mv], C["v33"], dashed=True)
wire([mg, (10.9, mg[1])], C["gnd"], dashed=True)

# battery sense (optional)
ax.text(0.4, 2.7, "Optional battery sense:\nVBAT - 100k - GPIO0 - 100k - GND\nthen set PIN_VBAT = 0 in Lik.ino", fontsize=8.5,
        color="#6b6457", va="top")
wire([eg0, (5.45, eg0[1])], C["sig"], dashed=True)

ax.text(0.4, 10.45, "LIK - wiring", fontsize=22, weight="black", color=INK, va="top")
ax.text(0.4, 1.35, "solid = needed\ndashed = optional\n470 uF across VBAT/GND at the DRV8833\n100 nF across each motor's pins",
        fontsize=8.5, color="#6b6457", va="top")
plt.savefig(OUT, facecolor=CREAM, bbox_inches="tight")
print("saved", OUT)
