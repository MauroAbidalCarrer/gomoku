from copy import deepcopy

import torch

from gomoku.constants import DEVICE
from gomoku.game_engine import GomokuGameEngine, ForbidenMoveException
from gomoku.config_classes import GomokuGameConfig


def rollouts(game: GomokuGameEngine, n_rollouts: int, progress: bool) -> list[int]:
    """Returns list of rollouts winning players, 0 for draws."""
    return [rollout(game) for _ in range(n_rollouts)]

def rollout(game: GomokuGameEngine) -> int:
    """Returns the index of the winning player, 0 for draws."""
    game = deepcopy(game)
    while not game.is_over:
        game.play_move(get_random_move(game))
    return game.winning_player

def get_random_move(game_engine: GomokuGameEngine) -> torch.Tensor:
    n_inters = game_engine.cfg.n_intersections
    probs = torch.rand((n_inters, n_inters), device=DEVICE) + 1
    allowed_moves = game_engine.allowed_moves
    if allowed_moves.any().item() == False:
        raise ValueError(f"Called get_random_move w/ a game engine w/ no more allowed moves for player {game_engine.current_player}.")
    probs[~allowed_moves] = 0
    max_prob = probs.max()
    move = probs.eq(max_prob).argwhere()
    return move[0]


if __name__ == "__main__":
    cfg = GomokuGameConfig()
    game = GomokuGameEngine(cfg)
    try:
        rollouts(game, 100, True)
    except ForbidenMoveException as e:
        print("Caught error:", e)
        from gomoku.game_gui import GomokuGameGUI
        gui = GomokuGameGUI(e.game_engine)
        gui.draw_allowed_moves()
        gui.draw_forbiden_move(e)
        gui.draw_open_threes()
        gui.root.mainloop()
