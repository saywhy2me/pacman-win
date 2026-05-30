"""
tests/test_ghost.py — Unit tests for Ghost and GhostManager.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
import math
from ghost import (Ghost, GhostManager, SCATTER, CHASE, FRIGHTENED, EATEN,
                   GHOST_SPEED, FRIGHTENED_SPEED, EATEN_SPEED,
                   HOUSE_CENTER_COL, HOUSE_CENTER_ROW)
from maze import Maze
from pacman import Pacman


class MockPacman:
    """Minimal Pacman mock for ghost tests."""
    def __init__(self, col=14, row=23, direction=(1, 0)):
        self.tile_col = col
        self.tile_row = row
        self.direction = direction
        self.x = col * 24 + 12
        self.y = row * 24 + 12
        self.alive = True
        self.offset = 0


class MockMazeOpen:
    """Open maze for ghost movement tests."""
    def is_passable_ghost(self, c, r):
        return True
    def is_passable(self, c, r):
        return True
    def is_ghost_door(self, c, r):
        return False
    def tunnel_exit(self, c, r):
        return c, r


class TestGhostInit:
    def test_names(self):
        for name in ('blinky', 'pinky', 'inky', 'clyde'):
            g = Ghost(name, 5, 5)
            assert g.name == name

    def test_initial_state(self):
        g = Ghost('blinky', 5, 5)
        assert g.state == SCATTER
        assert g.tile_col == 5
        assert g.tile_row == 5
        assert g.offset == 0

    def test_scatter_targets_set(self):
        g = Ghost('blinky', 5, 5)
        assert g.scatter_target is not None
        g2 = Ghost('pinky', 5, 5)
        assert g2.scatter_target != g.scatter_target

    def test_colors_defined(self):
        for name in ('blinky', 'pinky', 'inky', 'clyde'):
            g = Ghost(name, 5, 5)
            assert len(g.color) == 3


class TestGhostFrighten:
    def test_frighten_changes_state(self):
        g = Ghost('blinky', 5, 5)
        g.state = CHASE
        g._leaving_house = False
        g.frighten()
        assert g.state == FRIGHTENED

    def test_frighten_sets_timer(self):
        g = Ghost('blinky', 5, 5)
        g.state = CHASE
        g.frighten()
        assert g._fright_timer > 0

    def test_eaten_ghost_cannot_be_frightened(self):
        g = Ghost('blinky', 5, 5)
        g.state = EATEN
        g.frighten()
        assert g.state == EATEN  # should not change

    def test_frightened_expires(self):
        g = Ghost('blinky', 5, 5)
        g.state = CHASE
        g._leaving_house = False
        g.frighten()
        assert g.state == FRIGHTENED

        # Advance timer past duration
        g._fright_timer = 1
        g._advance_frightened(2)
        assert g.state == SCATTER


class TestGhostEaten:
    def test_eat_changes_state(self):
        g = Ghost('blinky', 5, 5)
        g.state = FRIGHTENED
        g._fright_timer = 100
        g.eat()
        assert g.state == EATEN

    def test_is_frightened_property(self):
        g = Ghost('blinky', 5, 5)
        g.state = FRIGHTENED
        g._fright_timer = 100
        assert g.is_frightened()

    def test_is_eaten_property(self):
        g = Ghost('blinky', 5, 5)
        g.state = EATEN
        assert g.is_eaten()

    def test_not_frightened_in_scatter(self):
        g = Ghost('blinky', 5, 5)
        assert not g.is_frightened()


class TestGhostSpeed:
    def test_normal_speed(self):
        g = Ghost('blinky', 5, 5)
        g.state = CHASE
        assert g._current_speed() == GHOST_SPEED

    def test_frightened_speed(self):
        g = Ghost('blinky', 5, 5)
        g.state = FRIGHTENED
        g._fright_timer = 100
        assert g._current_speed() == FRIGHTENED_SPEED

    def test_eaten_speed(self):
        g = Ghost('blinky', 5, 5)
        g.state = EATEN
        assert g._current_speed() == EATEN_SPEED


class TestGhostTargeting:
    def test_blinky_targets_pacman(self):
        g = Ghost('blinky', 5, 5)
        pacman = MockPacman(10, 15)
        tc, tr = g._target_tile(pacman)
        assert tc == 10
        assert tr == 15

    def test_pinky_targets_ahead(self):
        g = Ghost('pinky', 5, 5)
        # Pacman moving right, Pinky should target 4 tiles ahead
        pacman = MockPacman(10, 15, direction=(1, 0))
        tc, tr = g._target_tile(pacman)
        assert tc == 14
        assert tr == 15

    def test_pinky_targets_ahead_down(self):
        g = Ghost('pinky', 5, 5)
        pacman = MockPacman(10, 15, direction=(0, 1))
        tc, tr = g._target_tile(pacman)
        assert tc == 10
        assert tr == 19

    def test_clyde_chases_when_far(self):
        g = Ghost('clyde', 0, 0)
        # Pacman far away (>8 tiles)
        pacman = MockPacman(20, 20)
        tc, tr = g._target_tile(pacman)
        assert tc == 20
        assert tr == 20

    def test_clyde_scatters_when_close(self):
        g = Ghost('clyde', 10, 10)
        # Pacman close (<= 8 tiles)
        pacman = MockPacman(11, 11)
        tc, tr = g._target_tile(pacman)
        # Should scatter to corner target
        assert (tc, tr) == g.scatter_target

    def test_inky_uses_blinky(self):
        g = Ghost('inky', 5, 5)
        blinky = Ghost('blinky', 0, 0)
        blinky.tile_col = 0
        blinky.tile_row = 0
        pacman = MockPacman(10, 10, direction=(1, 0))
        tc, tr = g._target_tile(pacman, blinky)
        # ref = (12, 10), blinky = (0, 0)
        # target = (12 + 12, 10 + 10) = (24, 20)
        assert tc == 24
        assert tr == 20


class TestGhostSchedule:
    def test_initial_state_scatter(self):
        g = Ghost('blinky', 5, 5)
        assert g.state == SCATTER

    def test_advances_to_chase(self):
        g = Ghost('blinky', 5, 5)
        g._leaving_house = False
        # Advance past first scatter period (7 * 60 = 420 frames)
        g._advance_schedule(421)
        assert g.state == CHASE

    def test_reverse_pending_on_state_change(self):
        g = Ghost('blinky', 5, 5)
        g._leaving_house = False
        g.direction = (1, 0)
        g._advance_schedule(421)
        assert g._pending_reverse or g.state == CHASE


class TestGhostManager:
    def test_has_four_ghosts(self):
        gm = GhostManager()
        assert len(gm.ghosts) == 4
        assert 'blinky' in gm.ghosts
        assert 'pinky'  in gm.ghosts
        assert 'inky'   in gm.ghosts
        assert 'clyde'  in gm.ghosts

    def test_frighten_all(self):
        gm = GhostManager()
        # Set all to chase first
        for g in gm.ghosts.values():
            g.state = CHASE
            g._leaving_house = False
        gm.frighten_all()
        for g in gm.ghosts.values():
            assert g.state == FRIGHTENED

    def test_reset(self):
        gm = GhostManager()
        for g in gm.ghosts.values():
            g.state = EATEN
        gm.reset()
        for g in gm.ghosts.values():
            assert g.state == SCATTER

    def test_blinky_starts_outside(self):
        gm = GhostManager()
        blinky = gm.ghosts['blinky']
        assert not blinky._leaving_house

    def test_collision_detection_miss(self):
        """No collision when Pac-Man is far from all ghosts."""
        gm = GhostManager()
        pacman = MockPacman(14, 23)  # Pac-Man at default pos
        # Ghosts at house (rows 11-14, cols 11-16)
        # Pac-Man at row 23 — should be no collision
        results = gm.check_pacman_collision(pacman)
        die_events = [r for r in results if r[0] == 'die']
        assert len(die_events) == 0

    def test_collision_detection_frightened(self):
        """Pac-Man eating frightened ghost returns 'eat' event."""
        gm = GhostManager()
        blinky = gm.ghosts['blinky']
        blinky.state = FRIGHTENED
        blinky._fright_timer = 100
        blinky.tile_col = 14
        blinky.tile_row = 23
        blinky.offset = 0
        blinky._leaving_house = False

        pacman = MockPacman(14, 23)
        results = gm.check_pacman_collision(pacman)
        eat_events = [r for r in results if r[0] == 'eat']
        assert len(eat_events) >= 1

    def test_collision_detection_kill(self):
        """Normal ghost at Pac-Man's position returns 'die' event."""
        gm = GhostManager()
        blinky = gm.ghosts['blinky']
        blinky.state = CHASE
        blinky.tile_col = 14
        blinky.tile_row = 23
        blinky.offset = 0
        blinky._leaving_house = False

        pacman = MockPacman(14, 23)
        results = gm.check_pacman_collision(pacman)
        die_events = [r for r in results if r[0] == 'die']
        assert len(die_events) >= 1

    def test_eaten_ghost_no_kill(self):
        """Eaten ghost does not kill Pac-Man."""
        gm = GhostManager()
        blinky = gm.ghosts['blinky']
        blinky.state = EATEN
        blinky.tile_col = 14
        blinky.tile_row = 23
        blinky.offset = 0
        blinky._leaving_house = False

        pacman = MockPacman(14, 23)
        results = gm.check_pacman_collision(pacman)
        die_events = [r for r in results if r[0] == 'die']
        assert len(die_events) == 0


