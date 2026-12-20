import streamlit as st
import pandas as pd
from pages_src.model_files import OUTPUT, find_models

st.title("Model Comparison", anchor = False, text_alignment = "center")

st.subheader("Validation testing", anchor = False)

df = pd.read_csv(OUTPUT / "compare_validation.csv")
st.dataframe(df)

st.subheader("Walk-Forward testing", anchor = False)

model = st.selectbox("Model", find_models("wf_*_summary.csv"))

wf = pd.read_csv(OUTPUT / f"wf_{model}_summary.csv")
periods = wf["period"].unique().tolist()
period = st.selectbox("Period", periods)
st.dataframe(wf[wf["period"] == period])