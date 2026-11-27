import csv
import io
import html
from pathlib import Path

import numpy as np
import streamlit as st
import plotly.graph_objects as go
from openpyxl import load_workbook
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from financial_analysis import add_financial_metrics, get_latest_interpretations
from risk_engine import assess_all_years, risk_band
from recommendations import build_recommendations
from altman_model import calculate_altman_z_score

def show_html_table(rows):
    if not rows:
        st.info("No data available.")
        return

    headers = list(rows[0].keys())

    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"

    for row in rows:
        values = [str(row.get(header, "")) for header in headers]
        table += "| " + " | ".join(values) + " |\n"

    st.markdown(table)
    
APP_DIR = Path(__file__).resolve().parent
SAMPLE_CSV = APP_DIR / "sample_data" / "sample_company_financials.csv"

st.set_page_config(
    page_title="AI Bankruptcy Early Warning System",
    page_icon="🚨",
    layout="wide",
)


st.title("🚨 AI Bankruptcy Early Warning System")
st.caption("Company financial distress screening and early-warning dashboard")

st.warning(
    "Educational prototype only. This system flags financial warning indicators; "
    "it does not establish that a company will go bankrupt. Do not use it alone "
    "for lending, investment, audit, insolvency, or legal decisions."
)

REQUIRED_COLUMNS = [
    "Year", "Revenue", "EBIT", "Net_Income", "Total_Assets",
    "Current_Assets", "Current_Liabilities", "Total_Liabilities",
    "Total_Equity", "Retained_Earnings", "Operating_Cash_Flow",
    "Interest_Expense",
]

NUMERIC_COLUMNS = [c for c in REQUIRED_COLUMNS if c != "Year"]


def read_csv_bytes(raw_bytes):
    text = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    return list(reader)


def read_xlsx_bytes(raw_bytes):
    workbook = load_workbook(io.BytesIO(raw_bytes), data_only=True, read_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    headers = next(rows, None)
    if not headers:
        return []
    headers = [str(h).strip() if h is not None else "" for h in headers]
    records = []
    for row in rows:
        if all(v is None for v in row):
            continue
        records.append({headers[i]: row[i] for i in range(min(len(headers), len(row)))})
    workbook.close()
    return records


def normalize_records(records):
    if not records:
        raise ValueError("The file contains no data rows.")
    missing = [c for c in REQUIRED_COLUMNS if c not in records[0]]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    clean = []
    for line_no, record in enumerate(records, start=2):
        item = {}
        try:
            item["Year"] = int(float(str(record["Year"]).replace(",", "").strip()))
            for col in NUMERIC_COLUMNS:
                value = record[col]
                if value is None or str(value).strip() == "":
                    raise ValueError(f"Blank value in {col}")
                item[col] = float(str(value).replace(",", "").replace("₹", "").strip())
        except Exception as exc:
            raise ValueError(f"Invalid value on data row {line_no}: {exc}") from exc

        if item["Total_Assets"] <= 0:
            raise ValueError(f"Total_Assets must be greater than zero (row {line_no}).")
        if item["Revenue"] < 0 or item["Current_Assets"] < 0 or item["Current_Liabilities"] < 0:
            raise ValueError(f"Revenue and current asset/liability values cannot be negative (row {line_no}).")
        clean.append(item)

    clean.sort(key=lambda x: x["Year"])
    years = [r["Year"] for r in clean]
    if len(years) != len(set(years)):
        raise ValueError("Duplicate financial years found. Keep one annual record per year.")
    if len(clean) < 3:
        raise ValueError("Please provide at least 3 years of annual financial data.")
    return clean


def load_sample():
    with SAMPLE_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        return normalize_records(list(csv.DictReader(f)))


with st.sidebar:
    st.header("Company data")
    company_name = st.text_input("Company name", value="Sample Manufacturing Ltd.")
    uploaded = st.file_uploader("Upload CSV or Excel (.xlsx)", type=["csv", "xlsx"])
    st.caption("Use one currency consistently. Enter numeric values without currency symbols.")
    st.markdown("---")
    st.markdown("**Required columns**")
    st.code(", ".join(REQUIRED_COLUMNS), language="text")
    st.markdown("**Need a template?**")
    st.download_button(
        "Download CSV template",
        SAMPLE_CSV.read_bytes(),
        file_name="company_financial_data_template.csv",
        mime="text/csv",
    )

try:
    if uploaded is None:
        records = load_sample()
        st.info("Showing the included sample company data. Upload your own CSV/XLSX from the sidebar to analyse another company.")
    else:
        raw = uploaded.getvalue()
        parsed = read_csv_bytes(raw) if uploaded.name.lower().endswith(".csv") else read_xlsx_bytes(raw)
        records = normalize_records(parsed)
except Exception as exc:
    st.error(f"Could not load financial data: {exc}")
    st.stop()

metrics_rows = add_financial_metrics(records)
risk_rows = assess_all_years(metrics_rows)
latest = risk_rows[-1]
try:
    altman_result = calculate_altman_z_score(latest)
except (ValueError, KeyError, TypeError, ZeroDivisionError) as e:
    altman_result = None
    st.warning(f"Altman Z-Score unavailable: {e}")
latest_level = risk_band(latest["risk_points"])

st.subheader(f"Financial distress overview — {company_name or 'Company'}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Latest warning score", f'{latest["risk_points"]}/100')
c2.metric("Risk category", latest_level)
c3.metric("Latest net income", f'₹{latest["Net_Income"]:,.0f}')
c4.metric("Latest reporting year", str(latest["Year"]))
st.divider()
st.subheader("Altman Z-Score Bankruptcy Assessment")

if altman_result is not None:
    st.metric(
        "Altman Z-Score",
        altman_result["Z_Score"]
    )

    st.info(
        f"Risk Classification: {altman_result['Category']}"
    )

    st.write("Altman Model Components:")
    st.write("Model Components:")
    component_cols = st.columns(5)

    for col, key in zip(component_cols, ["X1", "X2", "X3", "X4", "X5"]):
         col.metric(key, f"{altman_result[key]:.3f}")
else:
    st.warning("Altman Z-Score could not be calculated.")
    st.caption("Higher warning score means more rule-based warning indicators were triggered. It is not a probability of bankruptcy.")

st.subheader("1. Financial performance trends")
years = [r["Year"] for r in risk_rows]
fig1 = go.Figure()
fig1.add_trace(go.Scatter(x=years, y=[r["Revenue"] for r in risk_rows], mode="lines+markers", name="Revenue"))
fig1.add_trace(go.Scatter(x=years, y=[r["Net_Income"] for r in risk_rows], mode="lines+markers", name="Net income"))
fig1.update_layout(title="Revenue and net income", xaxis_title="Year", yaxis_title="Amount", hovermode="x unified")
st.plotly_chart(fig1, use_container_width=True)

fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=years, y=[r["Current_Ratio"] for r in risk_rows], mode="lines+markers", name="Current ratio"))
fig2.add_trace(go.Scatter(x=years, y=[r["Debt_to_Assets"] for r in risk_rows], mode="lines+markers", name="Debt-to-assets"))
fig2.update_layout(title="Liquidity and leverage indicators", xaxis_title="Year", yaxis_title="Ratio", hovermode="x unified")
st.plotly_chart(fig2, use_container_width=True)

