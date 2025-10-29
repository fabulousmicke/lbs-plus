# main.py
import random
import tkinter as tk
from board import Board
from bot import Bot

ROWS = 8
COLS = 8
ROOF = 8          # max ”nivå” i gridceller (används i util_trap)
TICK_MS = 250      # GUI-uppdatering

root = tk.Tk()
root.wm_title("Boxed-In competitive multi-agent game (Py3)")

board = Board(root, ROWS, COLS)

def util_trap(bot: Bot, option):
    """
    Returnera True om 'option' bedöms vara en fälla (dvs bör undvikas).
    OBS: i din originalkod fanns felindexeringar; dessa är nu fixade.
    """
    oper, trow, tcol, _ = option
    if oper == bot.MOV:
        # kolla 4-neighborhood runt målcell (trow,tcol)
        for dr, dc in [(-1,0),(0,1),(1,0),(0,-1)]:
            nr, nc = trow + dr, tcol + dc
            if not bot.board.off(nr, nc):
                diff = bot.board.grid[nr][nc] - bot.board.grid[trow][tcol]
                if -2 <= diff <= 1:
                    return False
    else:
        # summera grannar runt nuvarande position
        s = 0
        r, c = bot.row, bot.col
        if not bot.board.off(r - 1, c): s += bot.board.grid[r - 1][c]
        if not bot.board.off(r, c + 1): s += bot.board.grid[r][c + 1]   # FIX: var c-1
        if not bot.board.off(r + 1, c): s += bot.board.grid[r + 1][c]
        if not bot.board.off(r, c - 1): s += bot.board.grid[r][c - 1]
        # enkel tröskel baserat på ROOF
        if s < 4 * (ROOF - 1) - 1:
            return False
    return True

def util_random(bot: Bot, option):
    # undvik fällor
    if util_trap(bot, option):
        return -1
    return random.randint(0, 99)

def util_red(bot: Bot, option):
    return util_random(bot, option)

def util_black(bot: Bot, option):
    score = util_random(bot, option)
    o, _, _, _ = option
    if o == bot.MOV: score *= 3
    if o == bot.GET: score *= 1
    if o == bot.PUT: score *= 2
    return score

def util_blue(bot: Bot, option):
    score = util_random(bot, option)
    o, _, _, _ = option
    if o == bot.MOV: score *= 2
    if o == bot.GET: score *= 3
    if o == bot.PUT: score *= max(1, bot.load)
    return score

def util_green(bot: Bot, option):
    score = util_random(bot, option)
    o, _, _, _ = option
    if o == bot.MOV: score *= 1
    if o == bot.GET: score *= 2
    if o == bot.PUT: score *= 3
    return score

# skapa bots (lägg gärna till blue/green igen om du vill)
bot_red   = Bot('Red',   fg='white', bg='red',   utility=util_red,   board=board, row=0,        col=0)
bot_black = Bot('Black', fg='white', bg='black', utility=util_black, board=board, row=ROWS-1,   col=COLS-1)
bot_blue  = Bot('Blue',  fg='white', bg='blue',  utility=util_blue,  board=board, row=0,      col=COLS-1)
bot_green = Bot('Green', fg='white', bg='green', utility=util_green, board=board, row=ROWS-1, col=0)

def iterate():
    bots = bot_red.bots  # gemensam lista
    # analysera
    for b in bots:
        if b.alive:
            b.analyze()
    # exekvera
    for b in bots:
        if b.alive:
            b.execute()
    board.draw(bots)
    root.after(TICK_MS, iterate)

board.draw(bot_red.bots)  # första ritning
iterate()
root.mainloop()

