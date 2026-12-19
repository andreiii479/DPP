from pathlib import Path
import streamlit as st
import pandas as pd

OUTPUT = Path(__file__).resolve().parents[2] / "output"

st.title("Backtest", anchor = False, text_alignment = "center")

model = st.selectbox("Model", ["lightgbm", "ridge"])
cost = st.radio("Cost pe tranzactie (bps)", [10, 20], horizontal=True)

equity = pd.read_csv(OUTPUT / f"backtest_{model}_{cost}bps_equity.csv",
    index_col="date",
    parse_dates=True
)

st.line_chart(equity)

summary = pd.read_csv(OUTPUT / f"backtest_{model}_summary.csv")
st.dataframe(summary)