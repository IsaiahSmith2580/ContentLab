import os
from flask import Flask, jsonify
from flask_cors import CORS
from routes.analyze import analyze_bp
from routes.upload import upload_bp

app = Flask(__name__)

# Allow requests from the Vercel frontend (set FRONTEND_URL in Render env vars)
# Falls back to allowing all origins for local development
frontend_url = os.environ.get("FRONTEND_URL", "*")
CORS(app, origins=[frontend_url] if frontend_url != "*" else "*")

@app.route("/")
def home():
    return jsonify({
        "status": "success",
        "message": "Backend is running correctly"
    })

# Register API blueprints
app.register_blueprint(analyze_bp)
app.register_blueprint(upload_bp)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
