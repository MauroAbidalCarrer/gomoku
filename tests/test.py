import torch

from gomoku.constants import WIN_STRIKE_DIRS


PATTERNS = [
    torch.Tensor([1, 1, 1, 1, 1])
]

BOARD_PPATTERNS = [
    [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
    ],
    [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 1, 1, 1, 1, 1, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 1, 1, 1, 1, 1, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0],
    ],
    [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0, 1, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 1, 1, 1, 0, 1, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],
    ],
    [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0, 1, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 1, 1, 1, 1, 1, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],
    ],
    [
        [0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 1, 0, 1, 0],
        [0, 0, 0, 0, 1, 1, 0],
        [0, 0, 0, 1, 0, 0, 0],
        [0, 1, 1, 1, 0, 1, 0],
        [0, 1, 0, 1, 0, 0, 0],
        [0, 0, 0, 1, 0, 0, 0],
    ],
]


def main():
    for board in BOARD_PPATTERNS:
        board = torch.Tensor(board)
        print(board)
        print(_detect_pattern(board, PATTERNS[0]))
        print("=====")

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
        directions = torch.tensor(
            [dir_x, dir_y],
            device=locations.device,
            dtype=locations.dtype,
        ).expand(locations.shape[0], -1)
        coords.append(torch.cat((locations, directions), dim=1))
    coords = torch.cat(coords)
    return len(coords) > 0, len(coords), coords


main()