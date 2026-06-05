from flask import Blueprint, jsonify
from app.services.registry import credit

bp = Blueprint("score", __name__)


@bp.get("/<wallet>")
def get_score(wallet: str):
    return jsonify(credit.get(wallet).to_dict())
