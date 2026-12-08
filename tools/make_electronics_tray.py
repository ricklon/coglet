# /// script
# requires-python = ">=3.10"
# dependencies = ["trimesh", "numpy", "scipy", "shapely", "networkx", "rtree", "lxml", "manifold3d"]
# ///
"""Generate a tray that holds the carrier perfboard and the PCA9685 between P18 and P19.

The tray is one printed plate that sits straight on P18's four free bosses
(Ø2.1 pilots): shallow pockets in its flat underside drop over the bosses so it
stays put while it is screwed down, and three M2.5 screws hold it. It is open over the oval slot,
where the gear comes up through it. Both boards screw to standoffs on the tray
with M2 screws. Third version (2026-12-08, owner's test fits): the first, on
four loose 4.6 mm spacers, made the stack too tall and the spacers were hard
to hold; in the second, the perfboard (3 mm above the PCA9685) pressed on P19.

Placement, in P18's print frame (see POST-RISERS.md):

- PCA9685 lengthwise across the plate between posts C and D. Its servo header
  row faces D/E and sits under P19's opening there, so the plugs and their
  wires rise into P19. Its right-angle 6-pin header is removed (owner).
- Perfboard over the oval slot, where a gear rises 5 mm above the plate
  (owner's measurement). The tray is cut away there. The perfboard sits at
  the PCA9685's height (owner, 2026-12-08: at 3 mm higher it pressed on P19),
  so its PCB is only just above the gear top: its underside must stay flat
  over the slot. The XIAO end sits under
  P19's middle opening, USB-C toward the B-C gap.

Board envelopes are simplified boxes. The PCA9685 comes from the owner's STEP
model; the perfboard from tools/carrier/carrier.py and the owner's 16 mm
overall height. Every clearance below is computed against the upstream reference
mesh, with P19 raised by the post risers. This version has not been printed.

    uv run tools/make_electronics_tray.py
"""
import argparse
import json
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/carrier'))
import make_post_risers as risers  # noqa: E402
import carrier  # noqa: E402

CAD = ROOT / 'hardware/mechanical'
PLATE_TOP_Z = 16.0
PLATE_CENTRE, PLATE_R = (192.42, 55.27), 47.47   # circle fitted to P18's plate edge
GEAR_TOP_Z = PLATE_TOP_Z + 5.0                    # owner: the gear rises 5 mm through the oval slot
OVAL_SLOT = (159.0, 39.5, 176.0, 77.0)            # bounds of P18's oval slot, with a margin
BOSSES = [(171.29, 20.81), (172.27, 82.02), (213.61, 46.21), (221.39, 88.88)]  # Ø2.1 pilots
# The boss by post A is 4.2 mm from a perfboard standoff, under the perfboard's wiring: no
# screw there. The tray just rests on it, held in place by its pocket.
SCREWED = [True, False, True, True]

# PCA9685, board frame: x along the long side, y across, z = 0 at the PCB's underside.
# Outline, holes and header columns from Adafruit's dimensioned board drawing (owner,
# 2026-12-08): 2.45 x 1.00 in, holes 2.20 x 0.75 in apart and centred, servo header
# groups starting 0.95 in left of centre and 0.5 / 0.6 / 0.5 in apart. The owner's STEP
# had the holes 2.1 mm short; its heights are kept: pins 8.5 mm above the PCB, terminal
# block 8.8 mm, tails 0.5 mm below. The board in the robot has no upright capacitor and
# (removed) no right-angle 6-pin header.
IN = 25.4
PCA_L, PCA_W, PCA_T = 2.45 * IN, 1.00 * IN, 1.5
PCA_HOLES = [(sx * 1.10 * IN, sy * 0.375 * IN) for sx in (-1, 1) for sy in (-1, 1)]
PCA_GROUPS = [-0.95 * IN, -0.45 * IN, 0.15 * IN, 0.65 * IN]   # first column of each group of four
PCA_HEADER = (-1.0 * IN, -12.7, 1.0 * IN, -4.9)  # x0, y0, x1, y1; rows at y -6.2, -8.75, -11.3
# Servo groups in use (channels 0-8, three groups of four): at the low-x end, where the
# owner's photos show them plugged. Each plug row spans its group's pins +-1.27 mm.
PCA_PLUGGED = [(g - 0.05 * IN, g + 0.35 * IN) for g in PCA_GROUPS[:3]]
PLUG_TOP = 1.5 + 2.5 + 14.0 + 6.0        # plastic base, plug housing, wire bend


