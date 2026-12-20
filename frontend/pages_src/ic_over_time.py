import streamlit as st
import pandas as pd
from pages_src.model_files import OUTPUT, find_models

st.title("IC Over Time", anchor = False, text_alignment = "center")

models = find_models("wf_*_monthly.csv")
selected = st.multiselect("Models", models, default = models)

frames = []
for m in selected:
    df = pd.read_csv(OUTPUT / f"wf_{m}_monthly.csv")
    frames.append(df.set_index("month")["ic_mean"].rename(m))

if frames:
    ic = pd.concat(frames, axis = 1)
    st.line_chart(ic)