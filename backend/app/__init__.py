import logging, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from flask import Flask, jsonify
from flask_cors import CORS
from app.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.ensure_ascii = False
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    logging.getLogger("werkzeug").setLevel(logging.WARNING)

    from app.api.loan import bp as loan_bp
    from app.api.score import bp as score_bp
    from app.api.asset import bp as asset_bp

    app.register_blueprint(loan_bp, url_prefix="/api")
    app.register_blueprint(score_bp, url_prefix="/api/score")
    app.register_blueprint(asset_bp, url_prefix="/api/assets")

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "service": "golgipay"})

    logger.info("Golgipay lending protocol initialized")
    return app
