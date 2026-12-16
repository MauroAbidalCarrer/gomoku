import tkinter
from typing import Literal
from itertools import product

import torch

# remove min pawns to win from cfg
from gomoku.config_classes import GomokuGameConfig
from gomoku.constants import DEVICE, WIN_STRIKE_DIRS, PLAYERS_NAMES, PATTERNS


class ForbidenMoveException(Exception):
    """Exception raised for custom error scenarios."""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)

class GomokuGame:
    def __init__(self, cfg: GomokuGameConfig):
        self.cfg = cfg
        # Holds the starting position of any winning strike.
        # Keys: direction of the strike: "horizontal", "anti_diagonal", ect..
        # Values: list of positions (which them self are lists of two elements (y and x)).
        self.winning_coords = torch.empty(0, 4, device=DEVICE, dtype=torch.long)
        self.current_player: Literal[1, 2] = 1
        self.winning_player = 0
        self.captures = {
            1: 0,
            2: 0
        }
        self.open_three = {
            1: 0,
            2: 0
        }
        
        self.board_state = _create_empty_board_state(self.cfg.n_intersections)
        self.root = tkinter.Tk()
        self.root.title("gomoku")
        self.root.config(bg="#000000") # Set background color to white.
        # Tkinter frame to contain the game canvas and leave room for other GUI elements such as scores.
        # main frame
        main_frame = tkinter.Frame(self.root, bg="#eeeeee")
        main_frame.pack(padx=1, pady=1)
        #separate board frame from the game info frame
        self.players_captures: dict[int, tkinter.Label] = {}
        self.turn_labels: dict[int, tkinter.Label] = {}
        self.create_player_info(
            self.current_player,
            main_frame,
            color="#FFD166",
            side="right",
        )
        self.create_player_info(
            self.opponent,
            main_frame,
            color="#FFFFFF",
            side="left",
        )

        # Game board
        board_frame = tkinter.Frame(main_frame, bg="#000000")
        board_frame.pack(side=tkinter.LEFT, padx=1)

        # Create the board
        self.create_game_canvas(board_frame)
    
    @property
    def opponent(self) -> int:
        return 1 if self.current_player == 2 else 2

    def update_turn_display(self):
        self.turn_labels[self.current_player].config(
            text="YOUR TURN!",
            fg="#FFD166"
        )
        self.turn_labels[self.opponent].config(
            text=f"{PLAYERS_NAMES[self.opponent]} PLAYER",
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
            text=f"Captures: {self.captures[1]} / 5",
            font=("Arial", 25),
            fg="#E0E0E0",
            bg="#252525"
        )
        self.players_captures[player].pack(pady=10)

    def update_player_info(self):
        self.players_captures[1].config(text=f"Captures: {self.captures[1]} / 5")
        self.players_captures[2].config(text=f"Captures: {self.captures[2]} / 5")

    def start_game_loop(self):
        self.root.mainloop()

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def on_canvas_click(self, event: tkinter.Event):
        move_pos = torch.Tensor([
            _pix_to_board_space(event.y, self.cfg),
            _pix_to_board_space(event.x, self.cfg),],
        ).to(dtype=torch.long)
        try:
            self.play_move(move_pos)
        except ForbidenMoveException as e:
            print(e)
        self.draw_board_on_canvas()

    def play_move(self, move_pos: torch.Tensor):
        if self.winning_player != 0:
            raise ForbidenMoveException("Can't play when the game is already finished!")
        if self.board_state[move_pos[0],  move_pos[1]] != 0:
            raise ForbidenMoveException(f"Forbiden move at {move_pos[0]} {move_pos[1]}: can't replace an exisiting pawn!")
        self.board_state[move_pos[0],  move_pos[1]] = self.current_player
        self.check_for_open_threes()
        if self.open_three[self.current_player] >= 2:
            self.board_state[move_pos[0], move_pos[1]] = 0
            self.open_three[self.current_player] -= 1
            raise ForbidenMoveException(f"Forbiden move at {move_pos[0]} {move_pos[1]}: This move would make a second open three!")
        self.capture_rule()
        self.update_player_info()
        self.uppdate_winnning_vars()
        if self.winning_player != 0:
            print("PLAYER", self.winning_player, "WON!")
        else :
            self.current_player = 2 if self.current_player == 1 else 1
            self.update_turn_display()



    def check_for_open_threes(self):
        for player, pattern in PATTERNS["open_three"].items():
            _, n_open_threes, _ = _detect_pattern(self.board_state, pattern)
            if n_open_threes:
                print(f"Player {player} has {n_open_threes} open threes.")
            self.open_three[player] = n_open_threes

    def capture_rule(self):
        for player, pattern in PATTERNS["capture"].items():
            _, n_captures, capture_coords = _detect_pattern(self.board_state, pattern)
            self.captures[player] += n_captures
            for coord in capture_coords:
                for off in range(1, 3):
                    pawn_coords = loc_from_coord_and_off(coord, off)
                    self.board_state[pawn_coords[0], pawn_coords[1]] = 0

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

    def draw_winning_strikes(self):
        stirke_offset = self.cfg.min_pawns_in_a_row_to_win - 1
        for coords in self.winning_coords:
            coords[:2] += 1
            start_x = coords[1].item() * self.cfg.cell_size
            start_y = coords[0].item() * self.cfg.cell_size
            # have to reverse end_y and end_x bc idk why tbh
            end_y, end_x = (loc_from_coord_and_off(coords, stirke_offset) * self.cfg.cell_size).tolist()
            self.canvas.create_line(start_x, start_y, end_x, end_y, fill="red")

    def uppdate_winnning_vars(self):
        """
        Recalculates winning variables from scratch.
        Resets their previous values before determining the current values.
        """
        _, p1_n_strikes, p1_strikes = _detect_pattern(self.board_state, PATTERNS["win_strike"][1])
        _, p2_n_strikes, p2_strikes = _detect_pattern(self.board_state, PATTERNS["win_strike"][2])
        self.winning_player = torch.tensor((0, p1_n_strikes, p2_n_strikes)).argmax().item()
        self.winning_coords = torch.cat((p1_strikes, p2_strikes))
        for player in range(1, 3):
            if self.captures[player] >= 5:
                print(f"Player {player} has more 4 captures.")
                self.winning_player = self.current_player

