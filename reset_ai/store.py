"""SQLite storage. One small file, no ORM, so every query is visible."""
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY, title TEXT NOT NULL, due TEXT, importance INTEGER NOT NULL DEFAULT 3);
CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY, goal_id INTEGER REFERENCES goals(id), title TEXT NOT NULL, minutes INTEGER NOT NULL DEFAULT 15, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checkins(habit_id INTEGER NOT NULL REFERENCES habits(id), day TEXT NOT NULL, PRIMARY KEY(habit_id, day));
"""


class Store:
    def __init__(self, path="reset.db"):
        self.path = path
        with self.db() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def db(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            yield c
            c.commit()
        finally:
            c.close()

    def rows(self, sql, args=()):
        with self.db() as c:
            return [dict(r) for r in c.execute(sql, args)]

    def add_goal(self, title, due=None, importance=3):
        with self.db() as c:
            return c.execute("INSERT INTO goals(title,due,importance) VALUES(?,?,?)", (title, due, importance)).lastrowid

    def add_habit(self, title, minutes=15, goal_id=None, created=None):
        created = created or date.today().isoformat()
        with self.db() as c:
            return c.execute("INSERT INTO habits(goal_id,title,minutes,created) VALUES(?,?,?,?)", (goal_id, title, minutes, created)).lastrowid

    def toggle(self, habit_id, day):
        """Mark done, or undo if already done. Returns the new state."""
        with self.db() as c:
            if c.execute("DELETE FROM checkins WHERE habit_id=? AND day=?", (habit_id, day)).rowcount:
                return False
            c.execute("INSERT INTO checkins VALUES(?,?)", (habit_id, day))
            return True

    def state(self):
        habits = self.rows("SELECT * FROM habits ORDER BY id")
        done = {}
        for r in self.rows("SELECT * FROM checkins"):
            done.setdefault(r["habit_id"], set()).add(r["day"])
        for h in habits:
            h["done"] = done.get(h["id"], set())
        return {"goals": self.rows("SELECT * FROM goals ORDER BY id"), "habits": habits}

    def seed(self, today=None):
        """Sample data, so the demo opens in a realistic state."""
        t = today or date.today()
        start = (t - timedelta(days=28)).isoformat()
        g1 = self.add_goal("Finish portfolio project", (t + timedelta(days=12)).isoformat(), 5)
        g2 = self.add_goal("Feel fitter", None, 3)
        plan = [("Portfolio coding", 45, g1, lambda d: d.weekday() < 5),
                ("Morning walk", 20, g2, lambda d: (t - d).days > 7),
                ("Read ten pages", 15, None, lambda d: d.toordinal() % 4 != 0)]
        for title, mins, goal, rule in plan:
            h = self.add_habit(title, mins, goal, start)
            for i in range(1, 29):
                d = t - timedelta(days=i)
                if rule(d):
                    self.toggle(h, d.isoformat())
