"""Loading, cleaning and summarising the service usage dataset."""
import json
import os
import urllib.request
from collections import defaultdict
from pathlib import Path

DATA_URL = "https://hiring.id8devhub.com/datasets/service-usage.json"
DATA_FILE = Path(__file__).parent / "data" / "service-usage.json"


def ensure_dataset():
    """Download the assessment dataset once if it is not already present."""
    if DATA_FILE.exists():
        return
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(DATA_URL, headers={"User-Agent": "ServiceUsageDashboard/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        DATA_FILE.write_bytes(response.read())


def load_clean_data():
    ensure_dataset()
    with DATA_FILE.open("r", encoding="utf-8") as file:
        raw = json.load(file)

    cleaned = []
    seen = set()
    duplicate_count = 0
    invalid_cost_count = 0
    missing_latency_count = 0
    invalid_rows_count = 0

    for item in raw:
        try:
            row = dict(item)
            row["date"] = str(row["date"])
            row["service"] = str(row["service"]).strip().lower()
            row["region"] = str(row.get("region", "unknown")).strip()
            if not row["service"] or not row["date"]:
                invalid_rows_count += 1
                continue
            # Treat same service/date as one daily observation; keep the first row.
            key = (row["date"], row["service"])
            if key in seen:
                duplicate_count += 1
                continue
            seen.add(key)

            for field in ("requests", "errors"):
                row[field] = max(0, int(row.get(field) or 0))
            latency = row.get("p95_ms")
            if latency is None or float(latency) < 0:
                row["p95_ms"] = None
                missing_latency_count += 1
            else:
                row["p95_ms"] = float(latency)
            cost = row.get("cost_usd")
            if cost is None or float(cost) < 0:
                row["cost_usd"] = None
                invalid_cost_count += 1
            else:
                row["cost_usd"] = float(cost)
            cleaned.append(row)
        except (TypeError, ValueError, KeyError):
            invalid_rows_count += 1

    cleaned.sort(key=lambda row: (row["date"], row["service"]))
    quality = {
        "source_rows": len(raw),
        "clean_rows": len(cleaned),
        "duplicates_removed": duplicate_count,
        "invalid_costs_ignored": invalid_cost_count,
        "missing_latency_values": missing_latency_count,
        "invalid_rows_skipped": invalid_rows_count,
    }
    return cleaned, quality


def filter_records(records, service="all", start=None, end=None, search=""):
    service = (service or "all").strip().lower()
    search = (search or "").strip().lower()
    result = []
    for row in records:
        if service != "all" and row["service"] != service:
            continue
        if start and row["date"] < start:
            continue
        if end and row["date"] > end:
            continue
        if search and search not in row["service"].lower() and search not in row["region"].lower():
            continue
        result.append(row)
    return result


def build_summary(records):
    total_requests = sum(row["requests"] for row in records)
    total_errors = sum(row["errors"] for row in records)
    costs = [row["cost_usd"] for row in records if row["cost_usd"] is not None]
    latencies = [row["p95_ms"] for row in records if row["p95_ms"] is not None]
    by_service = defaultdict(lambda: {"requests": 0, "errors": 0, "cost": 0.0, "cost_rows": 0})
    for row in records:
        item = by_service[row["service"]]
        item["requests"] += row["requests"]
        item["errors"] += row["errors"]
        if row["cost_usd"] is not None:
            item["cost"] += row["cost_usd"]
            item["cost_rows"] += 1
    top_service = max(by_service, key=lambda name: by_service[name]["requests"]) if by_service else None
    return {
        "total_requests": total_requests,
        "total_errors": total_errors,
        "error_rate_pct": round((total_errors / total_requests) * 100, 2) if total_requests else 0,
        "total_cost_usd": round(sum(costs), 2),
        "average_p95_ms": round(sum(latencies) / len(latencies), 1) if latencies else None,
        "service_count": len(by_service),
        "top_service": top_service,
        "services": [
            {"service": name, "requests": values["requests"], "errors": values["errors"],
             "cost_usd": round(values["cost"], 2)}
            for name, values in sorted(by_service.items(), key=lambda pair: pair[1]["requests"], reverse=True)
        ],
    }
