# QE4PE segment time

Scripts for https://github.com/gsarti/qe4pe/issues/2: what the released `segment_edit_time` measures, and how to rebuild it.

Public data: https://huggingface.co/datasets/gsarti/qe4pe (checked at revision `200f47f`)

| To do | Command |
|---|---|
| See the problem in the released CSV | `python check_released_columns.py processed_main.csv` (also reads `processed_pretask.csv` and `processed_posttask.csv`) |
| Rebuild the seconds per segment | `python rebuild_segment_time.py QE4PE_FOLDER out.csv` |
| Make the two tables below | `python make_tables.py QE4PE_FOLDER OUT_FOLDER` |
| Rebuild with two other reading-time rules | `python other_rules.py QE4PE_FOLDER segments_two_columns.csv OUT_FOLDER` |
| Refit the time model of Table 8 | `Rscript refit_table8.R slim.csv` |
| Refit it with another rule | `Rscript refit_table8.R slim.csv OUT_FOLDER/segments_left.csv` (or `segments_reached.csv`) |

`QE4PE_FOLDER` is the released tree (`task/main/processed_main.csv` and `task/main/outputs/eng-*/logs/`) or a flat copy (`processed_main.csv` next to `logs/`). The Python scripts need only the standard library. The refit needs R and glmmTMB.

- `segments_two_columns.csv`: 8,100 segments, 25 translators. `rel` is the released `segment_edit_time_filtered`, `new` the rebuilt seconds with gaps over 5 minutes dropped, `words` is `mt_num_words`.
- `slim.csv`: the 7,875 rows with `has_issue == False`. `t_new` is the same as `new`.

The rebuilt seconds are estimates. They add up to the document time, but the logs do not say which segment was being read between two actions.

The two tables are derived from the QE4PE dataset by Gabriele Sarti et al. (Apache-2.0, link above), with the changes described here. The scripts are under the same licence, see `LICENSE`.

An AI wrote the scripts and ran them. No person has repeated the runs yet.
