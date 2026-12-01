# /// script
# requires-python = ">=3.12"
# dependencies = [
# "numpy",
#  "pandas"
# ]
# ///
import tkinter
from typing import Literal
from itertools import product

import numpy as np
import pandas as pd


N_INTERSECTIONS = 19
PX_CANVAS_SIZE = 800
CELL_SIZE = PX_CANVAS_SIZE / (N_INTERSECTIONS + 1)
PAWN_RADIUS = (CELL_SIZE * 0.75) / 2 


class GomokuGame:
    def __init__(self):
        self.board_state = _create_empty_board_state(N_INTERSECTIONS)
        root = tkinter.Tk()
        root.title("gomoku")
        root.config(bg="white")
        board_frame = tkinter.Frame(root, width=200, height=200, bg="red")
        board_frame.pack(padx=10, pady=10)
        self.create_game_canvas(board_frame)
        self.current_player: Literal[0, 1] = 0
        root.mainloop()

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def draw_board_on_canvas(self):
        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 0, PX_CANVAS_SIZE, PX_CANVAS_SIZE, width = 10)
        for i in range(N_INTERSECTIONS):
            intersection_offset = CELL_SIZE + i * CELL_SIZE
            # Vertical line
            self.canvas.create_line(
                0, intersection_offset,
                PX_CANVAS_SIZE, intersection_offset,
            )
            # Horizontal line
            self.canvas.create_line(
                intersection_offset, 0,
                intersection_offset, PX_CANVAS_SIZE,
            )
        filled_intersections = self.board_state.notna()
        print(filled_intersections)
        for x, y in product(range(N_INTERSECTIONS), range(N_INTERSECTIONS)):
            if filled_intersections.iloc[y, x] == True:
                print("pawn at", x, y)
                self.canvas.create_oval(
                    x * CELL_SIZE - PAWN_RADIUS + CELL_SIZE,
                    y * CELL_SIZE - PAWN_RADIUS + CELL_SIZE,
                    x * CELL_SIZE + PAWN_RADIUS + CELL_SIZE,
                    y * CELL_SIZE + PAWN_RADIUS + CELL_SIZE,
                    fill = "red",
                    outline = "",
                    width = PAWN_RADIUS,
                )
        self.canvas.pack()

    def on_canvas_click(self, event: tkinter.Event):
        intersection_x = _pix_to_board_space(event.x)
        intersection_y = _pix_to_board_space(event.y)
        print("clicked on pix", event.x, event.y)
        print("clicked on cell", intersection_x, intersection_y)
        self.board_state.iloc[intersection_y,  intersection_x] = self.current_player
        self.draw_board_on_canvas()
        self.current_player = 1 - self.current_player


def _pix_to_board_space(x: int) -> int:
    offset  = x - CELL_SIZE
    scaled  = offset / CELL_SIZE
    rounded = int(round(scaled))
    clamped = min(max(rounded, 0), N_INTERSECTIONS - 1)
    return clamped

def _create_empty_board_state(n_intersections: int) -> pd.DataFrame:
    return pd.DataFrame(
        data=[[None] * n_intersections for _ in range(n_intersections)],
        dtype="Int8",
    )


if __name__ == "__main__":
    GomokuGame()    