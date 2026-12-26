"""QE4PE: does segment_edit_time measure the time spent on a segment? Needs only the released processed_main.csv (Python stdlib).

    python check_released_columns.py processed_main.csv
"""
import csv
import sys
from collections import defaultdict

docs = defaultdict(list)
with open(sys.argv[1], encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        docs[r["tgt_lang"], r["translator_main_id"], int(r["doc_id"])].append(r)
rows = [r for v in docs.values() for r in v]
print(f"{len(docs)} translator-documents, {len(rows)} segments")
for col in ("edit_time", "edit_time_filtered"):
    over = []
    for key, v in docs.items():
        seg, doc = sum(float(r["segment_" + col]) for r in v), float(v[0]["doc_" + col])
        if seg > doc + len(v):  # allow one second of rounding per segment
            over.append((seg - doc, key, seg, doc))
    print(f"segment_{col}: segments add up to more than doc_{col} in {len(over)} documents")
    for _, key, seg, doc in sorted(over, reverse=True)[:3]:
        print(f"    {'/'.join(map(str, key))}: segments {seg:.0f} s, document {doc:.0f} s")
zero = [r for r in rows if float(r["segment_edit_time"]) == 0]
print(f"segment_edit_time == 0: {len(zero)} segments, {sum(int(float(r['segment_num_edits'])) > 0 for r in zero)} of them with segment_num_edits > 0")
