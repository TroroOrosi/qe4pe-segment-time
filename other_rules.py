"""other_rules.py: QE4PE, the time column rebuilt with two other rules, to see whether the change in Table 8 comes from the rule.

    python -I -X utf8 other_rules.py QE4PE_FOLDER segments_two_columns.csv OUT_FOLDER
    # QE4PE_FOLDER may be the flat copy or the released tree (task/main/outputs/eng-*/logs/).

Every interval between two consecutive actions is still counted once. Only the interval in which the translator moves to another segment is given to
  left    = the segment that was left (the reading time counts for the text on which the last action was)
  reached = the segment that was reached
Same sessions, same 5-minute filter as rebuild_segment_time.py. Writes two files in the format of segments_two_columns.csv.
"""
import csv
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
def dataset_paths(root):
    """The flat copy keeps logs/ next to the CSV. The release keeps them under outputs/eng-*/logs/."""
    root = Path(root)
    for base in (root, root / "task" / "main"):
        csv_path = base / "processed_main.csv"
        if not csv_path.is_file():
            continue

        def log_of(lang, who, base=base):
            flat = base / "logs" / ("main_eng-%s_%s_logs.csv" % (lang, who))
            if flat.is_file():
                return flat
            return base / "outputs" / ("eng-%s" % lang) / "logs" / ("main_eng-%s_%s_logs.csv" % (lang, who))

        return csv_path, log_of
    raise SystemExit("processed_main.csv was not found in this folder or in task/main/")


root, two, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
csv_path, log_of = dataset_paths(root)
out.mkdir(parents=True, exist_ok=True)
rows = {r["unit"]: r for r in csv.DictReader(open(two, encoding="utf-8", newline=""))}
place = {}  # (lang, who, doc, segment) -> unit
with csv_path.open(encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        if r["unit_id"] in rows:
            place[r["tgt_lang"], r["translator_main_id"], int(r["doc_id"]), int(r["segment_in_doc_id"]) - 1] = r["unit_id"]
people = sorted({k[:2] for k in place})
print(len(rows), "segments,", len(people), "people")
for rule in ("left", "reached"):
    new = defaultdict(float)
    for lang, who in people:
        by_doc = defaultdict(list)
        with open(log_of(lang, who), encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                m = re.fullmatch(r"doc(\d+)", r["filename"])
                if m:
                    by_doc[int(m[1])].append((datetime.fromisoformat(r["time"]).timestamp(), r["event_type"], r["text_id"]))
        for doc, ev in by_doc.items():
            if not any(e == "start" for _, e, _ in ev):
                continue
            ev = ev[max(i for i, x in enumerate(ev) if x[1] == "start"):]
            ev = [ev[0]] + sorted(ev[1:], key=lambda x: x[0])
            cur, prev = -1, ev[0][0]
            for now, kind, sid in ev[1:]:
                gap, prev = now - prev, now
                if kind == "end" or kind == "remove_highlights" or not re.fullmatch(r"\d+(\.0)?", sid or ""):
                    at = max(cur, 0)
                else:
                    j = int(float(sid))
                    at = cur if rule == "left" and cur >= 0 else j
                    cur = j
                if gap <= 300 and (lang, who, doc, at) in place:
                    new[place[lang, who, doc, at]] += gap
    p = out / ("segments_%s.csv" % rule)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lang", "who", "mod", "unit", "words", "rel", "new"])
        for u, r in rows.items():
            w.writerow([r["lang"], r["who"], r["mod"], u, r["words"], r["rel"], round(new.get(u, 0.0), 3)])
    base = sum(float(r["new"]) for r in rows.values())
    print("%s: %.0f s in all (shared by words: %.0f s); segments with 0 s: %d (shared by words: %d)" % (
        rule, sum(new.values()), base, sum(new.get(u, 0.0) == 0 for u in rows), sum(float(r["new"]) == 0 for r in rows.values())))