class TestGhostMovement:
    def test_ghost_moves_forward(self):
        """Ghost should advance when path is clear."""
        g = Ghost('blinky', 5, 5)
        g._leaving_house = False
        g.direction = (1, 0)
        g.state = CHASE
        g._last_decision_tile = (5, 5)  # Already decided

        maze = MockMazeOpen()
        pacman = MockPacman(10, 10)

        initial_x = g.x
        g.update(maze, pacman)
        assert g.x > initial_x or g.offset > 0

    def test_ghost_no_180_reversal(self):
        """Ghost should not reverse 180 degrees at normal junction."""
        g = Ghost('blinky', 5, 5)
        g._leaving_house = False
        g.direction = (1, 0)
        g.state = CHASE
        g.offset = 0

        # Mock maze: open in all directions EXCEPT left (to test no reversal)
        g._last_decision_tile = (-1, -1)  # Force decision

        class PartialMaze:
            def is_passable_ghost(self, c, r):
                return True
            def is_ghost_door(self, c, r):
                return False
            def tunnel_exit(self, c, r):
                return c, r

        maze = PartialMaze()
        pacman = MockPacman(10, 5)  # Target to the right

        g._choose_direction(maze, pacman, blinky=None)
        # Should not choose reverse direction
        assert g.direction != (-1, 0)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
