# Post risers: lifting P19 off P18 to clear the carrier

The carrier perfboard stands a little too tall for the space between the base
plate **C068-O20-P18** (`Full (9).stl_3`) and the part above it,
**C068-O20-P19** (`Full (9).stl_2`). These four adapters sit on P18's posts and
raise P19 by **H** mm. Neither upstream part is changed.

Derived from Will Cogley / NMRobotics LTD geometry, CC BY-NC 4.0. See the
[upstream provenance](UPSTREAM.md).

## Files

- [Print layout STL, all four](exports/post-risers-print.stl)
- Single adapters, placed as they sit on P18: [A](exports/post-riser-A.stl),
  [B](exports/post-riser-B.stl), [C](exports/post-riser-C.stl),
  [D+E](exports/post-riser-DE.stl)
- [SolidCraft design](solidcraft/post-risers.sc): the four as mesh bodies, in P18's frame
- [Settings and checks for this build](solidcraft/post-risers.json)
- Generator: [`tools/make_post_risers.py`](../../tools/make_post_risers.py)

There is no STEP: these are meshes cut from meshes, and SolidCraft 0.58 won't
convert them.

![Risers on P18](reference/post-risers-on-p18.png)

## The joint

P19 meets P18 at five features, all reaching z 33.85 in P18's print frame:

| Feature | Shape on P18 | What P19 does there |
|---|---|---|
| A | Ø17 post, Ø10 × 3 mm boss on a shoulder at z 30.85, Ø2.1 pilot | Ø10.3 socket, screw through Ø2.5 with a Ø6 counterbore |
| B | 15 × 12.7 block, same boss (flush with one edge) | as A |
| C | 16.5 × 12.7 block, same boss | as A |
| D | 13.2 × 15.5 flat-topped block | rests on its top |
| E | Ø~10 post with a Ø2.1 pilot | 3 mm pocket, screw through Ø2.5 |

A, B, C and E are the four screwed posts. D only carries P19's weight. D is
4 mm from E, so it shares E's adapter, which makes four adapters. That was my
choice: a separate adapter for D, or none, is easy to make instead.
P19's placement on P18 was found by matching its three screw holes to the
pilots in A, B and C. In that position the two meshes overlap by 1.5 mm³,
all of it on D's top face.

## How each adapter is made

1. Take the post's outline just below the joint, grow it by the wall, and
   extrude it from the skirt depth below the shoulder up to the new shoulder.
   On top of that, add a copy of P18's own top (the boss, or the last 3 mm of D
   and E), raised by H.
2. Cut the sleeve off flush with the post face that has the side screw hole
   (A's upper-left face, the bottom face of B and C, D's right face). The body
   screws on there, so that face gets no wall.
3. Subtract P18, grown by the P18 clearance, so the adapter fits down over the post.
4. Subtract P19, raised by H and grown by the P19 clearance, so P19 fits onto it.
5. Cut Ø2.5 screw holes through at A, B, C and E.

The clearances are applied in X and Y only. The seating faces stay exactly H
apart, so P19 sits H higher and nothing else changes.

![Sections through each joint at H = 4 mm](reference/post-risers-sections.png)

## Settings (this build)

| Setting | Value | Option |
|---|---|---|
| Lift H | **4.0 mm**, confirmed by the owner on 2026-12-07 | `--height` |
| Clearance per side, over P18 | 0.1 mm (0.2 was loose) | `--clearance-p18` |
| Clearance per side, P19 onto the adapter | 0.2 mm (fits) | `--clearance-p19` |
| Flush at the side-hole faces | on | `--no-flush` turns it off |
| Sleeve wall | 1.6 mm | `--wall` |
| Skirt below the shoulder | 3.5 mm (stays above the side holes at z ≈ 25.5) | `--skirt` |
| Screw clearance hole | 2.5 mm | `--screw` |

```powershell
uv run tools/make_post_risers.py --height 4
```

**Choosing H.** P18's boss is 3 mm tall. Each adapter takes the boss in a
socket and repeats it on top, so H must be at least **3.8 mm**: the boss plus a
0.8 mm floor. The generator refuses anything smaller. At H = 2 the D+E
adapter's cap comes loose, and A and C lose their boss copy. For a lift under
3.8 mm, a flat shim ring under P19 is the better design; it isn't built here.

## Software checks (H = 4 mm)

- Each adapter is one body, and its overlap with P18 and with the raised P19
  is 0 mm³. That holds by construction, so as an independent check each part
  was also moved ¾ of its clearance in ±X and ±Y: the overlap stays 0.
