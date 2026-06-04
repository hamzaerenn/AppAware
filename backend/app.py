import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv

from routes.auth_routes import auth_bp
from routes.roles import roles_bp
from routes.departments import departments_bp
from routes.users import users_bp
from routes.question_sets import qs_bp, questions_bp
from routes.assessments import assessments_bp
from routes.risk_indicators import risk_bp
from routes.maturity import maturity_bp
from routes.training import training_bp
from routes.reports import reports_bp
from routes.audit_routes import audit_bp

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("appware")

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=False)

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per minute"],
)
limiter.limit("10 per minute")(auth_bp)

app.register_blueprint(auth_bp)
app.register_blueprint(roles_bp)
app.register_blueprint(departments_bp)
app.register_blueprint(users_bp)
app.register_blueprint(qs_bp)
app.register_blueprint(questions_bp)
app.register_blueprint(assessments_bp)
app.register_blueprint(risk_bp)
app.register_blueprint(maturity_bp)
app.register_blueprint(training_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(audit_bp)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "AppAware Backend"})


@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "Endpoint bulunamadı"}), 404


@app.errorhandler(500)
def server_error(e):
    logger.exception("Sunucu hatası: %s", e)
    return jsonify({"error": "Sunucu hatası"}), 500


@app.errorhandler(Exception)
def unhandled_exception(e):
    """Herhangi bir yakalanmamış istisnayı CORS başlıklarıyla döndür."""
    logger.exception("Yakalanmamış istisna: %s", e)
    return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", "5001"))
    app.run(host="0.0.0.0", port=port, debug=True)
