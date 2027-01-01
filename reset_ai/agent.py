"""The coaching agent: observe -> diagnose -> prioritise -> retrieve -> plan -> check.

Each step is a plain function and is written to a trace, so any suggestion can be
explained. Decisions are deterministic. An LLM may only reword the closing note.
"""
from datetime import date, timedelta

from . import llm
from .retrieval import Retriever

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def streak(done, today):
    """Consecutive days up to today. An unfinished today does not break it."""
    d = today if today.isoformat() in done else today - timedelta(days=1)
    n = 0
    while d.isoformat() in done:
        n, d = n + 1, d - timedelta(days=1)
    return n


def rate(done, end, days, created):
    window = [end - timedelta(days=i) for i in range(days)]
    window = [d for d in window if d >= created]
    return sum(d.isoformat() in done for d in window) / len(window) if window else None


def observe(state, today):
    out = []
    yesterday = today - timedelta(days=1)
    for h in state["habits"]:
        born, done = date.fromisoformat(h["created"]), h["done"]
        by_day = {}
        for i in range(1, 29):
            d = today - timedelta(days=i)
            if d >= born:
                by_day.setdefault(d.weekday(), []).append(d.isoformat() in done)
        weak = [DAYS[k] for k, v in sorted(by_day.items()) if len(v) >= 3 and sum(v) / len(v) <= 0.25]
        out.append({"id": h["id"], "title": h["title"], "minutes": h["minutes"], "goal_id": h["goal_id"],
                    "streak": streak(done, today), "last7": rate(done, yesterday, 7, born),
                    "prev21": rate(done, yesterday - timedelta(days=7), 21, born),
                    "weak_days": weak if len(weak) <= 3 else [], "done_today": today.isoformat() in done})
    return out


def diagnose(facts, minutes, energy):
    """Turn numbers into named signals. The thresholds are product decisions."""
    signals = []
    for f in facts:
        a, b = f["last7"], f["prev21"]
        if a is not None and b is not None and b - a >= 0.3:
            signals.append({"habit": f["id"], "type": "slipping", "severity": round(b - a, 2),
                            "why": f"{f['title']}: {b:.0%} before, {a:.0%} in the last 7 days",
                            "query": "missed broke streak restart slipped"})
        elif f["weak_days"]:
            signals.append({"habit": f["id"], "type": "weekday_gap", "severity": 0.3,
                            "why": f"{f['title']}: mostly missed on {', '.join(f['weak_days'])}",
                            "query": "certain weekday weekend pattern specific day"})
    load = sum(f["minutes"] for f in facts if not f["done_today"])
    if load > minutes:
        signals.append({"habit": None, "type": "overload", "severity": round(min(1, load / max(minutes, 1) - 1), 2),
                        "why": f"Habits need {load} min, you have {minutes}", "query": "too many habits overload busy"})
    if energy <= 2:
        signals.append({"habit": None, "type": "low_energy", "severity": 0.6,
                        "why": f"Energy is {energy}/5 today", "query": "low energy exhausted tired"})
    return sorted(signals, key=lambda s: -s["severity"])


def prioritise(facts, goals, signals, today):
    """Score = goal importance + deadline pressure + how much the habit is slipping."""
    goals = {g["id"]: g for g in goals}
    slip = {s["habit"]: s["severity"] for s in signals if s["type"] == "slipping"}
    ranked = []
    for f in facts:
        if f["done_today"]:
            continue
        g = goals.get(f["goal_id"])
        score = (g["importance"] if g else 2) / 5
        reasons = [f"supports '{g['title']}'"] if g else []
        if g and g["due"]:
            left = (date.fromisoformat(g["due"]) - today).days
            if left <= 14:
                score += 0.5
                reasons.append(f"due in {left} days" if left >= 0 else f"{-left} days overdue")
        if f["id"] in slip:
            score += slip[f["id"]] * 0.6
            reasons.append("slipping this week")
        ranked.append({**f, "score": round(score, 2), "reasons": reasons or ["keeps your routine going"]})
    return sorted(ranked, key=lambda r: -r["score"])


def plan(ranked, minutes, energy, limit=3):
    """Fill the time available. If the full habit will not fit, use a smaller version."""
    left, actions = minutes, []
    for r in ranked[:limit]:
        want = r["minutes"] if energy > 2 else max(2, r["minutes"] // 3)
        take = min(want, left)
        if take < 2:
            break
        actions.append({"habit_id": r["id"], "title": r["title"], "minutes": take,
                        "smaller": take < r["minutes"], "why": "; ".join(r["reasons"])})
        left -= take
    return actions


def check(actions, minutes, limit=3):
    """Guardrail: a plan must fit the day, whatever produced it."""
    problems = []
    if sum(a["minutes"] for a in actions) > minutes:
        problems.append("over time")
    if len(actions) > limit:
        problems.append("too many actions")
    return problems


class Coach:
    def __init__(self, retriever=None):
        self.r = retriever or Retriever()

    def run(self, state, minutes=60, energy=3, note="", today=None):
        today = today or date.today()
        facts = observe(state, today)
        signals = diagnose(facts, minutes, energy)
        ranked = prioritise(facts, state["goals"], signals, today)
        queries = ([note] if note.strip() else []) + [s["query"] for s in signals[:2]]
        tips, seen = [], set()
        for q in queries:
            for c in self.r.search(q, 1):
                if c["id"] not in seen:
                    seen.add(c["id"])
                    tips.append(c)
        actions = plan(ranked, minutes, energy)
        problems = check(actions, minutes)
        if problems:
            actions = []
        text = self.summary(actions, signals, tips)
        return {"actions": actions, "tips": tips, "summary": text, "signals": signals,
                "trace": [{"step": "observe", "out": f"{len(facts)} habits measured"},
                          {"step": "diagnose", "out": [s["why"] for s in signals] or "no warning signs"},
                          {"step": "prioritise", "out": [f"{r['title']} ({r['score']})" for r in ranked]},
                          {"step": "retrieve", "out": [t["id"] for t in tips]},
                          {"step": "check", "out": problems or "passed"}]}

    @staticmethod
    def summary(actions, signals, tips):
        if not actions:
            return "Nothing left for today. Rest counts too."
        base = f"Start with {actions[0]['title'].lower()} for {actions[0]['minutes']} minutes."
        if signals:
            base += f" I noticed: {signals[0]['why']}."
        if tips:
            base += f" {tips[0]['text']}"
        return llm.complete("Rewrite this coaching note warmly in at most 60 words. Keep every number. Add no new advice or health claims.", base, 200) or base
