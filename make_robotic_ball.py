"""Robotic ball generator: 2x N20 motor, DRV8833, ESP32-C3, 1x 18650.

Ball frame: ball centre = origin, wheel axle along Y at z = ZC.
Run:  python make_robotic_ball.py   -> writes STLs next to this file.
"""
import math, os, sys
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, JoinType

OUT = os.path.dirname(os.path.abspath(__file__))
SEG = next((int(a) for a in sys.argv[1:] if a.isdigit()), 160)

# ---------------- parameters (mm) ----------------
R_OUT = 50.0            # ball outer radius (100 mm ball)
WALL = 3.0
R_IN = R_OUT - WALL     # 47
FIT_GAP = 0.25          # lip <-> recess gap. Too tight: 0.35, too loose: 0.15
LIP = 5.0               # lip height
BEAD_Z = 2.5            # snap bead height on lip
ENV_CLR = 1.5           # chassis must clear the shell by this, at ANY tilt

ZC = -4.0               # axle height below ball centre
CORD = 3.0              # O-ring / rubber cord diameter
PRELOAD = 0.3           # tire squeeze against shell

N20_W, N20_H = 12.0, 10.0   # gearbox/can cross-section (x, z)
POCKET_TOL = 0.3
GEAR_FACE_Y = 28.5      # gearbox face (shaft side) |y|
END_WALL = 1.6
SHAFT_LEN = 10.0
SHAFT_D, SHAFT_FLAT = 3.0, 2.5

BAT_D, BAT_L = 18.5, 65.2
BAT_DROP = 16.3        # battery centre below the axle
CRADLE_T = 1.6

DECK_X, DECK_Y, DECK_T = 26.0, 27.0, 2.0

# Eyes: WS2812 at the foot of a horn-shaped light guide that ends just inside the shell
EYE_EL = 50.0           # eye centre elevation on the ball, degrees above the equator
EYE_SPLAY = 25.0        # each eye turned this many degrees sideways
EYE_GAP = 2.0           # light guide mouth -> shell gap (smaller = sharper eye)
LED_X, LED_Y, LED_DZ = 8.0, 7.0, 6.0   # LED floor centre (z = deck top + LED_DZ)
HORN_R0, HORN_R1, HORN_WALL = 5.4, 7.0, 1.4   # inner radius at LED / at mouth
# Support rollers (front + back): they touch the shell before anything else when the
# robot pitches too far, and let it roll back if it flips.
ROLLER_R, ROLLER_W = 5.0, 4.0
FRONT_ROLLER = (35.0, -18.0)   # (angle above +x seen from the axle, pitch where it touches)
BACK_ROLLER = (150.0, 75.0)
FORK_T, FORK_GAP = 2.0, 4.6
PIN_D = 1.9             # 1.75 mm filament = dowel pins and roller axles
ELEC_DECK_G, ELEC_DECK_X = 8.0, -12.0   # what sits on the deck, and where (balances the head)
TIE_Y = (17.5, 24.0)    # |y| of the deck zip ties (the inner pair also passes through the head pad)

# ---------------- derived ----------------
R_MID = (R_IN + R_OUT) / 2
R_LIP = R_MID - FIT_GAP / 2
R_REC = R_MID + FIT_GAP / 2
R_ENV = R_IN - ENV_CLR
D = abs(ZC)
POCKET_HW, POCKET_HH = (N20_W + POCKET_TOL) / 2, (N20_H + POCKET_TOL) / 2
WALL_OUT_Y = GEAR_FACE_Y + END_WALL
CH_HW = POCKET_HW + 1.85
CH_TOP = ZC + POCKET_HH
CH_BOT = ZC - POCKET_HH - 1.85
ZB = ZC - BAT_DROP
BAT_R_IN = BAT_D / 2 + 0.15
BAT_R_OUT = BAT_R_IN + CRADLE_T

HUB_Y0 = WALL_OUT_Y + 0.8                  # wheel inner face
HUB_Y1 = GEAR_FACE_Y + SHAFT_LEN - 0.2     # wheel outer face
TIRE_Y = HUB_Y0 + 3.6                      # cord centre plane
T = CORD / 2
RHO_C = math.sqrt((R_IN - T + PRELOAD) ** 2 - TIRE_Y ** 2) - D   # cord centre radius


def rho_lim(y, clr=1.0):
    """Max wheel radius at plane y that stays clr inside the shell."""
    return math.sqrt((R_IN - clr) ** 2 - y ** 2) - D


def poly(pts):
    pts = np.asarray(pts, float)
    x, y = pts[:, 0], pts[:, 1]
    if 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
        pts = pts[::-1]
    return CrossSection([pts])


def arc(r, z0, z1, n):
    zs = np.linspace(z0, z1, n)
    return [(math.sqrt(max(r * r - z * z, 0.0)), z) for z in zs]


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl_y(r, y0, y1, x=0.0, z=0.0, seg=48):
    return Manifold.cylinder(y1 - y0, r, circular_segments=seg).rotate((-90, 0, 0)).translate((x, y0, z))


def cyl_x(r, x0, x1, y=0.0, z=0.0, seg=64):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


def torus(R, r, z, seg):
    return Manifold.revolve(CrossSection.circle(r, 24).translate((R, z)), seg)


