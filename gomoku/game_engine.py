import tkinter
from typing import Literal
from itertools import product

import torch

from constants import DEVICE, WIN_STRIKE_DIRS
from config_classes import GomokuGameConfig


class GomokuGame:
    def __init__(self, cfg: GomokuGameConfig):
        self.cfg = cfg
        # Holds the starting position of any winning strike.
        # Keys: direction of the strike: "horizontal", "anti_diagonal", ect..
        # Values: list of positions (which them self are lists of two elements (y and x)).
        self.winning_locations = {}
        self.current_player: Literal[1, 2] = 1
        self.winning_player = 0
        self.intersection_x = 0
        self.intersection_y = 0
        self.opponent = 0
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
        # White player
        self.white_frame = tkinter.Frame(
            main_frame, width=350, height=800, bg="#000000"
        )
        self.white_frame.pack(side=tkinter.LEFT, padx=1, fill=tkinter.Y)
        self.white_frame.pack_propagate(False)

        # Game board
        board_frame = tkinter.Frame(main_frame, bg="#000000")
        board_frame.pack(side=tkinter.LEFT, padx=1)

        # Black player
        self.black_frame = tkinter.Frame(
            main_frame, width=350, height=800, bg="#000000"
        )
        self.black_frame.pack(side=tkinter.LEFT, padx=1, fill=tkinter.Y)
        self.black_frame.pack_propagate(False)


        # board_frame = tkinter.Frame(self.root, width=200, height=200, bg="red")
        # board_frame.pack(padx=10, pady=10)

        # Create the board
        self.create_game_canvas(board_frame)
        self.create_player_info()
        self.directions = [
            (0, 1),   # Horizontal
            (1, 0),   # Vertical
            (1, 1),   # Diagonal
            (1, -1),  # Anti-diagonal
        ]

    def update_turn_display(self):
        if self.current_player == 1:
            self.white_turn_label.config(
                text="YOUR TURN!",
                fg="#FFD166"
            )
            self.black_turn_label.config(
                text="BLACK PLAYER",
                fg="#FFFFFF"
            )
        else:
            self.black_turn_label.config(
                text="YOUR TURN!",
                fg="#FFD166"
            )
            self.white_turn_label.config(
                text="WHITE PLAYER",
                fg="#FFFFFF"
            )

    def create_player_info(self):
        self.white_turn_label = tkinter.Label(
            self.white_frame,
            text="WHITE PLAYER",
            font=("Arial", 30, "bold"),
            fg="#FFD166" if self.current_player == 1 else "#FFFFFF",
            bg="#252525"
        )
        self.white_turn_label.pack(pady=25)

        self.white_captures = tkinter.Label(
            self.white_frame,
            text=f"Captures: {self.captures[1]} / 5",
            font=("Arial", 25),
            fg="#E0E0E0",
            bg="#252525"
        )
        self.white_captures.pack(pady=10)
        self.black_turn_label = tkinter.Label(
            self.black_frame,
            text="BLACK PLAYER",
            font=("Arial", 30, "bold"),
            fg="#FFD166" if self.current_player == 2 else "#FFFFFF",
            bg="#252525"
        )
        self.black_turn_label.pack(pady=25)

        self.black_captures = tkinter.Label(
            self.black_frame,
            text=f"Captures: {self.captures[2]} / 5",
            font=("Arial", 25),
            fg="#E0E0E0",
            bg="#252525"
        )
        self.black_captures.pack(pady=10)

    def update_player_info(self):
        self.white_captures.config(
            text=f"Captures: {self.captures[1]} / 5"
        )
        self.black_captures.config(
            text=f"Captures: {self.captures[2]} / 5"
        )

    def start_game_loop(self):
        self.root.mainloop()

    def create_game_canvas(self, parent: tkinter.Tk) -> tkinter.Canvas:
        self.canvas = tkinter.Canvas(parent, width=800, height=800)
        self.draw_board_on_canvas()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def on_canvas_click(self, event: tkinter.Event):
        self.intersection_x = _pix_to_board_space(event.x, self.cfg)
        self.intersection_y = _pix_to_board_space(event.y, self.cfg)
        if self.board_state[self.intersection_y,  self.intersection_x] == 0:
            self.board_state[self.intersection_y,  self.intersection_x] = self.current_player

        # self.check_double_three_rule()
        self.forbidden_or_not()
        self.capture_rule()
        self.update_player_info()
        if self.winning_player != 0:
            print("=============================Player", self.winning_player,  "won!")
        else :
            self.current_player = 2 if self.current_player == 1 else 1
            self.update_turn_display()
        
        self.uppdate_winnning_vars()
        self.draw_board_on_canvas()

