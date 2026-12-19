import streamlit as st

pages = {
    "Dashboard" : [
        st.Page("pages_src/model_comparison.py", title="Model Comparison", icon = "📊"),
        st.Page("pages_src/ic_over_time.py", title="IC Over Time", icon = "📈"),
        st.Page("pages_src/backtest.py", title="Backtest", icon = "💰"),
        st.Page("pages_src/stock_predictions.py", title="Stock Predictions", icon = "🔮"),
    ],
    "Extras" : [
        st.Page("pages_src/wizard.py", title="Wizard", icon = "🧙"),
        st.Page("pages_src/cookies.py", title="Cookies", icon = "🍪"),
        st.Page("pages_src/numdle.py", title="Numdle", icon = "🔢"),
        st.Page("pages_src/snake.py", title="Python", icon = "🐍"),
        st.Page("pages_src/about_us.py", title="About Us", icon = "❓"),
    ],
}

st.navigation(pages, position = "top").run()