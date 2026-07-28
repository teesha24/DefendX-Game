import pygame
import sys
import os
from fighter import Fighter
from game.main_game import run_game
from database import db
import settings_popup

# ================= INIT =================
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("DefendX Button Tutorial")
clock = pygame.time.Clock()

# ================= SOUND =================
BUTTON_SOUND = pygame.mixer.Sound("assets/sounds/button.mp3")


# ================= COLORS =================
BLACK = (0, 0, 0)
GREEN = (0, 200, 0)
GRAY = (120, 120, 120)
LIGHT_GRAY = (220, 220, 220)
WHITE = (255, 255, 255)

# ================= FONTS =================
title_font = pygame.font.SysFont("arial", 36, bold=True)
text_font = pygame.font.SysFont("arial", 22)

# ================= UI HELPERS =================
def draw_text(text, font, color, pos):
    surf = font.render(text, True, color)
    screen.blit(surf, surf.get_rect(center=pos))

def draw_button(text, pos, w=180, h=50):
    rect = pygame.Rect(0, 0, w, h)
    rect.center = pos
    pygame.draw.rect(screen, LIGHT_GRAY, rect, border_radius=10)
    pygame.draw.rect(screen, BLACK, rect, 3, border_radius=10)
    draw_text(text, text_font, BLACK, rect.center)
    return rect

def draw_back_arrow(x=20, y=20, size=48, color=LIGHT_GRAY, border=3):
    rect = pygame.Rect(x, y, size, size)
    points = [
        (x + int(size * 0.7), y + int(size * 0.2)),
        (x + int(size * 0.3), y + int(size * 0.5)),
        (x + int(size * 0.7), y + int(size * 0.8)),
    ]
    pygame.draw.polygon(screen, color, points)
    pygame.draw.polygon(screen, BLACK, points, border)
    return rect

# ================= GROUND =================
GROUND_HEIGHT = int(HEIGHT * 0.4)
GROUND_Y = HEIGHT - GROUND_HEIGHT

