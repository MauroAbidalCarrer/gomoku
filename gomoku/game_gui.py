import tkinter
from typing import Literal
from itertools import product

import torch

from gomoku.config_classes import GomokuGameConfig
from gomoku.constants import PLAYERS_NAMES
from gomoku.game_engine import (
    GomokuGame,
    ForbidenMoveException,
    loc_from_coord_and_off,
    _create_empty_board_state
)


class GomokuGameGUI:
    def __init__(self, game_cfg: GomokuGameConfig):
        self.engine = GomokuGame(game_cfg)
        self.create_tkinter_gui()

    def create_tkinter_gui(self):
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
        self.board_frame = tkinter.Frame(main_frame, bg="#000000")
        self.board_frame.pack(side=tkinter.LEFT, padx=1)
        self.create_game_canvas(self.board_frame)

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

        self.engine.players_captures[player] = tkinter.Label(
            frame,
            text=f"Captures: {self.engine.captures[1]} / 5",
            font=("Arial", 25),
            fg="#E0E0E0",
            bg="#252525"
        )
        self.engine.players_captures[player].pack(pady=10)

    def start_game_loop(self):
        self.root.mainloop()

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        self.canvas.bind("<Motion>", self.on_mouse_motion)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def on_mouse_motion(self, event: tkinter.Event):
        self.canvas.delete("shadow")
        x = _pix_to_board_space(event.x, self.engine.cfg)
        y = _pix_to_board_space(event.y, self.engine.cfg)
        if self.engine.board_state[y,  x] == 0:
            self.canvas.create_oval(
                        x * self.engine.cfg.cell_size - self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                        y * self.engine.cfg.cell_size - self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                        x * self.engine.cfg.cell_size + self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                        y * self.engine.cfg.cell_size + self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                        fill = "white" if self.engine.current_player == 1 else "black",
                        outline = "",
                        width = self.engine.cfg.pawn_radius,
                        tags="shadow"
                    )

    def on_canvas_click(self, event: tkinter.Event):
        move_pos = torch.Tensor([
            _pix_to_board_space(event.y, self.engine.cfg),
            _pix_to_board_space(event.x, self.engine.cfg),],
        ).to(dtype=torch.long)
        try:
            self.engine.play_move(move_pos)
        except ForbidenMoveException as e:
            print(e)
        # self.update_player_info()
        if self.engine.winning_player != 0:
            self.draw_board_on_canvas()
            self.show_winner_window()
            return
        self.engine.current_player = self.engine.opponent
        self.update_turn_display()
        self.draw_board_on_canvas()

    def show_winner_window(self):
        self.canvas.unbind("<Motion>")
        self.canvas.unbind("<Button-1>")
        self.winner_frame = tkinter.Frame(
            self.board_frame,
            bg="#252525"
        )
        self.winner_frame.pack(side=tkinter.BOTTOM, fill=tkinter.X, pady=10)

        tkinter.Label(
            self.winner_frame,
            text=f"🎉 CONGRATULATIONS! {PLAYERS_NAMES[self.engine.winning_player]} WINS! 🎊",
            font=("Arial", 40, "bold"),
            fg="#FFD166",
            bg="#252525"
        ).pack(pady=10)

        tkinter.Button(
            self.winner_frame,
            text="Restart",
            font=("Arial", 40, "bold"),
            command=self.restart_game
        ).pack(pady=10)

    def restart_game(self):
        self.engine.board_state = _create_empty_board_state(self.engine.cfg.n_intersections)
        self.engine.current_player = 1
        self.engine.winning_player = 0
        self.engine.captures = {1: 0, -1: 0}
        self.engine.open_three = {1: 0, -1: 0}
        self.engine.winning_coords = torch.empty(
            0, 4,
            device=self.engine.winning_coords.device,
            dtype=torch.long
        )
        self.winner_frame.destroy()
        self.canvas.bind("<Motion>", self.on_mouse_motion)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.draw_board_on_canvas()
        self.update_player_info()
        self.update_turn_display()

    def update_player_info(self):
        self.engine.players_captures[1].config(text=f"Captures: {self.engine.captures[1]} / 5")
        self.engine.players_captures[-1].config(text=f"Captures: {self.engine.captures[-1]} / 5")

    def draw_board_on_canvas(self):
        """
        Fully redraws the canvas from scratch.
        Can be called at any time without relying on existing canvas elements.
        """
        self.canvas.delete("all")
        self.draw_board_grid()
        self.draw_pawns()
        self.draw_winning_strikes()
        self.canvas.pack()

    def draw_board_grid(self):
        self.canvas.create_rectangle(
            0, 0,
            self.engine.cfg.px_canvas_size, self.engine.cfg.px_canvas_size,
            width = 10,
        )
        for i in range(self.engine.cfg.n_intersections):
            intersection_offset = self.engine.cfg.cell_size + i * self.engine.cfg.cell_size
            # Vertical lines
            self.canvas.create_line(
                0, intersection_offset,
                self.engine.cfg.px_canvas_size, intersection_offset,
            )
            # Horizontal lines
            self.canvas.create_line(
                intersection_offset, 0,
                intersection_offset, self.engine.cfg.px_canvas_size,
            )

    def draw_pawns(self):
        filled_intersections = self.engine.board_state != 0
        n_inters_range = range(self.engine.cfg.n_intersections)
        for x, y in product(n_inters_range, n_inters_range):
            if filled_intersections[y, x] == True:
                self.canvas.create_oval(
                    x * self.engine.cfg.cell_size - self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                    y * self.engine.cfg.cell_size - self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                    x * self.engine.cfg.cell_size + self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                    y * self.engine.cfg.cell_size + self.engine.cfg.pawn_radius + self.engine.cfg.cell_size,
                    fill = "white" if self.engine.board_state[y, x] == 1 else "black",
                    outline = "",
                    width = self.engine.cfg.pawn_radius,
                )

    def draw_winning_strikes(self):
        stirke_offset = self.engine.cfg.min_pawns_in_a_row_to_win - 1
        winning_coords = self.engine.winning_coords + torch.tensor([1, 1, 0, 0], device=self.engine.winning_coords.device)
        for coords in winning_coords:
            # coords[:2] += 1
            start_x = coords[1].item() * self.engine.cfg.cell_size
            start_y = coords[0].item() * self.engine.cfg.cell_size
            # have to reverse end_y and end_x bc idk why tbh
            end_y, end_x = (loc_from_coord_and_off(coords, stirke_offset) * self.engine.cfg.cell_size).tolist()
            self.canvas.create_line(start_x, start_y, end_x, end_y, fill="red")

def _pix_to_board_space(x: int, cfg: GomokuGameConfig) -> int:
    """Returns the closest index in the board grid along an axis."""
    offset  = x - cfg.cell_size
    scaled  = offset / cfg.cell_size
    rounded = int(round(scaled))
    clamped = min(max(rounded, 0), cfg.n_intersections - 1)
    return clamped


if __name__ == "__main__":
    game_cfg = GomokuGameConfig()
    game = GomokuGameGUI(game_cfg)
    game.start_game_loop()
