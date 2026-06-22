import os
from flask import Flask, jsonify
from flask_cors import CORS
from routes.analyze import analyze_bp
from routes.upload import upload_bp

app = Flask(__name__)

# Allow requests from the Vercel frontend and local dev
# FRONTEND_URL is set in Render env vars (e.g. https://contentlab-orpin.vercel.app)
frontend_url = os.environ.get("FRONTEND_URL", "")
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if frontend_url:
    allowed_origins.append(frontend_url)
    # Also allow Vercel preview URLs from the same project
    allowed_origins.append("https://*.vercel.app")

CORS(app, origins=allowed_origins, supports_credentials=True,
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "OPTIONS"])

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
