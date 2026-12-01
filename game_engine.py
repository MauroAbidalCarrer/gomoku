import tkinter
from typing import Literal
from itertools import product
from dataclasses import dataclass

import pandas as pd



# N_INTERSECTIONS = 19
# PX_CANVAS_SIZE = 800
# CELL_SIZE = PX_CANVAS_SIZE / (N_INTERSECTIONS + 1)
# PAWN_RADIUS = (CELL_SIZE * 0.75) / 2 

@dataclass
class GomokuGameConfig:
    n_intersections = 19
    px_canvas_size  = 800
    pawn_radius_ratio = 0.75
    
    def __post_init__(self):
        self.cell_size = self.px_canvas_size / (self.n_intersections + 1)    
        self.pawn_radius = (self.cell_size * self.pawn_radius_ratio) / 2

class GomokuGame:
    def __init__(self, cfg: GomokuGameConfig):
        self.cfg = cfg
        self.board_state = _create_empty_board_state(self.cfg.n_intersections)
        self.root = tkinter.Tk()
        self.root.title("gomoku")
        self.root.config(bg="white")
        board_frame = tkinter.Frame(self.root, width=200, height=200, bg="red")
        board_frame.pack(padx=10, pady=10)
        self.create_game_canvas(board_frame)
        self.current_player: Literal[0, 1] = 0
    
    def start_game_loop(self):
        self.root.mainloop()

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def draw_board_on_canvas(self):
        self.canvas.delete("all")
        self.canvas.create_rectangle(
            0, 0,
            self.cfg.px_canvas_size, self.cfg.px_canvas_size,
            width = 10,
        )
        for i in range(self.cfg.n_intersections):
            intersection_offset = self.cfg.cell_size + i * self.cfg.cell_size
            # Vertical lines
            self.canvas.create_line(
                0, intersection_offset,
                self.cfg.px_canvas_size, intersection_offset,
            )
            # Horizontal lines
            self.canvas.create_line(
                intersection_offset, 0,
                intersection_offset, self.cfg.px_canvas_size,
            )
        filled_intersections = self.board_state.notna()
        n_inters_range = range(self.cfg.n_intersections)
        for x, y in product(n_inters_range, n_inters_range):
            if filled_intersections.iloc[y, x] == True:
                self.canvas.create_oval(
                    x * self.cfg.cell_size - self.cfg.pawn_radius + self.cfg.cell_size,
                    y * self.cfg.cell_size - self.cfg.pawn_radius + self.cfg.cell_size,
                    x * self.cfg.cell_size + self.cfg.pawn_radius + self.cfg.cell_size,
                    y * self.cfg.cell_size + self.cfg.pawn_radius + self.cfg.cell_size,
                    fill = "red",
                    outline = "",
                    width = self.cfg.pawn_radius,
                )
        self.canvas.pack()

    def on_canvas_click(self, event: tkinter.Event):
        intersection_x = _pix_to_board_space(event.x, self.cfg)
        intersection_y = _pix_to_board_space(event.y, self.cfg)
        self.board_state.iloc[intersection_y,  intersection_x] = self.current_player
        self.draw_board_on_canvas()
        self.current_player = 1 - self.current_player


def _pix_to_board_space(x: int, cfg: GomokuGameConfig) -> int:
    offset  = x - cfg.cell_size
    scaled  = offset / cfg.cell_size
    rounded = int(round(scaled))
    clamped = min(max(rounded, 0), cfg.n_intersections - 1)
    return clamped

def _create_empty_board_state(n_intersections: int) -> pd.DataFrame:
    return pd.DataFrame(
        data=[[None] * n_intersections for _ in range(n_intersections)],
        dtype="Int8",
    )


if __name__ == "__main__":
    dflt_cfg = GomokuGameConfig()
    game = GomokuGame(dflt_cfg)
    game.start_game_loop()