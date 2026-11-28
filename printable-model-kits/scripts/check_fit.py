#!/usr/bin/env python3
"""Fit check for an insert that goes into a hole in another part (both STLs in their ASSEMBLED position).

Usage:
  python3 check_fit.py --part body.stl [--part body2.stl ...] --insert insert.stl --dir 0,0,1 [--travel 15]
                       [--min-gap 0.2] [--key-check]

--dir: the direction the insert MOVES while it is pushed in (0,0,1 = pushed up from below).
Rules (each PASS / CHECK / FAIL, like the other guards):
  1. seated:  the insert in its final place does not overlap the part
  2. gap:     side gap between the insert's walls and the part is at least --min-gap (PETG: 0.2 mm)
  3. path:    the insert can travel in along --dir from --travel mm away (default: its own length + 0.5 mm, so it starts
              fully out of the hole) without hitting anything
              (catches flanges that hit surrounding walls, lips that can't pass the hole)
  4. key:     turned 180 degrees about the push direction, it must NOT fit (one way only) -- with --key-check
  5. crush:   with --crush ribs.stl (crush ribs / bumps meant to bite into the hole wall for grip): --insert is the insert
              WITHOUT its ribs (rules 1-4 run on that), and every rib must actually reach the wall when seated, by
              less than --max-bite mm (a rib that misses gives no grip; one that bites too deep won't go in)
Usage with ribs: --insert insert_core.stl --crush insert_ribs.stl
Written after the GT3 RS louvre inserts (Nov 2026): a flange that hit the test piece's walls and a 0.12 mm gap
were both visible in the model and would have been caught here before printing.
"""
import argparse, sys
import numpy as np
import trimesh
import manifold3d as mf

ap = argparse.ArgumentParser()
ap.add_argument("--part", action="append", required=True)
ap.add_argument("--insert", required=True)
ap.add_argument("--dir", default="0,0,1")
ap.add_argument("--travel", type=float, default=None, help="mm the insert travels in; default its own length along --dir + 0.5 (fully out of the hole)")
ap.add_argument("--step", type=float, default=0.25)
ap.add_argument("--min-gap", type=float, default=0.2)
ap.add_argument("--key-check", action="store_true")
ap.add_argument("--crush", default=None, help="STL of crush ribs (assembled position) that must bite into the part")
ap.add_argument("--max-bite", type=float, default=0.2)
ap.add_argument("--hole-depth", type=float, default=3.0, help="mm of the insert (from its far end) that sits in the hole")
a = ap.parse_args()


def to_mf(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


parts_t = [trimesh.load(p, force="mesh") for p in a.part]
part = mf.Manifold.batch_boolean([to_mf(t) for t in parts_t], mf.OpType.Add)
ins_t = trimesh.load(a.insert, force="mesh")
ins = to_mf(ins_t)
d = np.array([float(v) for v in a.dir.split(",")]); d /= np.linalg.norm(d)
results = []
def rule(st, tx): results.append((st, tx))

# 1. seated
ov = (part ^ ins).volume()
rule("FAIL" if ov > 0.01 else "PASS", f"seated: overlap with the part {ov:.2f} mm3")

# 2. side gap: the end of the insert that sits in the hole (last --hole-depth mm along the push direction), shifted
#    sideways by --min-gap in 12 directions, must still not touch the part
proj = np.asarray(ins_t.vertices) @ d
far = proj.max()
u = np.cross(d, [1.0, 0, 0]);  u = u if np.linalg.norm(u) > 1e-6 else np.cross(d, [0, 1.0, 0]); u /= np.linalg.norm(u)
w = np.cross(d, u)
big = 1000.0
# slab {far - depth <= x.d <= far + 1} built as a box in the (u, w, d) frame
B = mf.Manifold.cube([2 * big, 2 * big, a.hole_depth + 1.0]).translate([-big, -big, far - a.hole_depth])
M4 = np.eye(4); M4[:3, 0], M4[:3, 1], M4[:3, 2] = u, w, d
slab = B.transform(M4[:3, :4].tolist()) if hasattr(B, "transform") else B
tip = ins ^ slab
worst = None
for ang in np.linspace(0, 2 * np.pi, 12, endpoint=False):
    sh = (np.cos(ang) * u + np.sin(ang) * w) * a.min_gap
    v = (part ^ tip.translate(sh.tolist())).volume()
    if v > 0.01 and (worst is None or v > worst[1]):
        worst = (ang, v)
if worst:
    rule("FAIL", f"gap: moved {a.min_gap} mm sideways the insert touches the hole ({worst[1]:.2f} mm3), so the side gap is "
                 f"under {a.min_gap} mm. PETG press fits need about 0.2 mm per side")
else:
    rule("PASS", f"gap: at least {a.min_gap} mm all round in the hole")

# 3. insertion path
if a.travel is None:
    a.travel = float(proj.max() - proj.min()) + 0.5
hit = None
for s in np.arange(a.travel, -1e-9, -a.step):
    v = (part ^ ins.translate((-d * s).tolist())).volume()
    if v > 0.01:
        hit = (s, v); break
if hit:
    rule("FAIL", f"path: insert hits the part {hit[0]:.2f} mm before it is seated ({hit[1]:.2f} mm3). "
                 "Something (a wall, a lip, the flange) blocks the way in")
else:
    rule("PASS", f"path: slides in freely over the last {a.travel:.0f} mm")

# 4. keyed
if a.key_check:
    c = np.asarray(ins_t.centroid)
    R = trimesh.transformations.rotation_matrix(np.pi, d, c)
    rot = ins_t.copy(); rot.apply_transform(R)
    v = (part ^ to_mf(rot)).volume()
    rule("PASS" if v > 0.5 else "CHECK",
         f"key: turned 180 degrees it {'does not fit' if v > 0.5 else 'ALSO fits'} ({v:.1f} mm3 overlap)"
         + ("" if v > 0.5 else ". Add a cut-off corner or other key so it goes in one way only"))

# 5. crush ribs
if a.crush:
    rt = trimesh.load(a.crush, force="mesh")
    ribs = to_mf(rt).decompose()
    miss, deep = 0, 0
    for r in ribs:
        if (part ^ r).volume() < 0.001:
            miss += 1
            continue
        # bite depth: shrink the rib sideways by --max-bite (offset the part outward is not available, so test the rib
        # moved by max-bite in 12 directions: if it still overlaps in EVERY direction, it bites deeper than max-bite)
        c_ = np.asarray(r.bounding_box()).ravel()
        if all((part ^ r.translate(((np.cos(t) * u + np.sin(t) * w) * a.max_bite).tolist())).volume() > 0.001
               for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)):
            deep += 1
    if miss:
        rule("FAIL", f"crush: {miss} of {len(ribs)} ribs do not touch the hole wall, so they give no grip")
    elif deep:
        rule("FAIL", f"crush: {deep} of {len(ribs)} ribs bite deeper than {a.max_bite} mm, it will not go in")
    else:
        rule("PASS", f"crush: all {len(ribs)} ribs reach the wall, each by less than {a.max_bite} mm")

for st, tx in results:
    print(f"{st:<5} {tx}")
sys.exit(1 if any(st == "FAIL" for st, _ in results) else 0)