# ---------------- shell ----------------
def shell_bottom(seg):
    """Lower half (z<=0) with the inner lip standing up to z=LIP."""
    n = seg // 2
    pts = arc(R_OUT, -R_OUT, 0, n)
    pts += [(R_LIP, 0)] + arc(R_LIP, 0.0, LIP - 0.6, 8)[1:]
    pts += [(math.sqrt(R_LIP**2 - LIP**2) - 0.6, LIP)]          # lead-in chamfer
    pts += arc(R_IN, LIP, -R_IN, n)
    m = Manifold.revolve(poly(pts), seg)
    m += torus(math.sqrt(R_LIP**2 - BEAD_Z**2), 0.45, BEAD_Z, seg)          # 0.2 mm snap
    for a in (0, 180):                                           # pry notches
        m -= box(R_OUT - 1.2, R_OUT + 1, -4, 4, -1.2, 0.01).rotate((0, 0, a))
    return m


def shell_top(seg):
    """Upper half (z>=0) with the recess that receives the lip."""
    n = seg // 2
    depth = LIP + 0.3
    pts = [(R_OUT, 0)] + arc(R_OUT, 0, R_OUT, n)[1:]
    pts += arc(R_IN, R_IN, depth, n)
    pts += arc(R_REC, depth, 0, 8)
    m = Manifold.revolve(poly(pts), seg)
    m -= torus(math.sqrt(R_REC**2 - BEAD_Z**2) + 0.05, 0.55, BEAD_Z, seg)
    return m


# ---------------- wheel (local: axis = z, inner face at z=0) ----------------
def wheel(seg):
    h = lambda y: y - HUB_Y0
    W = h(HUB_Y1)
    lip_y = TIRE_Y - 1.9
    out_y = TIRE_Y + 1.9
    lip_r = RHO_C + 0.8
    assert lip_r <= rho_lim(lip_y), "inner lip hits shell"
    rim_in = 19.0
    rim = [(rim_in, 0), (lip_r, 0), (lip_r, h(lip_y)),
           (rho_lim(out_y), h(out_y)), (rho_lim(HUB_Y1), W), (rim_in, W)]
    m = Manifold.revolve(poly(rim), seg)
    m += Manifold.cylinder(1.8, rim_in + 0.5, circular_segments=seg)    # web
    m += Manifold.cylinder(W, 5.5, circular_segments=48)                # hub
    m -= torus(RHO_C, T + 0.1, h(TIRE_Y), seg)                          # cord groove
    for i in range(6):
        a = math.radians(i * 60)
        m -= Manifold.cylinder(5, 3.8, circular_segments=32).translate((12.4 * math.cos(a), 12.4 * math.sin(a), -1))
    flat = SHAFT_FLAT - SHAFT_D / 2 + 0.08
    bore = CrossSection.circle(SHAFT_D / 2 + 0.08, 32) ^ CrossSection.square((10, 10)).translate((flat - 10, -5))
    m -= Manifold.extrude(bore, W + 2).translate((0, 0, -1))
    return m


def wheel_in_ball(seg, side):
    m = wheel(seg).rotate((-90, 0, 0)).translate((0, HUB_Y0, ZC))
    return m if side > 0 else m.mirror((0, 1, 0))


# ---------------- chassis (ball frame) ----------------
def teardrop(r, seg=32):
    """Circle with a 45-degree point towards -v: prints without support when -v is up."""
    return CrossSection.batch_hull([CrossSection.circle(r, seg),
                                   CrossSection.square((0.02, 0.02), True).translate((0, -r * math.sqrt(2)))])


def extrude_y(cs_xz, y0, y1):
    """2D shape in (x, z) extruded along y."""
    return Manifold.extrude(cs_xz, y1 - y0).transform([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0]])


def extrude_x(cs_yz, x0, x1):
    """2D shape in (y, z) extruded along x."""
    return Manifold.extrude(cs_yz, x1 - x0).transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])


def chassis():
    """Printed upside down (deck side on the bed): no supports needed."""
    m = box(-CH_HW, CH_HW, -WALL_OUT_Y, WALL_OUT_Y, CH_BOT, CH_TOP)
    # cradle with a 45-degree roof (the roof is the underside when printed upside down)
    roof = CrossSection.batch_hull([CrossSection.circle(BAT_R_OUT, 64),
                                    CrossSection.square((0.02, 0.02), True).translate((0, BAT_R_OUT * math.sqrt(2)))])
    cr = extrude_x(roof.translate((0, ZB)), -30, 30) - cyl_x(BAT_R_IN, -31, 31, z=ZB)
    cr -= box(-40, 40, -20, 20, ZB - 30, ZB - 2.0)                  # open bottom, slight snap
    m += cr                                                         # battery zip ties sit at x = +/-20
    m += box(-CH_HW, CH_HW, -9, 9, ZB, CH_BOT + 0.5)                 # web
    fin = Manifold()                                                # holds the roof ridge up while printing
    for x0, x1 in ((CH_HW - 0.5, 18.0), (22.0, 30.0)):
        fin += box(x0, x1, -0.8, 0.8, ZB + BAT_R_OUT, CH_TOP)
    m += fin + fin.mirror((1, 0, 0))
    m -= cyl_x(BAT_R_IN, -31, 31, z=ZB)
    m -= box(-POCKET_HW, POCKET_HW, -GEAR_FACE_Y, GEAR_FACE_Y, ZC - POCKET_HH, CH_TOP + 1)
    m -= extrude_y(teardrop(2.3).translate((0, ZC)), -50, 50)        # gearbox boss + shaft
    for x in (-4.5, 4.5):
        m -= extrude_y(teardrop(0.9, 16).translate((x, ZC)), -50, 50)  # M1.6 face screws
    return m


