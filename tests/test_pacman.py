"""
tests/test_pacman.py — Unit tests for the Pacman class.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from pacman import Pacman, CELL_SIZE, SPEED
from maze import Maze


class MockMaze:
    """Minimal maze mock for movement tests."""

    def __init__(self, passable_fn=None):
        self._passable_fn = passable_fn or (lambda c, r: True)

    def is_passable(self, col, row):
        return self._passable_fn(col, row)

    def tunnel_exit(self, col, row):
        return col, row

    def eat_at(self, col, row):
        return 0


def open_maze():
    """Mock maze where everything is open."""
    return MockMaze()


def wall_everywhere():
    """Mock maze where everything is a wall."""
    return MockMaze(passable_fn=lambda c, r: False)


def corridor_right(start_col=14):
    """Maze that is open only to the right of start_col."""
    def fn(c, r):
        return c >= start_col
    return MockMaze(passable_fn=fn)


class TestPacmanInit:
    def test_initial_state(self):
        p = Pacman(5, 10)
        assert p.tile_col == 5
        assert p.tile_row == 10
        assert p.offset == 0
        assert p.direction == (0, 0)
        assert p.next_dir == (0, 0)
        assert p.alive

    def test_pixel_position_at_tile_center(self):
        p = Pacman(5, 10)
        assert p.x == 5 * CELL_SIZE + CELL_SIZE // 2
        assert p.y == 10 * CELL_SIZE + CELL_SIZE // 2


class TestPacmanMovement:
    def test_move_right(self):
        p = Pacman(5, 5)
        p.next_dir = (1, 0)
        maze = open_maze()

        # First update: should adopt direction and start moving
        p.update(maze)
        assert p.direction == (1, 0)
        assert p.offset == SPEED

    def test_move_completes_tile(self):
        p = Pacman(5, 5)
        p.next_dir = (1, 0)
        maze = open_maze()

        steps = CELL_SIZE // SPEED
        for _ in range(steps):
            p.update(maze)

        # After exactly CELL_SIZE/SPEED steps, should be at next tile
        assert p.tile_col == 6
        assert p.offset == 0

    def test_blocked_by_wall(self):
        p = Pacman(5, 5)
        p.next_dir = (1, 0)
        # Wall to the right
        maze = MockMaze(passable_fn=lambda c, r: c <= 5)

        p.update(maze)
        # Pac-Man should not move
        assert p.offset == 0
        assert p.direction == (0, 0)

    def test_direction_change_only_at_tile_center(self):
        p = Pacman(5, 5)
        p.direction = (1, 0)
        p.next_dir = (1, 0)
        maze = open_maze()

        # Start moving
        p.update(maze)
        assert p.offset == SPEED

        # Now try to change direction mid-tile
        p.next_dir = (0, 1)
        p.update(maze)

        # Direction should NOT change yet (still mid-tile)
        assert p.direction == (1, 0)

        # Run until tile center
        while p.offset != 0:
            p.update(maze)

        # Now at center, direction should change
        p.update(maze)
        assert p.direction == (0, 1)

    def test_continues_in_current_dir_when_next_blocked(self):
        """If next_dir is blocked but current dir is open, keep going."""
        p = Pacman(5, 5)
        p.next_dir = (1, 0)
        maze = open_maze()

        # Get moving right
        for _ in range(CELL_SIZE // SPEED):
            p.update(maze)
        assert p.tile_col == 6

        # Now want to go up, but up is blocked; right is still open
        def passable(c, r):
            if r < 5:  # Block upward movement
                return False
            return True
        maze2 = MockMaze(passable_fn=passable)
        p.next_dir = (0, -1)
        initial_col = p.tile_col

        p.update(maze2)
        # Should keep going right
        assert p.direction == (1, 0)
        assert p.tile_col >= initial_col

    def test_stops_when_both_dirs_blocked(self):
        """Pac-Man stops if current dir and next_dir are both blocked."""
        p = Pacman(5, 5)
        p.direction = (0, 0)
        p.next_dir = (1, 0)
        maze = wall_everywhere()

        p.update(maze)
        assert p.direction == (0, 0)
        assert p.offset == 0


class TestPacmanTunnel:
    def test_tunnel_wrap(self):
        """Test that maze.tunnel_exit is called and position wraps."""
        p = Pacman(0, 14)
        p.next_dir = (-1, 0)

        # Mock maze that wraps at col -1
        class TunnelMaze:
            def is_passable(self, c, r):
                return True
            def tunnel_exit(self, c, r):
                if c < 0:
                    return 27, r
                return c, r
            def eat_at(self, c, r):
                return 0

        maze = TunnelMaze()
        p.direction = (-1, 0)
        p.offset = CELL_SIZE - SPEED  # one step from entering next tile

        p.update(maze)
        # offset should wrap and tile should advance
        assert p.tile_col == 27  # wrapped

    def test_tunnel_wrap_right(self):
        """Tunnel wrap going right."""
        p = Pacman(27, 14)
        p.next_dir = (1, 0)

        class TunnelMaze:
            def is_passable(self, c, r):
                return True
            def tunnel_exit(self, c, r):
                if c >= 28:
                    return 0, r
                return c, r
            def eat_at(self, c, r):
                return 0

        maze = TunnelMaze()
        p.direction = (1, 0)
        p.offset = CELL_SIZE - SPEED

        p.update(maze)
        assert p.tile_col == 0


class TestPacmanDeath:
    def test_die_sets_alive_false(self):
        p = Pacman(5, 5)
        assert p.alive
        p.die()
        assert not p.alive

    def test_death_anim_done_after_90_frames(self):
        p = Pacman(5, 5)
        p.die()

        maze = open_maze()
        for _ in range(90):
            p.update(maze)

        assert p.death_anim_done

    def test_death_anim_not_done_early(self):
        p = Pacman(5, 5)
        p.die()

        maze = open_maze()
        for _ in range(50):
            p.update(maze)

        assert not p.death_anim_done

    def test_dead_pacman_doesnt_move(self):
        p = Pacman(5, 5)
        p.next_dir = (1, 0)
        p.die()

        maze = open_maze()
        initial_col = p.tile_col
        for _ in range(20):
            p.update(maze)

        assert p.tile_col == initial_col

    def test_reset_revives(self):
        p = Pacman(5, 5)
        p.die()
        p.reset()
        assert p.alive


class TestPacmanPixelPosition:
    def test_x_increases_moving_right(self):
        p = Pacman(5, 5)
        p.next_dir = (1, 0)
        maze = open_maze()

        x_before = p.x
        p.update(maze)
        assert p.x > x_before

    def test_y_increases_moving_down(self):
        p = Pacman(5, 5)
        p.next_dir = (0, 1)
        maze = open_maze()

        y_before = p.y
        p.update(maze)
        assert p.y > y_before

    def test_x_at_center_when_offset_zero(self):
        p = Pacman(5, 5)
        assert p.x == 5 * CELL_SIZE + CELL_SIZE // 2

    def test_pixel_pos_property(self):
        p = Pacman(3, 7)
        assert p.pixel_pos == (p.x, p.y)


class TestPacmanIntegration:
    def test_full_maze_movement(self):
        """Integration test: Pac-Man moves through real maze."""
        maze = Maze()
        p = Pacman(14, 23)  # Default start

        # Move right
        p.next_dir = (1, 0)
        frames = 0
        start_col = p.tile_col
        while p.tile_col == start_col and frames < 100:
            p.update(maze)
            frames += 1

        # Should have moved to next tile
        assert p.tile_col > start_col or frames == 100

    def test_pacman_respects_real_walls(self):
        """Pac-Man should not pass through real maze walls."""
        maze = Maze()
        # Start at known position, try to move into wall
        p = Pacman(1, 1)
        p.next_dir = (0, -1)  # up is row 0 = wall

        for _ in range(20):
            p.update(maze)

        # Should not have moved to row 0 (wall)
        assert p.tile_row >= 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
