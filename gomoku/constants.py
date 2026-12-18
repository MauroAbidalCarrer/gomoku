import torch


# The device that should be used to perform pyTorch operations.
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# Directions in which to draw the winning strikes lines.
WIN_STRIKE_DIRS = {
    "horizontal":  (0, 1),
    "vertical":  (1, 0),
    "diagonal":  (1, 1),
    "anti_diagonal":  (-1, 1),
}
PLAYERS_NAMES = {
    1: "WHITE",
    -1: "BLACK",
}

PATTERNS: dict[int, dict[int, torch.Tensor]] = {
    "win_strike": {
        1: torch.ones(5, device=DEVICE),
        -1: torch.ones(5, device=DEVICE) * -1,
    },
    "open_three": {
        1: torch.Tensor([0, 1, 1, 1, 0], device=DEVICE),
        -1: torch.Tensor([0, -1, -1, -1, 0], device=DEVICE),
    },
    "capture": {
        1: torch.Tensor([1, -1, -1, 1], device=DEVICE),
        -1: torch.Tensor([-1, 1, 1, -1], device=DEVICE),
    },
}