def deck(x_front=DECK_X, pins=True):
    z0 = CH_TOP
    p = CrossSection.square((x_front + DECK_X - 8, 2 * DECK_Y - 8), True).offset(4, JoinType.Round, circular_segments=24)
    m = Manifold.extrude(p.translate(((x_front - DECK_X) / 2, 0)), DECK_T).translate((0, 0, z0))
    cut = box(-5, 5, -4, 4, z0 - 1, z0 + 5)                         # motor wire hole
    add = Manifold()
    x0 = CH_HW + 0.1
    cut += box(-DECK_X - 1, -DECK_X + 4, 8, 14, z0 - 1, z0 + 5)      # battery wire notch (rear)
    for xs in (1, -1):
        c = Manifold()
        for y in TIE_Y + tuple(-t for t in TIE_Y):                  # deck zip-tie slots
            c += box(9.4, 11.2, y - 1.75, y + 1.75, z0 - 1, z0 + 5)
        a = Manifold()
        for y0, y1 in ((5, 12.5), (17.5, 21.5), (-12.5, -5), (-21.5, -17.5)):  # locating rails
            a += box(x0, x0 + 1.2, y0, y1, z0 - 3, z0 + 0.01)
        if xs < 0:
            c, a = c.mirror((1, 0, 0)), a.mirror((1, 0, 0))
        cut += c
        add += a
    for ys in (1, -1):                                              # ribs that clamp the motors
        r = box(-3, 3, 7, 26, z0 - 0.3, z0 + 0.01)
        add += r if ys > 0 else r.mirror((0, 1, 0))
    cut += box(-21, -12, -20.5, -16.5, z0 - 1, z0 + 5)              # slide switch slot
    for px, py in (HEAD_PINS + BACK_PINS) if pins else ():          # dowel holes for head / back fork
        cut += Manifold.cylinder(10, PIN_D / 2, circular_segments=16).translate((px, py, z0 - 1))
    return m + add - cut


# ---------------- head: 2 eye horns + front roller fork ----------------
DECK_TOP = CH_TOP + DECK_T
PAD_T = 1.6
HEAD_PINS = ((5.0, 12.0), (5.0, -12.0), (24.0, 3.3), (24.0, -3.3))
BACK_PINS = ((-19.0, 3.3), (-19.0, -3.3))


def roller_centre(theta, phi_touch):
    """Roller centre (x, z) on the chassis so it meets the shell exactly at pitch phi_touch."""
    s = math.sin(math.radians(theta + phi_touch))
    rho = D * s + math.sqrt((D * s) ** 2 - (D * D - (R_IN - ROLLER_R) ** 2))
    t = math.radians(theta)
    return rho * math.cos(t), ZC + rho * math.sin(t)


def eye_geometry(side=1):
    """LED point, unit axis, length to the shell spot."""
    e, a = math.radians(EYE_EL), math.radians(EYE_SPLAY) * side
    spot = R_IN * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    led = np.array([LED_X, side * LED_Y, DECK_TOP + LED_DZ])
    v = spot - led
    return led, v / np.linalg.norm(v), float(np.linalg.norm(v)), spot


def _aim(m, led, u):
    p = math.degrees(math.acos(u[2])); q = math.degrees(math.atan2(u[1], u[0]))
    return m.rotate((0, p, q)).translate(tuple(led))


def horn(side, seg):
    led, u, L, _ = eye_geometry(side)
    k = (HORN_R1 - HORN_R0) / L
    ro0, ro1 = HORN_R0 + HORN_WALL, HORN_R1 + HORN_WALL
    outer = _aim(Manifold.cylinder(L + 4, ro0 - 2 * k, ro1 + 2 * k, seg).translate((0, 0, -2)), led, u)
    outer ^= Manifold.sphere(R_IN - EYE_GAP, 4 * seg)                   # mouth follows the shell curve
    foot = _aim(Manifold.cylinder(12, ro0 - 2 * k, ro0 + 10 * k, seg).translate((0, 0, -2)), led, u)
    under = box(led[0] - 7, led[0] + 7, led[1] - 7, led[1] + 7, DECK_TOP, DECK_TOP + PAD_T)
    m = outer + Manifold.batch_hull([foot, under])
    m -= _aim(Manifold.cylinder(L + 12, HORN_R0, HORN_R1 + 12 * k, seg), led, u)          # light channel
    m -= _aim(Manifold.cylinder(4, 2.6, circular_segments=24).translate((0, 0, -3.5)), led, u)   # LED legs
    m -= cyl_x(2.6, led[0] - 20, led[0], y=led[1], z=led[2], seg=24)                    # wire exit, back
    return m


def fork(xr, zr, x0, x1):
    """Two plates holding a roller on a filament axle at (xr, zr); base x0..x1 on the pad."""
    base = CrossSection.square((x1 - x0, PAD_T)).translate((x0, DECK_TOP))
    tip = CrossSection.circle(3.5, 32).translate((xr, zr))
    plate = CrossSection.batch_hull([base, tip])
    m = Manifold()
    for s in (1, -1):
        p = Manifold.extrude(plate, FORK_T).rotate((90, 0, 0)).translate((0, FORK_GAP / 2 + FORK_T, 0))
        m += p if s > 0 else p.mirror((0, 1, 0))
    return m - cyl_y(PIN_D / 2, -20, 20, x=xr, z=zr, seg=16)


def head(seg=64):
    pad = box(2, 27, -18, 18, DECK_TOP, DECK_TOP + PAD_T)
    xr, zr = roller_centre(*FRONT_ROLLER)
    m = pad + horn(1, seg) + horn(-1, seg) + fork(xr, zr, 18, 27)
    m = m.trim_by_plane((0, 0, 1), DECK_TOP)
    for y in (TIE_Y[0], -TIE_Y[0]):                                 # deck zip ties pass through
        m -= box(9.4, 11.2, y - 1.75, y + 1.75, DECK_TOP - 1, DECK_TOP + 5)
    for px, py in HEAD_PINS:
        m -= Manifold.cylinder(5.5, PIN_D / 2, circular_segments=16).translate((px, py, DECK_TOP - 0.5))
    return m


