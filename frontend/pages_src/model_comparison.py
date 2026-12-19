from pathlib import Path
import streamlit as st
import pandas as pd

OUTPUT = Path(__file__).resolve().parents[2] / "output"

st.title("Model Comparison", anchor = False, text_alignment = "center")

st.subheader("Validation testing", anchor = False)

df = pd.read_csv(OUTPUT / "compare_validation.csv")
st.dataframe(df)

st.subheader("Walf-Forward testing", anchor = False)

model = st.selectbox("Model", ["lightgbm", "ridge"])

wf = pd.read_csv(OUTPUT / f"wf_{model}_summary.csv")
periods = wf["period"].unique().tolist()
period = st.selectbox("Period", periods)
st.dataframe(wf[wf["period"] == period])