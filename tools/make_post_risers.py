# /// script
# requires-python = ">=3.10"
# dependencies = ["trimesh", "numpy", "scipy", "shapely", "networkx", "rtree", "lxml", "manifold3d"]
# ///
"""Generate riser adapters that lift C068-O20-P19 off C068-O20-P18 by H mm.

The two upstream parts meet at five features on P18: three Ø10 bosses (A, B, C)
that go into sockets in P19, a post (E) that sits in a pocket, all four screwed
from above, and a flat-topped block (D) that P19 rests on. D and E are 4 mm apart, so they share one
adapter, which makes four adapters.

Each adapter is made the way you would by hand. Take the post's outline just
below the joint, grow it by a wall to make a sleeve, and extrude it from a
little below the joint up to the new shoulder, H above the old one. On top of
that put a copy of P18's own top, raised by H. Subtract P18, grown by a
clearance, so the adapter fits over the post. Subtract P19 raised by H and grown
the same way, so P19 fits onto it. Screw holes are cut through for the Ø2.1
pilots in A, B, C and E. Clearance is applied in X and Y only, so the seating faces
stay exactly H apart.

Dimensions come from the upstream reference mesh, not from printed parts.
The fit has not been tested.

    uv run tools/make_post_risers.py --height 4
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

import manifold3d as mf
import numpy as np
import trimesh
from shapely.geometry import box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware/mechanical'
SOURCE = CAD / 'reference/coglet-c0_6_8-individual.3mf'

# P19 placed on P18 in P18's print-plate frame. Found by matching P19's three
# Ø2.5 screw holes to the Ø2.1 pilots in A, B and C (A-B 57.07, B-C 66.61 mm),
# with P19's underside on the 30.85 mm shoulder. The two meshes then overlap
# by 1.5 mm³, all of it on D's top face.
P19_ON_P18 = (119.45, -138.66, 30.85)
SHOULDER_Z = 30.85   # boss shoulder on A, B and C; P19's underside
TOP_Z = 33.85        # top of the bosses, D and E
MIN_FLOOR = 0.8      # mm between the socket and the repeated boss

ADAPTERS = {
    'A': {'region': (144, 74, 165, 96), 'screws': [(155.41, 83.65)]},
    'B': {'region': (146, 17, 166, 34), 'screws': [(158.13, 26.64)]},
    'C': {'region': (217, 17, 238, 34), 'screws': [(224.74, 26.64)]},
    'DE': {'region': (232, 49, 250, 84), 'screws': [(237.13, 57.65)]},  # E is screwed too
}


def part(scene, tag):
    for node in scene.graph.nodes_geometry:
        transform, name = scene.graph[node]
        if tag in name:
            mesh = scene.geometry[name].copy()
            mesh.apply_transform(transform)
            return mesh
    raise ValueError(f'{tag} not in {SOURCE.name}')


def to_manifold(mesh):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                               tri_verts=np.asarray(mesh.faces, np.uint32)))


def to_trimesh(solid):
    mesh = solid.to_mesh()
    # process=False keeps manifold's own vertex sharing, so the shell stays closed.
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts),
                           process=False)


def crop(solid, x0, y0, x1, y1, z0, z1):
    return solid ^ mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def grow_xy(solid, c, steps=16):
    """Approximate an XY offset by c: union of copies moved c in each direction."""
    copies = [solid.translate([c * np.cos(a), c * np.sin(a), 0])
              for a in np.linspace(0, 2 * np.pi, steps, endpoint=False)]
    return mf.Manifold.batch_boolean([solid] + copies, mf.OpType.Add)


def extrude(polygon, z0, z1):
    loops = [np.asarray(polygon.exterior.coords)[:-1]]
    loops += [np.asarray(i.coords)[:-1] for i in polygon.interiors]
    section = mf.CrossSection([l.tolist() for l in loops], mf.FillRule.EvenOdd)
    return mf.Manifold.extrude(section, z1 - z0).translate([0, 0, z0])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--height', type=float, default=4.0, help='lift H in mm')
    parser.add_argument('--clearance', type=float, default=0.2, help='per side, X and Y, mm')
    parser.add_argument('--wall', type=float, default=1.6, help='sleeve wall, mm')
    parser.add_argument('--skirt', type=float, default=3.5, help='sleeve depth below the shoulder, mm')
    parser.add_argument('--screw', type=float, default=2.5, help='screw clearance hole, mm')
    args = parser.parse_args()
    h, c = args.height, args.clearance
    # Each adapter takes P18's 3 mm boss in a socket and repeats it on top, so it
    # needs 3 mm plus a floor. Below that the pieces come apart (the D+E cap
    # comes loose at H = 2), so it is refused rather than half-built.
    min_h = TOP_Z - SHOULDER_Z + MIN_FLOOR
    if h < min_h:
        parser.error(f'--height must be at least {min_h:.1f} mm: a 3 mm boss and a '
                     f'{MIN_FLOOR} mm floor. For less lift, use a flat shim under P19 instead.')

    scene = trimesh.load(SOURCE, force='scene')
    p18_mesh, p19_mesh = part(scene, 'C068-O20-P18'), part(scene, 'C068-O20-P19')
    p19_mesh.apply_translation(P19_ON_P18)
    p18, p19 = to_manifold(p18_mesh), to_manifold(p19_mesh)
    p19_raised = p19.translate([0, 0, h])

    z_low, z_high = SHOULDER_Z - args.skirt, TOP_Z + h
    section = p18_mesh.section(plane_origin=[0, 0, SHOULDER_Z - 0.25], plane_normal=[0, 0, 1])
    section = section.to_2D(to_2D=np.eye(4))[0].polygons_full

    out_dir, exports = CAD / 'solidcraft', CAD / 'exports'
    exports.mkdir(parents=True, exist_ok=True)
    report = {'height_mm': h, 'clearance_mm': c, 'wall_mm': args.wall, 'skirt_mm': args.skirt,
              'screw_hole_mm': args.screw, 'p19_on_p18_mm': P19_ON_P18, 'adapters': {}}
    layout, x_cursor = [], 0.0
    for name, spec in ADAPTERS.items():
        x0, y0, x1, y1 = spec['region']
        area = box(x0, y0, x1, y1)
        outline = unary_union([p.intersection(area) for p in section if p.intersects(area)])
        bridge = 2.5  # closes the 4 mm gap between D and E into one outline
        sleeve = outline.buffer(args.wall + bridge).buffer(-bridge)
        if sleeve.geom_type != 'Polygon':
            raise ValueError(f'{name}: outline is not one piece')
        bx0, by0, bx1, by1 = sleeve.bounds
        pad = args.wall + 3
        keep = (bx0 - pad, by0 - pad, bx1 + pad, by1 + pad, z_low - 1, z_high + 1)
        # The sleeve stops at the new shoulder. Above it is a copy of P18's own
        # top (the boss, or D's and E's last 3 mm), raised by H.
        solid = extrude(sleeve, z_low, SHOULDER_Z + h)
        solid += crop(p18, x0, y0, x1, y1, SHOULDER_Z, TOP_Z + 0.01).translate([0, 0, h])
        solid -= grow_xy(crop(p18, *keep), c)
        solid -= grow_xy(crop(p19_raised, *keep), c)
        for sx, sy in spec['screws']:
            solid -= mf.Manifold.cylinder(z_high - z_low + 2, args.screw / 2, -1, 48).translate(
                [sx, sy, z_low - 1])
        pieces = sorted(solid.decompose(), key=lambda p: -p.volume())
        dropped = [round(p.volume(), 2) for p in pieces[1:]]
        solid = pieces[0].simplify(0.01)  # merge the dilation's near-coincident facets
        info = {
            'volume_mm3': round(solid.volume(), 1),
            'bounds_mm': np.round(np.asarray(solid.bounding_box()), 2).tolist(),
            'overlap_with_p18_mm3': round((solid ^ p18).volume(), 3),
            'overlap_with_raised_p19_mm3': round((solid ^ p19_raised).volume(), 3),
            # Not true by construction like the two above: the worst overlap with
            # either part moved 0.15 mm (less than the clearance) in X or Y.
            'overlap_with_parts_moved_0_15_mm3': round(max(
                (solid ^ part.translate([dx, dy, 0])).volume()
                for part in (p18, p19_raised)
                for dx, dy in ((0.15, 0), (-0.15, 0), (0, 0.15), (0, -0.15))), 3),
            'dropped_pieces_mm3': dropped,
        }
        if dropped:
            info['note'] = ('H is too small to repeat the 3 mm boss above the socket; '
                            'the boss copy was dropped and this adapter is a shim ring')
        report['adapters'][name] = info
        mesh = to_trimesh(solid)
        mesh.export(exports / f'post-riser-{name}.stl')
        bb = mesh.bounds
        placed = mesh.copy()
        placed.apply_translation([x_cursor - bb[0][0], -bb[0][1], -bb[0][2]])
        layout.append(placed)
        x_cursor += bb[1][0] - bb[0][0] + 5
        print(f"{name}: {info['volume_mm3']} mm³, overlaps {info['overlap_with_p18_mm3']} / "
              f"{info['overlap_with_raised_p19_mm3']} mm³, dropped {dropped}")
    trimesh.util.concatenate(layout).export(exports / 'post-risers-print.stl')
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'post-risers.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    # SolidCraft: the four adapters where they sit on P18, as mesh bodies, and a STEP.
    cli = os.environ.get('SOLIDCRAFT_CLI') or shutil.which('solidcraft-cli') or str(
        Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'SolidCraft/solidcraft-cli.exe')
    if not Path(cli).exists():
        print('solidcraft-cli not found: STL only')
        return
    script = {'commands': [{'command': 'file.insert_mesh',
                            'params': {'path': f'../exports/post-riser-{n}.stl', 'name': f'PostRiser{n}'}}
                           for n in ADAPTERS]}
    script_path = out_dir / 'post-risers-insert.json'
    script_path.write_text(json.dumps(script, indent=2) + '\n', encoding='utf-8')
    subprocess.run([cli, 'run', str(script_path), '--script-relative', '--save', str(out_dir / 'post-risers.sc'), '--quiet'], check=True)
    # No STEP: these are meshes cut from meshes, and SolidCraft 0.58's STL-to-STEP
    # conversion rejects them (face loop orientation). Print from the STLs.


if __name__ == '__main__':
    main()
