#!/usr/bin/env python3
"""Tests for the guard scripts. Run: python3 tests/test_guards.py

Each case is a small fake file that reproduces a real failure from print-log.md.
When a new failure is learned, add a case here so the guard keeps catching it.
"""
import json, os, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
tmp = tempfile.mkdtemp()

def run(script, path, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), path, *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout

# ---------- 3MF fixtures ----------
def make_3mf(name, project, objects):
    """objects: list of (name, meta dict, [part extruders])"""
    xml = ['<?xml version="1.0"?>', "<config>"]
    for i, (oname, meta, parts) in enumerate(objects):
        xml.append(f'<object id="{i+1}"><metadata key="name" value="{oname}"/>')
        for k, v in meta.items():
            xml.append(f'<metadata key="{k}" value="{v}"/>')
        for j, ext in enumerate(parts):
            xml.append(f'<part id="{j+1}" subtype="normal_part"><metadata key="extruder" value="{ext}"/></part>')
        xml.append("</object>")
    xml.append("</config>")
    path = os.path.join(tmp, name)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(project))
        z.writestr("Metadata/model_settings.config", "\n".join(xml))
    return path

GOOD_PROJECT = {"filament_type": ["PETG", "PLA"], "nozzle_temperature": ["240", "220"],
                "layer_height": "0.16", "enable_prime_tower": "0", "support_filament": "2",
                "ironing_type": "no ironing", "enable_support": "0"}
BODY = ("Body", {"enable_support": "1", "support_filament": "2"}, ["1"])

def proj(**kw):
    d = dict(GOOD_PROJECT); d.update(kw); return d

CASES_3MF = [
    # (description, file, expected exit, text that must appear or None)
    ("known-good project passes", make_3mf("good.3mf", GOOD_PROJECT, [BODY]), 0, "PASS"),
    ("PLA and PETG in one object", make_3mf("mix.3mf", GOOD_PROJECT, [("Body", {}, ["1", "2"])]), 1, "without beam interlocking"),
    ("PLA + TPU with beam interlocking", make_3mf("lock.3mf", proj(filament_type=["TPU", "PLA"]),
        [("Grip", {"interlocking_beam": "1"}, ["1", "2"])]), 0, "joint test piece"),
    ("prime tower with PETG + PLA support", make_3mf("tower.3mf", proj(enable_prime_tower="1"), [BODY]), 1, "prime tower"),
    ("own layer height + prime tower", make_3mf("layer.3mf", proj(enable_prime_tower="1", filament_type=["PETG", "PETG"]),
        [("Body", {"layer_height": "0.12"}, ["1"])]), 1, "refuses to slice"),
    ("duplicate object names", make_3mf("dup.3mf", GOOD_PROJECT, [BODY, BODY]), 1, "used 2 times"),
    ("PETG colder than known-good", make_3mf("cold.3mf", proj(nozzle_temperature=["235", "220"]), [BODY]), 0, "235"),
    ("PETG support body", make_3mf("petgsup.3mf", GOOD_PROJECT,
        [("Body", {"enable_support": "1", "support_filament": "1"}, ["1"])]), 0, "not printed in PLA"),
    ("inserts share a supported object", make_3mf("inserts.3mf", GOOD_PROJECT,
        [("Test", {"enable_support": "1", "support_filament": "2"}, ["1", "1", "1"])]), 0, "own object with supports off"),
    ("ironing on PETG", make_3mf("iron.3mf", GOOD_PROJECT,
        [("Body", {"ironing_type": "top"}, ["1"])]), 0, "ironing"),
]

# ---------- gcode fixtures ----------
CONFIG = "; filament_type = PETG;PLA\n"

def square(x0, y0, size, e_per_mm=0.05):
    """Closed square perimeter, relative E."""
    pts = [(x0, y0), (x0 + size, y0), (x0 + size, y0 + size), (x0, y0 + size), (x0, y0)]
    out = [f"G0 X{x0} Y{y0}"]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        out.append(f"G1 X{bx} Y{by} E{abs(bx-ax+by-ay)*e_per_mm:.4f}")
    return out

