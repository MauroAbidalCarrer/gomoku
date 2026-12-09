import torch


# The device that should be used to perform pyTorch operations.
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# Directions in which to draw the winning strikes lines.
WIN_STRIKE_DIRS = {
    "horizontal":  (1, 0),
    "vertical":  (0, 1),
    "diagonal":  (1, 1),
    "anti_diagonal":  (1, -1),
}
PLAYERS_NAMES = {
    1: "WHITE",
    2: "BLACK",
}

WIN_STRIKE_PATTERNS = {
    1: torch.ones(5, device=DEVICE),
    2: torch.ones(5, device=DEVICE) * 2,
}
OPEN_THREE_PATTERNS = {
    1: torch.Tensor([0, 1, 1, 1, 0], device=DEVICE),
    2: torch.Tensor([0, 2, 2, 2, 0], device=DEVICE),
}
