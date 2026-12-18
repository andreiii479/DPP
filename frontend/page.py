import streamlit as st

page = st.navigation([
    st.Page("pages_src/home.py", title="Home", default=True, icon = "🏠"),
    st.Page("pages_src/wizard.py", title="Wizard", icon = "🧙"),
    st.Page("pages_src/cookies.py", title="Cookies", icon = "🍪"),
    st.Page("pages_src/numdle.py", title="Numdle", icon = "🔢"),
    st.Page("pages_src/snake.py", title="Python", icon = "🐍"),
    st.Page("pages_src/about_us.py", title="About Us", icon = "❓"),
], position = "top")

page.run()