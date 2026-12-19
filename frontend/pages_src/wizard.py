import streamlit as st
from pathlib import Path

BASE = Path(__file__).resolve().parent
img_path = BASE / "images" / "wizard.png"

st.title(":rainbow[I'm a wizard at work, making predictions]", anchor = False, text_alignment = "center")
with st.container(horizontal = True, horizontal_alignment = "center"):
    st.markdown(
        "<style>img { image-rendering: pixelated; }</style>",
        unsafe_allow_html=True,
    )
    st.image(img_path, caption = "Go back to the predictions, please", width = 500)