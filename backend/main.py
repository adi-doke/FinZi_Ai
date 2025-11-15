# backend/main.py

import os
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

from .database import SessionLocal, engine, Base
from .models import User, FinanceSummary, Transaction
from .insights import insights_bp

# Ensure schema exists
Base.metadata.create_all(bind=engine)

# Paths
BASE_DIR = os.path.dirname(__file__)
TEMPLATES_DIR = os.path.join(BASE_DIR, '..', 'frontend')
STATIC_DIR = os.path.join(TEMPLATES_DIR, 'static')

app = Flask(__name__, static_folder=STATIC_DIR, template_folder=TEMPLATES_DIR)
CORS(app)

# Register insights routes
app.register_blueprint(insights_bp)


def db():
    """Return DB session."""
    s = SessionLocal()
    return s


# ----------------- FRONTEND ROUTES -----------------
@app.route('/')
def index():
    return render_template("login.html")

@app.route('/register', methods=['GET'])
def register_page():
    return render_template("register.html")

@app.route('/chat_page')
def chat_page():
    return render_template("chat.html")

@app.route('/insights')
def insights_page():
    return render_template("insights.html")

@app.route('/portfolio')
def portfolio_page():
    return render_template("portfolio.html")


# ----------------- AUTH -----------------
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json(force=True, silent=True) or {}
    print("LOGIN REQUEST BODY:", data)   # <-- ADD THIS LINE

    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if not phone or not password:
        return ("Missing phone or password", 400)

    session = db()
    user = session.get(User, phone)

    # ❗ IMPORTANT: check hashed password
    if not user or not check_password_hash(user.password, password):
        session.close()
        return ("Invalid credentials", 401)

    # Load finance summary
    fs = session.query(FinanceSummary).filter_by(user_phone=phone).first()
    session.close()

    finance = {}
    if fs:
        finance = {
            "bank_balance": fs.bank_balance,
            "mutual_funds": fs.mutual_funds,
            "stocks": fs.stocks,
            "loan": fs.loan,
            "credit_score": fs.credit_score,
        }

    return jsonify({
        "success": True,
        "user": {"phone": phone, "name": user.name},
        "finance": finance
    })


# ----------------- REGISTRATION -----------------
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json(force=True, silent=True) or {}

    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if not name or not phone or not password:
        return ("Missing fields", 400)

    session = db()
    if session.get(User, phone):
        session.close()
        return (jsonify({"success": False, "message": "Phone already registered"}), 409)

    hashed = generate_password_hash(password)
    user = User(phone=phone, name=name, password=hashed)

    session.add(user)
    session.add(FinanceSummary(user_phone=phone))
    session.commit()
    session.close()

    return jsonify({"success": True, "message": "Registered successfully"})


# ----------------- MCP -----------------
@app.route('/mcp/<phone>', methods=['GET'])
def get_mcp(phone):
    phone = phone.strip()
    session = db()

    fs = session.query(FinanceSummary).filter_by(user_phone=phone).first()
    session.close()

    if not fs:
        return jsonify({})

    return jsonify({
        "bank_balance": fs.bank_balance,
        "mutual_funds": fs.mutual_funds,
        "stocks": fs.stocks,
        "loan": fs.loan,
        "credit_score": fs.credit_score,
    })


# ----------------- UPDATE FINANCE -----------------
@app.route('/update_finance/<phone>', methods=['POST'])
def update_finance(phone):
    updates = request.get_json(force=True) or {}
    phone = phone.strip()

    session = db()
    fs = session.query(FinanceSummary).filter_by(user_phone=phone).first()

    if not fs:
        fs = FinanceSummary(user_phone=phone)
        session.add(fs)

    for k, v in updates.items():
        if hasattr(fs, k):
            setattr(fs, k, v)

    fs.updated_at = datetime.utcnow()
    session.commit()

    result = {
        "bank_balance": fs.bank_balance,
        "mutual_funds": fs.mutual_funds,
        "stocks": fs.stocks,
        "loan": fs.loan,
        "credit_score": fs.credit_score,
    }

    session.close()
    return jsonify({"success": True, "finance": result})


# ----------------- GET TRANSACTIONS -----------------
@app.route('/api/transactions')
def get_transactions():
    phone = (request.args.get("phone") or "").strip()
    limit = int(request.args.get("limit") or 100)
    offset = int(request.args.get("offset") or 0)

    if not phone:
        return ("phone required", 400)

    session = db()
    rows = (
        session.query(Transaction)
        .filter_by(user_phone=phone)
        .order_by(Transaction.ts.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    session.close()

    out = [{
        "id": r.id,
        "amount": r.amount,
        "currency": r.currency,
        "category": r.category,
        "merchant": r.merchant,
        "txn_type": r.txn_type,
        "description": r.description,
        "ts": r.ts.isoformat(),
    } for r in rows]

    return jsonify(out)


# ----------------- HEALTH CHECK -----------------
@app.route('/health')
def health():
    return jsonify({"status": "ok"})


# ----------------- RUN SERVER -----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
