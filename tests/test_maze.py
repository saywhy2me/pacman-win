"""
tests/test_maze.py — Unit tests for the Maze class.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from maze import Maze, COLS, ROWS


class TestMazePassability:
    def setup_method(self):
        self.maze = Maze()

    def test_corners_are_walls(self):
        """Corners of the maze are always walls."""
        assert not self.maze.is_passable(0, 0)
        assert not self.maze.is_passable(COLS - 1, 0)
        assert not self.maze.is_passable(0, ROWS - 1)
        assert not self.maze.is_passable(COLS - 1, ROWS - 1)

    def test_out_of_bounds_is_wall(self):
        assert not self.maze.is_passable(-1, 0)
        assert not self.maze.is_passable(0, -1)
        assert not self.maze.is_passable(COLS, 0)
        assert not self.maze.is_passable(0, ROWS)

    def test_known_dot_tiles(self):
        """Known dot positions should be passable."""
        # Row 1 has dots between col 1 and 12
        assert self.maze.is_passable(1, 1)
        assert self.maze.is_passable(5, 1)

    def test_ghost_door_not_passable_by_pacman(self):
        """Ghost door tiles should NOT be passable by Pac-Man."""
        # Ghost door is at row 12, cols 13-14 (tile type 4)
        found_door = False
        for r in range(ROWS):
            for c in range(COLS):
                if self.maze.tile_type(c, r) == 4:
                    assert not self.maze.is_passable(c, r)
                    found_door = True
        assert found_door, "No ghost door found in maze"

    def test_ghost_door_passable_by_ghost(self):
        """Ghost door tiles should be passable by ghosts."""
        for r in range(ROWS):
            for c in range(COLS):
                if self.maze.tile_type(c, r) == 4:
                    assert self.maze.is_passable_ghost(c, r)


class TestMazeDots:
    def setup_method(self):
        self.maze = Maze()

    def test_initial_dot_count_positive(self):
        count = self.maze.dots_remaining()
        assert count > 0, "Maze should have dots"

    def test_initial_dot_count_reasonable(self):
        """Classic Pac-Man has ~240 dots."""
        count = self.maze.dots_remaining()
        assert 200 <= count <= 280, f"Unexpected dot count: {count}"

    def test_eat_dot_reduces_count(self):
        initial = self.maze.dots_remaining()
        # Find a dot tile
        for r in range(ROWS):
            for c in range(COLS):
                if self.maze.tile_type(c, r) == 1:
                    pts = self.maze.eat_at(c, r)
                    assert pts == 10
                    assert self.maze.dots_remaining() == initial - 1
                    assert self.maze.tile_type(c, r) == 3  # now empty
                    return
        pytest.fail("No dot tile found")

    def test_eat_pellet_gives_50_points(self):
        # Find a pellet tile
        for r in range(ROWS):
            for c in range(COLS):
                if self.maze.tile_type(c, r) == 2:
                    pts = self.maze.eat_at(c, r)
                    assert pts == 50
                    return
        pytest.fail("No pellet tile found")

    def test_eat_empty_tile_gives_0(self):
        # Find an empty/ghost-house tile
        for r in range(ROWS):
            for c in range(COLS):
                if self.maze.tile_type(c, r) == 3:
                    pts = self.maze.eat_at(c, r)
                    assert pts == 0
                    return

    def test_eat_wall_gives_0(self):
        pts = self.maze.eat_at(0, 0)
        assert pts == 0

    def test_eat_same_tile_twice(self):
        for r in range(ROWS):
            for c in range(COLS):
                if self.maze.tile_type(c, r) == 1:
                    self.maze.eat_at(c, r)
                    pts = self.maze.eat_at(c, r)
                    assert pts == 0
                    return

    def test_reset_restores_dots(self):
        initial = self.maze.dots_remaining()
        # Eat a bunch of dots
        for r in range(ROWS):
            for c in range(COLS):
                self.maze.eat_at(c, r)
        self.maze.reset()
        assert self.maze.dots_remaining() == initial


class TestMazeTunnel:
    def setup_method(self):
        self.maze = Maze()

    def test_tunnel_wrap_left(self):
        """Wrapping past col -1 on tunnel row returns to right side."""
        col, row = self.maze.tunnel_exit(-1, 14)
        assert col == COLS - 1

    def test_tunnel_wrap_right(self):
        """Wrapping past col COLS on tunnel row returns to left side."""
        col, row = self.maze.tunnel_exit(COLS, 14)
        assert col == 0

    def test_no_wrap_on_non_tunnel_row(self):
        """No wrapping on non-tunnel rows."""
        col, row = self.maze.tunnel_exit(-1, 5)
        assert col == -1
        col, row = self.maze.tunnel_exit(COLS, 5)
        assert col == COLS

    def test_tunnel_row_passable(self):
        """Tunnel row center tiles should be passable."""
        assert self.maze.is_passable(0, 14) or self.maze.tile_type(0, 14) == 3


class TestMazeStructure:
    def setup_method(self):
        self.maze = Maze()

    def test_dimensions(self):
        assert len(self.maze.grid) == ROWS
        for row in self.maze.grid:
            assert len(row) == COLS

    def test_all_tile_types_valid(self):
        valid_types = {0, 1, 2, 3, 4, 5}
        for r in range(ROWS):
            for c in range(COLS):
                t = self.maze.tile_type(c, r)
                assert t in valid_types, f"Invalid tile {t} at ({c},{r})"

    def test_pixel_rect_dimensions(self):
        from maze import CELL_SIZE
        rect = self.maze.pixel_rect(5, 5)
        assert rect[2] == CELL_SIZE
        assert rect[3] == CELL_SIZE


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
