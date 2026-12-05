# Experiments

Experiments are kept here, apart from the app. A change moves into `app/`
only when the held-out sets show it is better AND it gives no new wrong answers.

| File | What |
| --- | --- |
| `eval_set.py` | 75 held-out customer messages (messy spelling, 3 languages) |
| `eval_set_2.py` | 40 more, written after tuning, to check for overfitting |
| `evaluate.py` | Scores the bot. `python -m experiments.evaluate` (add `--set2` for set 2) |
| `exp1_thresholds.py` | FAQ threshold sweep |
| `exp2_boost_spell.py` | FAQ keyword boost + spelling fix |
| `exp3_compare_embedders.py` | ngram vs real multilingual models (run on your laptop) |

"Wrong" (bot gives wrong facts) is worse than "missed" (bot hands over), so
we never accept a change that adds wrong answers.
