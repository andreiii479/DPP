from pathlib import Path
import streamlit as st

OUTPUT = Path(__file__).resolve().parents[2] / "output"

def find_models(pattern):
    prefix, suffix = pattern.split("*")
    models = [f.name[len(prefix):-len(suffix)] for f in OUTPUT.glob(pattern)]
    if not models:
        st.warning(f"No results found (output/{pattern}). Run the backend first.")
        st.stop()
    # lightgbm first, so it stays the default choice
    return sorted(models, key = lambda m: (m != "lightgbm", m))
