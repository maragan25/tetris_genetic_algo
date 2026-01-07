from enum import Enum
from threading import Lock
from random import Random
import copy

# --- CONSTANTS ---
BOARD_HEIGHT = 24
BOARD_WIDTH = 10
DEFAULT_SEED = 42
BLOCK_LIMIT = 200 #the block limit
INTERVAL = 100
PREFIX = '<TETRIS WIRE PROTOCOL>'

# --- EXCEPTIONS ---
class UnknownInstructionException(Exception):
    pass

class BlockLimitException(Exception):
    pass

class NoBlockException(Exception):
    def __init__(self):
        super().__init__("This board has no block to manipulate.")

# --- ENUMS ---
class Action(Enum):
    Bomb = 'BOMB'
    Discard = 'DISCARD'

class Direction(Enum):
    Left = 'LEFT'
    Right = 'RIGHT'
    Down = 'DOWN'
    Drop = 'DROP'

class Rotation(Enum):
    Clockwise = 'CLOCKWISE'
    Anticlockwise = 'ANTICLOCKWISE'

class Shape(Enum):
    I = 'I'
    J = 'J'
    L = 'L'
    O = 'O'
    S = 'S'
    T = 'T'
    Z = 'Z'
    B = 'B'

# --- SHAPE DEFINITIONS ---
shape_to_cells = {
    Shape.I: {(0, 0), (0, 1), (0, 2), (0, 3)},
    Shape.J: {(1, 0), (1, 1), (0, 2), (1, 2)},
    Shape.L: {(0, 0), (0, 1), (0, 2), (1, 2)},
    Shape.O: {(0, 0), (1, 0), (0, 1), (1, 1)},
    Shape.S: {(1, 0), (2, 0), (0, 1), (1, 1)},
    Shape.T: {(0, 0), (1, 0), (2, 0), (1, 1)},
    Shape.Z: {(0, 0), (1, 0), (1, 1), (2, 1)},
    Shape.B: {(0, 0)}
}

shape_to_color = {
    Shape.I: "cyan", Shape.J: "blue", Shape.L: "orange",
    Shape.O: "yellow", Shape.S: "green", Shape.T: "magenta",
    Shape.Z: "red", Shape.B: "white",
}

shape_to_center = {
    Shape.I: (0.5, 1.5), Shape.J: (1, 1), Shape.L: (0, 1),
    Shape.O: (0.5, 0.5), Shape.S: (1, 1), Shape.T: (1, 0),
    Shape.Z: (1, 1), Shape.B: (0.5, 0.5),
}

# --- ADVERSARY ---
class Adversary:
    def choose_block(self, board):
        raise NotImplementedError

class RandomAdversary(Adversary):
    def __init__(self, seed, blocks=None):
        self.random = Random(seed)
        self.blocks = blocks

    def choose_block(self, board):
        if self.blocks is not None:
            if self.blocks == 0:
                raise BlockLimitException()
            else:
                self.blocks -= 1
        return self.random.choice(list(Shape)[:-1])

# --- BOARD LOGIC ---
class MoveFailedException(Exception):
    pass

class Bitmap:
    cells = None
    def collides(self, other):
        return any(cell in other for cell in self)
    def __iter__(self):
        return iter(self.cells)
    def __contains__(self, cell):
        return cell in self.cells

class Block(Bitmap):
    def __init__(self, shape=None):
        self.shape = shape
        self.color = shape_to_color[shape]
        self.cells = shape_to_cells[shape]
        self.center = shape_to_center[shape]

    @property
    def left(self): return min(x for (x, y) in self)
    @property
    def right(self): return max(x for (x, y) in self)
    @property
    def top(self): return min(y for (x, y) in self)
    @property
    def bottom(self): return max(y for (x, y) in self)

    def initialize(self, board):
        center = self.left + (self.right - self.left) // 2
        shift = board.width // 2 - center
        self.cells = {(x+shift, y) for (x, y) in self}
        self.center = self.center[0] + shift, self.center[1]

    def supported(self, board):
        return any((x, y+1) in board or y+1 == board.height for (x, y) in self)

    def move(self, direction, board, count=1):
        old_cells = self.cells
        if direction == Direction.Right:
            self.cells = {(x+count, y) for (x, y) in self}
            if self.right >= board.width or self.collides(board):
                self.cells = old_cells
            else:
                self.center = self.center[0]+count, self.center[1]
            return False
        elif direction == Direction.Left:
            self.cells = {(x-count, y) for (x, y) in self}
            if self.left < 0 or self.collides(board):
                self.cells = old_cells
            else:
                self.center = self.center[0]-count, self.center[1]
            return False
        elif direction == Direction.Down:
            if self.supported(board): return True
            self.cells = {(x, y+count) for (x, y) in self}
            board.score += count
            self.center = self.center[0], self.center[1]+count
            return False
        elif direction == Direction.Drop:
            while not self.supported(board):
                self.move(Direction.Down, board)
            return True

    def rotate(self, rotation, board):
        old_cells = self.cells
        old_center = self.center
        cx, cy = self.center
        if rotation == Rotation.Clockwise:
            self.cells = {(int(-(y-cy)+cx), int(x-cx+cy)) for (x, y) in self}
        elif rotation == Rotation.Anticlockwise:
            self.cells = {(int(y-cy+cx), int(-(x-cx)+cy)) for (x, y) in self}
        
        try:
            left = self.left
            if left < 0:
                self.move(Direction.Right, board, -left)
                if self.left < 0: raise MoveFailedException
            right = self.right
            if right >= board.width:
                self.move(Direction.Left, board, right-board.width+1)
                if self.right >= board.width: raise MoveFailedException
            top = self.top
            if top < 0:
                self.move(Direction.Down, board, -top)
                if self.top < 0: raise MoveFailedException
            if self.bottom >= board.height: raise MoveFailedException
            if self.collides(board): raise MoveFailedException
        except MoveFailedException:
            self.cells = old_cells
            self.center = old_center

    def clone(self):
        block = Block(self.shape)
        block.cells = set(self)
        block.center = self.center
        return block

