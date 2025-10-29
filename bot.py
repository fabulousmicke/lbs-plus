# bot.py
import random
from typing import Callable, List, Tuple, Any
import tkinter as tk  # <-- for the debug modal

FLOOR = 0
ROOF  = 8

# Mode flags
REQUIRE_LOAD_FOR_PUT = False   # False = classic build (no material required)
ENABLE_DIGGING       = True    # True = allow GET (dig); False = disable digging

# Debug flag: pause when a bot dies and require Enter to continue
DEBUG_PAUSE_ON_DEATH = True

class Bot:
    """Class for representing bots"""
    LIM = 16
    DIE = 0
    GET = 1
    PUT = 2
    MOV = 3
    bots: List["Bot"] = []

    def __init__(self, name: str, fg: str, bg: str,
                 utility: Callable[["Bot", Tuple[int,int,int,int]], int],
                 board: "Board", row: int, col: int):
        self.index = len(self.bots)
        self.bots.append(self)

        self.name = name
        self.fg = fg
        self.bg = bg
        self.utility = utility
        self.board = board

        self.action = (False, -1, -1, -1)
        self.row = row
        self.col = col
        self.prow = row
        self.pcol = col

        self.moves = 0
        self.gets = 0
        self.puts = 0
        self.history: List[Any] = []
        self.alive = True
        self.load = 0  # set >0 if you want initial material

    # --- helpers --------------------------------------------------------------

    def occupied(self, row: int, col: int) -> bool:
        """Is there another live bot on (row,col)?"""
        return any(o is not self and o.alive and o.row == row and o.col == col for o in self.bots)

    def _debug_pause(self, message: str):
        """Modal window that pauses until Enter is pressed."""
        root = self.board.root  # tk.Tk() provided by Board
        win = tk.Toplevel(root)
        win.title("Debug: Bot death")
        win.transient(root)
        win.grab_set()  # modal

        tk.Label(win, text=message, justify="left").pack(padx=12, pady=(12,6), anchor="w")
        tk.Label(win, text="Press Enter to continue").pack(padx=12, pady=(0,12))

        # Close on Enter or Escape
        win.bind("<Return>", lambda e: win.destroy())
        win.bind("<Escape>", lambda e: win.destroy())

        # Focus and block until destroyed
        win.focus_force()
        root.wait_window(win)

    # --- rules ----------------------------------------------------------------

    def valid(self, op: int, row: int, col: int) -> bool:
        assert not self.board.off(row, col)
        # All actions must target either current cell or a 4-neighbour
        if abs(row - self.row) + abs(col - self.col) > 1:
            return False

        cur_h = self.board.grid[self.row][self.col]
        tgt_h = self.board.grid[row][col]
        diff  = tgt_h - cur_h

        # forbid acting/moving onto occupied cells (except GET on self-cell)
        if (row, col) != (self.row, self.col) and self.occupied(row, col):
            return False

        if op == self.DIE:
            return True

        elif op == self.MOV:
            # height rule: up ≤ +1, down ≥ -2
            return -2 <= diff <= 1

        elif op == self.GET:
            # Digging allowed ONLY on the bot's current cell
            if not ENABLE_DIGGING:
                return False
            if (row, col) != (self.row, self.col):
                return False
            if tgt_h <= FLOOR:
                return False
            if self.load >= self.LIM:
                return False
            return True

        elif op == self.PUT:
            # Building allowed ONLY on adjacent cell at the SAME level as current
            if (row, col) == (self.row, self.col):
                return False
            if tgt_h >= ROOF:
                return False
            if tgt_h != cur_h:
                return False  # must match current height
            if REQUIRE_LOAD_FOR_PUT and self.load == 0:
                return False
            return True

        else:
            raise AssertionError("Unknown op")

    def surrounding(self, drow: int, dcol: int):
        trow = self.row + drow
        tcol = self.col + dcol
        if self.board.off(trow, tcol):
            return 'X'
        return self.board.grid[trow][tcol]

    def analyze(self):
        """Enumerate options and pick one by utility."""
        option: List[Tuple[int,int,int,int]] = []

        # neighbours for MOV/PUT
        delta = [(-1,0),(0,1),(1,0),(0,-1)]
        for idx, (drow, dcol) in enumerate(delta):
            trow = self.row + drow
            tcol = self.col + dcol
            if self.board.off(trow, tcol):
                continue

            if self.valid(self.MOV, trow, tcol):
                option.append((self.MOV, trow, tcol, idx))
            if self.valid(self.PUT, trow, tcol):
                option.append((self.PUT, trow, tcol, idx))

        # GET (current cell only)
        if self.valid(self.GET, self.row, self.col):
            option.append((self.GET, self.row, self.col, -1))

        # choose best by utility
        init = False
        best_index = -1
        best_score = -10**9
        for i, opt in enumerate(option):
            score = self.utility(self, opt)
            if (not init) or (score > best_score) or (score == best_score and random.randint(0,1)==1):
                init = True
                best_index = i
                best_score = score

        if not init:
            self.action = (self.DIE, -1, -1, -1)
        else:
            self.action = option[best_index]

    def execute(self):
        oper, trow, tcol, _ = self.action

        if (oper != self.DIE) and (abs(trow - self.row) + abs(tcol - self.col) > 1):
            raise AssertionError("Invalid target (not current or adjacent)")

        if oper == self.DIE:
            # Pause here to inspect death conditions
            if DEBUG_PAUSE_ON_DEATH:
                cur = self.board.grid[self.row][self.col]
                # Capture 4-neighbour heights for quick context
                n = self.board.grid[self.row-1][self.col] if not self.board.off(self.row-1, self.col) else 'X'
                e = self.board.grid[self.row][self.col+1] if not self.board.off(self.row, self.col+1) else 'X'
                s = self.board.grid[self.row+1][self.col] if not self.board.off(self.row+1, self.col) else 'X'
                w = self.board.grid[self.row][self.col-1] if not self.board.off(self.row, self.col-1) else 'X'
                msg = (
                    f"Bot '{self.name}' died at ({self.row},{self.col}).\n"
                    f"Cell={cur}  N/E/S/W={n}/{e}/{s}/{w}\n"
                    f"Moves={self.moves}  GETs={self.gets}  PUTs={self.puts}  Load={self.load}"
                )
                self._debug_pause(msg)

            self.alive = False
            self.board.draw_empty(self.row, self.col, self.fg, "#808080")
            return

        # save previous for redraw
        self.prow, self.pcol = self.row, self.col

        if oper == self.MOV:
            # re-check occupancy in case another bot moved first this tick
            if self.occupied(trow, tcol):
                return  # cancel move
            self.row, self.col = trow, tcol
            self.moves += 1

        elif oper == self.PUT:
            before = self.board.grid[trow][tcol]
            if before < ROOF and before == self.board.grid[self.row][self.col]:
                self.board.grid[trow][tcol] = before + 1
                if REQUIRE_LOAD_FOR_PUT and self.load > 0:
                    self.load -= 1
            after = self.board.grid[trow][tcol]
            assert after - before in (0, 1)
            self.board.draw_empty(trow, tcol, fg="#808080", bg="white")
            self.puts += 1

        elif oper == self.GET:
            # current cell only
            if (trow, tcol) != (self.row, self.col):
                return
            before = self.board.grid[trow][tcol]
            if ENABLE_DIGGING and before > FLOOR and self.load < self.LIM:
                self.board.grid[trow][tcol] = before - 1
                self.load += 2
            after = self.board.grid[trow][tcol]
            assert before - after in (0, 1)
            self.board.draw_empty(trow, tcol, fg="#808080", bg="white")
            self.gets += 1

