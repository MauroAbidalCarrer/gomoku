import tkinter
from typing import Literal
from itertools import product

import torch

# remove min pawns to win from cfg
from config_classes import GomokuGameConfig
from constants import DEVICE, WIN_STRIKE_DIRS, PLAYERS_NAMES, WIN_STRIKE_PATTERNS


class GomokuGame:
    def __init__(self, cfg: GomokuGameConfig):
        self.cfg = cfg
        # Holds the starting position of any winning strike.
        # Keys: direction of the strike: "horizontal", "anti_diagonal", ect..
        # Values: list of positions (which them self are lists of two elements (y and x)).
        self.winning_coords = {}
        self.current_player: Literal[1, 2] = 1
        self.winning_player = 0
        self.intersection_x = 0
        self.intersection_y = 0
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
        self.intersection_x = _pix_to_board_space(event.x, self.cfg)
        self.intersection_y = _pix_to_board_space(event.y, self.cfg)
        if self.board_state[self.intersection_y,  self.intersection_x] != 0:
            print(f"Forbiden move at {self.intersection_x} {self.intersection_y}: can't replace an exisiting pawn!")
            return
        
        self.board_state[self.intersection_y,  self.intersection_x] = self.current_player
        self.check_for_open_three()
        if self.open_three[self.current_player] >= 2:
            print(f"Forbiden move at {self.intersection_x} {self.intersection_y}: This move would make a second double three!")
            self.board_state[self.intersection_y, self.intersection_x] = 0
            self.open_three[self.current_player] -= 1
            return

        self.capture_rule()
        self.update_player_info()
        self.uppdate_winnning_vars()
        if self.winning_player != 0:
            print("=============================Player", self.winning_player,  "won!")
        else :
            self.current_player = 2 if self.current_player == 1 else 1
            self.update_turn_display()

        self.draw_board_on_canvas()
    
    def check_for_open_three(self):
        board = self.board_state
        rows, cols = board.shape
        self.count = 0
        for direction_x, direction_y in WIN_STRIKE_DIRS.values():
            for start in range(-4, 1):
                player_on_positions = []
                for i in range(5):
                    offset = start + i
                    y = self.intersection_y + offset * direction_y
                    x = self.intersection_x + offset * direction_x
                    if not (0 <= y < rows and 0 <= x < cols):
                        break
                    player_on_positions.append(board[y, x].item())

                if (
                    len(player_on_positions) == 5
                    and player_on_positions == [
                        0,
                        self.current_player,
                        self.current_player,
                        self.current_player,
                        0
                    ]
                ):
                    print("OPEN THREE detected!")
                    self.open_three[self.current_player] += 1

    def capture_rule(self):
        board = self.board_state
        for direction_x, direction_y in WIN_STRIKE_DIRS.values():
            rows, cols = board.shape
            for sign in (-1, 1):
                player_on_positions = []
                for i in range(4):
                    y = self.intersection_y + sign * i * direction_y
                    x = self.intersection_x + sign * i * direction_x
                    if not (0 <= y < rows and 0 <= x < cols):
                        break
                    player_on_positions.append(board[y, x])
                if (
                    len(player_on_positions) == 4
                    and player_on_positions[0] == self.current_player
                    and player_on_positions[1] == self.opponent
                    and player_on_positions[2] == self.opponent
                    and player_on_positions[3] == self.current_player
                ):
                    for i in range(1, 3):
                        y = self.intersection_y + sign * i * direction_y
                        x = self.intersection_x + sign * i * direction_x
                        self.board_state[y, x] = 0
                    self.captures[self.current_player] += 1
                    self.check_capture_win()
                    print("++++++++++++++++++++++++++++++++++Capture detected!  |", self.current_player, "| capture |", self.opponent, "| Stones")
                    print("boooooard : ", player_on_positions)
    
    # Might want to call this in update_winning_vars instead 
    def check_capture_win(self):
        print("----> ", self.captures)
        print("----> ", self.captures[self.current_player])
        if self.captures[self.current_player] >= 5:
            self.winning_player = self.current_player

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
            start_x = (coords[1] + 1).item() * self.cfg.cell_size
            start_y = (coords[0] + 1).item() * self.cfg.cell_size
            end_x = (coords[2] * stirke_offset + (coords[1] + 1)).item() * self.cfg.cell_size
            end_y = (coords[3] * stirke_offset + (coords[0] + 1)).item() * self.cfg.cell_size
            self.canvas.create_line(start_x, start_y, end_x, end_y, fill="red")

    def uppdate_winnning_vars(self):
        """
        Recalculates winning variables from scratch.
        Resets their previous values before determining the current values.
        """
        _, p1_n_strikes, p1_strikes = _detect_pattern(self.board_state, WIN_STRIKE_PATTERNS[1])
        _, p2_n_strikes, p2_strikes = _detect_pattern(self.board_state, WIN_STRIKE_PATTERNS[2])
        self.winning_player = torch.tensor((0, p1_n_strikes, p2_n_strikes)).argmax().item()
        self.winning_coords = torch.cat((p1_strikes, p2_strikes))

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
    for direction, locations in occurences_coords.items():
        dir_x, dir_y = WIN_STRIKE_DIRS[direction]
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


if __name__ == "__main__":
    dflt_cfg = GomokuGameConfig()
    game = GomokuGame(dflt_cfg)
    game.start_game_loop()