class Board(Bitmap):
    def __init__(self, width, height, score=0):
        self.width = width
        self.height = height
        self.score = score
        self.cells = set()
        self.cellcolor = {}
        self.lock = Lock()
        self.bombs_remaining = 5
        self.discards_remaining = 10
        self.falling = None
        self.next = None

    def line_full(self, line):
        return all((x, line) in self for x in range(0, self.width))

    def remove_line(self, line):
        self.cellcolor = {(x, y) if y > line else (x, y+1): c for (x, y), c in self.cellcolor.items() if y != line}
        self.cells = {(x, y) if y > line else (x, y+1) for (x, y) in self if y != line}

    def clean(self):
        scores = [0, 25, 100, 400, 1600]
        removed = 0
        line = self.height-1
        while line > 0:
            while self.line_full(line):
                self.remove_line(line)
                removed += 1
            line -= 1
        return scores[removed]

    def explode(self, pos):
        bx,by = next(iter(pos))
        self.cellcolor = {(x, y): c for (x, y), c in self.cellcolor.items() if (abs(bx - x) > 1 or abs(by - y) > 1)}
        self.cells = {(x, y) for (x, y), c in self.cellcolor.items()}
        for xi in range(bx-1,bx+2):
            lowest = 24
            for yi in range(by, 24):
                if (xi, yi) in self:
                    lowest = yi
                    break
            lowest -= 1
            for yi in range(by, -1, -1):
                if (xi,yi) in self:
                    c = self.cellcolor[(xi,yi)]
                    self.cells.remove((xi,yi))
                    self.cellcolor.pop((xi,yi))
                    self.cells.add((xi,lowest))
                    self.cellcolor[(xi,lowest)] = c
                    lowest -= 1

    @property
    def alive(self):
        with self.lock:
            return self.falling is None or not self.falling.collides(self)

    def place_next_block(self):
        self.falling = self.next
        if self.falling is not None:
            self.falling.initialize(self)
        self.next = None

    def run_adversary(self, adversary):
        self.next = Block(adversary.choose_block(self))
        return self.next.shape

    def run_player(self, player):
        while True:
            actions = player.choose_action(self.clone())
            try:
                actions = iter(actions)
            except TypeError:
                actions = [actions]
            landed = False
            for action in actions:
                if action is None: landed = self.skip()
                if action is Action.Bomb: landed = self.bomb()
                elif action is Action.Discard: landed = self.discard()
                elif isinstance(action, Direction): landed = self.move(action)
                elif isinstance(action, Rotation): landed = self.rotate(action)
                yield action
                if landed: return

    def run(self, player, adversary):
        yield self.run_adversary(adversary)
        self.place_next_block()
        while True:
            yield self.run_adversary(adversary)
            if not self.alive: return
            yield from self.run_player(player)

    def land_block(self):
        if self.falling.shape == Shape.B:
            self.explode(self.falling.cells)
        else:
            self.cells |= self.falling.cells
            for pos in self.falling.cells:
                self.cellcolor[pos] = self.falling.color
        self.falling = None
        self.score += self.clean()
        self.place_next_block()

    def move(self, direction):
        if self.falling is None: raise NoBlockException
        with self.lock:
            if self.falling.move(direction, self):
                self.land_block()
                return True
            if self.falling.move(Direction.Down, self):
                self.land_block()
                return True
            else:
                return False

    def rotate(self, rotation):
        if self.falling is None: raise NoBlockException
        with self.lock:
            self.falling.rotate(rotation, self)
            if self.falling.move(Direction.Down, self):
                self.land_block()
                return True
            else:
                return False

    def bomb(self):
        if self.bombs_remaining > 0 and self.next is not None and self.next.shape is not Shape.B:
            self.next = Block(Shape.B)
            self.bombs_remaining -= 1
        return self.skip()

    def discard(self):
        if self.falling is None: raise NoBlockException
        with self.lock:
            if self.discards_remaining > 0:
                self.discards_remaining -= 1
                self.place_next_block()
                return True
            return False

    def skip(self):
        if self.falling is None: raise NoBlockException
        with self.lock:
            res = self.falling.move(Direction.Down, self)
            if res: self.land_block()
            return res

    def clone(self):
        board = Board(self.width, self.height, self.score)
        board.cells = set(self)
        if self.falling is not None: board.falling = self.falling.clone()
        if self.next is not None: board.next = self.next.clone()
        return board