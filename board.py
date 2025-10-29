# board.py
import tkinter as tk
from typing import List, Tuple, Dict

class Board:
    """Canvas-based board with square cells and grid lines."""

    def __init__(self, root: tk.Tk, rows: int, cols: int, cell_size: int = 44, margin: int = 8):
        self.root = root
        self.rows = rows
        self.cols = cols
        self.grid: List[List[int]] = [[0] * cols for _ in range(rows)]  # start at 0
        self.initialized = False

        self.cell = cell_size
        self.margin = margin
        self.w = margin * 2 + cols * cell_size
        self.h = margin * 2 + rows * cell_size

        # canvas for cells
        self.canvas = tk.Canvas(root, width=self.w, height=self.h, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nw")

        # simple side panel for bot status
        self.panel = tk.Frame(root)
        self.panel.grid(row=0, column=1, padx=12, sticky="nw")
        self.bot_labels: Dict[int, tk.Label] = {}

        # cache of canvas item ids per cell: (rect_id, text_id)
        self.items: List[List[Tuple[int, int]]] = [[(-1, -1) for _ in range(cols)] for _ in range(rows)]

        # draw static grid once
        self._draw_grid_lines()

    # --- geometry helpers ---
    def _rc_to_xy(self, r: int, c: int) -> Tuple[int, int, int, int]:
        x0 = self.margin + c * self.cell
        y0 = self.margin + r * self.cell
        x1 = x0 + self.cell
        y1 = y0 + self.cell
        return x0, y0, x1, y1

    def _draw_grid_lines(self):
        # light grid lines on top (optional; rectangle outlines also form a grid)
        for r in range(self.rows + 1):
            y = self.margin + r * self.cell
            self.canvas.create_line(self.margin, y, self.margin + self.cols * self.cell, y, fill="#d0d0d0")
        for c in range(self.cols + 1):
            x = self.margin + c * self.cell
            self.canvas.create_line(x, self.margin, x, self.margin + self.rows * self.cell, fill="#d0d0d0")

    # --- API used by your game loop ---
    def off(self, row: int, col: int) -> bool:
        if row < 0 or row >= self.rows: return True
        if col < 0 or col >= self.cols: return True
        if self.grid[row][col] == 0xF:  # if you still want "15 = wall"
            return True
        return False

    def inc(self, row: int, col: int):
        if self.off(row, col): return
        self.grid[row][col] += 1

    def _draw_cell(self, r: int, c: int, fg: str, bg: str):
        x0, y0, x1, y1 = self._rc_to_xy(r, c)

        rect_id, text_id = self.items[r][c]
        value = self.grid[r][c]

        if rect_id == -1:
            rect_id = self.canvas.create_rectangle(
                x0, y0, x1, y1,
                fill=bg, outline="#808080", width=1  # outline = grid box
            )
            text_id = self.canvas.create_text(
                (x0 + x1) // 2, (y0 + y1) // 2,
                text=f"{value:x}",
                fill=fg,
                font=("TkFixedFont", max(10, int(self.cell*0.35)))  # monospace-ish, scales with cell
            )
            self.items[r][c] = (rect_id, text_id)
        else:
            self.canvas.itemconfigure(rect_id, fill=bg)
            self.canvas.itemconfigure(text_id, text=f"{value:x}", fill=fg)

    def draw_bot(self, bot):
        # current cell highlighted with bot color and text in fg
        self._draw_cell(bot.row, bot.col, bot.fg, bot.bg)

        # side panel status
        if bot.index not in self.bot_labels:
            lbl = tk.Label(self.panel, anchor="w")
            lbl.grid(row=bot.index, column=0, sticky="w")
            self.bot_labels[bot.index] = lbl

        self.bot_labels[bot.index].configure(
            text=f"{bot.name:6s}  ({bot.row:2d},{bot.col:2d})  "
                 f"M:{bot.moves:3d}  G:{bot.gets:3d}  P:{bot.puts:3d}  L:{bot.load:3d}",
            fg=bot.fg, bg=bot.bg
        )

    def draw_empty(self, row: int, col: int, fg: str, bg: str):
        # background cell (white) with hex value in small gray
        self._draw_cell(row, col, fg=fg, bg=bg)

    def draw_initialize(self, bots: List):
        # paint all cells as neutral board first
        for r in range(self.rows):
            for c in range(self.cols):
                self._draw_cell(r, c, fg="#808080", bg="white")
        # paint bots
        for b in bots:
            if b.alive:
                self.draw_bot(b)

    def draw_update(self, bots: List):
        for b in bots:
            if not b.alive:
                # mark dead cell as gray
                self._draw_cell(b.row, b.col, fg=b.fg, bg="#c0c0c0")
            else:
                # draw current and clear previous
                self.draw_bot(b)
                if (b.prow, b.pcol) != (b.row, b.col):
                    self._draw_cell(b.prow, b.pcol, fg="#808080", bg="white")

    def draw(self, bots: List):
        if self.initialized:
            self.draw_update(bots)
        else:
            self.initialized = True
            self.draw_initialize(bots)

