from dataclasses import dataclass


@dataclass
class GomokuGameConfig:
    n_intersections = 19
    px_canvas_size  = 800
    pawn_radius_ratio = 0.5
    min_pawns_in_a_row_to_win = 5

    def __post_init__(self):
        self.cell_size = self.px_canvas_size / (self.n_intersections + 1)    
        self.pawn_radius = (self.cell_size * self.pawn_radius_ratio) / 2

