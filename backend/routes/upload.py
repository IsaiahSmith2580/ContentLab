from flask import Blueprint, request, jsonify
from utils.file_reader import read_pdf, read_docx
from services.detector import detect_text

upload_bp = Blueprint("upload", __name__)

@upload_bp.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    filename = file.filename.lower()

    if filename.endswith(".pdf"):
        text = read_pdf(file)
    elif filename.endswith(".docx"):
        text = read_docx(file)
    else:
        return jsonify({"error": "Unsupported file type. Please upload a PDF or DOCX file."}), 400

    if len(text.strip()) < 20:
        return jsonify({"error": "File content too short — need at least 20 characters of text."}), 400

    try:
        result = detect_text(text)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500