def back_fork():
    xr, zr = roller_centre(*BACK_ROLLER)
    m = box(-26, -15, -6, 6, DECK_TOP, DECK_TOP + PAD_T) + fork(xr, zr, -26, -15)
    for px, py in BACK_PINS:
        m -= Manifold.cylinder(5.5, PIN_D / 2, circular_segments=16).translate((px, py, DECK_TOP - 0.5))
    return m


def roller():
    m = Manifold.cylinder(ROLLER_W, ROLLER_R, circular_segments=48)
    m -= Manifold.cylinder(ROLLER_W + 2, 1.0, circular_segments=16).translate((0, 0, -1))   # 1.75 axle, free spin
    return m


def rollers_in_ball():
    out = Manifold()
    for th, ph in (FRONT_ROLLER, BACK_ROLLER):
        xr, zr = roller_centre(th, ph)
        out += roller().translate((0, 0, -ROLLER_W / 2)).rotate((-90, 0, 0)).translate((xr, 0, zr))
    return out


def tire_tpu():
    """Optional TPU tire that replaces the O-ring (prints flat, stretches ~4 %)."""
    m = torus(RHO_C - 1.0, T, 0.0, 128)
    return m.trim_by_plane((0, 0, 1), -T + 0.3).translate((0, 0, T - 0.3))


def pitch(v, phi):
    """Rotate chassis points about the axle; +phi lifts the front."""
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    x, z = v[:, 0], v[:, 2] - ZC
    return np.c_[x * c - z * s, v[:, 1], ZC + x * s + z * c]


# ---------------- dummy parts for checks ----------------
def dummies():
    mot = Manifold()
    for s in (1, -1):
        body = box(-N20_W / 2, N20_W / 2, 1.5, GEAR_FACE_Y, ZC - N20_H / 2, ZC + N20_H / 2)
        sh = cyl_y(SHAFT_D / 2, GEAR_FACE_Y, GEAR_FACE_Y + SHAFT_LEN, z=ZC, seg=16)
        mm = body + sh
        mot += mm if s > 0 else mm.mirror((0, 1, 0))
    bat = cyl_x(BAT_D / 2, -BAT_L / 2, BAT_L / 2, z=ZB)
    z0 = CH_TOP + DECK_T                                  # 10 mm tall electronics zone, rear half
    elec = box(-24, 1, -25, 25, z0, z0 + 10) - box(-30, -14, -7, 7, z0 - 1, z0 + 20)
    return mot, bat, elec


def verts(m):
    return np.asarray(m.to_mesh().vert_properties)[:, :3]


def env_r(v):
    """Worst-case distance from ball centre if the part spins about the axle."""
    rho = np.hypot(v[:, 0], v[:, 2] - ZC)
    return np.sqrt(v[:, 1] ** 2 + (rho + D) ** 2)


def save(m, name):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    t = trimesh.Trimesh(v, np.asarray(mesh.tri_verts), process=False)
    t.export(os.path.join(OUT, name))
    return t


