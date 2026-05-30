"""
ghost.py — Ghost AI with SCATTER/CHASE/FRIGHTENED/EATEN states.
Uses same tile+offset movement system as Pac-Man.

Four ghosts:
  Blinky (red)   — targets Pac-Man's current tile
  Pinky  (pink)  — targets 4 tiles ahead of Pac-Man
  Inky   (cyan)  — uses Blinky's pos + 2-tiles-ahead vector
  Clyde  (orange)— chases if far (>8), scatters if close
"""

import pygame
import math
import random

CELL_SIZE = 24
GHOST_SPEED       = 2   # px/frame normal
FRIGHTENED_SPEED  = 1   # px/frame when frightened
EATEN_SPEED       = 4   # px/frame when eaten (returning home)

# Ghost house center (where eaten ghosts return)
HOUSE_ENTRY_COL = 13
HOUSE_ENTRY_ROW = 11
HOUSE_CENTER_COL = 13
HOUSE_CENTER_ROW = 14

# Scatter corner targets (off-maze, draws ghosts to corners)
SCATTER_TARGETS = {
    'blinky': (25, 0),
    'pinky':  (2,  0),
    'inky':   (27, 30),
    'clyde':  (0,  30),
}

# Ghost colors
GHOST_COLORS = {
    'blinky': (255, 0,   0),
    'pinky':  (255, 184, 255),
    'inky':   (0,   255, 255),
    'clyde':  (255, 184, 82),
}

FRIGHTENED_COLOR = (0, 0, 200)
FRIGHTENED_FLASH = (255, 255, 255)
EATEN_COLOR      = (255, 255, 255)

# State constants
SCATTER    = 'scatter'
CHASE      = 'chase'
FRIGHTENED = 'frightened'
EATEN      = 'eaten'

# Scatter/Chase timing (frames at 60fps)
SCATTER_CHASE_SCHEDULE = [
    (SCATTER, 7 * 60),
    (CHASE,   20 * 60),
    (SCATTER, 7 * 60),
    (CHASE,   20 * 60),
    (SCATTER, 5 * 60),
    (CHASE,   20 * 60),
    (SCATTER, 5 * 60),
    (CHASE,   -1),  # indefinite
]

FRIGHTENED_DURATION = 7 * 60   # 7 seconds
FRIGHTENED_FLASH_START = 2 * 60  # start flashing 2s before end


