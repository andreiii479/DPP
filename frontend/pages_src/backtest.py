import streamlit as st
import pandas as pd
from pages_src.model_files import OUTPUT, find_models

st.title("Backtest", anchor = False, text_alignment = "center")

model = st.selectbox("Model", find_models("backtest_*_10bps_equity.csv"))
cost = st.radio("Cost pe tranzactie (bps)", [10, 20], horizontal=True)

equity = pd.read_csv(OUTPUT / f"backtest_{model}_{cost}bps_equity.csv",
    index_col="date",
    parse_dates=True
)

st.line_chart(equity)

summary = pd.read_csv(OUTPUT / f"backtest_{model}_summary.csv")
st.dataframe(summary)