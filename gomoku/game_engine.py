import tkinter # TODO move to game gui, wtf is this doing here anyways???
from typing import Literal

import torch

from gomoku.config_classes import GomokuGameConfig
from gomoku.constants import DEVICE, WIN_STRIKE_DIRS, PATTERNS


# Actually we have to check two cells ahead in one direction.
# And one in the other.  
# This is bc if there is a stone after the empty intersection, adding a stone inbetween would make a "closed" three.
OPEN_TWO = torch.Tensor([0, 0, 1, 1, 0], device=DEVICE)
EMPTY_THREE =torch.Tensor([0, 1, 0, 1, 0], device=DEVICE) 


class GomokuGameEngine:
    def __init__(self, cfg: GomokuGameConfig):
        self.cfg = cfg
        # Holds the starting position of any winning strike.
        # Keys: direction of the strike: "horizontal", "anti_diagonal", ect..
        # Values: list of positions (which them self are lists of two elements (y and x)).
        self.winning_coords = torch.empty(0, 4, device=DEVICE, dtype=torch.long)
        self.current_player: Literal[1, -1] = 1
        self.winning_player = 0
        self.captures = {
            1: 0,
            -1: 0
        }
        self.open_three = {
            1: 0,
            -1: 0
        }
        self.board_state = _create_empty_board_state(self.cfg.n_intersections)
        # TODO move to game gui, wtf is this doing here anyways???
        self.players_captures: dict[int, tkinter.Label] = {}

    def play_move(self, move: torch.Tensor):
        if self.winning_player != 0:
            raise ForbidenMoveException("game is already finished", self, move, self.current_player)
        if self.board_state[move[0],  move[1]] != 0:
            raise ForbidenMoveException("can't replace an exisiting pawn", self, move, self.current_player)
        self.board_state[move[0],  move[1]] = self.current_player
        self.check_for_open_threes()
        if self.open_three[self.current_player] >= 2:
            self.board_state[move[0], move[1]] = 0
            self.open_three[self.current_player] -= 1
            raise ForbidenMoveException(f"this move would make a second open three", self, move, self.current_player)
        self.capture_rule()
        self.uppdate_winnning_vars()
        if self.winning_player != 0:
            print("PLAYER", self.winning_player, "WON!")
        else :
            self.current_player = self.opponent#2 if self.current_player == 1 else 1

    @property 
    def allowed_moves(self) -> torch.Tensor:
        """Allowed moves of the current player as 2D boolean mask."""
        allowed_moves = self.board_state == 0
        allowed_moves &= self.get_n_open_threes_after_move() < 2
        return allowed_moves

    def get_n_open_threes_after_move(self) -> torch.Tensor:
        n_open_threes = torch.zeros_like(self.board_state,  dtype=torch.uint8)
        n_open_threes += self.open_three[self.current_player]
        print("open twos:")
        self.add_forbiden_inters(n_open_threes, OPEN_TWO, [0])
        # print("reverse open twos:")
        # self.add_forbiden_inters(n_open_threes, OPEN_TWO.flip(0), [1])
        print("empty threes:")
        self.add_forbiden_inters(n_open_threes, EMPTY_THREE, [2])
        print("player", self.current_player, ", n potential open threes:")
        print(n_open_threes)
        print("====")
        return n_open_threes

    def add_forbiden_inters(
            self,
            n_open_threes: torch.Tensor,
            pattern: torch.Tensor,
            offsets: list[int],
        ) -> torch.Tensor:
        """Adds the number of open three that would exist if the current player played at the given inter."""
        pattern = pattern * self.current_player
        _, _, coords = _detect_pattern(self.board_state, pattern)
        print(coords)
        for offset in offsets:
            forbiden_locs = loc_from_coord_and_off(coords, offset)
            n_open_threes[forbiden_locs[:, 0], forbiden_locs[:, 1]] += 1

    # Check for open threes a second time after captures?
    def check_for_open_threes(self):
        for player in (-1, 1):
            pattern = player * PATTERNS["open_three"]
            _, n_open_threes, coords = _detect_pattern(self.board_state, pattern)
            if n_open_threes:
                print(f"Player {player} has {n_open_threes} open threes at coords: {coords}.")
            self.open_three[player] = n_open_threes

    def capture_rule(self):
        for player in (-1, 1):
            pattern = player * PATTERNS["capture"]
            _, n_captures, capture_coords = _detect_pattern(self.board_state, pattern)
            self.captures[player] += n_captures
            for coord in capture_coords:
                for off in range(1, 3):
                    pawn_coords = loc_from_coord_and_off(coord, off)
                    self.board_state[pawn_coords[0], pawn_coords[1]] = 0

    def uppdate_winnning_vars(self):
        """
        Recalculates winning variables from scratch.
        Resets their previous values before determining the current values.
        """
        _, p1_n_strikes, p1_strikes = _detect_pattern(self.board_state, PATTERNS["win_strike"])
        _, p2_n_strikes, p2_strikes = _detect_pattern(self.board_state, PATTERNS["win_strike"] * -1)
        self.winning_player = torch.tensor((0, p1_n_strikes, p2_n_strikes)).argmax().item()
        self.winning_coords = torch.cat((p1_strikes, p2_strikes))
        for player in (-1, 1):
            if self.captures[player] >= 5:
                print(f"Player {player} has more 4 captures.")
                self.winning_player = self.current_player

    @property
    def is_over(self) -> bool:
        return self.winning_player != 0 or self.board_state.ne(0).all().item()

    @property
    def opponent(self) -> int:
        return self.current_player * -1

class ForbidenMoveException(Exception):
    """Exception raised for custom error scenarios."""

    def __init__(
        self,
        message,
        game: GomokuGameEngine,
        move: torch.Tensor,
        player: int,
    ):
        self.message = message
        self.game_engine = game
        self.move = move
        self.player = player
        super().__init__(self.message)

    def __str__(self):
        move = self.move.tolist()
        return f"Forbiden move for player {self.player} at {move[0], move[1]}: {self.message}."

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

def _create_empty_board_state(n_intersections: int) -> torch.Tensor:
    """
    Generates an empty representation of the game board state as a zeroed matrix.
    Note that the x and y must be used  in reverse: state[y, x] instead of [x, y].
    """
    return torch.zeros(
        n_intersections, n_intersections,
        device=DEVICE,
        dtype=torch.int8,
    )

def loc_from_coord_and_off(coord: torch.Tensor, off: int) -> torch.Tensor:
    if coord.ndimension() == 1:
        return coord[:2] + coord[2:] * off
    else:
        return coord[:, :2] + coord[:, 2:] * off
