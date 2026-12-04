# Gomoku
*Gomoku game engine and AI engine implementation.*

## Installation
``
git clone https://github.com/MauroAbidalCarrer/gomoku.git
cd gomoku
make
``

## Usage
To test the game engine with your friend, simply run `uv run python gomoku/game_engine.py`.

## Project structure
```
├── gomoku                  <- holds all the modules
│   ├── config_classes.py   <- holds all the configuration classes
│   ├── constants.py        <- Holds all the constants.
│   └── game_engine.py      <- Implements the game engine, if called as a script it will start a game.
├── Makefile
├── pyproject.toml          <- File for the project configuration, will most likely only be handled by uv. 
├── readme.md
├── subject.pdf             <- School project subject file that this repo follows. 
└── uv.lock                 <- Keeps track of the pacakges, don't touch it by hand.
```
The project packages are managed by uv aka the best python package manager.

## Ressources
[Notion](https://app.notion.com/p/GOMOKU-Project-Documentation-42274ba457518025a5d3cbf0eaf127d6)
