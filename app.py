"""
app.py  –  Sales Performance Dashboard  –  Flask Backend
"""

import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, render_template, jsonify, request
import pandas as pd
import numpy as np

from database.db_setup import (
    init_db, get_kpis, get_monthly_trend, get_revenue_by_region,
    get_revenue_by_category, get_salesperson_performance,
    get_top_products, get_filter_options, get_raw_sample, query_df,
)

app = Flask(__name__)

# ── Ensure DB exists on startup ───────────────────────────────────────────────
init_db()

# Lazy-load forecast model
_forecast_cache = None

def _get_forecast():
    global _forecast_cache
    if _forecast_cache is None:
        try:
            from models.forecasting import predict_next_n_months, train
            model_path = os.path.join("models", "sales_forecast_model.pkl")
            if not os.path.exists(model_path):
                df = query_df("SELECT * FROM sales_data")
                train(df)
            _forecast_cache = predict_next_n_months(6)
        except Exception as e:
            print(f"Forecast error: {e}")
            _forecast_cache = []
    return _forecast_cache


# ── Helpers ───────────────────────────────────────────────────────────────────

def _filters_from_request() -> dict:
    return {
        "region":      request.args.get("region")      or None,
        "category":    request.args.get("category")    or None,
        "salesperson": request.args.get("salesperson") or None,
        "year":        request.args.get("year")        or None,
    }


def _df_to_json(df: pd.DataFrame) -> list:
    return json.loads(df.to_json(orient="records"))


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    filters = _filters_from_request()
    options = get_filter_options()
    kpis    = get_kpis(filters)
    return render_template("dashboard.html",
                           kpis=kpis,
                           filters=filters,
                           options=options)


# ── API ───────────────────────────────────────────────────────────────────────

@app.route("/api/sales")
def api_sales():
    """Full sales dataset sample (last 200 rows)."""
    df = get_raw_sample(200)
    return jsonify({"data": _df_to_json(df), "total": len(df)})


@app.route("/api/kpis")
def api_kpis():
    filters = _filters_from_request()
    return jsonify(get_kpis(filters))


@app.route("/api/monthly_trend")
def api_monthly_trend():
    filters = _filters_from_request()
    df = get_monthly_trend(filters)
    return jsonify(_df_to_json(df))


@app.route("/api/revenue_by_region")
def api_revenue_by_region():
    filters = _filters_from_request()
    df = get_revenue_by_region(filters)
    return jsonify(_df_to_json(df))


@app.route("/api/revenue_by_category")
def api_revenue_by_category():
    filters = _filters_from_request()
    df = get_revenue_by_category(filters)
    return jsonify(_df_to_json(df))


@app.route("/api/salesperson_performance")
def api_salesperson_performance():
    filters = _filters_from_request()
    df = get_salesperson_performance(filters)
    return jsonify(_df_to_json(df))


@app.route("/api/top_products")
def api_top_products():
    filters = _filters_from_request()
    df = get_top_products(filters, n=10)
    return jsonify(_df_to_json(df))


@app.route("/api/filter_options")
def api_filter_options():
    return jsonify(get_filter_options())


@app.route("/api/forecast")
def api_forecast():
    """Return 6-month revenue forecast."""
    forecasts = _get_forecast()

    # Also return historical monthly for the chart
    df_hist = get_monthly_trend()
    history = [
        {"label": r["month"], "revenue": r["revenue"]}
        for r in _df_to_json(df_hist)
    ]
    return jsonify({"history": history, "forecast": forecasts})


@app.route("/api/growth_analysis")
def api_growth_analysis():
    """Year-over-year monthly growth rates."""
    df = get_monthly_trend()
    df["prev_revenue"] = df["revenue"].shift(12)
    df["growth_rate"]  = ((df["revenue"] - df["prev_revenue"]) / df["prev_revenue"] * 100).round(2)
    df = df.dropna()
    return jsonify(_df_to_json(df))


@app.route("/api/deal_funnel")
def api_deal_funnel():
    filters = _filters_from_request()
    kpis = get_kpis(filters)
    total = kpis["total_orders"]
    won   = kpis["won_deals"]
    lost  = total - won
    return jsonify({
        "stages": [
            {"stage": "Total Leads",     "count": total},
            {"stage": "Active Deals",    "count": int(total * 0.75)},
            {"stage": "Proposals Sent",  "count": int(total * 0.55)},
            {"stage": "Negotiations",    "count": int(total * 0.40)},
            {"stage": "Closed Won",      "count": won},
        ]
    })


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🚀  Sales Dashboard running →  http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)
