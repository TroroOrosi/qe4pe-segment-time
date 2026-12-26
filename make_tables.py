"""QE4PE: write segments_two_columns.csv and slim.csv from the released data (Python stdlib).

    python make_tables.py QE4PE_FOLDER OUT_FOLDER

Uses rebuild_segment_time.py, which must be in the same folder as this file.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rebuild_segment_time import dataset_paths, rebuild

COPIED = ["unit_id", "tgt_lang", "translator_main_id", "highlight_modality", "wmt_category", "segment_id", "doc_edit_order", "mt_num_chars",
          "num_minor_highlighted_chars", "num_major_highlighted_chars", "mt_xcomet_qe", "segment_edit_time_filtered"]

if __name__ == "__main__":
    csv_path, log_of = dataset_paths(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    with csv_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    words = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        words[r["tgt_lang"], r["translator_main_id"]][int(r["doc_id"])][int(r["segment_in_doc_id"]) - 1] = max(1, int(r["mt_num_words"]))
    new = {k: rebuild((str(log_of(*k)), dict(v))) for k, v in words.items()}
    for r in rows:  # [1] is the value with gaps over 5 minutes dropped
        r["t_new"] = new[r["tgt_lang"], r["translator_main_id"]][int(r["doc_id"])][int(r["segment_in_doc_id"]) - 1][1]
    rows.sort(key=lambda r: (r["tgt_lang"], r["translator_main_id"]))
    with open(out / "segments_two_columns.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lang", "who", "mod", "unit", "words", "rel", "new"])
        w.writerows([r["tgt_lang"], r["translator_main_id"], r["highlight_modality"], r["unit_id"], r["mt_num_words"],
                     float(r["segment_edit_time_filtered"]), r["t_new"]] for r in rows)
    slim = [r for r in rows if r["has_issue"] == "False"]
    with open(out / "slim.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COPIED + ["t_new"], extrasaction="ignore")
        w.writeheader()
        w.writerows(slim)
    print(f"segments_two_columns.csv: {len(rows)} segments; slim.csv: {len(slim)} segments with has_issue == False")
