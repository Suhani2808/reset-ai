"""Does retrieval find the right card for how people really describe a problem?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from reset_ai.retrieval import Retriever  # noqa: E402

CASES = [
    ("I just can't get started, it feels like too much", "two-minute"), ("I keep forgetting to take my notes", "stacking"),
    ("travel ruined my routine", "if-then"), ("I broke my streak yesterday and feel guilty", "never-twice"),
    ("Instagram keeps pulling me in, always on my phone", "environment"), ("can't concentrate while studying", "focus-block"),
    ("I am trying to do everything at once, too many habits", "fewer-habits"), ("weekends always go wrong", "weekday-plan"),
    ("my project is huge and I don't know where to start", "next-action"), ("how do I reflect on my week", "weekly-review"),
    ("I sleep too late every night", "wind-down"), ("completely drained today", "easy-day"),
    ("doing this alone, nobody to support me", "accountability"), ("not seeing any results, progress is slow", "visible-progress"),
    ("exam is in three weeks", "deadline"), ("this habit is so boring", "reward"),
    ("I procrastinate a lot", "two-minute"), ("I never remember to drink water", "stacking"),
    ("skipped the gym and gave up", "never-twice"), ("my goal is vague", "next-action"),
]
if __name__ == "__main__":
    r = Retriever()
    h1 = h3 = 0
    for q, want in CASES:
        got = [c["id"] for c in r.search(q, 3)]
        h1 += got[:1] == [want]
        h3 += want in got
        if want not in got:
            print("MISS", q, "->", got)
    print(f"hit@1 {h1}/{len(CASES)}  hit@3 {h3}/{len(CASES)}")
