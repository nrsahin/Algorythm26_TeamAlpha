import os
import re
from datetime import date
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from db import BASE_DIR, get_db_connection

load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set (see .env.example).")
app.config["SECRET_KEY"] = SECRET_KEY

# Origins are scheme://host[:port] only -- no paths.
allowed = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
CORS(app, origins=allowed or [], allow_headers=["Content-Type", "Authorization"])

serializer = URLSafeTimedSerializer(SECRET_KEY, salt="xyzmandi-auth")
TOKEN_MAX_AGE = 60 * 60 * 24 * 7
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def query(sql, params=(), one=False, commit=False):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            result = None
            if cur.description:
                result = cur.fetchone() if one else cur.fetchall()
            if commit:
                conn.commit()
            return result
    finally:
        conn.close()


def public_user(u):
    return {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"]}


def make_token(user_id):
    return serializer.dumps({"uid": user_id})


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "Authentication required"}), 401
        try:
            uid = serializer.loads(header[7:], max_age=TOKEN_MAX_AGE)["uid"]
        except SignatureExpired:
            return jsonify({"error": "Session expired. Please sign in again."}), 401
        except (BadSignature, KeyError):
            return jsonify({"error": "Invalid session. Please sign in again."}), 401
        user = query("SELECT id, name, email, role FROM users WHERE id = %s;", (uid,), one=True)
        if not user:
            return jsonify({"error": "Account no longer exists"}), 401
        g.user = user
        return fn(*args, **kwargs)
    return wrapper


@app.errorhandler(Exception)
def handle_unexpected(exc):
    from werkzeug.exceptions import HTTPException
    if isinstance(exc, HTTPException):
        return jsonify({"error": exc.description}), exc.code
    app.logger.exception("Unhandled error")
    return jsonify({"error": "Server error. Please try again."}), 500


@app.get("/api/health")
def health():
    try:
        query("SELECT 1 AS ok;", one=True)
        return jsonify({"status": "ok"})
    except Exception:
        app.logger.exception("Health check failed")
        return jsonify({"status": "degraded"}), 500


# ---------------------------------------------------------------- auth
@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    user = query("SELECT * FROM users WHERE email = %s;", (email,), one=True)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401
    return jsonify({"token": make_token(user["id"]), "user": public_user(user)})


