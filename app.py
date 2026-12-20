import os
import sqlite3
import importlib.util
from functools import wraps
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
from werkzeug.security import check_password_hash, generate_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(APP_DIR, "accounts.db"))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            password TEXT NOT NULL,
            region TEXT NOT NULL DEFAULT 'Bangladesh',
            created_at TEXT NOT NULL
        )""")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def load_generator():
    # Drop your own generator module at guest_generator/generator.py.
    path = os.path.join(APP_DIR, "guest_generator", "generator.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("guest_generator_module", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "generate_accounts", None)):
        raise RuntimeError("generator.py must define generate_accounts(count, region, prefix).")
    return module

@app.route("/", methods=["GET"])
def home():
    if not session.get("admin"):
        return redirect(url_for("login"))
    with db() as conn:
        rows = conn.execute("SELECT * FROM accounts ORDER BY id DESC LIMIT 100").fetchall()
        total = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
    generator_ready = os.path.isfile(os.path.join(APP_DIR, "guest_generator", "generator.py"))
    return render_template("index.html", rows=rows, total=total, generator_ready=generator_ready)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # For deployment, set ADMIN_PASSWORD_HASH to a Werkzeug-generated hash.
        valid = bool(ADMIN_PASSWORD_HASH) and check_password_hash(ADMIN_PASSWORD_HASH, password)
        if username == ADMIN_USERNAME and valid:
            session.clear()
            session["admin"] = True
            return redirect(url_for("home"))
        flash("লগইন তথ্য সঠিক নয়।")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/generate", methods=["POST"])
@login_required
def generate():
    try:
        count = int(request.form.get("count", "1"))
    except ValueError:
        count = 0
    if count < 1 or count > 10:
        flash("একবারে ১ থেকে ১০টি পর্যন্ত নির্বাচন করুন।")
        return redirect(url_for("home"))

    try:
        generator = load_generator()
        if generator is None:
            flash("Guest Generator এখনো যোগ করা হয়নি। guest_generator ফোল্ডারে generator.py যোগ করুন।")
            return redirect(url_for("home"))
        # The generator must be supplied and authorized by the project owner.
        results = generator.generate_accounts(count=count, region="Bangladesh", prefix="SIAM")
        if not isinstance(results, list) or len(results) != count:
            raise RuntimeError("Generator must return a list containing exactly the requested number of accounts.")
        created_at = datetime.now(timezone.utc).isoformat()
        cleaned = []
        for item in results:
            if not isinstance(item, dict) or not item.get("uid") or not item.get("password"):
                raise RuntimeError("Each account must be a dict with non-empty uid and password.")
            cleaned.append((str(item["uid"]), str(item["password"]), "Bangladesh", created_at))
        with db() as conn:
            conn.executemany(
                "INSERT INTO accounts(uid,password,region,created_at) VALUES(?,?,?,?)",
                cleaned
            )
        flash(f"{len(cleaned)}টি ফলাফল সংরক্ষণ করা হয়েছে।")
    except Exception as exc:
        app.logger.exception("Generator error")
        flash(f"Generator চালানো যায়নি: {str(exc)}")
    return redirect(url_for("home"))

@app.route("/download")
@login_required
def download():
    with db() as conn:
        rows = conn.execute("SELECT uid,password FROM accounts ORDER BY id DESC").fetchall()
    content = "\n".join(f"{i}. {r['uid']}:{r['password']}" for i, r in enumerate(rows, 1))
    return Response(content, mimetype="text/plain",
                    headers={"Content-Disposition": "attachment; filename=zarif-accounts.txt"})

@app.route("/clear-history", methods=["POST"])
@login_required
def clear_history():
    with db() as conn:
        conn.execute("DELETE FROM accounts")
    flash("Account History মুছে ফেলা হয়েছে।")
    return redirect(url_for("home"))

@app.context_processor
def inject_brand():
    return {"brand": "ZARIF BOSS CREATION"}

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
