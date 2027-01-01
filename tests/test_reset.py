from datetime import date, timedelta

import pytest

from app import create_app
from reset_ai.agent import Coach, check, plan, streak
from reset_ai.store import Store

T = date(2026, 12, 29)


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "t.db")
    s.seed(T)
    return s


def test_streak_survives_unfinished_today():
    done = {(T - timedelta(days=i)).isoformat() for i in (1, 2, 3)}
    assert streak(done, T) == 3
    assert streak(done | {T.isoformat()}, T) == 4
    assert streak(set(), T) == 0


def test_finds_slipping_habit_and_weekend_gap(store):
    out = Coach().run(store.state(), 90, 4, today=T)
    kinds = {s["type"]: s["why"] for s in out["signals"]}
    assert "Morning walk" in kinds["slipping"]
    assert "Saturday, Sunday" in kinds["weekday_gap"]


@pytest.mark.parametrize("minutes", [5, 20, 60, 240])
@pytest.mark.parametrize("energy", [1, 3, 5])
def test_plan_always_fits(store, minutes, energy):
    out = Coach().run(store.state(), minutes, energy, today=T)
    assert out["actions"] and check(out["actions"], minutes) == []


def test_guardrail_rejects_bad_plan():
    assert check([{"minutes": 50}, {"minutes": 50}], 60) == ["over time"]


def test_low_energy_shrinks_plan():
    r = [{"id": 1, "title": "Run", "minutes": 30, "reasons": ["x"]}]
    assert plan(r, 60, 1)[0]["minutes"] == 10


def test_api(tmp_path):
    c = create_app(tmp_path / "a.db").test_client()
    assert c.post("/api/habits", json={"title": " "}).status_code == 400
    assert c.post("/api/goals", json={"title": "x", "due": "soon"}).status_code == 400
    hid = c.post("/api/habits", json={"title": "Read", "minutes": 10}).json["id"]
    assert c.post(f"/api/habits/{hid}/toggle").json["done"] is True
    assert c.post(f"/api/habits/{hid}/toggle").json["done"] is False
    assert c.post("/api/coach", json={"minutes": 30}).json["actions"][0]["title"] == "Read"
    assert c.post("/api/habits/99/toggle").status_code == 400
