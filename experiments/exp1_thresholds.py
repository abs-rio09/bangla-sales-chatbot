"""Experiment 1: FAQ threshold sweep. Lower = answers more, but risks wrong answers.

Run:  python -m experiments.exp1_thresholds
"""
from app.config import settings
from experiments.evaluate import run

if __name__ == "__main__":
    base = settings.faq_threshold
    for t in [0.55, 0.50, 0.45, 0.40, 0.35, 0.30]:
        settings.faq_threshold = t
        print(f"--- faq_threshold = {t}")
        run(verbose=False)
    settings.faq_threshold = base
