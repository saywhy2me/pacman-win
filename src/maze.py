"""
maze.py — Classic 28x31 Pac-Man maze layout, wall/dot rendering.

Tile types:
  0 = wall
  1 = dot
  2 = power pellet
  3 = empty (no dot, passable)
  4 = ghost house door (passable only for ghosts)
  5 = ghost house interior (no dot, passable)
"""

import pygame

CELL_SIZE = 24
COLS = 28
ROWS = 31

# Wall color (classic blue)
WALL_COLOR    = (33, 33, 222)
WALL_BORDER   = (100, 100, 255)
DOT_COLOR     = (255, 220, 180)
PELLET_COLOR  = (255, 220, 180)
BG_COLOR      = (0, 0, 0)

# Classic Pac-Man maze layout (28 cols x 31 rows)
# 0=wall, 1=dot, 2=power pellet, 3=empty passage, 4=ghost door, 5=ghost house
_BASE_MAZE = [
    # row 0
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    # row 1
    [0,1,1,1,1,1,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1,1,1,1,1,1,1,0],
    # row 2
    [0,1,0,0,0,0,1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1,0,0,0,0,1,0],
    # row 3
    [0,2,0,0,0,0,1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1,0,0,0,0,2,0],
    # row 4
    [0,1,0,0,0,0,1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1,0,0,0,0,1,0],
    # row 5
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],
    # row 6
    [0,1,0,0,0,0,1,0,0,1,0,0,0,0,0,0,0,0,1,0,0,1,0,0,0,0,1,0],
    # row 7
    [0,1,0,0,0,0,1,0,0,1,0,0,0,0,0,0,0,0,1,0,0,1,0,0,0,0,1,0],
    # row 8
    [0,1,1,1,1,1,1,0,0,1,1,1,1,0,0,1,1,1,1,0,0,1,1,1,1,1,1,0],
    # row 9
    [0,0,0,0,0,0,1,0,0,0,0,0,3,0,0,3,0,0,0,0,0,1,0,0,0,0,0,0],
    # row 10
    [0,0,0,0,0,0,1,0,0,0,0,0,3,0,0,3,0,0,0,0,0,1,0,0,0,0,0,0],
    # row 11
    [0,0,0,0,0,0,1,0,0,3,5,5,5,5,5,5,5,5,5,0,0,1,0,0,0,0,0,0],
    # row 12
    [0,0,0,0,0,0,1,0,0,3,5,0,0,4,4,0,0,5,3,0,0,1,0,0,0,0,0,0],
    # row 13
    [0,0,0,0,0,0,1,0,0,3,5,0,5,5,5,5,0,5,3,0,0,1,0,0,0,0,0,0],
    # row 14  (tunnel row)
    [3,3,3,3,3,3,1,3,3,3,5,0,5,5,5,5,0,5,3,3,3,1,3,3,3,3,3,3],
    # row 15
    [0,0,0,0,0,0,1,0,0,3,5,0,5,5,5,5,0,5,3,0,0,1,0,0,0,0,0,0],
    # row 16
    [0,0,0,0,0,0,1,0,0,3,5,0,0,0,0,0,0,5,3,0,0,1,0,0,0,0,0,0],
    # row 17
    [0,0,0,0,0,0,1,0,0,3,5,5,5,5,5,5,5,5,3,0,0,1,0,0,0,0,0,0],
    # row 18
    [0,0,0,0,0,0,1,0,0,3,0,0,0,0,0,0,0,0,3,0,0,1,0,0,0,0,0,0],
    # row 19
    [0,0,0,0,0,0,1,0,0,3,0,0,0,0,0,0,0,0,3,0,0,1,0,0,0,0,0,0],
    # row 20
    [0,1,1,1,1,1,1,1,1,1,1,1,1,0,0,1,1,1,1,1,1,1,1,1,1,1,1,0],
    # row 21
    [0,1,0,0,0,0,1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1,0,0,0,0,1,0],
    # row 22
    [0,1,0,0,0,0,1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1,0,0,0,0,1,0],
    # row 23
    [0,2,1,1,0,0,1,1,1,1,1,1,1,1,3,1,1,1,1,1,1,1,0,0,1,1,2,0],
    # row 24
    [0,0,0,1,0,0,1,0,0,1,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,0,0,0],
    # row 25
    [0,0,0,1,0,0,1,0,0,1,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,0,0,0],
    # row 26
    [0,1,1,1,1,1,1,0,0,1,1,1,1,0,0,1,1,1,1,0,0,1,1,1,1,1,1,0],
    # row 27
    [0,1,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,0,0,0,0,0,0,0,0,1,0],
    # row 28
    [0,1,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,0,0,0,0,0,0,0,0,1,0],
    # row 29
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],
    # row 30
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
]


