# backend/insights.py
from flask import Blueprint, request, jsonify
from sqlalchemy import func, case, desc
from datetime import datetime, timedelta
from .database import SessionLocal
from .models import Transaction, FinanceSummary

insights_bp = Blueprint("insights", __name__, url_prefix="/api/insights")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- MONTHLY SPENDING ----------------
@insights_bp.route("/monthly_spending", methods=["GET"])
def monthly_spending():
    phone = (request.args.get("phone") or "").strip()
    if not phone:
        return ("phone query param required", 400)

    db = next(get_db())

    month_fmt = func.date_format(Transaction.ts, "%Y-%m")

    q = (
        db.query(
            month_fmt.label("month"),
            func.sum(
                case(
                    (Transaction.txn_type == "debit", Transaction.amount),
                    else_=0
                )
            ).label("spent")
        )
        .filter(Transaction.user_phone == phone)
        .filter(Transaction.ts >= datetime.utcnow() - timedelta(days=180))
        .group_by("month")
        .order_by("month")
    )

    rows = q.all()
    db.close()

    # Build last 6 months in order
    now = datetime.utcnow().replace(day=1)
    months = [(now - timedelta(days=30 * i)).strftime("%Y-%m") for i in range(5, -1, -1)]

    rows_map = {r.month: float(r.spent or 0) for r in rows}
    amounts = [rows_map.get(m, 0.0) for m in months]

    return jsonify({"months": months, "amounts": amounts})


# ---------------- CATEGORY SPENDING ----------------
@insights_bp.route("/category_spending", methods=["GET"])
def category_spending():
    phone = (request.args.get("phone") or "").strip()
    days = int(request.args.get("days") or 180)

    if not phone:
        return ("phone query param required", 400)

    db = next(get_db())

    q = (
        db.query(
            Transaction.category.label("category"),
            func.sum(
                case(
                    (Transaction.txn_type == "debit", Transaction.amount),
                    else_=0
                )
            ).label("spent")
        )
        .filter(Transaction.user_phone == phone)
        .filter(Transaction.ts >= datetime.utcnow() - timedelta(days=days))
        .group_by(Transaction.category)
        .order_by(desc("spent"))
        .limit(20)
    )

    rows = q.all()
    db.close()

    categories = [r.category or "Unknown" for r in rows]
    amounts = [float(r.spent or 0) for r in rows]

    return jsonify({"categories": categories, "amounts": amounts})


# ---------------- INCOME vs EXPENSES ----------------
@insights_bp.route("/income_vs_expenses", methods=["GET"])
def income_vs_expenses():
    phone = (request.args.get("phone") or "").strip()
    if not phone:
        return ("phone query param required", 400)

    db = next(get_db())
    month_fmt = func.date_format(Transaction.ts, "%Y-%m")

    q = (
        db.query(
            month_fmt.label("month"),
            func.sum(
                case(
                    (Transaction.txn_type == "credit", Transaction.amount),
                    else_=0
                )
            ).label("income"),
            func.sum(
                case(
                    (Transaction.txn_type == "debit", Transaction.amount),
                    else_=0
                )
            ).label("expenses")
        )
        .filter(Transaction.user_phone == phone)
        .filter(Transaction.ts >= datetime.utcnow() - timedelta(days=180))
        .group_by("month")
        .order_by("month")
    )

    rows = q.all()
    db.close()

    now = datetime.utcnow().replace(day=1)
    months = [(now - timedelta(days=30 * i)).strftime("%Y-%m") for i in range(5, -1, -1)]

    income_map = {r.month: float(r.income or 0) for r in rows}
    expenses_map = {r.month: float(r.expenses or 0) for r in rows}

    incomes = [income_map.get(m, 0.0) for m in months]
    expenses = [expenses_map.get(m, 0.0) for m in months]

    return jsonify({"months": months, "income": incomes, "expenses": expenses})


# ---------------- TOP MERCHANTS ----------------
@insights_bp.route("/top_merchants", methods=["GET"])
def top_merchants():
    phone = (request.args.get("phone") or "").strip()
    days = int(request.args.get("days") or 180)
    limit = int(request.args.get("limit") or 10)

    if not phone:
        return ("phone query param required", 400)

    db = next(get_db())

    q = (
        db.query(
            Transaction.merchant.label("merchant"),
            func.sum(
                case(
                    (Transaction.txn_type == "debit", Transaction.amount),
                    else_=0
                )
            ).label("spent")
        )
        .filter(Transaction.user_phone == phone)
        .filter(Transaction.ts >= datetime.utcnow() - timedelta(days=days))
        .group_by(Transaction.merchant)
        .order_by(desc("spent"))
        .limit(limit)
    )

    rows = q.all()
    db.close()

    merchants = [r.merchant or "Unknown" for r in rows]
    amounts = [float(r.spent or 0) for r in rows]

    return jsonify({"merchants": merchants, "amounts": amounts})


# ---------------- NET WORTH TREND ----------------
@insights_bp.route("/net_worth_trend", methods=["GET"])
def net_worth_trend():
    phone = (request.args.get("phone") or "").strip()
    if not phone:
        return ("phone query param required", 400)

    db = next(get_db())
    fs = db.query(FinanceSummary).filter_by(user_phone=phone).first()
    db.close()

    now = datetime.utcnow().replace(day=1)
    months = [(now - timedelta(days=30 * i)).strftime("%Y-%m") for i in range(5, -1, -1)]

    if fs:
        current_net = (
            (fs.bank_balance or 0)
            + (fs.mutual_funds or 0)
            + (fs.stocks or 0)
            - (fs.loan or 0)
        )
    else:
        current_net = 0.0

    net = [float(current_net) for _ in months]

    return jsonify({"months": months, "net_worth": net})
