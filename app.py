"""
app.py
Runs the Flask web server.
It shows the web page and gives JavaScript two API endpoints.
All maths is done in algorithms.py - this file only passes data in and out.
"""

import os
from flask import Flask, render_template, request, jsonify
import algorithms

app = Flask(__name__)


@app.route("/")
def home():
    """Show the page (templates/index.html)."""
    return render_template("index.html")


@app.route("/api/check", methods=["POST"])
def api_check():
    """Receive {number}, detect the best system for it and return the result."""
    number = algorithms.clean_number(request.get_json().get("number", ""))
    if number is None:
        return jsonify({"error": "Please enter digits only."}), 400
    if len(number) < 2:
        return jsonify({"error": "Please enter at least 2 digits."}), 400

    return jsonify(algorithms.check_number(number))


@app.route("/api/experiment", methods=["POST"])
def api_experiment():
    """Receive {original, modified} and report which systems catch the error."""
    data = request.get_json()
    original = algorithms.clean_number(data.get("original", ""))
    modified = algorithms.clean_number(data.get("modified", ""))

    if original is None or modified is None:
        return jsonify({"error": "Please enter digits only in both boxes."}), 400
    if len(original) != len(modified):
        return jsonify({"error": "Original and modified numbers must have the same number of digits."}), 400

    result = algorithms.run_experiment(original, modified)
    if not any(r["used"] for r in result["results"]):
        return jsonify({"error": "The original number is not valid in any system. Start from a valid number."}), 400

    result["original"] = original
    result["modified"] = modified
    return jsonify(result)


if __name__ == "__main__":
    # On your computer: python app.py, then open http://127.0.0.1:5050
    # When deployed, the hosting site sets PORT and runs: gunicorn app:app
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5050)))