class Maze:
    """Manages maze state: walls, dots, pellets."""

    def __init__(self):
        # Deep copy so we can mutate (eat dots)
        self.grid = [list(row) for row in _BASE_MAZE]
        self._wall_surface = None   # Cached wall surface
        self._dot_surface = None    # Cached dot surface (rebuilt on eat)
        self._dot_surface_dirty = True
        self._count_dots()

    # ------------------------------------------------------------------
    # Tile queries
    # ------------------------------------------------------------------

    def tile_type(self, col, row):
        if 0 <= col < COLS and 0 <= row < ROWS:
            return self.grid[row][col]
        return 0  # out-of-bounds = wall

    def is_wall(self, col, row):
        return self.tile_type(col, row) == 0

    def is_passable(self, col, row):
        """Pac-Man passable: dots, pellets, empty, tunnel."""
        t = self.tile_type(col, row)
        return t in (1, 2, 3)

    def is_passable_ghost(self, col, row):
        """Ghost passable: same as Pac-Man plus ghost house tiles."""
        t = self.tile_type(col, row)
        return t in (1, 2, 3, 4, 5)

    def is_ghost_door(self, col, row):
        return self.tile_type(col, row) == 4

    def eat_at(self, col, row):
        """Remove dot/pellet at tile, return score (10/50) or 0."""
        t = self.tile_type(col, row)
        if t == 1:
            self.grid[row][col] = 3
            self._dot_count -= 1
            self._dot_surface_dirty = True
            return 10
        elif t == 2:
            self.grid[row][col] = 3
            self._pellet_count -= 1
            self._dot_count -= 1
            self._dot_surface_dirty = True
            return 50
        return 0

    def dots_remaining(self):
        return self._dot_count

    def tunnel_exit(self, col, row):
        """Wrap through the tunnel at row 14."""
        if row == 14:
            if col < 0:
                return COLS - 1, row
            if col >= COLS:
                return 0, row
        return col, row

    def reset(self):
        """Restore all dots/pellets."""
        self.grid = [list(row) for row in _BASE_MAZE]
        self._wall_surface = None
        self._dot_surface = None
        self._dot_surface_dirty = True
        self._count_dots()

    def _count_dots(self):
        self._dot_count = 0
        self._pellet_count = 0
        for row in self.grid:
            for cell in row:
                if cell == 1:
                    self._dot_count += 1
                elif cell == 2:
                    self._dot_count += 1
                    self._pellet_count += 1

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def pixel_rect(self, col, row):
        """Return (x, y, w, h) pixel rect for a tile (top-left origin)."""
        return (col * CELL_SIZE, row * CELL_SIZE, CELL_SIZE, CELL_SIZE)

    def _build_wall_surface(self):
        """Pre-render all walls onto a surface."""
        width = COLS * CELL_SIZE
        height = ROWS * CELL_SIZE
        surf = pygame.Surface((width, height))
        surf.fill(BG_COLOR)
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == 0:
                    x = c * CELL_SIZE
                    y = r * CELL_SIZE
                    pygame.draw.rect(surf, WALL_COLOR,
                                     (x + 1, y + 1, CELL_SIZE - 2, CELL_SIZE - 2))
                    pygame.draw.rect(surf, WALL_BORDER,
                                     (x + 1, y + 1, CELL_SIZE - 2, CELL_SIZE - 2), 1)
        return surf

    def _build_dot_surface(self):
        """Pre-render all dots and pellets onto a transparent surface."""
        width = COLS * CELL_SIZE
        height = ROWS * CELL_SIZE
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        for r in range(ROWS):
            for c in range(COLS):
                t = self.grid[r][c]
                cx = c * CELL_SIZE + CELL_SIZE // 2
                cy = r * CELL_SIZE + CELL_SIZE // 2
                if t == 1:
                    pygame.draw.circle(surf, DOT_COLOR, (cx, cy), 2)
                elif t == 2:
                    # Flashing handled in draw(); draw a big pellet here too
                    pygame.draw.circle(surf, PELLET_COLOR, (cx, cy), 6)
        return surf

    def draw(self, surface, tick=0):
        """Draw maze (walls + dots) onto surface."""
        if self._wall_surface is None:
            self._wall_surface = self._build_wall_surface()

        if self._dot_surface_dirty or self._dot_surface is None:
            self._dot_surface = self._build_dot_surface()
            self._dot_surface_dirty = False

        surface.blit(self._wall_surface, (0, 0))
        surface.blit(self._dot_surface, (0, 0))

        # Animate power pellets (flash every 15 ticks)
        if (tick // 15) % 2 == 0:
            for r in range(ROWS):
                for c in range(COLS):
                    if self.grid[r][c] == 2:
                        cx = c * CELL_SIZE + CELL_SIZE // 2
                        cy = r * CELL_SIZE + CELL_SIZE // 2
                        pygame.draw.circle(surface, PELLET_COLOR, (cx, cy), 6)
