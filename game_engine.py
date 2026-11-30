# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy"]
# ///
import tkinter
from time import *

import numpy as np



N_INTERSECTIONS = 19
PX_CANVAS_SIZE = 800
CELL_SIZE = PX_CANVAS_SIZE / (N_INTERSECTIONS + 1)
PAWN_RADIUS = (CELL_SIZE * 0.75) / 2 


def on_canvas_click(event: tkinter.Event):
    canvas: tkinter.Canvas = event.widget
    intersection_x = int(round(event.x / CELL_SIZE) * CELL_SIZE)
    intersection_y = int(round(event.y / CELL_SIZE) * CELL_SIZE)
    canvas.create_oval(
        intersection_x - PAWN_RADIUS,
        intersection_y - PAWN_RADIUS,
        intersection_x + PAWN_RADIUS,
        intersection_y + PAWN_RADIUS,
        fill = "red",
        outline = "",
        width = PAWN_RADIUS,
    )

def draw_board(canvas: tkinter.Canvas):
    canvas.create_rectangle(0, 0, PX_CANVAS_SIZE, PX_CANVAS_SIZE, width = 10)
    for i in range(N_INTERSECTIONS):
        intersection_offset = CELL_SIZE + i * CELL_SIZE
        canvas.create_line(
            0,
            intersection_offset,
            PX_CANVAS_SIZE,
            intersection_offset,
        )
        canvas.create_line(
            intersection_offset,
            0,
            intersection_offset,
            PX_CANVAS_SIZE,
        )

def main():
    root = tkinter.Tk()
    root.title("gomoku")
    root.config(bg="white")

    board_frame =  tkinter.Frame(root, width=200, height=200, bg="red")
    board_frame.pack(padx=10, pady=10)
    board_canvas = tkinter.Canvas(
        board_frame,
        width=800,
        height=800,
        # bg="red",
    )
    draw_board(board_canvas)
    board_canvas.bind("<Button-1>", on_canvas_click)
    # tkinter.Button(
    #     board_frame, width=10, height=10, text="hello"
    # ).pack()
    board_canvas.pack()
    root.mainloop()


if __name__ == "__main__":
    main()    