def to_trimesh(solid):
    return risers.to_trimesh(solid)


def prism(polygon, z0, z1):
    return risers.extrude(polygon, z0, z1)


def boxm(x0, y0, z0, x1, y1, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(x, y, z0, z1, d, n=48):
    return mf.Manifold.cylinder(z1 - z0, d / 2, d / 2, n).translate([x, y, z0])


def place(solid, transform):
    return solid.transform(transform)


def frame(rot_deg, tx, ty, tz):
    """Board frame -> P18 frame: rotate about Z, then translate (a 3x4 matrix)."""
    a = np.radians(rot_deg)
    c, s = np.cos(a), np.sin(a)
    return [[c, -s, 0, tx], [s, c, 0, ty], [0, 0, 1, tz]]


def xy(transform, x, y):
    m = np.asarray(transform)
    return tuple((m[:2, :2] @ [x, y] + m[:2, 3]).tolist())


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--riser', type=float, default=4.0, help='post riser height H, mm (as built)')
    p.add_argument('--pocket', type=float, default=0.6, help='depth of the pockets over the bosses, mm')
    p.add_argument('--gear-margin', type=float, default=0.6, help='tray cut-out beyond the oval slot, mm')
    p.add_argument('--floor', type=float, default=2.5, help='tray thickness, mm')
    p.add_argument('--pca-shift', type=float, default=7.5,
                   help="PCA9685 moved this far toward D/E from the owner's placement, mm")
    p.add_argument('--pca-dy', type=float, default=2.5, help='and this far toward A/D, mm (clears post C)')
    p.add_argument('--pca-gap', type=float, default=2.0, help='PCB underside above the tray, mm')
    p.add_argument('--perf-x', type=float, default=184.0, help='perfboard centre x, mm')
    p.add_argument('--perf-y', type=float, default=59.4, help='perfboard centre y, mm')
    p.add_argument('--perf-gap', type=float, default=None,
                   help="perfboard PCB underside above the tray, mm (default: --pca-gap, the PCA9685's height)")
    p.add_argument('--perf-under', type=float, default=1.5,
                   help='solder joints and wires below the perfboard, away from the gear, mm')
    p.add_argument('--perf-height', type=float, default=16.0, help='perfboard overall height (owner), mm')
    p.add_argument('--amp-height', type=float, default=8.0, help='amp end above the perfboard, mm (estimate)')
    args = p.parse_args()

    # ------------------------------------------------------------ the parts around it
    scene = trimesh.load(risers.SOURCE, force='scene')
    p18_mesh, p19_mesh = risers.part(scene, 'C068-O20-P18'), risers.part(scene, 'C068-O20-P19')
    p19_mesh.apply_translation(risers.P19_ON_P18)
    p18 = risers.to_manifold(p18_mesh)
    p19 = risers.to_manifold(p19_mesh).translate([0, 0, args.riser])
    riser_parts = [risers.to_manifold(trimesh.load(CAD / f'exports/post-riser-{n}.stl'))
                   for n in risers.ADAPTERS]
    around = {'P18': p18, 'P19 (raised)': p19, 'risers': mf.Manifold.batch_boolean(riser_parts, mf.OpType.Add)}

    # Boss tops, measured.
    boss_top = []
    for bx, by in BOSSES:
        hits = p18_mesh.ray.intersects_location([[bx + 3.0, by, 60]], [[0, 0, -1]])[0]
        boss_top.append(round(float(hits[:, 2].max()), 2))

    floor0 = round(max(boss_top) - args.pocket, 2)   # flat underside; the bosses sit in pockets
    floor1 = floor0 + args.floor

    # The oval slot, from P18's plate: the gear comes up inside it.
    sec = p18_mesh.section(plane_origin=[0, 0, PLATE_TOP_Z - 0.1], plane_normal=[0, 0, 1])
    slot = [Polygon(h) for g in sec.to_2D(to_2D=np.eye(4))[0].polygons_full for h in g.interiors
            if Polygon(h).contains(Point(167.0, 57.0))][0]

    # ------------------------------------------------------------ PCA9685
    # The owner placed it rotated 90°: board x -> +Y, board y -> -X, centre (210, 62).
    pca_t = frame(90, 210 + args.pca_shift, 62 + args.pca_dy, floor1 + args.pca_gap)
    pcb = boxm(-PCA_L / 2, -PCA_W / 2, 0, PCA_L / 2, PCA_W / 2, PCA_T)
    # Header pin tails, 0.5 mm below the PCB: 16 columns in four groups, rows y -11.3..-6.2.
    pin_x = [g + 0.1 * IN * i for g in PCA_GROUPS for i in range(4)]
    tails = mf.Manifold.batch_boolean([boxm(x - 0.8, -12.0, -0.5, x + 0.8, -5.5, 0)
                                       for x in pin_x], mf.OpType.Add)
    pca_body = (pcb + boxm(-PCA_L / 2 + 0.5, -PCA_W / 2, PCA_T, PCA_L / 2 - 0.5, PCA_W / 2, PCA_T + 2.0)  # SMD parts
                + tails + boxm(*PCA_HEADER[:2], PCA_T, *PCA_HEADER[2:], PCA_T + 8.5)  # headers
                + boxm(-3, 5, PCA_T, 3, 12.5, PCA_T + 8.8))                     # V+ terminal
    pca_plugs = mf.Manifold.batch_boolean(
        [boxm(x0, PCA_HEADER[1], PCA_T, x1, PCA_HEADER[3], PLUG_TOP) for x0, x1 in PCA_PLUGGED], mf.OpType.Add)
    pca_env, pca_plug_env = place(pca_body, pca_t), place(pca_plugs, pca_t)
    pca_holes = [xy(pca_t, *h) for h in PCA_HOLES]

    # ------------------------------------------------------------ perfboard
    # Board frame from carrier.py: u across (38.1), v along (50.8), row 1 (XIAO, USB-C) at -v.
    # Placed with v along +Y, so USB-C faces the B-C gap.
    # At the PCA9685's height. The underside joints (perf_under) must clear the tray's floor.
    perf_gap = args.pca_gap if args.perf_gap is None else args.perf_gap
    if args.perf_under > perf_gap - 0.3:
        raise SystemExit(f'--perf-under {args.perf_under} leaves no room above the tray (gap {perf_gap})')
    perf_pcb_z = floor1 + perf_gap
    perf_t = frame(0, args.perf_x, args.perf_y, perf_pcb_z)
    W, L, T = carrier.BOARD_W, carrier.BOARD_H, carrier.BOARD_T
    xiao_top = args.perf_height - args.perf_under
    u0, u1, v0, v1 = carrier.amp_box()
    # Underside wires and links keep 3.5 mm from the corner holes (carrier.CORNER_KEEP_MM).
    under = boxm(-W / 2, -L / 2, -args.perf_under, W / 2, L / 2, 0)
    for hx, hy in carrier.M2_HOLES:
        under -= cyl(hx, hy, -args.perf_under - 1, 1, 2 * carrier.CORNER_KEEP_MM)
    perf_body = (under + boxm(-W / 2, -L / 2, 0, W / 2, L / 2, T)
                 + boxm(carrier.XIAO_U - carrier.XIAO_W / 2, -L / 2, T,
                        carrier.XIAO_U + carrier.XIAO_W / 2, carrier.XIAO_V + carrier.XIAO_L / 2, xiao_top)
                 + boxm(u0, v0, T, u1, v1, T + args.amp_height))
    # USB-C plug and cable boot, straight out of the row-1 edge at the XIAO's height.
    usb = boxm(carrier.XIAO_U - 6, -L / 2 - 35, T + 1.5, carrier.XIAO_U + 6, -L / 2, T + 9.5)
    perf_env, usb_env = place(perf_body, perf_t), place(usb, perf_t)
    perf_holes = [xy(perf_t, *h) for h in carrier.M2_HOLES]

    # ------------------------------------------------------------ the tray
    pca_fp = affinity.rotate(box(-PCA_L / 2, -PCA_W / 2, PCA_L / 2, PCA_W / 2), 90, origin=(0, 0))
    pca_fp = affinity.translate(pca_fp, 210 + args.pca_shift, 62 + args.pca_dy)
    perf_fp = box(args.perf_x - W / 2, args.perf_y - L / 2, args.perf_x + W / 2, args.perf_y + L / 2)
    pads = [Point(b).buffer(5.0) for b in BOSSES] + [Point(h).buffer(3.5) for h in pca_holes + perf_holes]
    outline = unary_union([pca_fp.buffer(-1.0), perf_fp.buffer(-1.0)] + pads).convex_hull
    outline = outline.intersection(Point(PLATE_CENTRE).buffer(PLATE_R + 6.0, 128))
    # Keep clear of the posts, their feet at tray level and the riser sleeves (down to z 27.35).
    keep = []
    for z in (max(boss_top) + 0.2, floor1 - 0.3, risers.SHOULDER_Z - 0.25):   # above the boss tops
        sec = p18_mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        keep += list(sec.to_2D(to_2D=np.eye(4))[0].polygons_full)
    posts = unary_union(keep)
    outline = outline.difference(posts.buffer(2.0))
    outline = outline.buffer(-1.0).buffer(1.0)
    if outline.geom_type != 'Polygon':
        outline = max(outline.geoms, key=lambda g: g.area)

    tray = prism(outline, floor0, floor1)
    # Pockets that drop over the Ø8 bosses, so the tray can't slide while it is screwed down.
    for (bx, by), top in zip(BOSSES, boss_top):
        tray -= cyl(bx, by, floor0 - 1, top, 8.6)
    for hx, hy in pca_holes:
        tray += cyl(hx, hy, floor1 - 0.01, floor1 + args.pca_gap, 5.0)
    for hx, hy in perf_holes:
        tray += cyl(hx, hy, floor1 - 0.01, floor1 + perf_gap, 5.0)
    for hx, hy in pca_holes + perf_holes:
        tray -= cyl(hx, hy, floor0 - 1, floor1 + 10, 1.7)                    # M2 self-tapping
    for (bx, by), screwed in zip(BOSSES, SCREWED):
        if screwed:
            tray -= cyl(bx, by, floor0 - 1, floor1 + 1, 2.8)                 # M2.5 clearance
            tray -= cyl(bx, by, floor1 - 1.2, floor1 + 0.01, 5.4)            # head sits 1.2 mm down
    # Notch the standoffs wherever they meet the boards' undersides (solder tails, links).
    tray -= risers.grow_xy(pca_env, 0.4) + risers.grow_xy(perf_env, 0.4)
    # Open over the oval slot: the gear rises through the tray's level.
    tray -= prism(slot.buffer(args.gear_margin), floor0 - 1, perf_pcb_z)
    # And clear of P18 wherever the underside meets the bosses' fillets or the plate's rim.
    tray -= risers.grow_xy(p18 ^ boxm(140, 0, PLATE_TOP_Z - 1, 250, 110, perf_pcb_z), 0.3)
    pieces = sorted(tray.decompose(), key=lambda s: -s.volume())
    dropped = [round(s.volume(), 2) for s in pieces[1:]]
    tray = pieces[0]

    # Every standoff must survive the cuts: a full wall around its pilot, all the way up.
    standoffs = {}
    for name, holes, top in (('PCA9685', pca_holes, floor1 + args.pca_gap), ('perfboard', perf_holes, perf_pcb_z)):
        for hx, hy in holes:
            ring = cyl(hx, hy, max(boss_top) + 0.1, top - 0.6, 3.4) - cyl(hx, hy, floor0 - 1, top, 1.8)
            standoffs[f'{name} ({hx:.1f}, {hy:.1f})'] = round((tray ^ ring).volume() / ring.volume(), 3)
    if min(standoffs.values()) < 0.97:
        raise SystemExit(f'a standoff was cut into: {standoffs}')

    # ------------------------------------------------------------ checks
    def vol(a, b):
        return round((a ^ b).volume(), 3)
    report = {
        'riser_mm': args.riser, 'tray_z_mm': [floor0, floor1], 'boss_tops_z_mm': [round(z, 2) for z in boss_top],
        'boss_pocket_depth_mm': args.pocket, 'floor_over_bosses_under_screw_head_mm': round(floor1 - 1.2 - max(boss_top), 2),
        'gear_cutout': {'slot_bounds_xy_mm': [round(v, 2) for v in slot.bounds], 'margin_mm': args.gear_margin},
        # Over the oval slot the gear's teeth come up under the perfboard itself: nothing on the
        # underside there may hang lower than this (the envelope's joints are taken as clear of it).
        'gear_top_to_perfboard_pcb_mm': round(perf_pcb_z - GEAR_TOP_Z, 2),
        'perfboard_strip_over_gear_x_mm': [round(args.perf_x - W / 2, 1), round(slot.bounds[2] + args.gear_margin, 1)],
        'standoff_wall_kept': standoffs,
        'dropped_slivers_mm3': dropped,
        'screwed_bosses_xy_mm': [b for b, sc in zip(BOSSES, SCREWED) if sc],
        'support_only_boss_xy_mm': [b for b, sc in zip(BOSSES, SCREWED) if not sc],
        'pca9685': {'pcb_underside_z_mm': floor1 + args.pca_gap, 'holes_xy_mm': [list(np.round(h, 2)) for h in pca_holes],
                    # The pilots go through; keep the tip above the boss tops (one perfboard pilot is over a boss).
                    'longest_m2_screw_mm': round(PCA_T + floor1 + args.pca_gap - max(boss_top), 2)},
        'perfboard': {'pcb_underside_z_mm': perf_pcb_z, 'top_z_mm': perf_pcb_z + xiao_top,
                      'holes_xy_mm': [list(np.round(h, 2)) for h in perf_holes],
                      'longest_m2_screw_mm': round(T + perf_pcb_z - max(boss_top), 2)},
        # Boss material runs from z 12.15 to the boss top; the head sits 1.2 mm into the floor.
        'longest_m25_tray_screw_mm': round(floor1 - 1.2 - 12.15, 2),
        'tray_volume_mm3': round(tray.volume(), 1),
        'overlaps_mm3': {},
    }
    things = {'tray': tray, 'PCA9685': pca_env, 'perfboard': perf_env}
    names = list(things)
    for i, a in enumerate(names):
        for b in names[i + 1:] + list(around):
            sb = things.get(b, around.get(b))
            report['overlaps_mm3'][f'{a} / {b}'] = vol(things[a], sb)
    # Plugs and their wires need open space above: the part of the plug envelope under P19's floor.
    tall = place(boxm(PCA_HEADER[0], PCA_HEADER[1], PCA_T, PCA_HEADER[2], PCA_HEADER[3], 60), pca_t)
    report['plug_envelope_into_P19_mm3'] = vol(pca_plug_env, p19)
    report['header_column_to_z60_into_P19_mm3'] = vol(tall, p19)
    report['usb_plug_path_into'] = {k: vol(usb_env, v) for k, v in around.items()}
    for k in ('PCA9685', 'perfboard'):
        env = things[k]
        top = env.bounding_box()[5]
        report[f'{k}_top_z_mm'] = round(top, 2)
    report['min_gap_perfboard_to_P19_mm'] = round(min(
        d for d in np.arange(0, 6.01, 0.25) if (perf_env.translate([0, 0, d]) ^ p19).volume() > 0.01) - 0.25, 2) \
        if (perf_env.translate([0, 0, 6]) ^ p19).volume() > 0.01 else '>6'
    report['min_gap_PCA9685_to_P19_mm'] = round(min(
        d for d in np.arange(0, 6.01, 0.25) if (pca_env.translate([0, 0, d]) ^ p19).volume() > 0.01) - 0.25, 2) \
        if (pca_env.translate([0, 0, 6]) ^ p19).volume() > 0.01 else '>6'

    # ------------------------------------------------------------ outputs
    exports = CAD / 'exports'
    to_trimesh(tray).export(exports / 'electronics-tray.stl')
    # Print layout: flat underside on the bed, standoffs up. The boss pockets bridge.
    t = to_trimesh(tray)
    t.apply_translation(-t.bounds[0])
    t.export(exports / 'electronics-tray-print.stl')
    # Envelopes for viewing in place.
    for name, env in (('pca9685-envelope', pca_env + pca_plug_env), ('perfboard-envelope', perf_env + usb_env)):
        to_trimesh(env).export(exports / f'{name}.stl')
    out = CAD / 'solidcraft'
    (out / 'electronics-tray.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
