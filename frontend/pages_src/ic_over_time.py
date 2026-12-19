from pathlib import Path
import streamlit as st
import pandas as pd

OUTPUT = Path(__file__).resolve().parents[2] / "output"

st.title("IC Over Time", anchor = False, text_alignment = "center")

models = ["lightgbm", "ridge"]

frames = []
for m in models:
    df = pd.read_csv(OUTPUT / f"wf_{m}_monthly.csv")
    frames.append(df.set_index("month")["ic_mean"].rename(m))

ic = pd.concat(frames, axis = 1)
st.line_chart(ic)