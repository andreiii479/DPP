import streamlit as st
import random

sts = st.session_state

def init():
    sts.number = random.randint(10000, 99999)
    sts.guess = [0 for i in range(5)]
    sts.cnt = 0
    sts.guessed = False
    sts.guess_input = None

def check_guess(guess, number):
    guess = str(guess)
    number = str(number)
    result = [0 for i in range(5)]
    remaining = list(number)

    for i in range(5):
        if guess[i] == number[i]:
            result[i] = 2
            remaining[i] = None
    
    for i in range(5):
        if result[i] == 0 and guess[i] in remaining:
            result[i] = 1
            remaining[remaining.index(guess[i])] = None

    return result
    

if "number" not in sts:
    init()

st.title(":green[Nu]:yellow[m]dle", anchor = False, text_alignment = "center")

v_title = st.empty()

with st.form("Wow", clear_on_submit=True):
    if sts.cnt < 5 and sts.guessed == False:
        sts.guess[sts.cnt] = st.number_input("Guess today's number :)",min_value = 10000, max_value = 99999, value=None, key = "guess_input")
        if not sts.guess[sts.cnt] is None:
            sts.cnt += 1
    else:
        st.number_input("Guess today's number :)",min_value = 10000, max_value = 99999, value = None)
    with st.container(horizontal = True, horizontal_alignment = "center"):
        submitted = st.form_submit_button("Guess")


for i in sts.guess:
    if i is None:
        continue
    if i >= 10000 and i <= 99999:
        result = check_guess(i, sts.number)
        g_str = ""
        correct_digits = 0
        for j in range(5):
            digit = str(i)[j]
            if result[j] == 2:
                g_str += f":green[{digit}]"
                correct_digits += 1
            elif result[j] == 1:
                g_str += f":yellow[{digit}]"
            elif result[j] == 0:
                g_str += f"{digit}"
        st.title(f"{g_str}", anchor = False, text_alignment = "center")
        if correct_digits == 5:
            sts.guessed = True

with st.container(horizontal = True, horizontal_alignment = "center"):
    if st.button("Reset Game", key = "reset", on_click = init):
        st.rerun()

if sts.guessed:
    v_title.title("🏆", anchor = False, text_alignment = "center")
elif sts.cnt >= 5 and not sts.guessed:
    v_title.title(f"Today's number {sts.number} :(\n Reset to try again", anchor = False, text_alignment = "center")