# ================= FIGHTER =================
player = Fighter(WIDTH // 2, GROUND_Y)

# ================= TUTORIAL STEPS =================
STEPS = [
    ("MOVE",  "Press A or D to move", [pygame.K_a, pygame.K_d]),
    ("PUNCH", "Press F to punch",     [pygame.K_f]),
    ("BLOCK", "Press B to block",     [pygame.K_b]),
    ("KICK",  "Press G to kick",      [pygame.K_g]),
    ("DODGE", "Press V to dodge",     [pygame.K_v]),
]

# ================= STATE =================
current_step = 0
flash_timer = 0
tutorial_finished = False
hide_player = False

DODGE_PLAY_FRAMES = 22
EXIT_DELAY_FRAMES = 15

dodge_timer = 0
exit_timer = 0

# ================= RESET FUNCTION (⭐ FIX) =================
def reset_tutorial_state():
    global current_step, flash_timer
    global tutorial_finished, hide_player
    global dodge_timer, exit_timer

    current_step = 0
    flash_timer = 0
    tutorial_finished = False
    hide_player = False
    dodge_timer = 0
    exit_timer = 0

# ================= MAIN LOOP =================
def run_button_play():
    global current_step, flash_timer
    global tutorial_finished, hide_player
    global dodge_timer, exit_timer

    # ⭐ RESET EVERY TIME TUTORIAL OPENS
    reset_tutorial_state()

    # apply user's SFX mute setting to BUTTON_SOUND
    user_id, user = db.get_current_user()
    try:
        if user_id:
            _, sfx_enabled = db.get_settings(user_id)
        else:
            sfx_enabled = settings_popup.SFX_ENABLED
        BUTTON_SOUND.set_volume(settings_popup.SFX_VOLUME if sfx_enabled else 0)
    except Exception:
        BUTTON_SOUND.set_volume(settings_popup.SFX_VOLUME)

    if user_id and db.is_button_tutorial_done(user_id):
        # stop menu/background sounds before entering game
        try:
            pygame.mixer.stop()
            pygame.mixer.music.stop()
        except Exception:
            pass
        result = run_game()
        # restore epic intro music when returning to menu
        try:
            pygame.mixer.stop()
            pygame.mixer.music.stop()
            epic_path = os.path.join(os.path.dirname(__file__), "epic_bg.wav")
            if os.path.isfile(epic_path):
                pygame.mixer.music.load(epic_path)
                pygame.mixer.music.play(-1)
                try:
                    pygame.mixer.music.set_volume(settings_popup.MUSIC_VOLUME)
                except Exception:
                    pass
        except Exception:
            pass
        if result == "menu":
            return "menu"
        sys.exit()

    while True:
        clock.tick(60)

        allowed_keys = None
        if not tutorial_finished and current_step < len(STEPS):
            allowed_keys = STEPS[current_step][2]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"

            # ===== KEYBOARD STEP DETECTION =====
            if event.type == pygame.KEYDOWN and not tutorial_finished:
                if event.key in STEPS[current_step][2]:
                    if BUTTON_SOUND.get_volume() > 0:
                        BUTTON_SOUND.play()
                    flash_timer = 15

                    if STEPS[current_step][0] == "DODGE":
                        tutorial_finished = True
                        dodge_timer = DODGE_PLAY_FRAMES
                        user_id, user = db.get_current_user()
                        if user_id:
                            db.set_button_tutorial_done(user_id)

                    current_step += 1

            # ===== MOUSE INPUT =====
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos

                # 🔙 BACK ARROW
                if back_rect.collidepoint(mx, my):
                    if BUTTON_SOUND.get_volume() > 0:
                        BUTTON_SOUND.play()
                    reset_tutorial_state()
                    return "select_play_mode"

                if not tutorial_finished:
                    if prev_btn.collidepoint(mx, my):
                        if BUTTON_SOUND.get_volume() > 0:
                            BUTTON_SOUND.play()
                        current_step = max(0, current_step - 1)

                    if next_btn.collidepoint(mx, my):
                        if BUTTON_SOUND.get_volume() > 0:
                            BUTTON_SOUND.play()
                        current_step += 1

        # ===== UPDATE PLAYER =====
        if not hide_player:
            player.move(WIDTH, allowed_keys)
            player.update()

        if flash_timer > 0:
            flash_timer -= 1

        # ===== HANDLE DODGE FINISH =====
        if tutorial_finished and not hide_player:
            dodge_timer -= 1
            if dodge_timer <= 0:
                hide_player = True
                exit_timer = EXIT_DELAY_FRAMES

        # ===== EXIT =====
        if hide_player:
            exit_timer -= 1
            if exit_timer <= 0:
                # stop menu/background sounds before entering game
                try:
                    pygame.mixer.stop()
                    pygame.mixer.music.stop()
                except Exception:
                    pass
                result = run_game()
                
                # Ensure all game music is stopped when returning
                try:
                    pygame.mixer.stop()
                    pygame.mixer.music.stop()
                except Exception:
                    pass
                # restore epic intro music when returning to menu
                try:
                    epic_path = os.path.join(os.path.dirname(__file__), "epic_bg.wav")
                    if os.path.isfile(epic_path):
                        pygame.mixer.music.load(epic_path)
                        pygame.mixer.music.play(-1)
                        try:
                            pygame.mixer.music.set_volume(settings_popup.MUSIC_VOLUME)
                        except Exception:
                            pass
                except Exception:
                    pass

                if result == "menu":
                    return "menu"
                sys.exit()

        # ===== DRAW =====
        screen.fill(BLACK)

        back_rect = draw_back_arrow(20, 20, 48)

        if not hide_player:
            player.draw(screen)

        if not tutorial_finished and current_step < len(STEPS):
            title, instruction, _ = STEPS[current_step]
            draw_text("BUTTON PLAY TUTORIAL", title_font, GREEN, (WIDTH // 2, 40))
            draw_text(instruction, text_font, WHITE, (WIDTH // 2, 90))

            bar_x = WIDTH // 2 - 150
            bar_y = HEIGHT - 160
            pygame.draw.rect(screen, GRAY, (bar_x, bar_y, 300, 20), border_radius=5)

            if flash_timer > 0:
                pygame.draw.rect(screen, GREEN, (bar_x, bar_y, 300, 20), border_radius=5)

            prev_btn = draw_button("Previous", (WIDTH // 2 - 110, HEIGHT - 80))
            next_btn = draw_button("Skip Step", (WIDTH // 2 + 110, HEIGHT - 80))

        pygame.display.flip()
