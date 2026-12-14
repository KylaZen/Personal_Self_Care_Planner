from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import date

app = Flask(__name__)
app.secret_key = "self-care-planner-class-project"
DATABASE = "self_care.db"
USER_ID = 1  # This project uses one local demo profile.


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS routines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            routine_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            FOREIGN KEY (routine_id) REFERENCES routines(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            checkin_date TEXT NOT NULL,
            mood TEXT NOT NULL,
            energy INTEGER NOT NULL,
            note TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(user_id, checkin_date)
        );

        CREATE TABLE IF NOT EXISTS completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            activity_id INTEGER NOT NULL,
            completion_date TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
            UNIQUE(activity_id, completion_date)
        );
    """)

    user = conn.execute("SELECT id FROM users WHERE id = ?", (USER_ID,)).fetchone()
    if user is None:
        conn.execute(
            "INSERT INTO users (id, name, email) VALUES (?, ?, ?)",
            (USER_ID, "My Planner", "planner@example.com")
        )

    conn.commit()
    conn.close()


@app.route("/")
def home():
    today = date.today().isoformat()
    conn = get_db_connection()

    routine_count = conn.execute(
        "SELECT COUNT(*) AS total FROM routines WHERE user_id = ?", (USER_ID,)
    ).fetchone()["total"]

    activity_count = conn.execute("""
        SELECT COUNT(*) AS total
        FROM activities
        JOIN routines ON activities.routine_id = routines.id
        WHERE routines.user_id = ?
    """, (USER_ID,)).fetchone()["total"]

    completed_count = conn.execute("""
        SELECT COUNT(*) AS total
        FROM completions
        JOIN activities ON completions.activity_id = activities.id
        JOIN routines ON activities.routine_id = routines.id
        WHERE routines.user_id = ?
        AND completions.completion_date = ?
        AND completions.completed = 1
    """, (USER_ID, today)).fetchone()["total"]

    checkin = conn.execute(
        "SELECT * FROM checkins WHERE user_id = ? AND checkin_date = ?",
        (USER_ID, today)
    ).fetchone()

    conn.close()
    return render_template(
        "index.html",
        routine_count=routine_count,
        activity_count=activity_count,
        completed_count=completed_count,
        checkin=checkin,
        today=today
    )


@app.route("/routines", methods=["GET", "POST"])
def routines():
    conn = get_db_connection()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()

        if name and category:
            conn.execute(
                "INSERT INTO routines (user_id, name, category) VALUES (?, ?, ?)",
                (USER_ID, name, category)
            )
            conn.commit()
            flash("Your routine was added!")
        else:
            flash("Please enter a routine name and choose a category.")

        conn.close()
        return redirect(url_for("routines"))

    routine_rows = conn.execute(
        "SELECT * FROM routines WHERE user_id = ? ORDER BY id DESC",
        (USER_ID,)
    ).fetchall()

    routine_data = []
    today = date.today().isoformat()

    for routine in routine_rows:
        activities = conn.execute("""
            SELECT activities.*,
                   COALESCE(completions.completed, 0) AS completed
            FROM activities
            LEFT JOIN completions
                ON activities.id = completions.activity_id
                AND completions.completion_date = ?
            WHERE activities.routine_id = ?
            ORDER BY activities.id
        """, (today, routine["id"])).fetchall()

        routine_data.append({"routine": routine, "activities": activities})

    conn.close()
    return render_template("routines.html", routine_data=routine_data, today=today)


@app.route("/routine/<int:routine_id>/activity", methods=["POST"])
def add_activity(routine_id):
    name = request.form.get("activity_name", "").strip()
    conn = get_db_connection()

    routine = conn.execute(
        "SELECT id FROM routines WHERE id = ? AND user_id = ?",
        (routine_id, USER_ID)
    ).fetchone()

    if routine and name:
        conn.execute(
            "INSERT INTO activities (routine_id, name) VALUES (?, ?)",
            (routine_id, name)
        )
        conn.commit()
        flash("Activity added to your routine.")
    else:
        flash("Please enter an activity.")

    conn.close()
    return redirect(url_for("routines"))


@app.route("/activity/<int:activity_id>/toggle", methods=["POST"])
def toggle_activity(activity_id):
    today = date.today().isoformat()
    conn = get_db_connection()

    activity = conn.execute("""
        SELECT activities.id
        FROM activities
        JOIN routines ON activities.routine_id = routines.id
        WHERE activities.id = ? AND routines.user_id = ?
    """, (activity_id, USER_ID)).fetchone()

    if activity:
        current = conn.execute(
            "SELECT completed FROM completions WHERE activity_id = ? AND completion_date = ?",
            (activity_id, today)
        ).fetchone()

        if current:
            new_value = 0 if current["completed"] else 1
            conn.execute(
                "UPDATE completions SET completed = ? WHERE activity_id = ? AND completion_date = ?",
                (new_value, activity_id, today)
            )
        else:
            conn.execute(
                "INSERT INTO completions (activity_id, completion_date, completed) VALUES (?, ?, 1)",
                (activity_id, today)
            )

        conn.commit()

    conn.close()
    return redirect(url_for("routines"))


@app.route("/activity/<int:activity_id>/delete", methods=["POST"])
def delete_activity(activity_id):
    conn = get_db_connection()
    conn.execute("""
        DELETE FROM activities
        WHERE id IN (
            SELECT activities.id FROM activities
            JOIN routines ON activities.routine_id = routines.id
            WHERE activities.id = ? AND routines.user_id = ?
        )
    """, (activity_id, USER_ID))
    conn.commit()
    conn.close()
    flash("Activity deleted.")
    return redirect(url_for("routines"))


@app.route("/routine/<int:routine_id>/delete", methods=["POST"])
def delete_routine(routine_id):
    conn = get_db_connection()
    conn.execute(
        "DELETE FROM routines WHERE id = ? AND user_id = ?",
        (routine_id, USER_ID)
    )
    conn.commit()
    conn.close()
    flash("Routine deleted.")
    return redirect(url_for("routines"))


@app.route("/checkin", methods=["GET", "POST"])
def checkin():
    today = date.today().isoformat()
    conn = get_db_connection()

    if request.method == "POST":
        mood = request.form.get("mood", "").strip()
        energy = request.form.get("energy", "").strip()
        note = request.form.get("note", "").strip()

        if mood and energy.isdigit() and 1 <= int(energy) <= 5:
            conn.execute("""
                INSERT INTO checkins (user_id, checkin_date, mood, energy, note)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, checkin_date)
                DO UPDATE SET mood = excluded.mood,
                              energy = excluded.energy,
                              note = excluded.note
            """, (USER_ID, today, mood, int(energy), note))
            conn.commit()
            flash("Your daily check-in has been saved.")
        else:
            flash("Please choose a mood and an energy level.")

        conn.close()
        return redirect(url_for("checkin"))

    saved = conn.execute(
        "SELECT * FROM checkins WHERE user_id = ? AND checkin_date = ?",
        (USER_ID, today)
    ).fetchone()
    conn.close()
    return render_template("checkin.html", saved=saved, today=today)


@app.route("/history")
def history():
    conn = get_db_connection()
    entries = conn.execute(
        "SELECT * FROM checkins WHERE user_id = ? ORDER BY checkin_date DESC",
        (USER_ID,)
    ).fetchall()

    completion_rows = conn.execute("""
        SELECT completion_date, COUNT(*) AS total
        FROM completions
        JOIN activities ON completions.activity_id = activities.id
        JOIN routines ON activities.routine_id = routines.id
        WHERE routines.user_id = ? AND completions.completed = 1
        GROUP BY completion_date
        ORDER BY completion_date DESC
    """, (USER_ID,)).fetchall()
    conn.close()
    return render_template("history.html", entries=entries, completion_rows=completion_rows)


@app.route("/weather")
def weather():
    return render_template("weather.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
