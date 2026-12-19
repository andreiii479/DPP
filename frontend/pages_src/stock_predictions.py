from pathlib import Path
import streamlit as st
import pandas as pd

OUTPUT = Path(__file__).resolve().parents[2] / "output"

st.title("Model Comparison", anchor = False, text_alignment = "center")