def main():
    A, B = shell_bottom(SEG), shell_top(SEG)
    wR, wL = wheel_in_ball(SEG, 1), wheel_in_ball(SEG, -1)
    ch, dk = chassis(), deck()
    mot, bat, elec = dummies()
    hd, bf, rl = head(SEG // 2), back_fork(), rollers_in_ball()

    print(f"R_IN={R_IN}  ZC={ZC}  cord centre radius={RHO_C:.2f}  wheel OD~{2*(RHO_C+T):.1f}")
    led, u, L, spot = eye_geometry(1)
    print(f"eye: LED {np.round(led,1)} -> spot {np.round(spot,1)}, light guide {L - EYE_GAP:.1f} mm long, "
          f"eyes {np.linalg.norm(spot - eye_geometry(-1)[3]):.0f} mm apart on the shell")
    for nm, (th, ph) in (("front", FRONT_ROLLER), ("back", BACK_ROLLER)):
        print(f"{nm} roller centre (x,z) = {np.round(roller_centre(th, ph), 1)}")

    print("--- parts that must clear the shell at ANY pitch (<= %.2f) ---" % R_ENV)
    for name, m in (("chassis", ch), ("deck", dk), ("motors", mot), ("battery", bat), ("electronics 10mm", elec)):
        print(f"  {name:18s} worst radius {env_r(verts(m)).max():6.2f}")

    print("--- pitch sweep (+ = front up; forward driving tilts +) ---")
    rv = verts(rl)
    others = {"head/horns": verts(hd), "back fork": verts(bf)}
    phis = np.arange(-180, 180.5, 0.5)
    rgap = np.array([R_IN - np.linalg.norm(pitch(rv, p), axis=1).max() for p in phis])
    neg = phis[(phis < 0) & (rgap <= 0)]
    pos = phis[(phis > 0) & (rgap <= 0)]
    lo, hi = neg.max(), pos.min()
    print(f"  rollers stop the pitch at {lo:+.1f} / {hi:+.1f} deg; roller gap at rest {rgap[phis == 0][0]:.2f} mm")
    for nm, v in others.items():
        g = [R_IN - np.linalg.norm(pitch(v, p), axis=1).max() for p in phis[(phis >= lo) & (phis <= hi)]]
        g0 = R_IN - np.linalg.norm(v, axis=1).max()
        print(f"  {nm:12s} gap at rest {g0:5.2f} mm, smallest gap inside the roller range {min(g):5.2f} mm")

    # rough centre of gravity -> resting pitch (PLA parts at ~60 % fill)
    pla = lambda m, f=0.6: m.volume() / 1000 * 1.24 * f
    def cg(m):
        mm = m.to_mesh()
        return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts)).center_mass
    parts = {"18650": (45.0, np.array([0, 0, ZB])),
             "DRV8833+TP4056 under battery": (6.0, np.array([0, 0, ZB - BAT_D / 2 - 2])),
             "N20 x2": (22.0, np.array([0, 0, ZC])),
             "ESP32-C3+switch+wires on deck": (ELEC_DECK_G, np.array([ELEC_DECK_X, 0, DECK_TOP + 4])),
             "chassis": (pla(ch), cg(ch)), "deck": (pla(dk), cg(dk)), "head": (pla(hd), cg(hd)),
             "back fork": (pla(bf), cg(bf)), "wheels+tires": (pla(wR + wL) + 3, np.array([0, 0, ZC])),
             "rollers": (pla(rl, 1.0), cg(rl))}
    mtot = sum(p[0] for p in parts.values())
    c = sum(p[0] * p[1] for p in parts.values()) / mtot
    rest = math.degrees(math.atan2(-c[0], ZC - c[2]))
    print("--- mass budget ---")
    for k, (mg, pos) in parts.items():
        print(f"  {k:34s} {mg:5.1f} g  at x={pos[0]:+6.1f} z={pos[2]:+6.1f}")
    print(f"  inner robot ~{mtot:.0f} g, CG {(ZC - c[2]):.1f} mm below the axle "
          f"({-c[2]:.1f} mm below ball centre), x offset {c[0]:+.1f} mm -> rests at pitch {rest:+.1f} deg")
    wv = verts(wR)
    print(f"  wheel rim (no cord) worst radius {env_r(wv).max():6.2f}  (shell {R_IN})")
    print(f"  cord reaches {math.hypot(TIRE_Y, RHO_C + D) + T:6.2f}  (preload into shell {PRELOAD})")
    print("--- overlaps (mm^3, want ~0) ---")
    for n, a, b in (("wheelR x chassis", wR, ch), ("wheelL x chassis", wL, ch), ("wheel x deck", wR + wL, dk),
                    ("motors x chassis", mot, ch), ("battery x chassis", bat, ch), ("deck x chassis", dk, ch),
                    ("wheels x shellA", wR + wL, A), ("shellA x shellB", A, B),
                    ("head x deck", hd, dk), ("head x wheels", hd, wR + wL), ("head x electronics", hd, elec),
                    ("back fork x deck", bf, dk), ("back fork x elec", bf, elec), ("rollers x head", rl, hd),
                    ("rollers x backfork", rl, bf)):
        print(f"  {n:18s} {(a ^ b).volume():8.2f}")
    for y in (TIE_Y[0], -TIE_Y[0]):
        col = box(9.4, 11.2, y - 1.75, y + 1.75, DECK_TOP - 1, DECK_TOP + 45)
        print(f"  head over tie slot {y:+.1f} {(hd ^ col).volume():8.2f}")

    old = os.path.join(OUT, "6_eye_pod_print_x2.stl")
    if os.path.exists(old):
        os.remove(old)
    save(hd.translate((0, 0, -DECK_TOP)), "6_head_eyes_front_roller.stl")
    save(bf.translate((0, 0, -DECK_TOP)), "7_back_roller_fork.stl")
    save(roller(), "8_roller_print_x2.stl")
    save(tire_tpu(), "9_tire_TPU_optional_x2.stl")

    cflip = ch.rotate((180, 0, 0))
    save(cflip.translate((0, 0, -cflip.bounding_box()[2])), "3_chassis.stl")
    dflip = dk.rotate((180, 0, 0))
    save(dflip.translate((0, 0, -dflip.bounding_box()[2])), "4_deck.stl")
    save(wheel(SEG), "5_wheel_print_x2.stl")
    save(A.translate((0, 0, R_OUT)), "1_shell_bottom_with_lip.stl")          # dome down
    save(B.mirror((0, 0, 1)).translate((0, 0, R_OUT)), "2_shell_top.stl")    # dome down
    return dict(A=A, B=B, wR=wR, wL=wL, ch=ch, dk=dk, mot=mot, bat=bat, hd=hd, bf=bf, rl=rl)


# ======================= v2: one-piece bowl body (like the MakerWorld robot) =======================
OUT_V2 = os.path.join(OUT, "v2_bowl")
BODY_CLR = 1.5          # body -> shell gap at the worst pitch the rollers allow
BODY_WALL = 1.6
Z_RIM = 10.0            # open top behind the face
X_FACE = 12.0           # the face (eyes + front roller) starts here
EYE2_EL, EYE2_SPLAY = 45.0, 25.0
FUNNEL_LEN = 16.0       # LED sits this far inside the body surface
DECK2_FRONT = 12.0
FACE_LAT = 48.0         # face skin stops at this latitude (steeper would need support inside)
BOSS_REACH = 16.0       # how far the eye boss reaches forward/down to meet the face skin
WINDOW_HW = 14.0        # bottom window half-width (TP4056 is 26 mm wide)
BAT2_X = 0.0            # battery position in the v2 cradle (a front stop locates it)
DRV2_X = (-29.0, -13.0)  # DRV8833 under the rear half of the battery (balances the face); further back hits the shell
TP2_X = (-12.0, 5.0)     # TP4056 next to it, USB-C reachable through the bottom window
ESP2_X = -16.0      # centre of what sits on the deck (ESP32-C3 + switch); tune for a level rest


