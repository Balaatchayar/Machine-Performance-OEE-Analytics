
import pandas as pd
import numpy as np
import streamlit as st

st.set_page_config(page_title="Real-time OEE Dashboard (CSV-Only)", layout="wide")

st.title("Machine Performance & OEE Analytics")
st.caption("Input: machine_data.csv → Calculations done on the fly using standard OEE formulas")

# Sidebar controls
st.sidebar.header("Controls")
csv_file = st.sidebar.text_input("CSV path", value="machine_data.csv", help="Path to your CSV file")
refresh = st.sidebar.button("Reload CSV")

@st.cache_data(show_spinner=False)
def load_data(path):
    df = pd.read_csv(path)
    return df

if refresh:
    st.cache_data.clear()

# Load
try:
    df = load_data(csv_file)
except Exception as e:
    st.error(f"Failed to load CSV: {e}")
    st.stop()

# Validate columns
required = ["timestamp","machine","planned_time_min","run_time_min","total_count","defect_count","ideal_cycle_time_sec"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error(f"Missing columns in CSV: {missing}")
    st.stop()

# Compute OEE metrics
df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values(["timestamp","machine"]).reset_index(drop=True)

df["availability"] = np.where(df["planned_time_min"]>0, df["run_time_min"] / df["planned_time_min"], 0.0)
df["ideal_ct_min"] = df["ideal_cycle_time_sec"] / 60.0
df["performance_raw"] = np.where(df["run_time_min"]>0, (df["ideal_ct_min"] * df["total_count"]) / df["run_time_min"], 0.0)
df["performance"] = df["performance_raw"].clip(upper=1.0)
df["good_count"] = (df["total_count"] - df["defect_count"]).clip(lower=0)
df["quality"] = np.where(df["total_count"]>0, df["good_count"] / df["total_count"], 0.0)
df["oee"] = df["availability"] * df["performance"] * df["quality"]

# Filters
machines = ["All"] + sorted(df["machine"].unique().tolist())
machine_sel = st.sidebar.selectbox("Machine", machines, index=0)

date_list = ["All"] + sorted(df["timestamp"].dt.date.unique().astype(str).tolist())
date_sel = st.sidebar.selectbox("Date", date_list, index=0)

fdf = df.copy()
if machine_sel != "All":
    fdf = fdf[fdf["machine"] == machine_sel]
if date_sel != "All":
    fdf = fdf[fdf["timestamp"].dt.date.astype(str) == date_sel]

# KPI section
kpi_cols = st.columns(4)
kpi_cols[0].metric("Avg Availability", f"{fdf['availability'].mean():.2%}")
kpi_cols[1].metric("Avg Performance", f"{fdf['performance'].mean():.2%}")
kpi_cols[2].metric("Avg Quality", f"{fdf['quality'].mean():.2%}")
kpi_cols[3].metric("Avg OEE", f"{fdf['oee'].mean():.2%}")

# Charts
st.subheader("Trends")
chart_df = fdf[["timestamp","availability","performance","quality","oee"]].set_index("timestamp")
st.line_chart(chart_df)

st.subheader("Machine-wise Snapshot")
pivot = fdf.groupby("machine")[["availability","performance","quality","oee"]].mean().sort_values("oee", ascending=False)
st.dataframe(pivot.style.format("{:.2%}"))

st.subheader("Raw Records")
st.dataframe(fdf)