def fill(x0, y0, size, step=0.42):
    """Solid first layer: zig-zag lines covering size x size."""
    out, y, d = [f"G0 X{x0} Y{y0}"], y0, 1
    while y <= y0 + size:
        xe = x0 + size if d > 0 else x0
        out += [f"G1 X{xe} Y{y:.2f} E{size*0.05:.4f}", f"G0 Y{y+step:.2f}"]
        y += step; d = -d
    return out

def gcode(name, body_lines, temps=(240, 220), bed=(70, 65)):
    g = ["M83", f"M140 S{bed[0]}", f"M104 T0 S{temps[0]}", f"M104 T1 S{temps[1]}", "T0"]
    g += body_lines(bed)
    path = os.path.join(tmp, name)
    open(path, "w").write("\n".join(g) + "\n" + CONFIG)
    return path

def layers(objs, bed):
    """objs: list of (name, tool, type, footprint mm, support_tool or None)"""
    out = []
    for layer in range(1, 4):
        out += [";LAYER_CHANGE", f";Z:{layer*0.2:.1f}"]
        if layer == 2: out.append(f"M140 S{bed[1]}")
        for i, (name, tool, size, sup_tool) in enumerate(objs):
            out.append(f"EXCLUDE_OBJECT_START NAME={name}")
            if sup_tool is not None:
                out += [f"T{sup_tool}", ";TYPE:Support", ";WIDTH:0.42"] + square(i * 60 + 1, 1, size + 4)
            out += [f"T{tool}", ";TYPE:Outer wall", ";WIDTH:0.42"]
            out += fill(i * 60 + 3, 3, size) if layer == 1 else square(i * 60 + 3, 3, size)
            out.append(f"EXCLUDE_OBJECT_END NAME={name}")
    return out

CASES_GCODE = [
    ("known-good slice passes", gcode("good.gcode", lambda b: layers([("Body", 0, 40, 1)], b)), 0, "PASS"),
    ("PETG colder than known-good", gcode("cold.gcode", lambda b: layers([("Body", 0, 40, 1)], b), temps=(235, 220)), 0, "235"),
    ("small PETG insert with PLA support around it", gcode("insert.gcode", lambda b: layers([("Insert", 0, 12, 1)], b)), 1, "will come loose"),
    ("tiny footprint", gcode("tiny.gcode", lambda b: layers([("Insert", 0, 5, None)], b)), 0, "small first-layer"),
    ("support where none wanted", gcode("sup.gcode", lambda b: layers([("Insert", 0, 20, 1)], b)), 1, "should have no support"),
    ("PETG support with PLA on plate", gcode("petgsup.gcode", lambda b: layers([("Body", 0, 40, 0), ("Ring", 1, 40, None)], b)), 0, "not PLA"),
    ("bed too hot for PLA support", gcode("hot.gcode", lambda b: layers([("Body", 0, 40, 1)], b), bed=(75, 75)), 0, "bed above 70"),
]
def toolchange_markers(bed):
    """real GT3 RS body slice (2026-11-27): PETG body + PLA support, plus Orca's empty type markers after tool changes
    (PLA 'Inner wall' with only an unretract) and ooze-prevention standby temperatures. Must not FAIL."""
    out = layers([("Body", 0, 40, 1)], bed)
    out += ["M104 T0 S90", "M104 T0 S150", "M109 T0 S240",
            "EXCLUDE_OBJECT_START NAME=Body", "T1", ";TYPE:Inner wall", "G1 E0.8", "T0", ";TYPE:Outer wall"] + square(3, 3, 40) + ["EXCLUDE_OBJECT_END NAME=Body"]
    return out

CASES_GCODE.append(("tool-change markers and standby temps are not a PLA+PETG join", gcode("markers.gcode", toolchange_markers), 0, "PASS"))
NO_SUPPORT_ARGS = {"sup.gcode": ["--no-support", "Insert"]}

