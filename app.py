import os
from datetime import date

from flask import Flask, abort, jsonify, request, send_from_directory

from reset_ai.agent import Coach, observe
from reset_ai.store import Store


def create_app(db=None):
    app = Flask(__name__, static_folder="static")
    store, coach = Store(db or os.getenv("RESET_DB", "reset.db")), Coach()

    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400, "Send a JSON object")
        return data

    def number(data, key, default, lo, hi):
        try:
            return max(lo, min(hi, int(data.get(key, default))))
        except (TypeError, ValueError):
            abort(400, f"{key} must be a number")

    def title(data):
        t = str(data.get("title", "")).strip()[:120]
        return t or abort(400, "title is required")

    @app.errorhandler(400)
    def bad(e):
        return jsonify(error=e.description), 400

    @app.get("/")
    def home():
        return send_from_directory("static", "index.html")

    @app.get("/api/state")
    def state():
        s, today = store.state(), date.today()
        return jsonify(goals=s["goals"], habits=observe(s, today))

    @app.post("/api/goals")
    def goal():
        d = body()
        due = d.get("due") or None
        if due:
            try:
                date.fromisoformat(due)
            except (TypeError, ValueError):
                abort(400, "due must be YYYY-MM-DD")
        return jsonify(id=store.add_goal(title(d), due, number(d, "importance", 3, 1, 5))), 201

    @app.post("/api/habits")
    def habit():
        d = body()
        gid = d.get("goal_id")
        if gid is not None and gid not in [g["id"] for g in store.state()["goals"]]:
            abort(400, "unknown goal")
        return jsonify(id=store.add_habit(title(d), number(d, "minutes", 15, 2, 240), gid)), 201

    @app.post("/api/habits/<int:hid>/toggle")
    def toggle(hid):
        if hid not in [h["id"] for h in store.state()["habits"]]:
            abort(400, "unknown habit")
        return jsonify(done=store.toggle(hid, date.today().isoformat()))

    @app.post("/api/coach")
    def run():
        d = body()
        return jsonify(coach.run(store.state(), number(d, "minutes", 60, 5, 600), number(d, "energy", 3, 1, 5), str(d.get("note", ""))[:300]))

    @app.post("/api/demo")
    def demo():
        if not store.state()["habits"]:
            store.seed()
        return jsonify(ok=True)

    return app


if __name__ == "__main__":
    create_app().run(port=5001)
