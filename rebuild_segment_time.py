"""QE4PE: seconds per segment from the action logs, with every logged interval counted exactly once (Python stdlib).

    python rebuild_segment_time.py QE4PE_FOLDER [out.csv]
    # QE4PE_FOLDER may be the flat copy (processed_main.csv and logs/ side by side)
    # or the released tree (task/main/processed_main.csv and task/main/outputs/eng-*/logs/).

The interval between two consecutive actions of a document goes to the segment being worked on:
  same segment                    -> that segment
  forward from i to a later j     -> i+1..j, shared by MT words (segments passed without a click were read then)
  back to an earlier j            -> j
  before `end`                    -> segments not reached yet, or the whole document if all were reached
Like the released columns, only the last session of a document is used, and *_filtered drops gaps over 5 minutes.
"""
import csv
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path


def dataset_paths(root):
    """The flat copy keeps logs/ next to the CSV. The release keeps them under outputs/eng-*/logs/."""
    root = Path(root)
    for base in (root, root / "task" / "main"):
        csv_path = base / "processed_main.csv"
        if not csv_path.is_file():
            continue

        def log_of(lang, who, base=base):
            flat = base / "logs" / f"main_eng-{lang}_{who}_logs.csv"
            if flat.is_file():
                return flat
            return base / "outputs" / f"eng-{lang}" / "logs" / f"main_eng-{lang}_{who}_logs.csv"

        return csv_path, log_of
    raise SystemExit("processed_main.csv was not found in this folder or in task/main/")


def rebuild(job):
    path, words = job
    by_doc = defaultdict(list)
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            m = re.fullmatch(r"doc(\d+)", r["filename"])
            if m:
                by_doc[int(m[1])].append((datetime.fromisoformat(r["time"]).timestamp(), r["event_type"], r["text_id"]))
    out = {}
    for doc, ev in by_doc.items():
        if doc not in words or not any(e == "start" for _, e, _ in ev):
            continue
        ev = ev[max(i for i, x in enumerate(ev) if x[1] == "start"):]
        ev = [ev[0]] + sorted(ev[1:], key=lambda x: x[0])  # the released code sorts by time too
        w, last, cur, prev = words[doc], max(words[doc]), -1, ev[0][0]
        t = {s: [0.0, 0.0] for s in w}
        for now, kind, sid in ev[1:]:
            gap, prev = now - prev, now
            if kind == "end":
                target = range(cur + 1, last + 1) if cur < last else sorted(w)
            elif kind == "remove_highlights" or not re.fullmatch(r"\d+(\.0)?", sid or ""):
                target = [max(cur, 0)]
            else:
                j = int(float(sid))
                target = range(cur + 1, j + 1) if j > cur else [j]
                cur = j
            total = sum(w[s] for s in target)
            for s in target:
                t[s][0] += gap * w[s] / total
                t[s][1] += gap * w[s] / total if gap <= 300 else 0.0
        out[doc] = t
    return out


if __name__ == "__main__":
    root = Path(sys.argv[1])
    csv_path, log_of = dataset_paths(root)
    rows = defaultdict(list)
    with csv_path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows[r["tgt_lang"], r["translator_main_id"]].append(r)
    keys, jobs = [], []
    for (lang, who), v in rows.items():
        path = log_of(lang, who)
        if path.is_file():
            words = defaultdict(dict)
            for r in v:
                words[int(r["doc_id"])][int(r["segment_in_doc_id"]) - 1] = max(1, int(r["mt_num_words"]))
            keys.append((lang, who)); jobs.append((str(path), dict(words)))
    with ProcessPoolExecutor() as ex:
        new = dict(zip(keys, ex.map(rebuild, jobs)))
    docs = close = close_f = cross = n = moved = moved_f = 0
    table = []
    for key in keys:
        per = defaultdict(list)
        for r in rows[key]:
            d, s = int(r["doc_id"]), int(r["segment_in_doc_id"]) - 1
            if d not in new[key]:
                continue
            a, b = new[key][d][s]
            per[d].append((a, b, float(r["doc_edit_time"]), float(r["doc_edit_time_filtered"])))
            old, old_f = float(r["segment_edit_time"]), float(r["segment_edit_time_filtered"])
            n += 1; moved += abs(old - a) > max(5, 0.2 * old); moved_f += abs(old_f - b) > max(5, 0.2 * old_f)
            table.append([r["unit_id"], round(a, 1), round(b, 1)])
        for d, v in per.items():
            docs += 1; a, b = sum(x[0] for x in v), sum(x[1] for x in v)
            close += abs(a - v[0][2]) <= 1.5; close_f += abs(b - v[0][3]) <= 1.5; cross += abs(b - v[0][2]) <= 1.5
    print(f"{len(keys)} translators with logs, {docs} documents, {n} segments")
    print("documents where the rebuilt segments add up to the document time (within 1.5 s):")
    print(f"    all gaps kept,               against doc_edit_time:          {close} of {docs}")
    print(f"    gaps over 5 minutes dropped, against doc_edit_time_filtered: {close_f} of {docs}")
    print(f"    gaps over 5 minutes dropped, against doc_edit_time:          {cross} of {docs}")
    print("segments whose released value differs from the rebuilt one by more than 5 s and by more than 20% of the released value:")
    print(f"    segment_edit_time:          {moved} of {n}")
    print(f"    segment_edit_time_filtered: {moved_f} of {n}")
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows([["unit_id", "segment_time_once", "segment_time_once_filtered"]] + table)
