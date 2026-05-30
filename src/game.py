"""
game.py — Main game loop, state machine, event handling.

States: MENU → READY → PLAYING → DYING → WIN / GAME_OVER
"""

import sys
import os
import pygame

# Allow running from src/ or project root
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from maze   import Maze, CELL_SIZE, COLS, ROWS
from pacman import Pacman
from ghost  import GhostManager
from ui     import UI, SCREEN_WIDTH, SCREEN_HEIGHT, HUD_TOP
from audio  import AudioManager

# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------

FPS            = 60
READY_DURATION = 2 * FPS    # 2 seconds
DYING_DURATION = int(1.5 * FPS)  # 1.5 seconds
MAX_LIVES      = 3
GHOST_EAT_BASE_SCORE = 200   # doubles each successive eat in one pellet

# Game states
MENU      = 'menu'
READY     = 'ready'
PLAYING   = 'playing'
DYING     = 'dying'
WIN       = 'win'
GAME_OVER = 'game_over'
PAUSED    = 'paused'


class Game:
    """Top-level game object."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption('Pac-Man')

        self.clock = pygame.time.Clock()

        # Sub-systems
        self.maze   = Maze()
        self.pacman = Pacman()
        self.ghosts = GhostManager()
        self.ui     = UI()
        self.audio  = AudioManager()
        self.audio.init()

        # Game state
        self.state       = MENU
        self._prev_state = None
        self._state_timer = 0

        # Scoring
        self.score      = 0
        self.high_score = 0
        self.lives      = MAX_LIVES
        self.level      = 1

        # Ghost eat combo (resets when pellet wears off)
        self._ghost_eat_combo = 0

        # Ghost score flash: list of (cx, cy, points, timer)
        self._score_flashes = []

        # Tick counter (for animations)
        self._tick = 0

        # Input
        self._held_dir = None   # (key_constant, direction_tuple)
        self._dir_map  = {
            pygame.K_RIGHT: (1, 0),
            pygame.K_d:     (1, 0),
            pygame.K_LEFT:  (-1, 0),
            pygame.K_a:     (-1, 0),
            pygame.K_UP:    (0, -1),
            pygame.K_w:     (0, -1),
            pygame.K_DOWN:  (0, 1),
            pygame.K_s:     (0, 1),
        }

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self):
        """Main game loop."""
        running = True
        while running:
            dt = self.clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if not self._handle_keydown(event):
                        running = False
                elif event.type == pygame.KEYUP:
                    self._handle_keyup(event)

            self._update()
            self._draw()
            pygame.display.flip()

        pygame.quit()
        sys.exit()

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def _handle_keydown(self, event):
        """Return False to quit."""
        if event.key == pygame.K_ESCAPE:
            return False

        if self.state == MENU:
            self._start_game()
            return True

        if self.state == GAME_OVER:
            if event.key == pygame.K_r:
                self._full_restart()
            return True

        if self.state == WIN:
            if event.key == pygame.K_r:
                self._next_level()
            return True

        if self.state == PAUSED:
            if event.key == pygame.K_p:
                self._set_state(PLAYING)
                self.audio.resume_music()
            return True

        if self.state == PLAYING:
            if event.key == pygame.K_p:
                self._set_state(PAUSED)
                self.audio.pause_music()
                return True
            if event.key == pygame.K_m:
                self.audio.toggle_music()
                return True

        # Direction keys (valid in PLAYING / READY)
        if event.key in self._dir_map:
            d = self._dir_map[event.key]
            self.pacman.next_dir = d
            self._held_dir = (event.key, d)

        return True

    def _handle_keyup(self, event):
        if self._held_dir and event.key == self._held_dir[0]:
            self._held_dir = None

    # ------------------------------------------------------------------
    # State machine
    # ------------------------------------------------------------------

    def _set_state(self, new_state):
        self._prev_state = self.state
        self.state = new_state
        self._state_timer = 0

    def _start_game(self):
        self.score  = 0
        self.lives  = MAX_LIVES
        self.level  = 1
        self._reset_level()
        self.audio.play_start_music()
        self._set_state(READY)

    def _reset_level(self):
        """Reset maze, Pac-Man, ghosts for a new level (or after death)."""
        self.maze.reset()
        self.pacman.reset()
        self.ghosts.reset()
        self._ghost_eat_combo = 0
        self._score_flashes = []
        self._held_dir = None

    def _reset_positions(self):
        """Reset only entity positions (not maze dots) after death."""
        self.pacman.reset()
        self.ghosts.reset()
        self._ghost_eat_combo = 0
        self._score_flashes = []
        self._held_dir = None

    def _full_restart(self):
        self.score = 0
        self.lives = MAX_LIVES
        self.level = 1
        self._reset_level()
        self.audio.play_start_music()
        self._set_state(READY)

    def _next_level(self):
        self.level += 1
        self._reset_level()
        self.audio.play_start_music()
        self._set_state(READY)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def _update(self):
        self._tick += 1
        self._state_timer += 1

        if self.state == MENU:
            pass  # static menu

        elif self.state == READY:
            if self._state_timer >= READY_DURATION:
                self._set_state(PLAYING)
                self.audio.start_music()

        elif self.state == PLAYING:
            self._update_playing()

        elif self.state == DYING:
            if self._state_timer >= DYING_DURATION:
                self.lives -= 1
                if self.lives <= 0:
                    self.high_score = max(self.high_score, self.score)
                    self._set_state(GAME_OVER)
                    self.audio.stop_music()
                else:
                    self._reset_positions()
                    self._set_state(READY)
                    self.audio.play_start_music()

        elif self.state == WIN:
            pass  # wait for key press

        elif self.state == GAME_OVER:
            pass  # wait for key press

        elif self.state == PAUSED:
            pass

        # Update score flash timers
        self._score_flashes = [
            (cx, cy, pts, t - 1)
            for cx, cy, pts, t in self._score_flashes if t > 1
        ]

    def _update_playing(self):
        # Re-apply held direction each frame
        if self._held_dir:
            self.pacman.next_dir = self._held_dir[1]

        # Update entities
        self.pacman.update(self.maze)
        self.ghosts.update(self.maze, self.pacman)

        # Eat dot/pellet at Pac-Man's tile center
        if self.pacman.offset == 0:
            points = self.maze.eat_at(self.pacman.tile_col, self.pacman.tile_row)
            if points == 10:
                self.score += 10
                self.audio.play_dot_eat()
            elif points == 50:
                self.score += 50
                self.audio.play_pellet()
                self.ghosts.frighten_all()
                self._ghost_eat_combo = 0

        # Check win condition
        if self.maze.dots_remaining() == 0:
            self.high_score = max(self.high_score, self.score)
            self._set_state(WIN)
            self.audio.stop_music()
            return

        # Ghost collision
        if self.pacman.alive:
            results = self.ghosts.check_pacman_collision(self.pacman)
            for event_type, ghost_name in results:
                if event_type == 'eat':
                    self._ghost_eat_combo += 1
                    pts = GHOST_EAT_BASE_SCORE * (2 ** (self._ghost_eat_combo - 1))
                    pts = min(pts, 1600)
                    self.score += pts
                    ghost = self.ghosts.ghosts[ghost_name]
                    self._score_flashes.append(
                        (ghost.x, ghost.y + HUD_TOP, pts, 60))
                    self.audio.play_ghost_eat()

                elif event_type == 'die':
                    self.pacman.die()
                    self.audio.play_death()
                    self._set_state(DYING)
                    self.audio.stop_music()
                    return

        # Extra life at 10,000
        # (track via score crossing threshold)

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def _draw(self):
        self.screen.fill((0, 0, 0))

        if self.state == MENU:
            self.ui.draw_menu(self.screen, self.high_score, self._tick)
            return

        # Offset all game drawing down by HUD_TOP
        game_surface = self.screen.subsurface(
            pygame.Rect(0, HUD_TOP, SCREEN_WIDTH, ROWS * CELL_SIZE))

        # Draw maze
        self.maze.draw(game_surface, self._tick)

        # Draw ghosts (below Pac-Man)
        if self.state != DYING or self._state_timer < 20:
            self.ghosts.draw(game_surface, self._tick)

        # Draw Pac-Man
        self.pacman.draw(game_surface)

        # HUD
        self.ui.draw_hud(self.screen, self.score, self.high_score,
                          self.level, self.lives)

        # Ghost-eat score flashes (in screen coords)
        for cx, cy, pts, t in self._score_flashes:
            # cy is already in screen coords
            self.ui.draw_ghost_score(self.screen, pts, int(cx), int(cy))

        # State overlays
        if self.state == READY:
            self.ui.draw_overlay(game_surface, 'READY!', color=(255, 255, 0))

        elif self.state == DYING:
            pass  # Pac-Man death animation handles it

        elif self.state == WIN:
            self.ui.draw_multi_overlay(game_surface, [
                ('YOU WIN!',       (255, 255, 0), 'large'),
                (f'LEVEL {self.level} CLEAR', (0, 255, 255), 'medium'),
                ('PRESS R TO CONTINUE', (255, 255, 255), 'medium'),
            ])

        elif self.state == GAME_OVER:
            self.ui.draw_multi_overlay(game_surface, [
                ('GAME OVER',     (255, 0, 0), 'large'),
                (f'SCORE: {self.score:06d}', (255, 255, 255), 'medium'),
                ('PRESS R TO RESTART', (255, 255, 0), 'medium'),
            ])

        elif self.state == PAUSED:
            self.ui.draw_paused(game_surface)
