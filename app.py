from datetime import date
from flask import Flask, jsonify, render_template, request
from data_utils import load_clean_data, filter_records, build_summary

app = Flask(__name__)


def get_records():
    return load_clean_data()


@app.get("/")
def dashboard():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/services")
def services():
    records, _ = get_records()
    return jsonify(sorted({row["service"] for row in records}))


@app.get("/api/usage")
def usage():
    records, quality = get_records()
    filtered = filter_records(
        records,
        service=request.args.get("service", "all"),
        start=request.args.get("start"),
        end=request.args.get("end"),
        search=request.args.get("search", ""),
    )
    return jsonify({"records": filtered, "quality": quality})


@app.get("/api/summary")
def summary():
    records, quality = get_records()
    filtered = filter_records(
        records,
        service=request.args.get("service", "all"),
        start=request.args.get("start"),
        end=request.args.get("end"),
        search=request.args.get("search", ""),
    )
    return jsonify({"summary": build_summary(filtered), "quality": quality})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