class Ghost:
    """Single ghost entity."""

    def __init__(self, name, start_col, start_row):
        self.name = name
        self.start_col = start_col
        self.start_row = start_row
        self.color = GHOST_COLORS[name]
        self.scatter_target = SCATTER_TARGETS[name]
        self.reset()

    def reset(self):
        self.tile_col = self.start_col
        self.tile_row = self.start_row
        self.offset = 0
        self.direction = (0, 0)
        self._last_decision_tile = (-1, -1)
        self.state = SCATTER
        self._fright_timer = 0
        self._schedule_index = 0
        self._schedule_timer = 0
        self._leaving_house = True
        self._leave_timer = 0
        self._anim_tick = 0
        # Reverse direction flag (on state change)
        self._pending_reverse = False

    @property
    def x(self):
        return (self.tile_col * CELL_SIZE + CELL_SIZE // 2
                + self.direction[0] * self.offset)

    @property
    def y(self):
        return (self.tile_row * CELL_SIZE + CELL_SIZE // 2
                + self.direction[1] * self.offset)

    def frighten(self):
        if self.state not in (EATEN,):
            prev = self.state
            self.state = FRIGHTENED
            self._fright_timer = FRIGHTENED_DURATION
            if prev in (SCATTER, CHASE):
                self._pending_reverse = True

    def eat(self):
        """Called when Pac-Man eats this ghost."""
        self.state = EATEN
        self._pending_reverse = False

    def is_frightened(self):
        return self.state == FRIGHTENED

    def is_eaten(self):
        return self.state == EATEN

    def _advance_schedule(self, dt_frames):
        """Advance scatter/chase schedule."""
        if self.state in (FRIGHTENED, EATEN):
            return
        self._schedule_timer += dt_frames
        idx = self._schedule_index
        if idx < len(SCATTER_CHASE_SCHEDULE):
            mode, duration = SCATTER_CHASE_SCHEDULE[idx]
            if duration == -1:
                self.state = CHASE
                return
            if self._schedule_timer >= duration:
                self._schedule_timer -= duration
                self._schedule_index += 1
                new_mode, _ = SCATTER_CHASE_SCHEDULE[min(
                    self._schedule_index, len(SCATTER_CHASE_SCHEDULE) - 1)]
                if self.state != new_mode:
                    self.state = new_mode
                    self._pending_reverse = True
        else:
            self.state = CHASE

    def _advance_frightened(self, dt_frames):
        if self.state == FRIGHTENED:
            self._fright_timer -= dt_frames
            if self._fright_timer <= 0:
                self.state = SCATTER
                # Resume schedule from current index
                self._pending_reverse = False

    def _target_tile(self, pacman, blinky=None):
        """Compute chase target tile for this ghost."""
        pc, pr = pacman.tile_col, pacman.tile_row
        pd = pacman.direction

        if self.name == 'blinky':
            return pc, pr

        elif self.name == 'pinky':
            tc = pc + pd[0] * 4
            tr = pr + pd[1] * 4
            return tc, tr

        elif self.name == 'inky':
            if blinky is None:
                return pc, pr
            # 2 tiles ahead of Pac-Man
            ref_c = pc + pd[0] * 2
            ref_r = pr + pd[1] * 2
            # Double the vector from Blinky to that point
            bc, br = blinky.tile_col, blinky.tile_row
            tc = ref_c + (ref_c - bc)
            tr = ref_r + (ref_r - br)
            return tc, tr

        elif self.name == 'clyde':
            # Distance from Pac-Man
            dc = self.tile_col - pc
            dr = self.tile_row - pr
            dist = math.sqrt(dc * dc + dr * dr)
            if dist > 8:
                return pc, pr
            else:
                return self.scatter_target

        return pc, pr

    def update(self, maze, pacman, blinky=None):
        """Advance ghost one frame."""
        self._anim_tick += 1
        self._advance_frightened(1)
        self._advance_schedule(1)

        if self._leaving_house:
            self._try_leave_house(maze)
            return

        # Handle pending reverse
        if self._pending_reverse and self.offset == 0:
            self._pending_reverse = False
            self.direction = (-self.direction[0], -self.direction[1])

        speed = self._current_speed()

        if self.offset == 0:
            # At tile center: choose next direction
            if (self.tile_col, self.tile_row) != self._last_decision_tile:
                self._last_decision_tile = (self.tile_col, self.tile_row)
                self._choose_direction(maze, pacman, blinky)

        # Move
        if self.direction != (0, 0):
            can_move = (self.offset > 0
                        or self._can_enter(maze,
                                           self.tile_col + self.direction[0],
                                           self.tile_row + self.direction[1]))
            if can_move:
                self.offset += speed
                if self.offset >= CELL_SIZE:
                    self.offset -= CELL_SIZE
                    self.tile_col += self.direction[0]
                    self.tile_row += self.direction[1]
                    self.tile_col, self.tile_row = maze.tunnel_exit(
                        self.tile_col, self.tile_row)
            else:
                self.offset = 0
                self._last_decision_tile = (-1, -1)

        # EATEN: check if back home
        if self.state == EATEN:
            if (abs(self.tile_col - HOUSE_CENTER_COL) <= 1
                    and abs(self.tile_row - HOUSE_CENTER_ROW) <= 1):
                self._revive()

    def _try_leave_house(self, maze):
        """Move ghost toward house exit."""
        self._leave_timer += 1
        # Move up toward row 11 (house entry)
        target_r = HOUSE_ENTRY_ROW
        target_c = HOUSE_ENTRY_COL

        if self.tile_row > target_r:
            self.direction = (0, -1)
        elif self.tile_row == target_r and self.tile_col == target_c:
            self._leaving_house = False
            self.direction = (-1, 0)  # exit left by default
            return
        else:
            # Move horizontally toward center
            if self.tile_col < target_c:
                self.direction = (1, 0)
            elif self.tile_col > target_c:
                self.direction = (-1, 0)
            else:
                self.direction = (0, -1)

        self.offset += GHOST_SPEED
        if self.offset >= CELL_SIZE:
            self.offset -= CELL_SIZE
            self.tile_col += self.direction[0]
            self.tile_row += self.direction[1]

    def _revive(self):
        """Ghost eaten and returned home — revive."""
        self.tile_col = HOUSE_CENTER_COL
        self.tile_row = HOUSE_CENTER_ROW
        self.offset = 0
        self.direction = (0, 0)
        self.state = SCATTER
        self._leaving_house = True
        self._last_decision_tile = (-1, -1)

    def _current_speed(self):
        if self.state == FRIGHTENED:
            return FRIGHTENED_SPEED
        if self.state == EATEN:
            return EATEN_SPEED
        return GHOST_SPEED

    def _can_enter(self, maze, col, row):
        """Check if ghost can enter a tile."""
        if self.state == EATEN:
            return maze.is_passable_ghost(col, row)
        # Normal ghosts can't enter ghost house door (except when leaving)
        if maze.is_ghost_door(col, row):
            return False
        return maze.is_passable_ghost(col, row)

    def _choose_direction(self, maze, pacman, blinky):
        """Choose best direction toward target, no 180-degree reversal."""
        if self.state == FRIGHTENED:
            target_c, target_r = self._random_target()
        elif self.state == EATEN:
            target_c, target_r = HOUSE_CENTER_COL, HOUSE_CENTER_ROW
        elif self.state == CHASE:
            target_c, target_r = self._target_tile(pacman, blinky)
        else:  # SCATTER
            target_c, target_r = self.scatter_target

        # Try all directions, pick closest to target (exclude reverse)
        reverse = (-self.direction[0], -self.direction[1])
        candidates = [(1, 0), (-1, 0), (0, 1), (0, -1)]

        best_dir = None
        best_dist = float('inf')

        for d in candidates:
            if d == reverse and self.direction != (0, 0):
                continue
            nc = self.tile_col + d[0]
            nr = self.tile_row + d[1]
            if not self._can_enter(maze, nc, nr):
                continue
            dist = (nc - target_c) ** 2 + (nr - target_r) ** 2
            if dist < best_dist:
                best_dist = dist
                best_dir = d

        if best_dir is not None:
            self.direction = best_dir
        elif self.direction == (0, 0):
            # Stuck: pick any valid direction
            for d in candidates:
                nc = self.tile_col + d[0]
                nr = self.tile_row + d[1]
                if self._can_enter(maze, nc, nr):
                    self.direction = d
                    break

    def _random_target(self):
        """Random target for frightened movement."""
        return (random.randint(0, 27), random.randint(0, 30))

    def draw(self, surface, tick=0):
        """Draw ghost."""
        cx, cy = int(self.x), int(self.y)
        r = CELL_SIZE // 2 - 1

        # Choose color
        if self.state == EATEN:
            color = EATEN_COLOR
            self._draw_eyes_only(surface, cx, cy, r)
            return
        elif self.state == FRIGHTENED:
            flash_threshold = FRIGHTENED_FLASH_START
            if self._fright_timer < flash_threshold and (tick // 8) % 2 == 1:
                color = FRIGHTENED_FLASH
            else:
                color = FRIGHTENED_COLOR
        else:
            color = self.color

        self._draw_body(surface, cx, cy, r, color)
        self._draw_face(surface, cx, cy, r, frightened=(self.state == FRIGHTENED))

    def _draw_body(self, surface, cx, cy, r, color):
        """Draw ghost body: rounded top + wavy bottom."""
        # Main body rect
        body_rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
        pygame.draw.ellipse(surface, color, (cx - r, cy - r, r * 2, r * 2))
        # Bottom rectangle
        pygame.draw.rect(surface, color, (cx - r, cy, r * 2, r))

        # Wavy bottom (3 bumps)
        bump_r = r // 3
        for i in range(3):
            bx = cx - r + bump_r + i * bump_r * 2
            by = cy + r
            pygame.draw.circle(surface, color, (bx, by), bump_r)

    def _draw_face(self, surface, cx, cy, r, frightened=False):
        """Draw ghost eyes."""
        eye_color = (255, 255, 255)
        pupil_color = (0, 0, 200)
        eye_r = max(2, r // 4)
        pupil_r = max(1, eye_r // 2)

        if frightened:
            # Worried eyes
            eye_color = (200, 200, 200)

        lx = cx - r // 3
        rx = cx + r // 3
        ey = cy - r // 4

        pygame.draw.circle(surface, eye_color, (lx, ey), eye_r)
        pygame.draw.circle(surface, eye_color, (rx, ey), eye_r)

        if not frightened:
            # Pupils point toward movement direction
            dx = self.direction[0] * pupil_r // 2
            dy = self.direction[1] * pupil_r // 2
            pygame.draw.circle(surface, pupil_color,
                                (lx + dx, ey + dy), pupil_r)
            pygame.draw.circle(surface, pupil_color,
                                (rx + dx, ey + dy), pupil_r)

            # Mouth wavy line for frightened
        if frightened:
            # Squiggly mouth
            for i in range(4):
                mx = cx - r // 2 + i * (r // 2)
                my = cy + r // 4 + (0 if i % 2 == 0 else r // 4)
                pygame.draw.circle(surface, (100, 100, 255), (mx, my), 2)

    def _draw_eyes_only(self, surface, cx, cy, r):
        """Draw only eyes (eaten ghost)."""
        eye_color = (255, 255, 255)
        pupil_color = (0, 0, 200)
        eye_r = max(2, r // 4)
        pupil_r = max(1, eye_r // 2)

        lx = cx - r // 3
        rx = cx + r // 3
        ey = cy - r // 4

        pygame.draw.circle(surface, eye_color, (lx, ey), eye_r)
        pygame.draw.circle(surface, eye_color, (rx, ey), eye_r)

        dx = self.direction[0] * pupil_r // 2
        dy = self.direction[1] * pupil_r // 2
        pygame.draw.circle(surface, pupil_color, (lx + dx, ey + dy), pupil_r)
        pygame.draw.circle(surface, pupil_color, (rx + dx, ey + dy), pupil_r)


class GhostManager:
    """Manages all four ghosts, staggered release timing."""

    # Release delays (frames) for each ghost
    RELEASE_DELAYS = {
        'blinky': 0,
        'pinky':  120,   # 2s
        'inky':   300,   # 5s
        'clyde':  480,   # 8s
    }

    # Start positions in ghost house
    START_POSITIONS = {
        'blinky': (13, 11),
        'pinky':  (13, 14),
        'inky':   (11, 14),
        'clyde':  (16, 14),
    }

    def __init__(self):
        self.ghosts = {}
        self._release_timers = {}
        self._init_ghosts()

    def _init_ghosts(self):
        for name, (col, row) in self.START_POSITIONS.items():
            g = Ghost(name, col, row)
            # Blinky starts outside the house
            if name == 'blinky':
                g._leaving_house = False
                g.tile_col = 13
                g.tile_row = 11
                g.direction = (-1, 0)
            self.ghosts[name] = g
            self._release_timers[name] = self.RELEASE_DELAYS[name]

    def reset(self):
        self._init_ghosts()

    def update(self, maze, pacman):
        blinky = self.ghosts.get('blinky')
        for name, ghost in self.ghosts.items():
            ghost.update(maze, pacman, blinky if name != 'blinky' else None)

    def frighten_all(self):
        for ghost in self.ghosts.values():
            ghost.frighten()

    def check_pacman_collision(self, pacman):
        """
        Check if Pac-Man overlaps any ghost.
        Returns list of eaten ghost names (frightened -> eaten),
        or 'dead' if Pac-Man is killed.
        """
        results = []
        px, py = pacman.x, pacman.y
        hit_radius = CELL_SIZE - 4

        for name, ghost in self.ghosts.items():
            dx = ghost.x - px
            dy = ghost.y - py
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < hit_radius:
                if ghost.state == FRIGHTENED:
                    ghost.eat()
                    results.append(('eat', name))
                elif ghost.state not in (EATEN,):
                    results.append(('die', name))

        return results

    def draw(self, surface, tick=0):
        for ghost in self.ghosts.values():
            ghost.draw(surface, tick)
