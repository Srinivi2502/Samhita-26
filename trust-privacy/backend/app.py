from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app)
    JWTManager(app)
    
    from models.models import db
    db.init_app(app)

    from api.auth_routes import auth_bp
    from api.patient_routes import patient_bp
    from api.analytics_routes import analytics_bp
    from api.audit_routes import audit_bp
    from api.anomaly_routes import anomaly_bp

    app.register_blueprint(auth_bp,      url_prefix="/api/auth")
    app.register_blueprint(patient_bp,   url_prefix="/api/patients")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")
    app.register_blueprint(audit_bp,     url_prefix="/api/audit")
    app.register_blueprint(anomaly_bp,   url_prefix="/api/anomaly")

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok", "system": "Healthcare Privacy Analytics v1.0"})

    return app

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        from models.models import db
        db.create_all()
        print("Database tables ready!")
    app.run(debug=True, host="0.0.0.0", port=5000) 
