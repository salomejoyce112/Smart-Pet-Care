from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

DATABASE = "pawsync.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    # Pet profile
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            species TEXT NOT NULL,
            gender TEXT,
            breed TEXT,
            age TEXT,
            weight REAL,
            allergies TEXT,
            medications TEXT,
            care_notes TEXT
        )
    """)
    # Family members
    conn.execute("""
        CREATE TABLE IF NOT EXISTS family_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            relationship TEXT NOT NULL
        )
    """)
    # Care tasks
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            icon TEXT,
            due_time TEXT,
            weight INTEGER,
            completed INTEGER DEFAULT 0,
            completed_by TEXT,
            completed_at TEXT
        )
    """)

    # Food records
    conn.execute("""
        CREATE TABLE IF NOT EXISTS food (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount TEXT,
            meal_time TEXT,
            logged_by TEXT
        )
    """)

    # Add default tasks only if none exist
    if conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0:

        tasks = [
            ("Morning Walk", "🐕", "07:00", 15),
            ("Breakfast", "🍖", "08:00", 20),
            ("Water Bowl", "💧", "10:00", 15),
            ("Medicine", "💊", "12:00", 30),
            ("Evening Walk", "🐕", "18:00", 10),
            ("Dinner", "🥣", "20:00", 10)
        ]

        conn.executemany("""
            INSERT INTO tasks
            (name, icon, due_time, weight)
            VALUES (?, ?, ?, ?)
        """, tasks)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/dashboard")
def dashboard():

    conn = get_db()

    pet_row = conn.execute(
        "SELECT * FROM pet ORDER BY id DESC LIMIT 1"
    ).fetchone()

    tasks = [
        dict(row)
        for row in conn.execute(
            "SELECT * FROM tasks ORDER BY id"
        ).fetchall()
    ]

    foods = [
        dict(row)
        for row in conn.execute(
            "SELECT * FROM food ORDER BY id DESC"
        ).fetchall()
    ]
    family_members = [
        dict(row)
        for row in conn.execute(
            "SELECT * FROM family_members ORDER BY id"
        ).fetchall()
    ]
    conn.close()

    total_weight = sum(task["weight"] for task in tasks)

    completed_weight = sum(
        task["weight"]
        for task in tasks
        if task["completed"]
    )

    care_score = round(
        completed_weight / total_weight * 100
    ) if total_weight else 0

    return jsonify({
      "pet": dict(pet_row) if pet_row else None,
      "tasks": tasks,
      "foods": foods,
      "family_members": family_members,
      "care_score": care_score
    })


@app.route("/api/pet", methods=["POST"])
def save_pet():

    data = request.json

    name = data.get("name", "").strip()
    species = data.get("species", "").strip()

    if not name or not species:
        return jsonify({
            "success": False,
            "message": "Pet name and species are required."
        }), 400

    conn = get_db()

    # Keep one active pet profile
    conn.execute("DELETE FROM pet")

    conn.execute("""
        INSERT INTO pet
        (name, species, gender, breed, age, weight,
         allergies, medications, care_notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name,
        species,
        data.get("gender", ""),
        data.get("breed", ""),
        data.get("age", ""),
        float(data["weight"]) if data.get("weight") else None,
        data.get("allergies", ""),
        data.get("medications", ""),
        data.get("care_notes", "")
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })


@app.route(
    "/api/tasks/<int:task_id>/complete",
    methods=["POST"]
)
def complete_task(task_id):

    data = request.json

    member = data.get(
        "member",
        "Family Member"
    )

    time = datetime.now().strftime(
        "%I:%M %p"
    )

    conn = get_db()

    conn.execute("""
        UPDATE tasks
        SET completed = 1,
            completed_by = ?,
            completed_at = ?
        WHERE id = ?
    """, (
        member,
        time,
        task_id
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })


@app.route(
    "/api/tasks/<int:task_id>/undo",
    methods=["POST"]
)
def undo_task(task_id):

    conn = get_db()

    conn.execute("""
        UPDATE tasks
        SET completed = 0,
            completed_by = NULL,
            completed_at = NULL
        WHERE id = ?
    """, (task_id,))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })


@app.route(
    "/api/food",
    methods=["POST"]
)
def add_food():

    data = request.json

    name = data.get("name", "").strip()
    amount = data.get("amount", "").strip()
    member = data.get(
        "logged_by",
        "Family Member"
    )

    if not name:
        return jsonify({
            "success": False,
            "message": "Food name is required."
        }), 400

    conn = get_db()

    conn.execute("""
        INSERT INTO food
        (name, amount, meal_time, logged_by)
        VALUES (?, ?, ?, ?)
    """, (
        name,
        amount,
        datetime.now().strftime("%I:%M %p"),
        member
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })

@app.route("/api/family", methods=["POST"])
def add_family_member():

    data = request.json

    name = data.get("name", "").strip()
    relationship = data.get("relationship", "").strip()

    if not name or not relationship:
        return jsonify({
            "success": False,
            "message": "Name and relationship are required."
        }), 400

    conn = get_db()

    conn.execute("""
        INSERT INTO family_members
        (name, relationship)
        VALUES (?, ?)
    """, (
        name,
        relationship
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })
if __name__ == "__main__":
    init_db()

    app.run(
        debug=True
    )