st.subheader("2. Latest financial ratios")
interpretations = get_latest_interpretations(latest)
ratio_rows = []
for name, value, meaning in interpretations:
    ratio_rows.append({"Indicator": name, "Latest value": "N/A" if value is None else f"{value:.3f}", "What it indicates": meaning})
    
show_html_table(ratio_rows)
st.subheader("3. Early-warning findings")
if latest["warnings"]:
    for warning in latest["warnings"]:
        st.error(warning)
else:
    st.success("No warning was triggered by the current screening rules. This does not guarantee financial safety.")

st.subheader("4. Machine-learning unusual-year screening")
feature_names = ["Revenue", "EBIT", "Net_Income", "Current_Ratio", "Debt_to_Assets", "Operating_Cash_Flow", "Interest_Coverage"]
feature_matrix = []
for row in risk_rows:
    vals = []
    for key in feature_names:
        value = row.get(key)
        vals.append(0.0 if value is None or not np.isfinite(value) else float(value))
    feature_matrix.append(vals)

if len(feature_matrix) >= 5:
    scaled = StandardScaler().fit_transform(np.asarray(feature_matrix, dtype=float))
    model = IsolationForest(contamination=0.2, random_state=42)
    predictions = model.fit_predict(scaled)
    ml_rows = []
    for row, pred in zip(risk_rows, predictions):
        ml_rows.append({
            "Year": row["Year"],
            "Rule-based category": risk_band(row["risk_points"]),
            "Warning score": row["risk_points"],
            "ML pattern flag": "Unusual — review" if pred == -1 else "Within observed pattern",
        })
    show_html_table(ml_rows)
    st.caption("Isolation Forest identifies years that differ from this company's own historical pattern. It does not classify bankruptcy or prove fraud.")
else:
    st.info("At least 5 annual observations are required for the machine-learning unusual-year screen.")

st.subheader("5. Recommended follow-up actions")
actions = build_recommendations(latest)
for action in actions:
    st.write("• " + action)

st.subheader("6. Year-by-year screening results")
table_rows = []
for row in risk_rows:
    table_rows.append({
        "Year": row["Year"],
        "Revenue": f'₹{row["Revenue"]:,.0f}',
        "Net income": f'₹{row["Net_Income"]:,.0f}',
        "Current ratio": "N/A" if row["Current_Ratio"] is None else f'{row["Current_Ratio"]:.2f}',
        "Debt / assets": "N/A" if row["Debt_to_Assets"] is None else f'{row["Debt_to_Assets"]:.1%}',
        "Warning score": row["risk_points"],
        "Risk category": risk_band(row["risk_points"]),
    })
show_html_table(table_rows)

report_buffer = io.StringIO()
fieldnames = [
    "Year", "Revenue", "Net_Income", "Current_Ratio", "Debt_to_Assets",
    "Net_Profit_Margin", "ROA", "Interest_Coverage", "Operating_Cash_Flow",
    "risk_points", "risk_category", "warnings",
]
writer = csv.DictWriter(report_buffer, fieldnames=fieldnames)
writer.writeheader()
for row in risk_rows:
    out = {k: row.get(k) for k in fieldnames if k != "risk_category" and k != "warnings"}
    out["risk_category"] = risk_band(row["risk_points"])
    out["warnings"] = " | ".join(row["warnings"])
    writer.writerow(out)

st.download_button(
    "Download financial early-warning report (CSV)",
    report_buffer.getvalue().encode("utf-8"),
    file_name="bankruptcy_early_warning_report.csv",
    mime="text/csv",
)

with st.expander("View raw uploaded data"):
    show_html_table(records)

st.caption(
    "Model limitations: warning thresholds are illustrative and not universal. "
    "This starter is not trained or validated against a verified dataset of bankrupt and non-bankrupt companies. "
    "Use the output as a prompt for further review by a qualified CA/financial professional."
)
