"""
CV Information Extractor — Flask backend
Menggunakan Groq API sebagai LLM provider (tidak perlu install lokal).
"""

import json
import os
import re

from dotenv import load_dotenv
from groq import Groq
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
load_dotenv()  # membaca .env jika ada

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
PROMPTS_DIR  = os.path.join(os.path.dirname(__file__), "..", "prompts")
CONTOH_DIR   = os.path.join(os.path.dirname(__file__), "..", "contoh")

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
# Helper: call Groq API
# ---------------------------------------------------------------------------
def _call_groq(cv_text: str) -> dict:
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY belum diset. "
            "Tambahkan ke file .env atau variabel lingkungan."
        )

    template = _load_prompt_template()
    prompt   = template.replace("{{CV_TEXT}}", cv_text.strip())

    try:
        client = Groq(api_key=GROQ_API_KEY)
        chat   = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=1024,
        )
        raw_text = chat.choices[0].message.content or ""
    except Exception as exc:
        err = str(exc)
        if "api_key" in err.lower() or "authentication" in err.lower() or "401" in err:
            raise RuntimeError(
                "API key Groq tidak valid. Periksa kembali nilai GROQ_API_KEY."
            )
        raise RuntimeError(f"Groq API error: {err}")

    return _parse_response(raw_text)


# ---------------------------------------------------------------------------
# Helper: extract JSON block from model response
# ---------------------------------------------------------------------------
def _parse_response(raw: str) -> dict:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            return _normalise(data)
        except json.JSONDecodeError:
            pass

    return {
        "nama":         None,
        "pendidikan":   [],
        "pengalaman":   [],
        "keahlian":     [],
        "sertifikasi":  [],
        "_raw":         raw,
        "_parse_error": True,
    }


def _normalise(data: dict) -> dict:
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
    body    = request.get_json(silent=True) or {}
    cv_text = (body.get("cv_text") or "").strip()

    if not cv_text:
        return jsonify({"error": "cv_text tidak boleh kosong."}), 400

    try:
        result = _call_groq(cv_text)
        return jsonify(result)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502


@app.route("/api/dummy-cvs", methods=["GET"])
def list_dummy_cvs():
    try:
        files = sorted(f for f in os.listdir(CONTOH_DIR) if f.endswith(".txt"))
        return jsonify(files)
    except FileNotFoundError:
        return jsonify([])


@app.route("/api/dummy-cvs/<filename>", methods=["GET"])
def get_dummy_cv(filename):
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