# ---------- fit fixtures (check_fit.py): a plate with a hole and an insert pushed up from below ----------
def fit_case(name, gap=0.2, keyed=True, blocker=False, bite=None):
    import numpy as np, trimesh, manifold3d as mf
    def rect(w, h, cut):
        pts = [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2 + cut, h/2), (-w/2, h/2 - cut)] if cut else \
              [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]
        return mf.CrossSection([np.array(pts)])
    cut = 2.0 if keyed else 0.0
    plate = mf.Manifold.cube([30, 30, 2]).translate([-15, -15, 10]) - mf.Manifold.extrude(rect(10, 6, cut).offset(gap, mf.JoinType.Miter), 4).translate([0, 0, 9])
    if blocker:   # a rib under the plate that the flange would hit on the way up (the GT3 RS test-piece wall)
        plate = plate + mf.Manifold.cube([1.5, 20, 6]).translate([6.0, -10, 4])
    ins = mf.Manifold.extrude(rect(10, 6, cut), 3).translate([0, 0, 9]) + mf.Manifold.extrude(rect(10, 6, cut).offset(1.6, mf.JoinType.Round), 1).translate([0, 0, 8])
    out, items = [], [("part", plate), ("ins", ins)]
    if bite is not None:   # crush ribs on the two long sides, reaching `bite` mm into the hole wall (negative: short of it)
        ribs = mf.Manifold.batch_boolean([mf.Manifold.cube([0.8, 0.1 + gap + bite, 2.5]).translate([-0.4, 2.9, 9.0]),
                                          mf.Manifold.cube([0.8, 0.1 + gap + bite, 2.5]).translate([-0.4, -3.0 - gap - bite, 9.0])], mf.OpType.Add)
        items.append(("ribs", ribs))
    for nm, m in items:
        me = m.to_mesh(); path = os.path.join(tmp, f"{name}_{nm}.stl")
        trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts)).export(path); out.append(path)
    return out

def run_fit(paths):
    p = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "check_fit.py"), "--part", paths[0], "--insert", paths[1],
                        "--dir", "0,0,1", "--key-check", "--hole-depth", "2"] + (["--crush", paths[2]] if len(paths) > 2 else []),
                       capture_output=True, text=True)
    return p.returncode, p.stdout

CASES_FIT = [
    ("insert fits: gap, path and key all fine", fit_case("fit_good"), 0, "PASS  key"),
    ("0.12 mm gap is too tight for PETG", fit_case("fit_tight", gap=0.12), 1, "gap:"),
    ("flange hits a wall on the way in", fit_case("fit_blocked", blocker=True), 1, "path:"),
    ("symmetric insert also fits turned round", fit_case("fit_sym", keyed=False), 0, "ALSO fits"),
    ("crush ribs bite 0.1 mm: grip, still goes in", fit_case("fit_ribs", bite=0.1), 0, "PASS  crush"),
    ("crush ribs stop short of the wall: loose", fit_case("fit_ribs_short", bite=-0.05), 1, "do not touch"),
    ("crush ribs bite 0.35 mm: will not go in", fit_case("fit_ribs_deep", bite=0.35), 1, "bite deeper"),
]

fails = 0
for script, cases in (("check_3mf.py", CASES_3MF), ("check_gcode.py", CASES_GCODE)):
    for desc, path, want_code, want_text in cases:
        code, out = run(script, path, *NO_SUPPORT_ARGS.get(os.path.basename(path), []))
        ok = code == want_code and (want_text is None or want_text in out)
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {script:<15} {desc}")
        if not ok:
            print(f"     expected exit {want_code} and '{want_text}', got exit {code}:\n{out}")
for desc, paths, want_code, want_text in CASES_FIT:
    code, out = run_fit(paths)
    ok = code == want_code and want_text in out
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {'check_fit.py':<15} {desc}")
    if not ok:
        print(f"     expected exit {want_code} and '{want_text}', got exit {code}:\n{out}")
print(f"\n{'all passed' if not fails else f'{fails} failed'}")
sys.exit(1 if fails else 0)
