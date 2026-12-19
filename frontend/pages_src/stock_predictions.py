from pathlib import Path
import streamlit as st
import pandas as pd

OUTPUT = Path(__file__).resolve().parents[2] / "output"

st.title("Stock Predictions", anchor = False, text_alignment = "center")

st.subheader("Latest Predictions", anchor = False)

df = pd.read_csv(OUTPUT / "latest_predictions.csv")
df = df.sort_values("rank")
st.dataframe(df, hide_index = True)

st.subheader("Predicted vs Actual", anchor = False)

model = st.selectbox("Model", ["lightgbm", "ridge"])

preds = pd.read_parquet(OUTPUT / f"wf_{model}_predictions.parquet")
ticker = st.selectbox("Ticker", sorted(preds["ticker"].unique()))
one = preds[preds["ticker"] == ticker].set_index("date")[["pred", "target"]]
st.line_chart(one)