def pitch_envelope(r, seg):
    """Everything that stays inside a sphere of radius r at every pitch the rollers allow."""
    lo, hi = FRONT_ROLLER[1], BACK_ROLLER[1]
    s = Manifold.sphere(r, seg).translate((0, 0, -ZC))
    out = None
    for p in np.arange(lo - 1.5, hi + 1.51, 3.0):
        m = s.rotate((0, float(p), 0)).translate((0, 0, ZC))
        out = m if out is None else out ^ m
    return out


def eye2(side):
    e, a = math.radians(EYE2_EL), math.radians(EYE2_SPLAY) * side
    u = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    return (R_IN - BODY_CLR - FUNNEL_LEN) * u, u          # LED floor centre, axis


def funnel(side, seg, inner):
    led, u = eye2(side)
    k = (HORN_R1 - HORN_R0) / FUNNEL_LEN
    L = FUNNEL_LEN + 6
    if not inner:
        w = HORN_WALL
        return _aim(Manifold.cylinder(L + 2, HORN_R0 + w - 2 * k, HORN_R1 + w + 6 * k, seg).translate((0, 0, -2)), led, u)
    ch = _aim(Manifold.cylinder(L + 4, HORN_R0, HORN_R1 + (L + 4 - FUNNEL_LEN) * k, seg), led, u)
    return ch + _aim(Manifold.cylinder(4, 2.6, circular_segments=24).translate((0, 0, -3.5)), led, u)


# ---------------- mouth: 3rd WS2812 behind a smile mask ----------------
MOUTH_EL = 12.0          # mouth centre elevation on the ball (under the front roller)
MOUTH_TILT = 45.0        # light guide axis elevation: 45 deg prints without support
MOUTH_LEN = 18.0         # LED floor -> body surface along the axis
MOUTH_W, MOUTH_H = 24.0, 11.0   # guide opening; 11 mm lets a 10 mm LED board go in through the mouth
MOUTH_R_SURF = R_IN - BODY_CLR - 1.2
MASK_T, MASK_SEAT = 1.4, 3.0    # smile mask thickness; seat depth below the surface
MASK_CLR = 0.25


def mouth_geometry():
    e, t = math.radians(MOUTH_EL), math.radians(MOUTH_TILT)
    spot = MOUTH_R_SURF * np.array([math.cos(e), 0.0, math.sin(e)])
    u = np.array([math.cos(t), 0.0, math.sin(t)])
    return spot - MOUTH_LEN * u, u, spot


def stadium(w, h, seg=32):
    """Rounded slot, w sideways (ball y) x h 'up' in the guide plane."""
    r = h / 2
    s = CrossSection.batch_hull([CrossSection.circle(r, seg).translate((-(w / 2 - r), 0)),
                                 CrossSection.circle(r, seg).translate((w / 2 - r, 0))])
    return s.rotate(90)            # (sideways, up) -> guide-local (x = down, y = sideways)


def smile(w=MOUTH_W, h=MOUTH_H):
    """Crescent smile aperture, same plane as stadium()."""
    a = CrossSection.circle(20, 128).translate((0, 16.5))
    b = CrossSection.circle(21, 128).translate((0, 21.5))
    clip = CrossSection.batch_hull([CrossSection.circle(h / 2 - 0.9, 32).translate((-(w / 2 - h / 2), 0)),
                                    CrossSection.circle(h / 2 - 0.9, 32).translate((w / 2 - h / 2, 0))])
    return ((a - b) ^ clip).rotate(90)


def mouth_parts(seg=48):
    led, u, _ = mouth_geometry()
    w = HORN_WALL
    tip = MOUTH_LEN + 8
    plate = lambda cs, z: _aim(Manifold.extrude(cs, 0.01).translate((0, 0, z)), led, u)
    big = stadium(MOUTH_W + 2 * MASK_CLR + 0.8 + 2 * w, MOUTH_H + 2 * MASK_CLR + 0.8 + 2 * w)   # wall around the seat
    outer = Manifold.batch_hull([_aim(Manifold.cylinder(2, HORN_R0 + w, circular_segments=seg).translate((0, 0, -2)), led, u),
                                 plate(big, MOUTH_LEN - MASK_SEAT - 1.5), plate(big, tip)])
    inner = Manifold.batch_hull([plate(CrossSection.circle(HORN_R0, seg), 0.0),
                                 plate(stadium(MOUTH_W, MOUTH_H), MOUTH_LEN)])
    inner += _aim(Manifold.extrude(stadium(MOUTH_W, MOUTH_H), 20).translate((0, 0, MOUTH_LEN - 0.01)), led, u)
    seat = _aim(Manifold.extrude(stadium(MOUTH_W + 2 * MASK_CLR + 0.8, MOUTH_H + 2 * MASK_CLR + 0.8), 20)
                .translate((0, 0, MOUTH_LEN - MASK_SEAT)), led, u)                     # mask rests on this step
    inner += _aim(Manifold.cylinder(4, 2.6, circular_segments=24).translate((0, 0, -3.5)), led, u)
    slab = box(-60, 60, -BODY_WALL / 2, BODY_WALL / 2, -60, 60)
    rib = Manifold.batch_hull([outer, outer.translate((BOSS_REACH, 0, -BOSS_REACH))]) ^ slab
    tunnel = cyl_x(2.6, 19.0, led[0], y=0, z=led[2], seg=24)                         # wires out to the tie gap
    return outer, rib, inner + seat + tunnel


def smile_mask():
    """Separate print: flat plate with the smile cut out; glue it into the mouth seat."""
    m = Manifold.extrude(stadium(MOUTH_W + 0.8, MOUTH_H + 0.8), MASK_T)
    return m - Manifold.extrude(smile(), MASK_T + 2).translate((0, 0, -1))


