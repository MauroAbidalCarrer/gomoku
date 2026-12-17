import tkinter
import argparse
from typing import Literal, Callable, Optional

import torch

from gomoku.config_classes import GomokuGameConfig
from gomoku.game_gui import GomokuGameGUI, pix_to_board_space
from gomoku.game_engine import GomokuGameEngine, ForbidenMoveException


bot_fn = Callable[[GomokuGameEngine],  torch.Tensor]


class GomokuGame:
    """Class implementing the full front+back end."""
    def __init__(self, bot_fns: dict[int, bot_fn] = {}):
        self.bot_fns = bot_fns
        self.cfg = GomokuGameConfig()
        self.engine = GomokuGameEngine(self.cfg)
        self.gui = GomokuGameGUI(self.engine)
        self.gui.canvas.bind("<Button-1>", self.on_canvas_click)
        # self.n_forbiden_moves_before_loss = 

    def start_game_loop(self):
        if 1 in self.bot_fns:
            self.play_bot_move()
        self.gui.root.mainloop()

    def on_canvas_click(self, event: tkinter.Event):
        if self.engine.current_player in self.bot_fns:
            print(f"Player {self.engine.current_player} is a bot and has not done predicting its next move, please wait.")
            return
        move_pos = torch.Tensor([
            pix_to_board_space(event.y, self.engine.cfg),
            pix_to_board_space(event.x, self.engine.cfg),],
        ).to(dtype=torch.long)
        try:
            self.play_move(move_pos)
        except ForbidenMoveException as e:
            print(e)

    def play_bot_move(self):
        current_player = self.engine.current_player
        if current_player not in self.bot_fns:
            raise ValueError(f"play_bot_move called for player {current_player} but no bot function is present for it.")
        move = self.bot_fns[current_player](self.engine)
        self.play_move(move)

    def play_move(self, move: torch.Tensor):
        self.engine.play_move(move)
        self.gui.update_display()
        if self.engine.current_player in self.bot_fns:
            self.gui.root.after(0, self.play_bot_move)

def random_move(game_engine: GomokuGameEngine) -> torch.Tensor:
    return torch.randint(0, game_engine.cfg.n_intersections, (2, ))

if __name__ == "__main__":
    game = GomokuGame({1: random_move})
    game.start_game_loop()
