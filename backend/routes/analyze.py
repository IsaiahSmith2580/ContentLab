from flask import Blueprint, request, jsonify
from services.detector import detect_text

analyze_bp = Blueprint("analyze", __name__)

@analyze_bp.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    text = data.get("text", "")

    if not text or len(text.strip()) < 20:
        return jsonify({"error": "Text too short — please enter at least 20 characters."}), 400

    try:
        result = detect_text(text)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500