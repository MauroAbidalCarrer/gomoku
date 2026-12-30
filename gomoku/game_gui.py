import tkinter
from itertools import product
from typing import Literal, Callable

import torch

from gomoku.config_classes import GomokuGameConfig
from gomoku.constants import PLAYERS_NAMES, PATTERNS
from gomoku.game_engine import (
    GomokuGameEngine,
    loc_from_coord_and_off,
    ForbidenMoveException,
    _detect_pattern
)


bot_fn = Callable[[torch.Tensor, GomokuGameConfig, int],  torch.Tensor]


class GomokuGameGUI:
    def __init__(self, engine: GomokuGameEngine):
        self.engine = engine
        self.create_tkinter_gui()
    
    @property
    def cfg(self) -> GomokuGameConfig:
        return self.engine.cfg

    def create_tkinter_gui(self):
        self.players_captures: dict[int, tkinter.Label] = {}
        self.root = tkinter.Tk()
        self.root.title("gomoku")
        self.root.config(bg="#000000") # Set background color to white.
        # Tkinter frame to contain the game canvas and leave room for other GUI elements such as scores.
        main_frame = tkinter.Frame(self.root, bg="#eeeeee")
        main_frame.pack(padx=1, pady=1)
        #separate board frame from the game info frame
        self.turn_labels: dict[int, tkinter.Label] = {}
        self.create_player_info(
            self.engine.current_player,
            main_frame,
            color="#FFD166",
            side="right",
        )
        self.create_player_info(
            self.engine.opponent,
            main_frame,
            color="#FFFFFF",
            side="left",
        )
        # Game board
        board_frame = tkinter.Frame(main_frame, bg="#000000")
        board_frame.pack(side=tkinter.LEFT, padx=1)
        self.create_game_canvas(board_frame)

    def update_turn_display(self):
        self.turn_labels[self.engine.current_player].config(
            text="YOUR TURN!",
            fg="#FFD166"
        )
        self.turn_labels[self.engine.opponent].config(
            text=f"{PLAYERS_NAMES[self.engine.opponent]} PLAYER",
            fg="#FFFFFF"
        )

    def create_player_info(
            self,
            player: int,
            main_frame: tkinter.Frame,
            color: str,
            side: Literal["left", "right"],
        ):
        frame = tkinter.Frame(
            main_frame, width=350, height=800, bg="#000000"
        )
        frame.pack(side=side, padx=1, fill=tkinter.Y)
        frame.pack_propagate(False)

        self.turn_labels[player] = tkinter.Label(
            frame,
            text=f"{PLAYERS_NAMES[player]} PLAYER",
            font=("Arial", 30, "bold"),
            fg=color,
            bg="#252525"
        )
        self.turn_labels[player].pack(pady=25)

        self.players_captures[player] = tkinter.Label(
            frame,
            text=f"Captures: {self.engine.captures[1]} / 5",
            font=("Arial", 25),
            fg="#E0E0E0",
            bg="#252525"
        )
        self.players_captures[player].pack(pady=10)

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        
    def update_display(self):
        self.update_player_info()
        self.draw_board_on_canvas()
        self.draw_allowed_moves()
        self.draw_potential_n_open_threes()
        self.update_turn_display()

    def update_player_info(self):
        self.players_captures[1].config(text=f"Captures: {self.engine.captures[1]} / 5")
        self.players_captures[-1].config(text=f"Captures: {self.engine.captures[-1]} / 5")

    def draw_board_on_canvas(self):
        """
        Fully redraws the canvas from scratch.
        Can be called at any time without relying on existing canvas elements.
        """
        self.canvas.delete("all")
        self.draw_board_grid()
        self.draw_pawns()
        self.draw_winning_strikes()
        #self.draw_allowed_moves()
        self.canvas.pack()

    def draw_board_grid(self):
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

    def draw_pawns(self):
        filled_intersections = self.engine.board_state != 0
        n_inters_range = range(self.cfg.n_intersections)
        for x, y in product(n_inters_range, n_inters_range):
            if filled_intersections[y, x] == True:
                self.canvas.create_oval(
                    x * self.cfg.cell_size - self.cfg.pawn_radius + self.cfg.cell_size,
                    y * self.cfg.cell_size - self.cfg.pawn_radius + self.cfg.cell_size,
                    x * self.cfg.cell_size + self.cfg.pawn_radius + self.cfg.cell_size,
                    y * self.cfg.cell_size + self.cfg.pawn_radius + self.cfg.cell_size,
                    fill = "white" if self.engine.board_state[y, x] == 1 else "black",
                    outline = "",
                    width = self.cfg.pawn_radius,
                )

    def draw_winning_strikes(self):
        strike_offset = self.cfg.min_pawns_in_a_row_to_win - 1
        winning_coords = self.engine.winning_coords + torch.tensor([1, 1, 0, 0], device=self.engine.winning_coords.device)
        for coords in winning_coords:
            start_x = coords[1].item() * self.cfg.cell_size
            start_y = coords[0].item() * self.cfg.cell_size
            # have to reverse end_y and end_x bc idk why tbh
            end_y, end_x = (loc_from_coord_and_off(coords, strike_offset) * self.cfg.cell_size).tolist()
            self.canvas.create_line(start_x, start_y, end_x, end_y, fill="red")

    def draw_allowed_moves(self):
        allowed_moves = self.engine.allowed_moves
        cell_size = self.cfg.cell_size
        half_cell_size = self.cfg.cell_size / 2
        for x, y in product(range(self.cfg.n_intersections), range(self.cfg.n_intersections)):
            if allowed_moves[y, x]:
                self.canvas.create_oval(
                    x * cell_size + half_cell_size, y * cell_size + half_cell_size,
                    x * cell_size + half_cell_size * 3, y * cell_size + half_cell_size * 3, # This is dumb I know...
                    fill="",
                    outline="green",
                )

    def draw_forbiden_move(self, exception: ForbidenMoveException):
        cell_size = self.cfg.cell_size
        half_cell_size = self.cfg.cell_size / 2
        self.canvas.create_oval(
            exception.move[1].item() * cell_size + half_cell_size,
            exception.move[0].item() * cell_size + half_cell_size,
            exception.move[1].item() * cell_size + half_cell_size * 3,
            exception.move[0].item() * cell_size + half_cell_size * 3,
            fill="",
            outline="red",
        )

    def draw_open_threes(self):
        for player in (-1, 1):
            pattern = player * PATTERNS["open_three"]
            _, n_open_threes, open_three_coords = _detect_pattern(self.engine.board_state, pattern)
            print(f"Player {player} has {n_open_threes} open threes at coords: {open_three_coords}.")
            for coords in open_three_coords:
                start_x = coords[1].item() * self.cfg.cell_size
                start_y = coords[0].item() * self.cfg.cell_size
                # have to reverse end_y and end_x bc idk why tbh
                end_y, end_x = (loc_from_coord_and_off(coords, 2) * self.cfg.cell_size).tolist()
                self.canvas.create_line(start_x, start_y, end_x, end_y, fill="blue")

    def draw_potential_n_open_threes(self):
        n_open_threes = self.engine.get_n_open_threes_after_move()
        for x, y in product(range(self.cfg.n_intersections), range(self.cfg.n_intersections)):
            self.canvas.create_text(
                x * self.cfg.cell_size + self.cfg.cell_size,
                y * self.cfg.cell_size + self.cfg.cell_size,
                text=str(n_open_threes[y, x].item()),
                fill="red",
            )

def pix_to_board_space(x: int, cfg: GomokuGameConfig) -> int:
    """Returns the closest index in the board grid along an axis."""
    offset  = x - cfg.cell_size
    scaled  = offset / cfg.cell_size
    rounded = int(round(scaled))
    clamped = min(max(rounded, 0), cfg.n_intersections - 1)
    return clamped
