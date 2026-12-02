"""
CV Information Extractor — Flask backend
Bridges the frontend with a local Ollama model.
"""

import json
import os
import re

import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "llama3.2")
FRONTEND_DIR    = os.path.join(os.path.dirname(__file__), "..", "frontend")
PROMPTS_DIR     = os.path.join(os.path.dirname(__file__), "..", "prompts")
CONTOH_DIR      = os.path.join(os.path.dirname(__file__), "..", "contoh")

app = Flask(__name__, static_folder=FRONTEND_DIR)
CORS(app)

# ---------------------------------------------------------------------------
# Helper: load extraction prompt template
# ---------------------------------------------------------------------------
def _load_prompt_template() -> str:
    path = os.path.join(PROMPTS_DIR, "extraction_prompt.txt")
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


# ---------------------------------------------------------------------------
# Helper: call Ollama /api/generate
# ---------------------------------------------------------------------------
def _call_ollama(cv_text: str) -> dict:
    template = _load_prompt_template()
    prompt   = template.replace("{{CV_TEXT}}", cv_text.strip())

    payload = {
        "model":  OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.0},
    }

    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=120,
        )
        resp.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            f"Tidak dapat terhubung ke Ollama di {OLLAMA_BASE_URL}. "
            "Pastikan Ollama sudah berjalan (`ollama serve`)."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError("Permintaan ke Ollama melebihi batas waktu (120 s).")
    except requests.exceptions.HTTPError as exc:
        raise RuntimeError(f"Ollama mengembalikan error: {exc.response.status_code} — {exc.response.text}")

    raw_text = resp.json().get("response", "")
    return _parse_response(raw_text)


# ---------------------------------------------------------------------------
# Helper: extract JSON block from model response
# ---------------------------------------------------------------------------
def _parse_response(raw: str) -> dict:
    # Try to find a JSON object in the response
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            return _normalise(data)
        except json.JSONDecodeError:
            pass

    # Fallback: return raw text under a special key
    return {
        "nama":          None,
        "pendidikan":    [],
        "pengalaman":    [],
        "keahlian":      [],
        "sertifikasi":   [],
        "_raw":          raw,
        "_parse_error":  True,
    }


def _normalise(data: dict) -> dict:
    """Ensure all five required keys exist and have the right types."""
    defaults = {
        "nama":        None,
        "pendidikan":  [],
        "pengalaman":  [],
        "keahlian":    [],
        "sertifikasi": [],
    }
    for key, default in defaults.items():
        if key not in data:
            data[key] = default
        elif isinstance(default, list) and isinstance(data[key], str):
            data[key] = [data[key]] if data[key] else []
    return data


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    return send_from_directory(FRONTEND_DIR, filename)


@app.route("/api/extract", methods=["POST"])
def extract():
    body     = request.get_json(silent=True) or {}
    cv_text  = (body.get("cv_text") or "").strip()

    if not cv_text:
        return jsonify({"error": "cv_text tidak boleh kosong."}), 400

    try:
        result = _call_ollama(cv_text)
        return jsonify(result)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502


@app.route("/api/dummy-cvs", methods=["GET"])
def list_dummy_cvs():
    """Return a list of available dummy CV file names."""
    try:
        files = sorted(f for f in os.listdir(CONTOH_DIR) if f.endswith(".txt"))
        return jsonify(files)
    except FileNotFoundError:
        return jsonify([])


@app.route("/api/dummy-cvs/<filename>", methods=["GET"])
def get_dummy_cv(filename):
    """Return the content of a single dummy CV file."""
    # Security: reject path traversal attempts
    if "/" in filename or "\\" in filename or ".." in filename:
        return jsonify({"error": "Nama file tidak valid."}), 400
    filepath = os.path.join(CONTOH_DIR, filename)
    if not os.path.isfile(filepath):
        return jsonify({"error": "File tidak ditemukan."}), 404
    with open(filepath, "r", encoding="utf-8") as fh:
        return jsonify({"filename": filename, "content": fh.read()})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
