import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from timeline_engine import Engine

with open(os.path.join(BASE, "full_video_v1_config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
eng = Engine(cfg)
events = {e["year"]: e for e in cfg["events"]}
segs = cfg["segments"]

def seg_for(year):
    # An event year starts its own segment (e.g. 1912 starts the
    # 1912-1912 segment) — prefer start == year over merely
    # containing the year, else the 1912 frame would reuse the
    # 1864-1912 segment's event and rulers.
    for s in segs:
        if s["start"] == year:
            return s
    for s in segs:
        if s["start"] <= year <= s["end"]:
            return s
    return None

TARGETS = [
    (1894, "y1894-occupation-control.png"),
    (1900, "y1900-occupation.png"),
    (1910, "y1910-occupation.png"),
    (1912, "y1912-occupation.png"),
]

for year, fname in TARGETS:
    seg = seg_for(year)
    ev = events[seg["event_year"]]
    rulers = seg.get("rulers")
    print("--- %d: segment %s-%s event=%s rulers=%s" % (
        year, seg["start"], seg["end"], ev["lines"], rulers))
    img = eng.render_frame(year, ev, rulers)
    out = os.path.join(BASE, "smoke_x5x6", fname)
    img.save(out)
    print("saved", out, img.size)
    # label report for this interval: where did 日本（台湾） land?
    for key, rep in eng._label_reports.items():
        if "日本（台湾）" in [s for s, _ in rep["in"]] + \
                [s for s, _ in rep["leader"]] + rep["none"]:
            print("  label report key=%s" % (key,))
            print("    in:", [x for x in rep["in"] if x[0] == "日本（台湾）"])
            print("    leader:", [x for x in rep["leader"] if x[0] == "日本（台湾）"])
            print("    none:", "日本（台湾）" in rep["none"],
                  "| 台湾民主国 none:", "台湾民主国" in rep["none"])
    print("  fit rejects:", eng._fit_rejects)
print("ALL DONE")
