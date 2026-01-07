from threading import Condition, Thread
from time import sleep
from tkinter import Tk, Canvas, Frame, BOTH, TclError, font

from game import Board, Direction, Rotation, Action, Shape, BOARD_WIDTH, BOARD_HEIGHT, DEFAULT_SEED, INTERVAL, BLOCK_LIMIT, RandomAdversary, BlockLimitException
from player import SelectedPlayer

DRAW_INTERVAL = 100

class Visual(Frame):
    board = None
    canvas = None
    discards = None
    bombs = None
    score = None
    CELL_SIZE = 20

    def __init__(self, board):
        super().__init__()
        self.board = board
        self.master.geometry(f'{(BOARD_WIDTH+6)*self.CELL_SIZE}x{BOARD_HEIGHT*self.CELL_SIZE}')
        self.pack(fill=BOTH, expand=1)
        self.canvas = Canvas(self, bg="black")
        self.canvas.pack(fill=BOTH, expand=1)
        self.after(DRAW_INTERVAL, self.draw)
        self.focus_set()
        self.bind("<Escape>", self.quit)
        self.bind("q", self.quit)
        GREY = '#1e1e1e'
        for i in range(0,10,2):
           self.canvas.create_rectangle(i * self.CELL_SIZE, 0, (i+1)*self.CELL_SIZE, BOARD_HEIGHT * self.CELL_SIZE, fill=GREY) 
        try: self.font = font.nametofont("Helvetica")
        except: self.font = font.nametofont("TkDefaultFont")
        size = 10; width = 0
        while width < 90:
            size += 1
            self.font.configure(size=size)
            testtxt = self.canvas.create_text(0,-100, text="DISCARDS", font = self.font)
            bounds = self.canvas.bbox(testtxt)
            width = bounds[2] - bounds[0]
            self.canvas.delete(testtxt)
        self.scorefont = font.nametofont("TkFixedFont")
        size = 10; width = 0
        while width < 100:
            size += 1
            self.scorefont.configure(size=size)
            testtxt = self.canvas.create_text(0,-100, text="88888", font = self.scorefont)
            bounds = self.canvas.bbox(testtxt)
            width = bounds[2] - bounds[0]
            self.canvas.delete(testtxt)
        self.text = self.canvas.create_text((BOARD_WIDTH + 3)*self.CELL_SIZE, 0, text="SCORE", font=self.font, anchor="n", fill="white")
        self.scoretext = self.canvas.create_text((BOARD_WIDTH + 3)*self.CELL_SIZE, self.CELL_SIZE-5, text=str(self.board.score), font=self.scorefont, anchor="n", fill="white", tag="score")
        self.text = self.canvas.create_text((BOARD_WIDTH + 3)*self.CELL_SIZE, self.CELL_SIZE*3, text="NEXT", font=self.font, anchor="n", fill="white")
        self.text = self.canvas.create_text((BOARD_WIDTH + 3)*self.CELL_SIZE, self.CELL_SIZE*9, text="BOMBS", font=self.font, anchor="n", fill="white")
        self.text = self.canvas.create_text((BOARD_WIDTH + 3)*self.CELL_SIZE, self.CELL_SIZE*12, text="DISCARDS", font=self.font, anchor="n", fill="white")

    def update_score(self):
        if self.board.score == self.score: return
        self.score = self.board.score
        self.canvas.itemconfig(self.scoretext, text=str(self.board.score))
        self.master.title(f'Score: {self.board.score}')
        
    def quit(self, event): raise SystemExit

    def draw_cell(self, x, y, color, shape):
        if shape is Shape.B:
            self.canvas.create_oval(x * self.CELL_SIZE, y * self.CELL_SIZE, (x+1) * self.CELL_SIZE, (y+1) * self.CELL_SIZE, fill="white", tag="block")
        else:
            if color == 'green': color = 'green2'
            self.canvas.create_rectangle(x * self.CELL_SIZE, y * self.CELL_SIZE, (x+1) * self.CELL_SIZE, (y+1) * self.CELL_SIZE, fill=color, outline="white", tag="block")

    def draw_discard(self, x, y):
        x = x * self.CELL_SIZE; y = y * self.CELL_SIZE
        self.canvas.create_line(x, y, x+self.CELL_SIZE, y+self.CELL_SIZE, fill="red", width=3, tag="discard")
        self.canvas.create_line(x, y+self.CELL_SIZE, x+self.CELL_SIZE, y, fill="red", width=3, tag="discard")

    def update_discards(self):
        if self.board.discards_remaining == self.discards: return
        self.discards = self.board.discards_remaining
        self.canvas.delete("discard")
        for i in range(self.board.discards_remaining):
            self.draw_discard(BOARD_WIDTH + 0.25 + (i%5)*1.1,13+(i//5)*1.1)

    def draw(self):
        with self.board.lock:
            self.canvas.delete("block")
            self.update_score()
            self.update_discards()
            for (x, y) in self.board: self.draw_cell(x, y, self.board.cellcolor[x, y], Shape.O)
            if self.board.falling is not None:
                for (x, y) in self.board.falling: self.draw_cell(x, y, self.board.falling.color, self.board.falling.shape)
            if self.board.next is not None:
                width = self.board.next.right - self.board.next.left
                for (x, y) in self.board.next: self.draw_cell(x + BOARD_WIDTH + 2.5 - width/2, y+4, self.board.next.color, self.board.next.shape)
            for i in range(self.board.bombs_remaining): self.draw_cell(BOARD_WIDTH + 0.25 + i*1.1,10, "white", Shape.B)
            x = BOARD_WIDTH * self.CELL_SIZE + 1
            y = BOARD_HEIGHT * self.CELL_SIZE
            self.canvas.create_line(x, 0, x, y, fill='blue')
            self.after(DRAW_INTERVAL, self.draw)

def run():
    root = Tk()
    try: root.attributes('-type', 'dialog')
    except TclError: pass
    player = SelectedPlayer()
    adversary = RandomAdversary(122, BLOCK_LIMIT)
    board = Board(BOARD_WIDTH, BOARD_HEIGHT)
    def runner():
        try:
            for move in board.run(player, adversary):
                sleep(0.05)
        except BlockLimitException: print("Out of blocks")
        print("Score=", board.score)
        print("Press ESC in game window to exit")
    Visual(board)
    background = Thread(target=runner)
    background.daemon = True
    background.start()
    root.mainloop()
    raise SystemExit

if __name__ == '__main__':
    run()