"""two_clocks.py: QE4PE's two released time columns, side by side, for the same translators (Python stdlib, about 5 s).

    python two_clocks.py processed_main.csv

`segment_edit_time_filtered` summed over a translator's work, and `doc_edit_time_filtered` (the document clock) summed over the same work, both per source word.
Each highlight group is compared with `no_highlight` through the geometric mean over its translators.
Also lists translators whose id (`{highlight_modality}_tXX` in the README) disagrees with their `highlight_modality`.
"""
import csv
import math
import statistics as st
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
seg, doc, words, group = defaultdict(float), {}, defaultdict(int), {}
with open(sys.argv[1], encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        k = (r["tgt_lang"], r["translator_main_id"])
        group[k] = r["highlight_modality"]
        seg[k] += float(r["segment_edit_time_filtered"])
        doc[k, r["doc_id"]] = float(r["doc_edit_time_filtered"])
        words[k] += int(r["src_num_words"])
clock = defaultdict(float)
for (k, _), s in doc.items():
    clock[k] += s
odd = [k for k in group if not k[1].startswith(group[k] + "_t")]
print("ids that disagree with their label:", [(lang, who, "labelled " + group[lang, who]) for lang, who in odd])
for left_out in ([], odd):
    print("\n%s" % ("all 25 translators" if not left_out else "without " + ", ".join(w for _, w in left_out)))
    for lang in sorted({k[0] for k in group}):
        for name, t in (("segments added up", seg), ("document clock", clock)):
            per = defaultdict(list)
            for k in group:
                if k[0] == lang and k not in left_out:
                    per[group[k]].append(math.log(t[k] / words[k]))
            base = st.mean(per["no_highlight"])
            print("  %s  %-18s" % (lang, name), "  ".join("%s %+4.0f%% (%d people)" % (m, 100 * (math.exp(st.mean(per[m]) - base) - 1), len(per[m])) for m in ("oracle", "supervised", "unsupervised")))
