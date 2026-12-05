"""Experiment 2: FAQ keyword boost and spelling fix, alone and together.

Run:  python -m experiments.exp2_boost_spell
"""
from app.config import settings
from experiments.evaluate import run

if __name__ == "__main__":
    for boost in [0.0, 0.1, 0.15, 0.2]:
        for spell in [False, True]:
            settings.faq_keyword_boost, settings.spell_fix = boost, spell
            print(f"--- faq_keyword_boost={boost} spell_fix={spell}")
            run(verbose=False)