@app.post("/api/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = data.get("role") or "farmer"
    if not name or not EMAIL_RE.match(email):
        return jsonify({"error": "A name and a valid email are required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    if role not in ("farmer", "trader"):
        return jsonify({"error": "Role must be farmer or trader"}), 400
    if query("SELECT 1 FROM users WHERE email = %s;", (email,), one=True):
        return jsonify({"error": "An account with this email already exists"}), 409
    user = query(
        "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s) "
        "RETURNING id, name, email, role;",
        (name, email, generate_password_hash(password), role), one=True, commit=True,
    )
    # No email service is configured, so there is no OTP step: sign the user in directly.
    return jsonify({"token": make_token(user["id"]), "user": public_user(user)}), 201


@app.get("/api/auth/me")
@require_auth
def me():
    return jsonify({"user": public_user(g.user)})


@app.post("/api/auth/logout")
@require_auth
def logout():
    return jsonify({"ok": True})  # tokens are stateless; the client discards its copy


# ---------------------------------------------------------------- market data
@app.get("/api/market/snapshot")
def market_snapshot():
    crops = query("SELECT id, name FROM crops ORDER BY id;")
    rows = query(
        """
        SELECT p.crop_id, p.mandi_id, p.price_date, p.min_price, p.modal_price, p.max_price,
               m.name AS mandi, m.district, m.distance_km
        FROM prices p JOIN mandis m ON m.id = p.mandi_id
        WHERE p.price_date >= (SELECT MAX(price_date) FROM prices) - 29
        ORDER BY p.crop_id, p.mandi_id, p.price_date;
        """
    )
    by_pair, by_day = {}, {}
    for r in rows:
        by_pair.setdefault((r["crop_id"], r["mandi_id"]), []).append(r)
        by_day.setdefault((r["crop_id"], r["price_date"]), []).append(r)

    records = []
    for (crop_id, mandi_id), hist in by_pair.items():
        last = hist[-1]
        prev = hist[-2]["modal_price"] if len(hist) > 1 else last["modal_price"]
        change = round((last["modal_price"] - prev) / prev * 100, 1) if prev else 0.0
        records.append({
            "crop_id": crop_id, "mandi_id": mandi_id, "mandi": last["mandi"],
            "district": last["district"], "distance_km": last["distance_km"],
            "min": last["min_price"], "modal": last["modal_price"], "max": last["max_price"],
            "change_pct": change, "history7": [h["modal_price"] for h in hist[-7:]],
            "price_date": last["price_date"].isoformat(), "source": "seed", "status": "DEMO",
        })

    series = {}
    for (crop_id, day), items in sorted(by_day.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        n = len(items)
        series.setdefault(str(crop_id), []).append({
            "date": day.isoformat(),
            "modal": round(sum(i["modal_price"] for i in items) / n),
            "min": round(sum(i["min_price"] for i in items) / n),
            "max": round(sum(i["max_price"] for i in items) / n),
        })

    as_of = max((r["price_date"] for r in rows), default=date.today())
    return jsonify({
        "crops": [{"id": c["id"], "name": c["name"]} for c in crops],
        "records": records, "series": series,
        "as_of": as_of.strftime("%d %b %Y"), "status": "DEMO",
    })


# ---------------------------------------------------------------- alerts
def alert_json(a):
    return {"id": a["id"], "crop_id": a["crop_id"], "mandi_id": a["mandi_id"],
            "target_price": a["target_price"], "condition": a["condition"], "active": a["active"]}


def parse_alert_body(data):
    try:
        crop_id = int(data.get("crop_id"))
        mandi_id = int(data["mandi_id"]) if data.get("mandi_id") is not None else None
        target = int(data.get("target_price"))
    except (TypeError, ValueError):
        return None, "crop_id, mandi_id and target_price must be numbers"
    if target <= 0:
        return None, "Target price must be above zero"
    return (crop_id, mandi_id, target), None


@app.get("/api/alerts")
@require_auth
def list_alerts():
    rows = query("SELECT * FROM price_alerts WHERE user_id = %s ORDER BY created_at DESC, id DESC;",
                 (g.user["id"],))
    return jsonify([alert_json(a) for a in rows])


@app.post("/api/alerts")
@require_auth
def create_alert():
    parsed, err = parse_alert_body(request.get_json(silent=True) or {})
    if err:
        return jsonify({"error": err}), 400
    crop_id, mandi_id, target = parsed
    try:
        a = query(
            "INSERT INTO price_alerts (user_id, crop_id, mandi_id, target_price) "
            "VALUES (%s, %s, %s, %s) RETURNING *;",
            (g.user["id"], crop_id, mandi_id, target), one=True, commit=True)
    except Exception:
        return jsonify({"error": "Unknown crop or mandi"}), 400
    return jsonify(alert_json(a)), 201


@app.put("/api/alerts/<int:alert_id>")
@require_auth
def update_alert(alert_id):
    data = request.get_json(silent=True) or {}
    a = query("UPDATE price_alerts SET active = %s WHERE id = %s AND user_id = %s RETURNING *;",
              (bool(data.get("active", True)), alert_id, g.user["id"]), one=True, commit=True)
    if not a:
        return jsonify({"error": "Alert not found"}), 404
    return jsonify(alert_json(a))


@app.delete("/api/alerts/<int:alert_id>")
@require_auth
def delete_alert(alert_id):
    a = query("DELETE FROM price_alerts WHERE id = %s AND user_id = %s RETURNING id;",
              (alert_id, g.user["id"]), one=True, commit=True)
    if not a:
        return jsonify({"error": "Alert not found"}), 404
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG") == "1")