- Volumes: A 1244, B 1018, C 1053, D+E 1651 mm³.
- Nothing stands proud of the side-hole faces: the cut line for each is in
  `solidcraft/post-risers.json` (`flush_cut_line_xy_mm`).
- SolidCraft reports all four as closed. A few edges are shared by four faces,
  where two faces of the part touch; slicers handle these.

These checks come from the upstream mesh, not from printed parts.

## Test fit

**First print (2026-12-07, owner's report):** 0.2 mm clearance on both sides,
full sleeves. The adapters were too loose on P18's posts. P19 fitted onto them
fine. The sleeve walls on the faces with the side screw holes stood out too
far for the body that screws on there.

**Second version (this build):** P18 clearance down to 0.1 mm, P19 unchanged at
0.2 mm, and the sleeve cut flush on the side-hole faces. Not yet printed.

## Print

`post-risers-print.stl` is already laid out for the bed: each adapter stands
on its open side with the boss up, as below. Print it as it is.

![Print layout on the bed](reference/post-risers-print-bed.png)

![The same layout from below: open cups, sleeve rim on the bed](reference/post-risers-print-underside.png)

| Setting | Use | Why |
|---|---|---|
| Orientation | As laid out: open side down, boss up. Don't flip it | The seating face and the new shoulder print flat. Boss-down would put the shoulder on an overhang |
| Supports | None | The roof over the post (about 17 mm) and over the boss socket (about 10 mm) bridge. Supports inside a blind cup are hard to remove |
| Brim | 3–5 mm | Only the 1.6 mm sleeve rim touches the bed |
| Layer height | 0.1, 0.2 or 0.25 mm | The faces that set the lift sit 3.5, 6.5, 7.5 and 10.5 mm above the bed, which these divide evenly. 0.15 rounds them. 0.1 gives the crispest boss |
| Walls | 4 perimeters (0.4 mm nozzle) | The sleeve is 1.6 mm: solid perimeters, no gap |
| Infill | 100% (40% at least) | The adapters carry P19 and take screw clamping, and they're small |
| Material | Match the robot, probably PLA | PETG tends to print slightly fat, so fits get tighter |
| Seam | Rear or aligned | Keeps it out of the boss socket |

**Print one first.** Print `post-riser-A.stl` alone and check it both ways.
It should slide over post A and sit flat on the shoulder, and P19's socket at A
should go onto its boss.

- **Tight on the post:** rebuild with more clearance:
  `uv run tools/make_post_risers.py --height 4 --clearance-p18 0.15`.
- **Still loose on the post:** use `--clearance-p18 0.05`.
- **P19 tight or loose on the adapter:** change `--clearance-p19` the same way.
- **Doesn't sit flat, or tips on the post top:** the roof inside the cup has
  sagged. Try the support interface below before changing the design.

Then print all four.

### Optional: PLA/PETG support interface for a flat seat

The roof inside each cup is the face that sits on P18's post shoulder, so it
sets the lift. Printed as a bridge, it can sag slightly. If the test print
doesn't sit flat on the post, support that roof with an interface in the other material.
PLA and PETG barely bond, so the support comes away cleanly and leaves a flat
face. This needs a printer that can change filament mid-print (an AMS, an MMU
or a toolchanger).

- Use the other material for the **support interface only**: PLA under PETG
  parts, or PETG under PLA parts. Print the support body in the part's own
  material to keep swaps and purge waste down.
- Set the top Z distance to 0. The materials don't bond, so no gap is needed.
- Supports inside the cup start on the bed, so "on build plate only" still
  generates them. The support comes out through the open bottom of the cup.

**Expect to adjust settings.** The low adhesion that makes the interface
release can also stop it holding: the owner had to adjust settings because
PETG didn't stick well to PLA in the support. Things to try:

- More interface layers (3–4), and a denser interface pattern with less spacing.
- Slower interface speed, and less cooling on the interface layers.
- PLA as the interface under PETG parts, if PETG on PLA is the combination
  that won't hold.
- A smaller top Z distance, if it was set above 0.

## Fit

- Don't overtighten the screws. Each adapter is clamped between P18 and P19,
  and PLA creeps.
- The screws at A, B, C and E must be **H longer** than the originals.
- The sleeves cover the other block faces from 3.5 mm below the shoulder.
  The faces with the side screw holes (A, B, C, D) have no wall: the adapter is
  flush with the post there, so the body seats on them as before. The holes
  themselves (z 24.4–26.3) are below the sleeve.
- Raising P19 moves everything above this joint up by H. Check that skins,
  linkages and cables crossing the joint still line up.
- Record the printed fit (snug, loose, needs sanding) and the H you used in
  [BUILD-PROGRESS.md](../../docs/BUILD-PROGRESS.md).
