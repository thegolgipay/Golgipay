from flask import Blueprint, jsonify, request
from app.services.registry import loans
from app.utils.logger import get_logger

bp = Blueprint("loan", __name__)
logger = get_logger(__name__)


@bp.post("/loan/quote")
def quote():
    body = request.get_json(silent=True) or {}
    for f in ["wallet", "asset", "collateral_amount"]:
        if not body.get(f):
            return jsonify({"error": f"Missing: {f}"}), 400
    try:
        q = loans.quote(body["wallet"], body["asset"], float(body["collateral_amount"]))
        return jsonify(q.to_dict())
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Quote error: {e}")
        return jsonify({"error": str(e)}), 500


@bp.post("/loan/open")
def open_loan():
    body = request.get_json(silent=True) or {}
    for f in ["wallet", "asset", "collateral_amount"]:
        if not body.get(f):
            return jsonify({"error": f"Missing: {f}"}), 400
    try:
        loan = loans.open(body["wallet"], body["asset"], float(body["collateral_amount"]))
        return jsonify(loans.get_with_health(loan.id)), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Open error: {e}")
        return jsonify({"error": str(e)}), 500


@bp.post("/loan/<loan_id>/repay")
def repay(loan_id: str):
    body = request.get_json(silent=True) or {}
    amount = body.get("amount")
    try:
        loan = loans.repay(loan_id, amount=float(amount) if amount is not None else None)
        return jsonify(loan.to_dict())
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/loan/<loan_id>/check")
def check(loan_id: str):
    return jsonify(loans.check_liquidation(loan_id))


@bp.get("/loan/<loan_id>")
def get_loan(loan_id: str):
    d = loans.get_with_health(loan_id)
    if not d:
        return jsonify({"error": "Loan not found"}), 404
    return jsonify(d)


@bp.get("/loans")
def list_loans():
    wallet = request.args.get("wallet")
    if not wallet:
        return jsonify({"error": "wallet required"}), 400
    items = loans.list_for_wallet(wallet)
    return jsonify({"loans": [loans.get_with_health(l.id) for l in items], "total": len(items)})
