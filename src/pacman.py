"""
pacman.py — Pac-Man entity with tile-based movement system.

Uses tile + offset approach to eliminate corner/edge freeze bugs.
Direction changes ONLY when offset == 0 (exactly at tile center).
"""

import pygame
import math

CELL_SIZE = 24
SPEED = 4          # pixels per frame at 60fps → 1 tile per 6 frames

# Pac-Man start position (tile coords)
START_COL = 14
START_ROW = 23

# Colors
YELLOW = (255, 255, 0)
BLACK  = (0, 0, 0)


class Pacman:
    """Pac-Man player character."""

    def __init__(self, start_col=START_COL, start_row=START_ROW):
        self.start_col = start_col
        self.start_row = start_row
        self.reset()

    def reset(self):
        """Reset to start position and state."""
        self.tile_col = self.start_col
        self.tile_row = self.start_row
        self.offset = 0              # px moved into current tile direction
        self.direction = (0, 0)      # current moving direction (dc, dr)
        self.next_dir = (0, 0)       # player's queued desired direction
        self._anim_tick = 0          # animation frame counter
        self.alive = True
        self._death_tick = 0
        self._death_anim_done = False

    @property
    def x(self):
        """Pixel x of center."""
        return (self.tile_col * CELL_SIZE + CELL_SIZE // 2
                + self.direction[0] * self.offset)

    @property
    def y(self):
        """Pixel y of center."""
        return (self.tile_row * CELL_SIZE + CELL_SIZE // 2
                + self.direction[1] * self.offset)

    @property
    def pixel_pos(self):
        return (self.x, self.y)

    def update(self, maze):
        """Advance movement one frame."""
        if not self.alive:
            self._death_tick += 1
            if self._death_tick >= 90:  # 1.5s at 60fps
                self._death_anim_done = True
            return

        # At tile center: try to apply queued direction
        if self.offset == 0:
            if (self.next_dir != (0, 0)
                    and maze.is_passable(self.tile_col + self.next_dir[0],
                                         self.tile_row + self.next_dir[1])):
                self.direction = self.next_dir

        # Move if valid
        if self.direction != (0, 0):
            can_move = (self.offset > 0
                        or maze.is_passable(self.tile_col + self.direction[0],
                                             self.tile_row + self.direction[1]))
            if can_move:
                self.offset += SPEED
                if self.offset >= CELL_SIZE:
                    self.offset -= CELL_SIZE
                    self.tile_col += self.direction[0]
                    self.tile_row += self.direction[1]
                    # Handle tunnel wrap
                    self.tile_col, self.tile_row = maze.tunnel_exit(
                        self.tile_col, self.tile_row)
            else:
                # Wall ahead: stop and try next_dir next cycle
                self.offset = 0
                self.direction = (0, 0)

        self._anim_tick += 1

    def die(self):
        """Trigger death animation."""
        self.alive = False
        self._death_tick = 0
        self._death_anim_done = False
        self.direction = (0, 0)
        self.offset = 0

    @property
    def death_anim_done(self):
        return self._death_anim_done

    def draw(self, surface):
        """Draw Pac-Man with mouth animation."""
        if not self.alive:
            self._draw_death(surface)
            return

        cx, cy = self.x, self.y
        radius = CELL_SIZE // 2 - 2

        # Mouth angle: oscillates 0..45 degrees based on anim tick
        # Moving: open/close. Stopped: slightly open.
        if self.direction != (0, 0):
            phase = (self._anim_tick % 12) / 12.0
            mouth_angle = int(45 * abs(math.sin(phase * math.pi)))
        else:
            mouth_angle = 10

        # Facing direction determines rotation offset
        dir_to_angle = {
            (1, 0): 0,
            (-1, 0): 180,
            (0, -1): 90,
            (0, 1): 270,
            (0, 0): 0,
        }
        base_angle = dir_to_angle.get(self.direction, 0)

        start_angle = math.radians(base_angle + mouth_angle)
        end_angle   = math.radians(base_angle + 360 - mouth_angle)

        # Draw the pie slice (filled arc)
        _draw_pie(surface, YELLOW, (cx, cy), radius, start_angle, end_angle)

    def _draw_death(self, surface):
        """Death animation: Pac-Man shrinks/rotates over 90 frames."""
        progress = min(self._death_tick / 80.0, 1.0)
        cx, cy = self.x, self.y
        radius = max(1, int((CELL_SIZE // 2 - 2) * (1.0 - progress)))
        mouth_angle = int(180 * progress)  # mouth opens fully

        start_angle = math.radians(mouth_angle)
        end_angle   = math.radians(360 - mouth_angle)

        if start_angle < end_angle:
            _draw_pie(surface, YELLOW, (cx, cy), radius, start_angle, end_angle)


def _draw_pie(surface, color, center, radius, start_rad, end_rad):
    """Draw a filled pie/wedge shape."""
    if radius <= 0:
        return
    cx, cy = int(center[0]), int(center[1])

    # Build point list for polygon
    points = [(cx, cy)]
    # Ensure we go from start to end in increasing angle
    start = start_rad % (2 * math.pi)
    end   = end_rad   % (2 * math.pi)
    if end <= start:
        end += 2 * math.pi

    steps = max(12, int((end - start) / (2 * math.pi) * 36))
    for i in range(steps + 1):
        angle = start + (end - start) * i / steps
        points.append((
            cx + int(radius * math.cos(angle)),
            cy - int(radius * math.sin(angle))
        ))

    if len(points) >= 3:
        pygame.draw.polygon(surface, color, points)