#####################
    def forbidden_or_not(self):
        if self.check_double_three_rule():
            print("FORBIDDEN MOVE!")
            self.board_state[self.intersection_y, self.intersection_x] = 0
            # self.draw_board_on_canvas()
            return

    def check_double_three_rule(self):
        self.check_for_open_three()
        if self.open_three[self.current_player] >= 2:
            print("FORBIDDEN! Double three detected!")
            return True
        return False
    
    def check_for_open_three(self):
        print("open three !")
        board = self.board_state
        rows, cols = board.shape
        self.count = 0
        for direction_x, direction_y in self.directions:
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
        # print("TO KNOW : ", self.intersection_x, "|", self.intersection_y)
        self.opponent = 1 if self.current_player == 2 else 2
        for direction_x, direction_y in self.directions:
            # print("Direction:", direction_x, direction_y)
            rows, cols = board.shape
            for sign in (-1, 1):
                player_on_positions = []
                for i in range(4):
                    y = self.intersection_y + sign * i * direction_y
                    x = self.intersection_x + sign * i * direction_x
                    if not (0 <= y < rows and 0 <= x < cols):
                        break
                    player_on_positions.append(board[y, x])
                    # print(f"Position ({y}, {x}) = {board[y, x]}")
                if (
                    len(player_on_positions) == 4
                    and player_on_positions[0] == self.current_player
                    and player_on_positions[1] == self.opponent
                    and player_on_positions[2] == self.opponent
                    and player_on_positions[3] == self.current_player
                ):
                    self.captures[self.current_player] += 1
                    self.check_capture_win()
                    print("++++++++++++++++++++++++++++++++++Capture detected!  |", self.current_player, "| capture |", self.opponent, "| Stones")
    
    def check_capture_win(self):
        print("----> ", self.captures)
        print("----> ", self.captures[self.current_player])
        if self.captures[self.current_player] >= 5:
            self.winning_player = self.current_player

#####################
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
        print(self.winning_locations)
        for direction, locations in self.winning_locations.items():
            dir_vector = (
                WIN_STRIKE_DIRS[direction][0] * (self.cfg.min_pawns_in_a_row_to_win - 1),
                WIN_STRIKE_DIRS[direction][1] * (self.cfg.min_pawns_in_a_row_to_win - 1),
            )
            for location in locations:
                if direction == "anti_diagonal":
                    location[0] += self.cfg.min_pawns_in_a_row_to_win - 1
                start_x = (location[1] + 1) * self.cfg.cell_size
                start_y = (location[0] + 1) * self.cfg.cell_size
                end_x = (dir_vector[0] + (location[1] + 1)) * self.cfg.cell_size
                end_y = (dir_vector[1] + (location[0] + 1)) * self.cfg.cell_size
                self.canvas.create_line(start_x, start_y, end_x, end_y, fill="red")

    def uppdate_winnning_vars(self):
        """
        Recalculates winning variables from scratch.
        Resets their previous values before determining the current values.
        """
        self.winning_locations = {}
        self.winning_player = 0
        # self.captures = {
        #     1: 0,
        #     2: 0
        # }
        self.update_winning_vars_for_single_player(1)
        self.update_winning_vars_for_single_player(2)

    def update_winning_vars_for_single_player(self, player: int):
        """
        Appends any winning locations to self.winning_locations of the selected player.  
        Updates self.winning_player if the player won.
        Checks for wins and locations in a vectorized manner.
        Args:
            player (int): index of the player to check for winning locations.         
        """
        n = self.cfg.min_pawns_in_a_row_to_win
        horizontal = self.board_state.unfold(1, n, 1)                       # [rows, window, n]
        vertical = self.board_state.unfold(0, n, 1)                         # [window, columns, n, n]
        windows = horizontal.unfold(0, n, 1)                                # [n_windows, n_windows, n, n]
        diagonal = torch.diagonal(windows, dim1=-2, dim2=-1)                # [n_windows, n_windows, n]
        anti_diagonal = torch.diagonal(windows.flip(-1), dim1=-2, dim2=-1)  # [n_windows, n_windows, n]
        winning_strikes = {
            "horizontal": torch.all(horizontal == player, axis=-1),
            "vertical": torch.all(vertical == player, axis=-1),
            "diagonal": torch.all(diagonal == player, axis=-1),
            "anti_diagonal": torch.all(anti_diagonal == player, axis=-1),
        }
        player_won = any(map(lambda x: torch.any(x), winning_strikes.values()))
        if player_won:
            self.winning_player = player
        for k, v in winning_strikes.items():
            self.winning_locations[k] = self.winning_locations.get(k, []) + torch.argwhere(v).tolist()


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






