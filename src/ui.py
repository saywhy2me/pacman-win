"""
ui.py — HUD rendering: score, lives, level, messages.
"""

import pygame
import math

CELL_SIZE = 24
COLS = 28
ROWS = 31

MAZE_WIDTH  = COLS * CELL_SIZE   # 672
MAZE_HEIGHT = ROWS * CELL_SIZE   # 744
HUD_TOP     = 24   # pixels for top HUD
HUD_BOTTOM  = 40   # pixels for bottom HUD

SCREEN_WIDTH  = MAZE_WIDTH
SCREEN_HEIGHT = MAZE_HEIGHT + HUD_TOP + HUD_BOTTOM

# Colors
WHITE   = (255, 255, 255)
YELLOW  = (255, 255, 0)
CYAN    = (0,   255, 255)
RED     = (255, 0,   0)
BLACK   = (0,   0,   0)
GREY    = (180, 180, 180)


class UI:
    """Renders all HUD elements and overlay messages."""

    def __init__(self):
        self._font_large  = None
        self._font_medium = None
        self._font_small  = None
        self._life_icon   = None
        self._init_fonts()

    def _init_fonts(self):
        pygame.font.init()
        try:
            self._font_large  = pygame.font.SysFont('consolas', 28, bold=True)
            self._font_medium = pygame.font.SysFont('consolas', 20, bold=True)
            self._font_small  = pygame.font.SysFont('consolas', 14)
        except Exception:
            self._font_large  = pygame.font.Font(None, 28)
            self._font_medium = pygame.font.Font(None, 20)
            self._font_small  = pygame.font.Font(None, 14)

    def draw_hud(self, surface, score, high_score, level, lives):
        """Draw top and bottom HUD bars."""
        # Top bar background
        pygame.draw.rect(surface, BLACK, (0, 0, SCREEN_WIDTH, HUD_TOP))

        # Score (left)
        score_surf = self._font_medium.render(f'SCORE {score:06d}', True, WHITE)
        surface.blit(score_surf, (8, 4))

        # High score (center)
        hi_surf = self._font_medium.render(f'BEST {high_score:06d}', True, YELLOW)
        hi_rect = hi_surf.get_rect(centerx=SCREEN_WIDTH // 2, top=4)
        surface.blit(hi_surf, hi_rect)

        # Level (right)
        lvl_surf = self._font_medium.render(f'LVL {level:02d}', True, CYAN)
        lvl_rect = lvl_surf.get_rect(right=SCREEN_WIDTH - 8, top=4)
        surface.blit(lvl_surf, lvl_rect)

        # Bottom bar
        bottom_y = HUD_TOP + MAZE_HEIGHT
        pygame.draw.rect(surface, BLACK, (0, bottom_y, SCREEN_WIDTH, HUD_BOTTOM))

        # Lives label
        lives_label = self._font_small.render('LIVES:', True, WHITE)
        surface.blit(lives_label, (8, bottom_y + 10))

        # Draw life icons (small pac-man circles)
        icon_x = 60
        icon_y = bottom_y + 20
        for i in range(lives):
            self._draw_life_icon(surface, icon_x + i * 22, icon_y)

    def _draw_life_icon(self, surface, cx, cy):
        """Draw a small Pac-Man icon for life counter."""
        r = 9
        points = [(cx, cy)]
        start = math.radians(30)
        end   = math.radians(330)
        steps = 20
        for i in range(steps + 1):
            angle = start + (end - start) * i / steps
            points.append((
                cx + int(r * math.cos(angle)),
                cy - int(r * math.sin(angle))
            ))
        if len(points) >= 3:
            pygame.draw.polygon(surface, YELLOW, points)

    def draw_overlay(self, surface, message, color=YELLOW, size='large'):
        """Draw a centered text overlay on the maze area."""
        font = self._font_large if size == 'large' else self._font_medium
        surf = font.render(message, True, color)
        rect = surf.get_rect(
            centerx=SCREEN_WIDTH // 2,
            centery=HUD_TOP + MAZE_HEIGHT // 2
        )
        # Draw background box
        pad = 12
        bg_rect = rect.inflate(pad * 2, pad * 2)
        pygame.draw.rect(surface, BLACK, bg_rect)
        pygame.draw.rect(surface, color, bg_rect, 2)
        surface.blit(surf, rect)

    def draw_multi_overlay(self, surface, lines):
        """Draw multiple centered lines."""
        total_h = len(lines) * 36
        start_y = HUD_TOP + MAZE_HEIGHT // 2 - total_h // 2

        # Background box
        max_w = max(
            self._font_large.size(text)[0] for text, _, _ in lines
        )
        pad = 16
        bg_rect = pygame.Rect(
            SCREEN_WIDTH // 2 - max_w // 2 - pad,
            start_y - pad,
            max_w + pad * 2,
            total_h + pad * 2
        )
        pygame.draw.rect(surface, BLACK, bg_rect)
        pygame.draw.rect(surface, YELLOW, bg_rect, 2)

        for i, (text, color, size) in enumerate(lines):
            font = self._font_large if size == 'large' else self._font_medium
            surf = font.render(text, True, color)
            rect = surf.get_rect(centerx=SCREEN_WIDTH // 2,
                                  top=start_y + i * 36)
            surface.blit(surf, rect)

    def draw_menu(self, surface, high_score, tick):
        """Draw the main menu screen."""
        surface.fill(BLACK)

        # Title
        title_font = pygame.font.SysFont('consolas', 48, bold=True)
        title = title_font.render('PAC-MAN', True, YELLOW)
        surface.blit(title, title.get_rect(centerx=SCREEN_WIDTH // 2,
                                           centery=SCREEN_HEIGHT // 4))

        # Subtitle
        sub = self._font_medium.render('WINDOWS EDITION', True, CYAN)
        surface.blit(sub, sub.get_rect(centerx=SCREEN_WIDTH // 2,
                                       centery=SCREEN_HEIGHT // 4 + 50))

        # High score
        hi = self._font_medium.render(f'HIGH SCORE: {high_score:06d}', True, WHITE)
        surface.blit(hi, hi.get_rect(centerx=SCREEN_WIDTH // 2,
                                      centery=SCREEN_HEIGHT // 2 - 20))

        # Blink "press any key"
        if (tick // 30) % 2 == 0:
            start = self._font_medium.render('PRESS ANY KEY TO START', True, WHITE)
            surface.blit(start, start.get_rect(centerx=SCREEN_WIDTH // 2,
                                                centery=SCREEN_HEIGHT // 2 + 40))

        # Controls hint
        controls = [
            'WASD / ARROW KEYS to move',
            'P to pause   |   ESC to quit',
        ]
        for i, line in enumerate(controls):
            surf = self._font_small.render(line, True, GREY)
            surface.blit(surf, surf.get_rect(centerx=SCREEN_WIDTH // 2,
                                              centery=SCREEN_HEIGHT * 3 // 4 + i * 20))

    def draw_ghost_score(self, surface, points, cx, cy):
        """Flash ghost-eat score at position."""
        surf = self._font_medium.render(str(points), True, CYAN)
        rect = surf.get_rect(center=(cx, cy))
        surface.blit(surf, rect)

    def draw_paused(self, surface):
        self.draw_overlay(surface, 'PAUSED', color=WHITE)
