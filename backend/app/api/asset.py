from flask import Blueprint, jsonify, request
from app.services.registry import valuation, risk_agent

bp = Blueprint("asset", __name__)


@bp.get("/")
def list_assets():
    return jsonify({"assets": valuation.list_assets()})


@bp.post("/assess")
def assess():
    body = request.get_json(silent=True) or {}
    asset = body.get("asset", "").upper()
    if not asset:
        return jsonify({"error": "asset required"}), 400
    try:
        return jsonify(risk_agent.assess(asset).to_dict())
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500
