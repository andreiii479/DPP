import streamlit as st

st.title(":rainbow[I'm a wizard at work, making predictions]", anchor = False, text_alignment = "center")
with st.container(horizontal = True, horizontal_alignment = "center"):
    st.markdown(
        "<style>img { image-rendering: pixelated; }</style>",
        unsafe_allow_html=True,
    )
    st.image("./pages_src/images/wizard.png", caption = "Go back to the predictions, please", width = 500)