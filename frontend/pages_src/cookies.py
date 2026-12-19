import streamlit as st

def multiplier(shop, shop_mult, upgrades):
    mult = 1
    for i in range(len(shop)):
        item = shop[i]
        if i == 0 and upgrades[4] == True:
            item *= (1 + 0.1 * shop[1])
        if i == 1 and upgrades[3] == True:
            item *= 2
        if i == 5 and upgrades[5] == True:
            item *= (1 + 0.01 * shop[3])
        mult += item * shop_mult[i]
    return mult

shop_items = ["🖱️ Click", "🧓 Grandma", "🐚 Shell", "🐍 Python", "☕ Coffee", "♻️ Git"]

upgrades = ["x2🍪", "x5🍪", "+3.14%🍪", "x2🧓", "+10%🖱️ for every 🧓", "+1%♻️ for every 🐍", "🏆"]
upgrades_prices = [500, 5000, 6769, 10000, 50000, 314159, 100000000]
if "upgrades_show" not in st.session_state:
    st.session_state.upgrades_show = [False for i in range(len(upgrades))]
if "upgrades_got" not in st.session_state:
    st.session_state.upgrades_got = [False for i in range(len(upgrades))]

if "cookies" not in st.session_state:
    st.session_state.cookies = 0

shop_mult = [0.1, 1, 5, 10, 25, 314]

if "shop" not in st.session_state:
    st.session_state.shop = [0 for i in range(6)]
    
base_price = [10, 100, 404, 1000, 3141, 20000]

if "real_price" not in st.session_state:
    st.session_state.real_price = [i for i in base_price]


for i in base_price:
    st.session_state.real_price[base_price.index(i)] = i * pow(1.15, st.session_state.shop[base_price.index(i)])

st.title("COOKIES", anchor = False, text_alignment = "center")
if st.session_state.upgrades_got[len(upgrades) - 1]:
    st.title("🏆", anchor = False, text_alignment = "center")
metric = st.empty()
upgrade_mult = (2 if st.session_state.upgrades_got[0] else 1) * (5 if st.session_state.upgrades_got[1] else 1) * (1.0314 if st.session_state.upgrades_got[2] else 1)
mult = upgrade_mult * multiplier(st.session_state.shop, shop_mult, st.session_state.upgrades_got)
with st.container(horizontal = True, horizontal_alignment = "center"):
    if st.button(f"+{mult:.2f}", icon = "🍪", key = "cookie"):
        st.session_state.cookies += mult

st.title("SHOP", anchor = False, text_alignment = "center")

with st.container(horizontal = True, horizontal_alignment = "center"):
    for i in range(6):
        if st.button(f"{shop_items[i]}: Price -> {st.session_state.real_price[i]:.2f}, Count -> {st.session_state.shop[i]}", key = f"{shop_items[i]}") and st.session_state.cookies >= st.session_state.real_price[i]:
            st.session_state.cookies -= st.session_state.real_price[i]
            st.session_state.shop[i] += 1
            st.rerun()

st.title("UPGRADES", anchor = False, text_alignment = "center")

#Upgrade conditions

if st.session_state.cookies >= 200:
    st.session_state.upgrades_show[0] = True

if st.session_state.cookies >= 2000:
    st.session_state.upgrades_show[1] = True

if st.session_state.cookies >= 3141:
    st.session_state.upgrades_show[2] = True

if st.session_state.shop[1] >= 35:
    st.session_state.upgrades_show[3] = True

if st.session_state.shop[0] >= 50 and st.session_state.shop[1] >= 45:
    st.session_state.upgrades_show[4] = True

if st.session_state.shop[3] >= 30 and st.session_state.shop[5] >= 15:
    st.session_state.upgrades_show[5] = True

if st.session_state.cookies >= 10000000:
    st.session_state.upgrades_show[6] = True

#They are different for each upgrade

with st.container(horizontal = True, horizontal_alignment = "center"):
    for i in range(len(upgrades)):
        if st.session_state.upgrades_show[i] and st.session_state.upgrades_got[i] == False:
            if st.button(f"{upgrades[i]}: Price -> {upgrades_prices[i]:.2f}", key = f"{upgrades[i]}") and st.session_state.cookies >= upgrades_prices[i]:
                st.session_state.cookies -= upgrades_prices[i]
                st.session_state.upgrades_got[i] = True
                st.rerun()


metric.subheader(f"{st.session_state.cookies:.0f}", anchor = False, text_alignment = "center")
