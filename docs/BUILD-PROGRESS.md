# Coglet build progress

Updated: 2026-12-07. This is a milestone record, not a live activity indicator.
The work below was committed on 2026-11-11 (`6a01b8e`, `3fee81f`).

## On hold (2026-12-07)

The owner has paused the CAD work so they can assemble the physical robot and
work on modifications. The SolidCraft work stops at the checkpoint below.
Nothing is half-built: every file it produced is committed, and no CAD process
is running. To resume, start from **Next owner input**. Measurements taken
during assembly (spline fit, horn types, the XIAO board actually used) feed
straight back into that list.

## Current checkpoint

Individual part separation and structural close-ups are complete. Functional
identification has begun; assembled positions and editable reconstruction remain.
The first editable SolidCraft sizing coupon is complete, with STL/STEP exports:
[diameter screening coupon and procedure](../hardware/mechanical/SIZING-COUPON.md).
No CAD reconstruction process is running in the background at this checkpoint.
The owner confirmed MG90S servos and reported two spline sizes. Horn types,
variant measurements and the intended XIAO board remain pending.
Further part identification can proceed independently; final
mounting and horn dimensions depend on those answers.

| Milestone | Status | Evidence / next action |
|---|---|---|
| Review builder readiness | Complete | [Findings](BUILD-REVIEW.md) |
| Set project license | Complete | CC BY-NC 4.0; root LICENSE and NOTICE.md preserve upstream and third-party notices |
| Select and retrieve upstream prints | Complete | C0_6_8, pinned revision, license and verified hashes in [source inventory](../hardware/mechanical/UPSTREAM.md) |
| Establish SolidCraft CLI/MCP support | Launcher verified | [Setup](SOLIDCRAFT.md); MCP initialization/tool discovery passed; chat client registration not done |
| Inventory print pack | Complete | [61 component occurrences on 5 plates](../hardware/mechanical/reference/INVENTORY.md) |
| Import SolidCraft reference | Complete | [48 grouped mesh bodies; triangle counts preserved](../hardware/mechanical/solidcraft/README.md) |
| Identify functional parts and assembly placement | On hold (was in progress) | 61 separate meshes verified; [six structural close-ups](../hardware/mechanical/reference/parts/STRUCTURAL-PARTS.md); assembled datums still needed |
| Recreate editable CAD | Not started | Begin with parts affected by electronics mounting |
| Servo sizing coupon | Ready for physical trial | 31 round bores, 3.0–6.0 mm; editable SolidCraft source and checked STL/STEP exports; no toothed interface yet |
| Design carrier installation and horn adaptations | Not started | Dimensions and component variants required before finalizing |
| Mod: post risers to clear the carrier (P18 to P19) | Second print needed | Four adapters, H = 4 mm (owner confirmed); [design and checks](../hardware/mechanical/POST-RISERS.md). First print (2026-12-07, owner): loose on P18, fine on P19, sleeves stood proud of the side-hole faces. Second version (P18 clearance 0.1 mm, flush at those faces) not yet printed |
| Mod: electronics tray for the perfboard and PCA9685 (P18 to P19) | Second print needed | [Design and checks](../hardware/mechanical/ELECTRONICS-TRAY.md); owner-reported: gear 5 mm above the plate, bosses free, perfboard 16 mm tall, 6-pin header removed. First print (2026-12-08, owner's report): seated well on P18 and M2 screws held tightly in its standoffs, but the stack was too tall and the loose spacers wouldn't stay put while screwing. Second print (2026-12-08, owner's report): so close; the perfboard pressed up on P19 by a little. Third version puts the perfboard at the PCA9685's height (2.7 mm lower; its PCB 0.8 mm above the gear top) and takes the PCA9685's holes from Adafruit's drawing. Not yet printed. Open: USB-C plug angle, amp end height |
| Reconcile carrier generated outputs | Fixed | False stale warnings caused by Windows text encoding; generator now uses UTF-8 explicitly |
| Write illustrated installation sequence | Not started | Use verified CAD views and physical build photos |
| Physical build and second-builder validation | Not started | Record observed results only |

## Latest visible result

This is the imported print layout, not an assembled or modified robot:

![SolidCraft mesh reference](../hardware/mechanical/reference/solidcraft-reference.png)

## Next owner input

MG90S is confirmed; see [servo interface requirements](../hardware/mechanical/SERVO-INTERFACES.md).
The owner also uses KPower M0090. Next: print and try the diameter coupon on
each sample separately, then report smallest free-fit hole and printer settings.
Before finalizing horn interfaces and carrier mounting, collect the two spline
variants' dimensions, horn types, electronics variants and existing modifications.
First prepare annotated views showing precisely what needs measuring.

## Update convention

During active work, post short chat updates explaining the current operation,
new findings and any blocker. Update this file at each meaningful checkpoint,
link new artifacts, and clearly distinguish completed work from queued work.
Do not mark physical verification complete from software checks.