def _detect_pattern(
    board_state: torch.Tensor,
    pattern: torch.Tensor,
) -> tuple[bool, int, torch.Tensor]:
    """
    Look for a pattern and return its occurrence locations.
    Returns:
        tuple:  
            pattern_found_flag: bool  
            n_occurrences: int  
            locations: Tensor of shape [n_occurrences, 4], columns [start_x, start_y, dir_x, dir_y].  
    """
    n = len(pattern)
    windows = board_state.unfold(0, n, 1).unfold(1, n, 1)
    views = {
        "horizontal": board_state.unfold(1, n, 1),
        "vertical": board_state.unfold(0, n, 1),
        "diagonal": windows.diagonal(dim1=-2, dim2=-1),
        "anti_diagonal": windows.flip(-1).diagonal(dim1=-2, dim2=-1),
    }
    get_occ_coords = lambda v: v.eq(pattern).all(dim=-1).argwhere()
    occurences_coords = {k: get_occ_coords(v) for k, v in views.items()}
    occurences_coords["anti_diagonal"][:, 0] += n - 1
    coords = []
    for dir_name, locations in occurences_coords.items():
        dir_x, dir_y = WIN_STRIKE_DIRS[dir_name]
        directions = (
            torch.tensor([dir_x, dir_y], device=locations.device, dtype=locations.dtype)
            .expand(locations.shape[0], -1)
        )
        coords.append(torch.cat((locations, directions), dim=1))
    coords = torch.cat(coords)
    return len(coords) > 0, len(coords), coords

def _pix_to_board_space(x: int, cfg: GomokuGameConfig) -> int:
    """Returns the closest index in the board grid along an axis."""
    offset  = x - cfg.cell_size
    scaled  = offset / cfg.cell_size
    rounded = int(round(scaled))
    clamped = min(max(rounded, 0), cfg.n_intersections - 1)
    return clamped

def _create_empty_board_state(n_intersections: int) -> torch.Tensor:
    """
    Generates an empty representation of the game board state as a zeroed matrix.
    Note that the x and y must be used  in reverse: state[y, x] instead of [x, y].
    """
    return torch.zeros(
        n_intersections, n_intersections,
        device=DEVICE,
        dtype=torch.uint8,
    )

def loc_from_coord_and_off(coord: torch.Tensor, off: int) -> torch.Tensor:
    return coord[:2] + coord[2:] * off


if __name__ == "__main__":
    dflt_cfg = GomokuGameConfig()
    game = GomokuGame(dflt_cfg)
    game.start_game_loop()