def body(seg=128):
    B_out = pitch_envelope(R_IN - BODY_CLR, seg)
    B_in = pitch_envelope(R_IN - BODY_CLR - BODY_WALL, seg)
    skin = (B_out ^ box(-60, 60, -WALL_OUT_Y, WALL_OUT_Y, -60, 60)) - \
           (B_in ^ box(-60, 60, -GEAR_FACE_Y, GEAR_FACE_Y, -60, 60))
    face_top = (R_IN - BODY_CLR) * math.sin(math.radians(FACE_LAT))  # higher skin would overhang inside
    skin -= box(-60, X_FACE, -60, 60, Z_RIM, 60)                     # open top behind the face
    skin -= box(-60, 60, -60, 60, face_top, 60)

    xr, zr = roller_centre(*FRONT_ROLLER)
    xb, zb = roller_centre(*BACK_ROLLER)
    th = math.radians(FRONT_ROLLER[0])
    ffork = CrossSection.batch_hull([CrossSection.circle(3.5, 32).translate((xr, zr)),
                                     CrossSection.circle(3.5, 32).translate((xr + 9 * math.cos(th), zr + 9 * math.sin(th))),
                                     CrossSection.circle(3.5, 32).translate((xr + 9, zr - 9))])   # 45-deg foot to the skin
    bfork = CrossSection.batch_hull([CrossSection.circle(3.5, 32).translate((xb, zb)),        # 45-deg underside
                                     CrossSection.circle(3.5, 32).translate((xb - 9, zb - 9))])
    forks = Manifold()
    for cs in (ffork, bfork):
        p = extrude_y(cs, FORK_GAP / 2, FORK_GAP / 2 + FORK_T)
        forks += p + p.mirror((0, 1, 0))
    forks ^= B_out

    eyes = Manifold()
    for s in (1, -1):                       # funnel + a thin 45-deg rib down to the face skin: no mid-air start
        f = funnel(s, 48, False)
        led, u = eye2(s)
        q = math.degrees(math.atan2(u[1], u[0]))
        slab = box(-60, 60, -BODY_WALL / 2, BODY_WALL / 2, -60, 60).rotate((0, 0, q)).translate((led[0], led[1], 0))
        eyes += f + (Manifold.batch_hull([f, f.translate((BOSS_REACH, 0, -BOSS_REACH))]) ^ slab)
    mo, mrib, mcut = mouth_parts(48)
    m = skin + chassis() + forks + (eyes ^ B_out) + ((mo + mrib) ^ B_out)
    m -= funnel(1, 48, True) + funnel(-1, 48, True) + mcut
    for s in (1, -1):                                               # LED wires leave straight backwards
        led, _ = eye2(s)
        m -= cyl_x(2.6, led[0] - 25, led[0], y=led[1], z=led[2], seg=24)
    m -= box(-POCKET_HW, POCKET_HW, -GEAR_FACE_Y, GEAR_FACE_Y, ZC - POCKET_HH, CH_TOP + 1)
    m -= cyl_x(BAT_R_IN, -31, 31, z=ZB)
    up = lambda r, s=32: teardrop(r, s).scale((1, -1))               # printed upright: point up
    m -= extrude_y(up(2.3).translate((0, ZC)), -50, 50)             # gearbox boss + shaft
    for x in (-4.5, 4.5):
        m -= extrude_y(up(0.9, 16).translate((x, ZC)), -50, 50)     # M1.6 screws through the flats
    for (x, z), th_deg in (((xr, zr), FRONT_ROLLER[0]), ((xb, zb), BACK_ROLLER[0])):
        t_ = math.radians(th_deg)
        slot = CrossSection.batch_hull([CrossSection.circle(ROLLER_R + 0.6, 32).translate((x, z)),   # open to
                                        CrossSection.circle(ROLLER_R + 0.6, 32).translate(            # the outside
                                            (x + 15 * math.cos(t_), z + 15 * math.sin(t_)))])
        m -= extrude_y(slot, -FORK_GAP / 2, FORK_GAP / 2)
        m -= cyl_y(PIN_D / 2, -20, 20, x=x, z=z, seg=16)
    m -= box(-35, 35, -WINDOW_HW, WINDOW_HW, -60, ZB - 2.0)          # battery + boards go in from below
    sx = BAT2_X + BAT_L / 2 + 0.3                                    # front stop: battery sits BAT2_X back
    arch = (cyl_x(BAT_R_OUT, 29.5, sx + 1.6, z=ZB) - cyl_x(BAT_R_IN, 29.0, sx + 1.6, z=ZB)) ^ \
           box(20, 40, -20, 20, ZB - 2.0, ZB + 20)                   # cradle extension, same lips as the cradle
    cap = cyl_x(BAT_R_IN + 0.1, sx, sx + 1.6, z=ZB) ^ box(20, 40, -20, 20, ZB + 3.0, ZB + 20)
    m += arch + cap
    m = m.trim_by_plane((0, 0, 1), m.bounding_box()[2] + 1.2)        # small flat foot for the print bed
    return m.simplify(0.01)                                         # drop sliver triangles from the sphere stack


