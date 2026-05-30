# Pac-Man for Windows

A fully playable Pac-Man clone built with Python and pygame. All audio is generated in code — no external sound files needed. Runs directly from Python or can be compiled to a standalone Windows `.exe`.

---

## Requirements

- **Python 3.10 or higher** — [Download here](https://www.python.org/downloads/)
- **pip** (comes with Python)

---

## Quick Start

### 1. Install dependencies

Open a terminal in the project folder and run:

```
pip install -r requirements.txt
```

### 2. Run the game

```
python src/main.py
```

That's it. The game window will open immediately.

---

## Controls

| Key | Action |
|-----|--------|
| Arrow keys or WASD | Move Pac-Man |
| P | Pause / Unpause |
| M | Toggle background music on/off |
| R | Restart (from Game Over or Win screen) |
| ESC | Quit |

---

## Build a Standalone Windows .exe

If you want to run the game without Python installed, you can compile it into a single `.exe` file.

### Steps

1. Make sure dependencies are installed:
   ```
   pip install -r requirements.txt
   ```

2. Run the build script:
   ```
   scripts\build.bat
   ```

3. The finished executable will be at:
   ```
   dist\PacMan.exe
   ```

Double-click `PacMan.exe` to launch — no Python required on the target machine.

---

## Project Structure

```
pacman-win/
├── src/
│   ├── main.py       ← Entry point
│   ├── game.py       ← Game loop and state machine
│   ├── maze.py       ← Maze layout and tile logic
│   ├── pacman.py     ← Pac-Man movement and animation
│   ├── ghost.py      ← Ghost AI (Blinky, Pinky, Inky, Clyde)
│   ├── ui.py         ← Score, lives, HUD rendering
│   └── audio.py      ← Procedural sound and music generation
├── tests/            ← 75 unit tests
├── scripts/
│   └── build.bat     ← Windows .exe build script
└── requirements.txt
```

---

## Gameplay

- Eat all dots to win the level
- Power pellets (large dots in corners) let you eat ghosts temporarily
- Avoid ghosts — you have 3 lives
- Score: dots = 10 pts, power pellet = 50 pts, eating a ghost = 200 pts
- Speed increases slightly on each new level

---

## Troubleshooting

**"No module named pygame" or "No module named numpy"**
Run `pip install -r requirements.txt` and try again.

**Game window does not open**
Make sure you are running from the project root folder, not from inside `src/`:
```
cd C:\Users\pc\Documents\Coding_Stuff\CodingProjectMiniPC\pacman-win
python src/main.py
```

**No sound**
Press M to toggle music on. If there is still no sound, check that your system volume is not muted.

**Build fails**
Make sure `pyinstaller` is installed: `pip install pyinstaller`, then re-run `scripts\build.bat`.
