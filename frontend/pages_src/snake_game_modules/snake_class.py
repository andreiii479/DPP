import random

class Vec2:
    x: int
    y: int

    def __add__(self, other: "Vec2") -> "Vec2":
        return Vec2(self.x + other.x, self.y + other.y)

    def __eq__(self, other: "Vec2"):
        return self.x == other.x and self.y == other.y

class Snake:
    def __init__(self):
        self.components = [Vec2(0, 0), Vec2(1, 0), Vec2(2, 0)]
        self.direction = "right"
        self.sprite = "🟩"

    def new_head(self, g_width, g_height):
        match self.direction:
            case "up":
                return self.components[-1] + Vec2(0, -1)
            case "down":
                return self.components[-1] + Vec2(0, 1)
            case "left":
                return self.components[-1] + Vec2(-1, 0)
            case "right":
                return self.components[-1] + Vec2(1, 0)

    def enqueue(self, new_head):
        self.components.append(new_head)

    def dequeue(self):
        self.components.pop(0)

    def set_direction(self, direction: str):
        match self.direction:
            case "up":
                if direction == "down":
                    return False
            case "down":
                if direction == "up":
                    return False
            case "left":
                if direction == "right":
                    return False
            case "right":
                if direction == "left":
                    return False
        self.direction = direction

    def update(self, g_width, g_height):
        new_head = self.new_head(g_width, g_height)
        if new_head in self.components:
            return False
        self.enqueue(new_head)
        self.dequeue()

class Apple:
    def __init__(self, g_width, g_height):
        self.pos = Vec2(random.randrange(g_width/2 ,g_width), random.randrange(g_height/2, g_height))
        self.sprite = "🟥"

    def change_position(self, g_width, g_height, snake):
        while True:
            new_pos = Vec2(random.randrange(g_width), random.randrange(g_height))
            if new_pos not in snake:
                break
        self.pos = new_pos

class Snake_Game:
    def __init__(self, g_width, g_height):
        self.width = g_width
        self.height = g_height
        self.snake = Snake()
        self.apple = Apple(self.width, self.height)
        self.score = 0
        self.empty_sprite = "⬛"
        self.board = [[self.empty_sprite]]

    def update(self):
        self.snake.update(self.width, self.height)
        if self.apple.pos == self.snake.components[-1]:
            self.apple.change_position(self.width, self.height, self.snake)
            self.score += 1

    def draw(self):

        