def main_v2():
    os.makedirs(OUT_V2, exist_ok=True)
    bd = body(SEG)
    dk = deck(DECK2_FRONT, pins=False)
    wR, wL = wheel_in_ball(SEG, 1), wheel_in_ball(SEG, -1)
    mot, bat, _ = dummies()
    bat = bat.translate((BAT2_X, 0, 0))
    rl = rollers_in_ball()
    bot = ZB - BAT_D / 2
    boards = box(*DRV2_X, -9.2, 9.2, bot - 3.5, bot - 0.2) + box(*TP2_X, -13, 13, bot - 3.5, bot - 0.2)
    esp = box(-19, -1, 2, 24.5, DECK_TOP, DECK_TOP + 8) + box(-24, -8, -26, -9, DECK_TOP, DECK_TOP + 6)

    print(f"body volume {bd.volume()/1000:.1f} cm3, genus {bd.genus()}")
    for s in (1, -1):
        led, u = eye2(s)
        v = verts(bd)
        near = v[(v @ u) / np.linalg.norm(v, axis=1) > math.cos(math.radians(9))]
        print(f"eye {s:+d}: LED {np.round(led,1)}, mouth -> shell gap at rest {R_IN - np.linalg.norm(near, axis=1).max():.2f} mm")
    print(f"eyes {np.linalg.norm(R_IN * (eye2(1)[1] - eye2(-1)[1])):.0f} mm apart on the shell")
    mled, mu, mspot = mouth_geometry()
    v = verts(bd)
    near = v[(np.abs(v[:, 1]) < MOUTH_W / 2) & ((v @ (mspot / np.linalg.norm(mspot))) > np.linalg.norm(mspot) - 6)]
    print(f"mouth: LED {np.round(mled,1)}, centre {math.degrees(math.atan2(mspot[2], mspot[0])):.0f} deg up, "
          f"{np.degrees(np.arcsin(eye2(1)[1][2])) - MOUTH_EL:.0f} deg below the eyes, "
          f"surface -> shell gap {R_IN - np.linalg.norm(near, axis=1).max():.2f} mm")

    print("--- pitch sweep ---")
    phis = np.arange(-180, 180.5, 0.5)
    rv = verts(rl)
    rgap = np.array([R_IN - np.linalg.norm(pitch(rv, p), axis=1).max() for p in phis])
    lo, hi = phis[(phis < 0) & (rgap <= 0)].max(), phis[(phis > 0) & (rgap <= 0)].min()
    print(f"  rollers stop the pitch at {lo:+.1f} / {hi:+.1f} deg, roller gap at rest {rgap[phis == 0][0]:.2f} mm")
    rng = phis[(phis >= lo) & (phis <= hi)]
    for nm, m in (("body", bd), ("deck", dk), ("motors", mot), ("battery", bat), ("boards under battery", boards),
                  ("ESP32/TP zone", esp)):
        v = verts(m)
        g = min(R_IN - np.linalg.norm(pitch(v, p), axis=1).max() for p in rng)
        print(f"  {nm:22s} gap at rest {R_IN - np.linalg.norm(v, axis=1).max():5.2f}  worst in range {g:5.2f} mm")

    print("--- overlaps (mm^3, want ~0) ---")
    for n, a, b in (("body x wheels", bd, wR + wL), ("body x deck", bd, dk), ("body x motors", bd, mot),
                    ("body x battery", bd, bat), ("body x boards", bd, boards), ("body x ESP32 zone", bd, esp),
                    ("body x rollers", bd, rl), ("deck x motors", dk, mot), ("deck x wheels", dk, wR + wL)):
        print(f"  {n:20s} {(a ^ b).volume():8.2f}")

    pla = lambda m, f=0.6: m.volume() / 1000 * 1.24 * f
    def cg(m):
        mm = m.to_mesh()
        return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts)).center_mass
    parts = {"18650": (45.0, np.array([BAT2_X, 0, ZB])),
             "DRV8833+TP4056 under battery": (6.0, np.array([(sum(DRV2_X) + sum(TP2_X)) / 4, 0, bot - 2])),
             "N20 x2": (22.0, np.array([0, 0, ZC])), "mouth + eye LEDs": (1.0, mouth_geometry()[0]),
             "ESP32+switch on deck": (ELEC_DECK_G, np.array([ESP2_X, 0, DECK_TOP + 4])),
             "body": (pla(bd, 0.8), cg(bd)), "deck": (pla(dk), cg(dk)),
             "wheels+tires": (pla(wR + wL) + 3, np.array([0, 0, ZC])), "rollers": (pla(rl, 1.0), cg(rl))}
    mtot = sum(p[0] for p in parts.values())
    c = sum(p[0] * p[1] for p in parts.values()) / mtot
    print("--- mass budget ---")
    for k, (mg, pos) in parts.items():
        print(f"  {k:30s} {mg:5.1f} g  at x={pos[0]:+6.1f} z={pos[2]:+6.1f}")
    print(f"  inner robot ~{mtot:.0f} g, CG {ZC - c[2]:.1f} mm below the axle, x {c[0]:+.1f} mm "
          f"-> rests at pitch {math.degrees(math.atan2(-c[0], ZC - c[2])):+.1f} deg")

    sv = lambda m, n: save(m, os.path.join("v2_bowl", n))
    sv(shell_bottom(SEG).translate((0, 0, R_OUT)), "1_shell_bottom_with_lip.stl")
    sv(shell_top(SEG).mirror((0, 0, 1)).translate((0, 0, R_OUT)), "2_shell_top.stl")
    sv(bd.translate((0, 0, -bd.bounding_box()[2])), "3_body.stl")
    dflip = dk.rotate((180, 0, 0))
    sv(dflip.translate((0, 0, -dflip.bounding_box()[2])), "4_deck.stl")
    sv(wheel(SEG), "5_wheel_print_x2.stl")
    sv(roller(), "6_roller_print_x2.stl")
    sv(tire_tpu(), "7_tire_TPU_optional_x2.stl")
    sv(smile_mask(), "8_smile_mask.stl")
    return dict(bd=bd, dk=dk, wR=wR, wL=wL, rl=rl, mot=mot, bat=bat, boards=boards, esp=esp)


if __name__ == "__main__":
    main_v2() if "v2" in sys.argv[1:] else main()
