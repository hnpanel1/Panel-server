from flask import Flask, request, jsonify
import sqlite3
from datetime import datetime, timedelta
import random, string

app = Flask(__name__)

ADMIN_PASSWORD = "harsh9979"   # 🔐 change if needed

# 📦 Database
def init_db():
    conn = sqlite3.connect("keys.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS keys (
        key TEXT,
        days INTEGER,
        expiry TEXT,
        used INTEGER
    )""")
    conn.commit()
    conn.close()

init_db()

# 🔑 key generator
def generate_key():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))

# 🛠️ ADMIN: generate key
@app.route("/generate", methods=["POST"])
def generate():
    password = request.json.get("password")
    days = int(request.json.get("days"))

    if password != ADMIN_PASSWORD:
        return jsonify({"status": "wrong_password"})

    key = generate_key()

    conn = sqlite3.connect("keys.db")
    c = conn.cursor()
    c.execute("INSERT INTO keys VALUES (?, ?, ?, ?)", (key, days, None, 0))
    conn.commit()
    conn.close()

    return jsonify({"key": key, "days": days})

# 🔐 USER: verify
@app.route("/verify", methods=["POST"])
def verify():
    user_key = request.json.get("key")

    conn = sqlite3.connect("keys.db")
    c = conn.cursor()
    c.execute("SELECT days, expiry, used FROM keys WHERE key=?", (user_key,))
    result = c.fetchone()

    if not result:
        conn.close()
        return jsonify({"status": "invalid"})

    days, expiry, used = result

    # 🟢 first time activation
    if expiry is None:
        new_expiry = datetime.now() + timedelta(days=days)
        c.execute("UPDATE keys SET expiry=?, used=1 WHERE key=?", (new_expiry, user_key))
        conn.commit()
        conn.close()
        return jsonify({"status": "activated", "expiry": str(new_expiry)})

    # 🔁 already active
    expiry_date = datetime.fromisoformat(expiry)

    if datetime.now() < expiry_date:
        conn.close()
        return jsonify({"status": "success", "expiry": expiry})
    else:
        conn.close()
        return jsonify({"status": "expired"})

app.run(host="0.0.0.0", port=5000)
