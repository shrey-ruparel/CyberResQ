from flask import Flask, request, jsonify
from flask_cors import CORS
from checker import full_url_check
import re

app = Flask(__name__)
CORS(app)


def is_valid_url(url: str) -> bool:
    pattern = re.compile(
        r'^(https?://)?'
        r'([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)*'
        r'[a-zA-Z]{2,}'
        r'(:\d{1,5})?'
        r'(/[^\s]*)?$'
    )
    return bool(pattern.match(url.strip()))


@app.route("/check", methods=["POST"])
def check_url():
    data = request.get_json()

    if not data or "url" not in data:
        return jsonify({"error": "Missing 'url' field in request body"}), 400

    url = data["url"].strip()

    if not url:
        return jsonify({"error": "URL cannot be empty"}), 400

    if not is_valid_url(url):
        return jsonify({"error": "Invalid URL format"}), 400

    if len(url) > 2000:
        return jsonify({"error": "URL too long (max 2000 characters)"}), 400

    try:
        result = full_url_check(url)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Check failed: {str(e)}"}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "URL Checker API running"})


if __name__ == "__main__":
    print("🔐 URL Checker API starting on http://localhost:5000")
    print("📌 POST /check  — Check a URL")
    print("📌 GET  /health — Health check")
    app.run(debug=True, port=5000)
