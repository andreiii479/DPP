import streamlit as st
from pages_src.snake_game_modules.snake_class import Snake_Game

sts = st.session_state
width = 15
height = 15

def game_init(width, height):
    sts.game = Snake_Game(width, height)
    sts.game_restart = False

def snake_turn(direction):
    sts.game.snake.set_direction(direction)

if "game" not in sts:
    game_init(width, height)

st.title(f":green[Python]", text_alignment = "center", anchor = False)

with st.container(horizontal_alignment = "center"):
    st.text("Controls: ")
    with st.container(horizontal = True, gap = None, horizontal_alignment = "center"):
        st.button("", key = "W", shortcut = "W", on_click = snake_turn, args = ("up",))
    with st.container(horizontal = True, gap = None, horizontal_alignment = "center"):
        st.button("", key = "A", shortcut = "A", on_click = snake_turn, args = ("left",))
        st.button("", key = "S", shortcut = "S", on_click = snake_turn, args = ("down",))
        st.button("", key = "D", shortcut = "D", on_click = snake_turn, args = ("right",))

@st.fragment(run_every=0.2)
def game_run():
    if not sts.game.update():
        game_init(height, width)
    sts.game.draw()
    board = "\n".join("".join(row) for row in sts.game.board)
    with st.container(horizontal = True, horizontal_alignment="center"):
        st.text(board)
    st.title(f":green[Score: {sts.game.score}]", text_alignment = "center", anchor = False)

game_run()
