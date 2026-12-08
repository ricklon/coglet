# /// script
# requires-python = ">=3.10"
# dependencies = ["trimesh", "numpy", "scipy", "shapely", "networkx", "rtree", "lxml", "manifold3d"]
# ///
"""Generate a tray that holds the carrier perfboard and the PCA9685 between P18 and P19.

The tray is a flat printed plate that floats above P18's plate on four printed
spacers. M2.5 screws go through the tray and the spacers into the four free
bosses on P18 (Ø2.1 pilots). Both boards screw to standoffs on the tray with M2
screws.

Placement, in P18's print frame (see POST-RISERS.md):

- PCA9685 lengthwise across the plate between posts C and D. Its servo header
  row faces D/E and sits under P19's opening there, so the plugs and their
  wires rise into P19. Its right-angle 6-pin header is removed (owner).
- Perfboard over the oval slot, where a gear rises 5 mm above the plate
  (owner's measurement). The tray covers the slot and clears the gear. The
  XIAO end sits under P19's middle opening, USB-C toward the B-C gap.

Board envelopes are simplified boxes. The PCA9685 comes from the owner's STEP
model; the perfboard from tools/carrier/carrier.py and the owner's 16 mm
overall height. Every clearance below is computed against the upstream reference
mesh, with P19 raised by the post risers. Nothing has been printed or fitted.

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
# screw there. Its spacer has a peg into the pilot and just holds the tray up.
SCREWED = [True, False, True, True]

# PCA9685, board frame: x along the 62 mm length, y across, z = 0 at the PCB's underside.
# From the owner's STEP: 62 x 25 x 1.5 mm, Ø2 holes, servo headers along y -12.5..-5,
# pins 8.5 mm above the PCB, terminal block 8.8 mm, tails 0.5 mm below. The board in
# the robot has no upright capacitor and (removed) no right-angle 6-pin header.
PCA_L, PCA_W, PCA_T = 62.0, 25.0, 1.5
PCA_HOLES = [(-28.0, -9.5), (-28.0, 9.5), (25.75, -9.5), (25.75, 9.5)]
PCA_HEADER = (-25.5, -12.5, 25.5, -5.0)  # x0, y0, x1, y1
# Servo groups in use (channels 0-8, three groups of four): at the low-x end, where the
# owner's photos show them plugged.
PCA_PLUGGED = [(-25.5, -16.5), (-12.5, -4.0), (4.0, 12.5)]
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
    p.add_argument('--floor-z', type=float, default=22.5, help='tray underside, mm (gear top is 21)')
    p.add_argument('--floor', type=float, default=2.0, help='tray thickness, mm')
    p.add_argument('--pca-shift', type=float, default=7.5,
                   help="PCA9685 moved this far toward D/E from the owner's placement, mm")
    p.add_argument('--pca-dy', type=float, default=2.5, help='and this far toward A/D, mm (clears post C)')
    p.add_argument('--pca-gap', type=float, default=2.0, help='PCB underside above the tray, mm')
    p.add_argument('--perf-x', type=float, default=184.0, help='perfboard centre x, mm')
    p.add_argument('--perf-y', type=float, default=59.4, help='perfboard centre y, mm')
    p.add_argument('--perf-under', type=float, default=2.5, help='wires below the perfboard, mm')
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
        boss_top.append(float(hits[:, 2].max()))

    floor0, floor1 = args.floor_z, args.floor_z + args.floor

    # ------------------------------------------------------------ PCA9685
    # The owner placed it rotated 90°: board x -> +Y, board y -> -X, centre (210, 62).
    pca_t = frame(90, 210 + args.pca_shift, 62 + args.pca_dy, floor1 + args.pca_gap)
    pcb = boxm(-PCA_L / 2, -PCA_W / 2, 0, PCA_L / 2, PCA_W / 2, PCA_T)
    # Header pin tails, 0.5 mm below the PCB: 16 columns in four groups, rows y -11.25..-6.25 (STEP).
    pin_x = [g + 2.5 * i for g in (-24.25, -11.75, 4.25, 16.75) for i in range(4)]
    tails = mf.Manifold.batch_boolean([boxm(x - 0.8, -12.0, -0.5, x + 0.8, -5.5, 0)
                                       for x in pin_x], mf.OpType.Add)
    pca_body = (pcb + boxm(-31, -12.5, PCA_T, 31, 12.5, PCA_T + 2.0)           # SMD parts
                + tails + boxm(*PCA_HEADER[:2], PCA_T, *PCA_HEADER[2:], PCA_T + 8.5)  # headers
                + boxm(-3, 5, PCA_T, 3, 12.5, PCA_T + 8.8))                     # V+ terminal
    pca_plugs = mf.Manifold.batch_boolean(
        [boxm(x0, PCA_HEADER[1], PCA_T, x1, PCA_HEADER[3], PLUG_TOP) for x0, x1 in PCA_PLUGGED], mf.OpType.Add)
    pca_env, pca_plug_env = place(pca_body, pca_t), place(pca_plugs, pca_t)
    pca_holes = [xy(pca_t, *h) for h in PCA_HOLES]

    # ------------------------------------------------------------ perfboard
    # Board frame from carrier.py: u across (38.1), v along (50.8), row 1 (XIAO, USB-C) at -v.
    # Placed with v along +Y, so USB-C faces the B-C gap.
    perf_pcb_z = floor1 + args.perf_under + 0.5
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
    outline = outline.intersection(Point(PLATE_CENTRE).buffer(PLATE_R + 3.0, 128))
    # Keep clear of the posts and of the riser sleeves that come down to z 27.35.
    sec = p18_mesh.section(plane_origin=[0, 0, risers.SHOULDER_Z - 0.25], plane_normal=[0, 0, 1])
    posts = unary_union(sec.to_2D(to_2D=np.eye(4))[0].polygons_full)
    outline = outline.difference(posts.buffer(2.0))
    outline = outline.buffer(-1.0).buffer(1.0)
    if outline.geom_type != 'Polygon':
        outline = max(outline.geoms, key=lambda g: g.area)

    tray = prism(outline, floor0, floor1)
    for hx, hy in pca_holes:
        tray += cyl(hx, hy, floor1 - 0.01, floor1 + args.pca_gap, 5.0)
    perf_gap = perf_pcb_z - floor1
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
    tray = sorted(tray.decompose(), key=lambda s: -s.volume())[0]

    spacers = [cyl(bx, by, top, floor0, 7.0) - cyl(bx, by, top - 1, floor0 + 1, 2.8) if screwed
               else cyl(bx, by, top, floor0, 7.0) + cyl(bx, by, top - 3.0, top + 0.01, 1.9)  # peg
               for (bx, by), top, screwed in zip(BOSSES, boss_top, SCREWED)]

    # ------------------------------------------------------------ checks
    def vol(a, b):
        return round((a ^ b).volume(), 3)
    report = {
        'riser_mm': args.riser, 'tray_z_mm': [floor0, floor1], 'boss_tops_z_mm': [round(z, 2) for z in boss_top],
        'spacer_heights_mm': [round(floor0 - z, 2) for z in boss_top],
        'gear_clearance_mm': round(floor0 - GEAR_TOP_Z, 2),
        'screwed_bosses_xy_mm': [b for b, sc in zip(BOSSES, SCREWED) if sc],
        'support_only_boss_xy_mm': [b for b, sc in zip(BOSSES, SCREWED) if not sc],
        'pca9685': {'pcb_underside_z_mm': floor1 + args.pca_gap, 'holes_xy_mm': [list(np.round(h, 2)) for h in pca_holes]},
        'perfboard': {'pcb_underside_z_mm': perf_pcb_z, 'top_z_mm': perf_pcb_z + xiao_top,
                      'holes_xy_mm': [list(np.round(h, 2)) for h in perf_holes]},
        'tray_volume_mm3': round(tray.volume(), 1),
        'overlaps_mm3': {},
    }
    things = {'tray': tray, 'spacers': mf.Manifold.batch_boolean(spacers, mf.OpType.Add),
              'PCA9685': pca_env, 'perfboard': perf_env}
    names = list(things)
    for i, a in enumerate(names):
        for b in names[i + 1:] + list(around):
            if {a, b} == {'tray', 'spacers'}:
                continue  # they meet by design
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
    to_trimesh(spacers[0].translate([-BOSSES[0][0], -BOSSES[0][1], -boss_top[0]])).export(
        exports / 'electronics-tray-spacer.stl')
    # The peg spacer prints peg-up: flip it.
    peg = to_trimesh(spacers[1].translate([-BOSSES[1][0], -BOSSES[1][1], -floor0]).mirror([0, 0, 1]))
    peg.export(exports / 'electronics-tray-spacer-peg.stl')
    # Print layout: tray as placed, floor on the bed; the four spacers beside it.
    t = to_trimesh(tray)
    t.apply_translation(-t.bounds[0])
    layout = [t]
    for i, (s, screwed) in enumerate(zip(spacers, SCREWED)):
        m = to_trimesh(s if screwed else s.mirror([0, 0, 1]))
        m.apply_translation(-m.bounds[0] + [t.bounds[1][0] + 6, i * 10.0, 0])
        layout.append(m)
    trimesh.util.concatenate(layout).export(exports / 'electronics-tray-print.stl')
    # Envelopes for viewing in place.
    for name, env in (('pca9685-envelope', pca_env + pca_plug_env), ('perfboard-envelope', perf_env + usb_env)):
        to_trimesh(env).export(exports / f'{name}.stl')
    out = CAD / 'solidcraft'
    (out / 'electronics-tray.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
