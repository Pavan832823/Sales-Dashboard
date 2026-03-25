"""
models/forecasting.py
Trains a Random-Forest–based monthly revenue forecasting model,
evaluates it, serialises it with pickle, and exposes a predict() helper.
"""

import os
import sys
import pickle
import numpy  as np
import pandas as pd
from sklearn.ensemble           import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model       import LinearRegression
from sklearn.model_selection    import train_test_split, cross_val_score
from sklearn.preprocessing      import LabelEncoder
from sklearn.metrics            import mean_absolute_error, mean_squared_error, r2_score

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

MODEL_PATH = os.path.join(os.path.dirname(__file__), "sales_forecast_model.pkl")
META_PATH  = os.path.join(os.path.dirname(__file__), "forecast_meta.pkl")


# ── Feature engineering ───────────────────────────────────────────────────────

def _build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create monthly aggregate features for supervised learning."""
    df = df.copy()
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["year"]  = df["order_date"].dt.year
    df["month"] = df["order_date"].dt.month
    df["quarter"] = df["order_date"].dt.quarter

    monthly = (
        df.groupby(["year", "month"])
        .agg(
            revenue      =("revenue",      "sum"),
            orders       =("order_id",     "count"),
            avg_price    =("unit_price",   "mean"),
            total_qty    =("quantity",     "sum"),
            won_deals    =("deal_status",  lambda x: (x == "Won").sum()),
        )
        .reset_index()
    )

    monthly["win_rate"]     = monthly["won_deals"] / monthly["orders"]
    monthly["month_idx"]    = (monthly["year"] - monthly["year"].min()) * 12 + monthly["month"]
    monthly["sin_month"]    = np.sin(2 * np.pi * monthly["month"] / 12)
    monthly["cos_month"]    = np.cos(2 * np.pi * monthly["month"] / 12)
    monthly["quarter"]      = ((monthly["month"] - 1) // 3) + 1
    monthly["is_q4"]        = (monthly["quarter"] == 4).astype(int)

    # Lag features
    monthly = monthly.sort_values("month_idx").reset_index(drop=True)
    for lag in [1, 2, 3]:
        monthly[f"revenue_lag{lag}"] = monthly["revenue"].shift(lag)

    monthly["revenue_rolling3"] = monthly["revenue"].shift(1).rolling(3).mean()

    monthly = monthly.dropna().reset_index(drop=True)
    return monthly


FEATURE_COLS = [
    "month_idx", "month", "quarter", "is_q4",
    "sin_month", "cos_month",
    "orders", "avg_price", "total_qty", "win_rate",
    "revenue_lag1", "revenue_lag2", "revenue_lag3",
    "revenue_rolling3",
]


# ── Train ─────────────────────────────────────────────────────────────────────

def train(df: pd.DataFrame) -> dict:
    monthly = _build_features(df)

    X = monthly[FEATURE_COLS]
    y = monthly["revenue"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, shuffle=False
    )

    models = {
        "RandomForest":       RandomForestRegressor(n_estimators=200, max_depth=8, random_state=42),
        "GradientBoosting":   GradientBoostingRegressor(n_estimators=150, max_depth=4, random_state=42),
        "LinearRegression":   LinearRegression(),
    }

    results = {}
    best_model, best_r2 = None, -np.inf

    for name, mdl in models.items():
        mdl.fit(X_train, y_train)
        preds = mdl.predict(X_test)
        mae   = mean_absolute_error(y_test, preds)
        rmse  = np.sqrt(mean_squared_error(y_test, preds))
        r2    = r2_score(y_test, preds)
        cv    = cross_val_score(mdl, X, y, cv=5, scoring="r2").mean()
        results[name] = {"mae": round(mae, 2), "rmse": round(rmse, 2), "r2": round(r2, 4), "cv_r2": round(cv, 4)}
        print(f"  {name:22s}  MAE={mae:,.0f}  RMSE={rmse:,.0f}  R²={r2:.4f}  CV-R²={cv:.4f}")
        if r2 > best_r2:
            best_r2    = r2
            best_model = mdl

    # Persist best model + metadata
    meta = {
        "feature_cols":    FEATURE_COLS,
        "monthly_history": monthly[["year", "month", "month_idx", "revenue"]].to_dict("records"),
        "eval_results":    results,
        "best_model_name": [k for k, m in models.items() if m is best_model][0],
    }

    with open(MODEL_PATH, "wb") as f: pickle.dump(best_model, f)
    with open(META_PATH,  "wb") as f: pickle.dump(meta, f)

    print(f"\n✅  Best model saved → {MODEL_PATH}")
    return {"model": best_model, "meta": meta, "eval": results}


# ── Predict ───────────────────────────────────────────────────────────────────

def predict_next_n_months(n: int = 6) -> list[dict]:
    """Load saved model and forecast the next n months."""
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError("Model not trained yet. Run training first.")

    with open(MODEL_PATH, "rb") as f: model = pickle.load(f)
    with open(META_PATH,  "rb") as f: meta  = pickle.load(f)

    history   = pd.DataFrame(meta["monthly_history"])
    last_idx  = int(history["month_idx"].max())
    last_year = int(history.loc[history["month_idx"] == last_idx, "year"].iloc[0])
    last_month= int(history.loc[history["month_idx"] == last_idx, "month"].iloc[0])

    # Rolling revenue window
    rev_window = history.sort_values("month_idx")["revenue"].tolist()

    forecasts = []
    cur_year, cur_month = last_year, last_month

    for _ in range(n):
        cur_month += 1
        if cur_month > 12:
            cur_month = 1
            cur_year += 1
        last_idx += 1

        quarter = ((cur_month - 1) // 3) + 1
        row = {
            "month_idx":       last_idx,
            "month":           cur_month,
            "quarter":         quarter,
            "is_q4":           int(quarter == 4),
            "sin_month":       np.sin(2 * np.pi * cur_month / 12),
            "cos_month":       np.cos(2 * np.pi * cur_month / 12),
            "orders":          int(np.mean([r for r in rev_window[-3:]]  ) // 1592),  # approx
            "avg_price":       350.0,
            "total_qty":       int(np.mean([r for r in rev_window[-3:]]) // 500),
            "win_rate":        0.68,
            "revenue_lag1":    rev_window[-1],
            "revenue_lag2":    rev_window[-2],
            "revenue_lag3":    rev_window[-3],
            "revenue_rolling3": np.mean(rev_window[-3:]),
        }
        X_pred = pd.DataFrame([row])[meta["feature_cols"]]
        pred   = float(model.predict(X_pred)[0])
        rev_window.append(pred)

        forecasts.append({
            "year":     cur_year,
            "month":    cur_month,
            "label":    f"{cur_year}-{cur_month:02d}",
            "forecast": round(pred, 2),
        })

    return forecasts


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from database.db_setup import init_db, query_df
    init_db()
    df = query_df("SELECT * FROM sales_data")

    print("Training models …")
    result = train(df)

    print("\nNext 6-month forecast:")
    for row in predict_next_n_months(6):
        print(f"  {row['label']}  →  ${row['forecast']:,.2f}")
