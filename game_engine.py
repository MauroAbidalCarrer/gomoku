import tkinter
from typing import Literal
from itertools import product
from dataclasses import dataclass

import torch
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DIRS = {
    "horizontal":  (1, 0),
    "vertical":  (0, 1),
    "diagonal":  (1, 1),
    "anti_diagonal":  (1, -1),
}

@dataclass
class GomokuGameConfig:
    n_intersections = 19
    px_canvas_size  = 800
    pawn_radius_ratio = 0.5
    min_pawns_in_a_row_to_win = 5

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
        self.current_player: Literal[1, 2] = 1
        self.winnig_locations = {}
        self.winning_player = 0
        
    def start_game_loop(self):
        self.root.mainloop()

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def on_canvas_click(self, event: tkinter.Event):
        intersection_x = _pix_to_board_space(event.x, self.cfg)
        intersection_y = _pix_to_board_space(event.y, self.cfg)
        self.board_state[intersection_y,  intersection_x] = self.current_player
        self.draw_board_on_canvas()
        self.current_player = 2 if self.current_player == 1 else 1
        self.update_winning_vars(1)
        self.update_winning_vars(2)
        if self.winning_player != 0:
            print("Player", self.winning_player,  "won!")
            print("winning locations:", self.winnig_locations, sep="\n")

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
        filled_intersections = self.board_state != 0
        n_inters_range = range(self.cfg.n_intersections)
        for x, y in product(n_inters_range, n_inters_range):
            if filled_intersections[y, x] == True:
                self.canvas.create_oval(
                    x * self.cfg.cell_size - self.cfg.pawn_radius + self.cfg.cell_size,
                    y * self.cfg.cell_size - self.cfg.pawn_radius + self.cfg.cell_size,
                    x * self.cfg.cell_size + self.cfg.pawn_radius + self.cfg.cell_size,
                    y * self.cfg.cell_size + self.cfg.pawn_radius + self.cfg.cell_size,
                    fill = "white" if self.board_state[y, x] == 1 else "black",
                    outline = "",
                    width = self.cfg.pawn_radius,
                )
        self.canvas.pack()

    def update_winning_vars(self, player: int):
        n = self.cfg.min_pawns_in_a_row_to_win
        board = self.board_state.numpy()
        horizontal = sliding_window_view(board, n, axis=1)                  # [columns, window, n]
        vertical = sliding_window_view(board, n, axis=0)                    # [window, rows, n, n]
        windows = sliding_window_view(board, (n, n))                        # [n_windows, n_windows, n, n]
        diagonal = np.diagonal(windows, axis1=-2, axis2=-1)                 # [n_windows, n_windows, n]
        anti_diagonal = np.diagonal(windows[..., ::-1], axis1=-2, axis2=-1) # [n_windows, n_windows, n]
        winning_strikes = {
            "horizontal": np.all(horizontal == player, axis=-1),
            "vertical": np.all(vertical == player, axis=-1),
            "diagonal": np.all(diagonal == player, axis=-1),
            "anti_diagonal": np.all(anti_diagonal == player, axis=-1),
        }
        player_won = any(map(lambda x: np.any(x), winning_strikes.values()))
        if player_won:
            self.winning_player = player
        winning_locations = {k: np.argwhere(v) for k, v in winning_strikes.items()}
        self.winnig_locations |= winning_locations


def _pix_to_board_space(x: int, cfg: GomokuGameConfig) -> int:
    offset  = x - cfg.cell_size
    scaled  = offset / cfg.cell_size
    rounded = int(round(scaled))
    clamped = min(max(rounded, 0), cfg.n_intersections - 1)
    return clamped

def _create_empty_board_state(n_intersections: int) -> torch.Tensor:
    return torch.zeros(
        n_intersections, n_intersections,
        device=DEVICE,
        dtype=torch.uint8,
    )


if __name__ == "__main__":
    dflt_cfg = GomokuGameConfig()
    game = GomokuGame(dflt_cfg)
    game.start_game_loop()