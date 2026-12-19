import random

class Vec2:
    x: int
    y: int

    def __init__(self, x, y):
        self.x = x
        self.y = y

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
                new_head = self.components[-1] + Vec2(0, -1)
                new_head.x = new_head.x % g_width
                new_head.y = new_head.y % g_height
            case "down":
                new_head = self.components[-1] + Vec2(0, 1)
                new_head.x = new_head.x % g_width
                new_head.y = new_head.y % g_height
            case "left":
                new_head = self.components[-1] + Vec2(-1, 0)
                new_head.x = new_head.x % g_width
                new_head.y = new_head.y % g_height
            case "right":
                new_head = self.components[-1] + Vec2(1, 0)
                new_head.x = new_head.x % g_width
                new_head.y = new_head.y % g_height
        return new_head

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

    def update(self, g_width, g_height, apple_pos):
        new_head = self.new_head(g_width, g_height)
        if new_head in self.components:
            return False
        self.enqueue(new_head)
        if not apple_pos == new_head:
            self.dequeue()
        return True

class Apple:
    def __init__(self, g_width, g_height):
        self.pos = Vec2(random.randrange(int(g_width/2), g_width), random.randrange(int(g_height/2), g_height))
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
        self.board = [[self.empty_sprite for _ in range(self.width)] for _ in range(self.height)]

    def update(self):
        if not self.snake.update(self.width, self.height, self.apple.pos):
            return False
        if self.apple.pos == self.snake.components[-1]:
            self.apple.change_position(self.width, self.height, self.snake.components)
            self.score += 1
        return True

    def draw(self):
        self.board = [[self.empty_sprite for _ in range(self.width)] for _ in range(self.height)]
        for snake_cell in self.snake.components:
            self.board[snake_cell.y][snake_cell.x] = self.snake.sprite
        self.board[self.apple.pos.y][self.apple.pos.x] = self.apple.sprite

        




