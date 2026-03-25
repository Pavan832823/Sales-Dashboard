# ◈ SalesPulse — Sales Performance Dashboard

A production-ready, full-stack business intelligence dashboard that monitors,
analyzes, and visualizes sales data in real time.

---

## Tech Stack

| Layer       | Technology                               |
|-------------|------------------------------------------|
| Backend     | Python · Flask                           |
| Database    | SQLite (sales_database.db)               |
| Data        | Pandas · NumPy                           |
| ML Forecast | scikit-learn (Gradient Boosting)         |
| Charts      | Plotly (interactive) · Seaborn/Matplotlib|
| Frontend    | HTML5 · CSS3 · Vanilla JS               |
| EDA         | Jupyter Notebook                         |

---

## Project Structure

```
sales-dashboard/
├── app.py                   ← Flask application (routes + API)
├── dataset_generator.py     ← Synthetic 8,000-row dataset generator
├── requirements.txt
├── README.md
│
├── data/
│   └── sales_data.csv       ← Generated dataset
│
├── database/
│   ├── db_setup.py          ← SQLite schema, loader, query helpers
│   └── sales_database.db    ← SQLite database (auto-created)
│
├── models/
│   ├── forecasting.py       ← ML training + prediction
│   ├── sales_forecast_model.pkl   ← Trained model
│   └── forecast_meta.pkl    ← Model metadata
│
├── analysis/
│   └── eda.ipynb            ← Exploratory Data Analysis notebook
│
├── templates/
│   ├── index.html           ← Landing page
│   └── dashboard.html       ← Interactive dashboard
│
└── static/
    ├── css/style.css        ← Design system (dark editorial theme)
    └── js/charts.js         ← Plotly chart rendering + KPI logic
```

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate dataset (if not present)
```bash
python dataset_generator.py
```

### 3. Initialize database
```bash
python database/db_setup.py
```

### 4. Train ML model
```bash
python models/forecasting.py
```

### 5. Run the dashboard
```bash
python app.py
```

Open → **http://127.0.0.1:5000**

---

## API Reference

| Route                         | Description                          |
|-------------------------------|--------------------------------------|
| `GET /`                       | Landing page                         |
| `GET /dashboard`              | Interactive dashboard                |
| `GET /api/kpis`               | KPI summary (revenue, win rate…)    |
| `GET /api/sales`              | Raw sales data (last 200 rows)      |
| `GET /api/monthly_trend`      | Monthly revenue + order counts      |
| `GET /api/revenue_by_region`  | Revenue aggregated by region        |
| `GET /api/revenue_by_category`| Revenue by product category         |
| `GET /api/salesperson_performance` | Team leaderboard metrics       |
| `GET /api/top_products`       | Top 10 products by revenue          |
| `GET /api/forecast`           | 6-month ML revenue forecast         |
| `GET /api/growth_analysis`    | YoY monthly growth rates            |
| `GET /api/deal_funnel`        | Sales pipeline funnel data          |
| `GET /api/filter_options`     | Available filter values             |

### Query Parameters (all API routes support)
```
?year=2023&region=East&category=Electronics&salesperson=Alice+Johnson
```

---

## Dashboard Features

- **5 KPI Cards** — Revenue · Deals Won · Avg Deal Value · Win Rate · Target Achievement
- **Monthly Trend** — Line chart with 3-month moving average; toggle Revenue/Orders
- **Regional Revenue** — Bar chart with color-coded regions
- **Category Mix** — Donut chart of revenue by product category
- **Top 10 Products** — Horizontal bar chart
- **Sales Leaderboard** — Ranked team with revenue bars and win rates
- **Team Performance** — Revenue vs Target grouped bar chart
- **ML Forecast** — 6-month Gradient Boosting prediction overlaid on history
- **Deal Funnel** — Pipeline stage breakdown
- **YoY Growth** — Month-over-month growth rate bars

---

## Dataset Schema

| Field             | Type    | Description                    |
|-------------------|---------|--------------------------------|
| Order_ID          | string  | Unique order identifier        |
| Order_Date        | date    | Order placement date           |
| Product_Name      | string  | Product name                   |
| Product_Category  | string  | Electronics/Software/etc.      |
| Region            | string  | North/South/East/West/Central  |
| Salesperson       | string  | Sales rep name                 |
| Quantity          | int     | Units ordered                  |
| Unit_Price        | float   | Price per unit                 |
| Total_Revenue     | float   | Actual revenue (0 if Lost)     |
| Deal_Status       | string  | Won / Lost                     |
| Sales_Target      | float   | Revenue target for the deal    |

---

## EDA Notebook

```bash
cd analysis
jupyter notebook eda.ipynb
```

Covers: data quality, distributions, regional analysis, product analysis,
salesperson performance, seasonal heatmap, and correlation matrix.

---

*Built with Flask · Plotly · SQLite · scikit-learn*
