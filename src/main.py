"""
Pac-Man for Windows
Entry point: initializes and runs the game.
"""
import sys
import os

# Ensure src/ is on the path when run as a script
sys.path.insert(0, os.path.dirname(__file__))

from game import Game


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
