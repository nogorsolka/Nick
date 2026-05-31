"""
EDI Decoder Web Application
Supports X12 (ANSI ASC X12) and EDIFACT formats.
"""
import json
import os
from flask import Flask, request, jsonify, render_template, send_from_directory
from edi_parser import parse_edi, interchange_to_dict

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/decode", methods=["POST"])
def decode():
    try:
        if "file" in request.files and request.files["file"].filename:
            f = request.files["file"]
            content = f.read().decode("utf-8", errors="replace")
        elif request.is_json:
            data = request.get_json()
            content = data.get("content", "")
        else:
            content = request.form.get("content", "")

        if not content.strip():
            return jsonify({"error": "No EDI content provided"}), 400

        interchange = parse_edi(content)
        result = interchange_to_dict(interchange)
        return jsonify({"ok": True, "data": result})

    except Exception as exc:
        return jsonify({"error": str(exc)}), 422


@app.route("/samples/<path:filename>")
def sample_file(filename):
    samples_dir = os.path.join(app.root_path, "samples")
    return send_from_directory(samples_dir, filename, mimetype="text/plain")


@app.route("/samples")
def list_samples():
    samples_dir = os.path.join(app.root_path, "samples")
    files = [
        f for f in os.listdir(samples_dir) if os.path.isfile(os.path.join(samples_dir, f))
    ]
    return jsonify(files)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)
