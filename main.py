import pygame
import sys
import cv2
import os
import tutorial
import settings_popup
import button_play
import profile_popup
import user_state
from database import db

# ======================= INITIAL SETUP =======================
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
pygame.mixer.init()

BASE_WIDTH, BASE_HEIGHT = 1280, 720
screen = pygame.display.set_mode((BASE_WIDTH, BASE_HEIGHT))
pygame.display.set_caption("DefendX")
clock = pygame.time.Clock()

# ======================= PATHS =======================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def asset(*paths):
    return os.path.join(BASE_DIR, *paths)

# ======================= SOUNDS =======================
BUTTON_SOUND = pygame.mixer.Sound(asset("assets", "sounds", "button.mp3"))
BUTTON_SOUND.set_volume(0.6)

EPIC_BG = pygame.mixer.Sound(asset("epic_bg.wav"))
EPIC_BG.set_volume(0.3)

# Channel used to play the looping background sound. Keep reference so wen# we
# can check if it's already playing and avoid overlapping playback.
EPIC_BG_CHANNEL = None

def is_epic_bg_playing():
    try:
        return EPIC_BG_CHANNEL is not None and EPIC_BG_CHANNEL.get_busy()
    except Exception:
        return False

def play_epic_bg():
    global EPIC_BG_CHANNEL
    try:
        if not is_epic_bg_playing():
            EPIC_BG_CHANNEL = EPIC_BG.play(loops=-1)
    except Exception:
        pass

def stop_epic_bg():
    try:
        EPIC_BG.stop()
    except Exception:
        pass

def apply_user_audio_settings(username):
    # get persisted settings and apply volumes
    try:
        if username:
            music_enabled, sfx_enabled = user_state.get_user_settings(username)
        else:
            music_enabled, sfx_enabled = True, True
    except Exception:
        music_enabled, sfx_enabled = True, True

    # Use settings_popup's volume constants
    try:
        BUTTON_SOUND.set_volume(settings_popup.SFX_VOLUME if sfx_enabled else 0)
    except Exception:
        pass
    try:
        EPIC_BG.set_volume(settings_popup.MUSIC_VOLUME if music_enabled else 0)
    except Exception:
        pass

# ======================= GLOBAL STATES =======================
play_mode = None

def get_current_user_from_db():
    """Get current user from database - always queries fresh"""
    user_id, username = db.get_current_user()
    return username

current_user = get_current_user_from_db()
# apply user audio settings before playing
apply_user_audio_settings(current_user)
# start background music after applying user prefs (only if not already playing)
play_epic_bg()

# ======================= COLORS =======================
BLACK = (0, 0, 0)
BROWN = (120, 75, 40)
BEIGE = (230, 215, 180)

# ======================= FONTS =======================
FONT_PATH = asset("assets", "fonts", "BAD GRUNGE.ttf")

def load_fonts(h):
    return (
        pygame.font.Font(FONT_PATH, int(h * 0.12)),
        pygame.font.Font(FONT_PATH, int(h * 0.05)),
        pygame.font.Font(FONT_PATH, int(h * 0.06)),
        pygame.font.Font(None, int(h * 0.03))
    )

title_font, story_font, button_font, label_font = load_fonts(BASE_HEIGHT)

# ======================= SAFE ICON LOADER =======================
def load_icon(path, size):
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, (size, size))
    except Exception:
        print(f"ERROR loading icon: {path}")
        return None

# ======================= UI COMPONENTS =======================
class Button:
    def __init__(self, text, rect, img_path):
        self.base_rect = rect.copy()
        self.rect = rect.copy()
        img = pygame.image.load(img_path).convert_alpha()
        self.img_base = pygame.transform.scale(img, rect.size)
        self.img_hover = pygame.transform.scale(
            img, (int(rect.width * 1.1), int(rect.height * 1.1))
        )
        self.text_surf = button_font.render(text, True, BROWN)

    def draw(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        img = self.img_hover if self.rect.collidepoint(mouse_pos) else self.img_base
        self.rect = img.get_rect(center=self.base_rect.center)
        surface.blit(img, self.rect)
        surface.blit(self.text_surf, self.text_surf.get_rect(center=self.rect.center))

    def clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            BUTTON_SOUND.play()
            return True
        return False

class ImageIcon:
    def __init__(self, image, x, y, size=48, hover_scale=1.15):
        self.image_src = image
        self.size = size
        self.hover_scale = hover_scale

        if image:
            self.base_image = pygame.transform.scale(image, (size, size))
            self.hover_image = pygame.transform.scale(
                image, (int(size * hover_scale), int(size * hover_scale))
            )
            self.base_rect = self.base_image.get_rect(topleft=(x, y))
            self.rect = self.base_rect.copy()
        else:
            self.base_rect = None
            self.rect = None

    def draw(self, surface):
        if not self.base_rect:
            return
        hovered = self.base_rect.collidepoint(pygame.mouse.get_pos())
        img = self.hover_image if hovered else self.base_image
        self.rect = img.get_rect(center=self.base_rect.center)
        surface.blit(img, self.rect)

    def clicked(self, event):
        if self.rect and event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            BUTTON_SOUND.play()
            return True
        return False


def draw_back_arrow(surface, x=20, y=20, size=48, color=BEIGE, border=3):
    rect = pygame.Rect(x, y, size, size)
    points = [
        (x + int(size * 0.7), y + int(size * 0.2)),
        (x + int(size * 0.3), y + int(size * 0.5)),
        (x + int(size * 0.7), y + int(size * 0.8)),
    ]
    pygame.draw.polygon(surface, color, points)
    pygame.draw.polygon(surface, BROWN, points, border)
    return rect

# ======================= VIDEO =======================
menu_video = cv2.VideoCapture(asset("Defendx menu.mp4"))

def get_menu_video_surface(w, h):
    global menu_video
    ret, frame = menu_video.read()
    if not ret:
        # Reset video to beginning if it ended
        menu_video.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = menu_video.read()
    if not ret:
        # Fallback: create black surface if video can't be read
        return pygame.Surface((w, h))
    
    try:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.resize(frame, (w, h))
        surface = pygame.Surface((w, h))
        pygame.surfarray.blit_array(surface, frame.swapaxes(0, 1))
        return surface
    except Exception:
        # Return black surface on any error
        return pygame.Surface((w, h))

def draw_text(text, font, color, pos):
    surf = font.render(text, True, color)
    screen.blit(surf, surf.get_rect(center=pos))

# ======================= LOAD ICONS =======================
PROFILE_ICON = load_icon(asset("assets", "icons", "profile.png"), 48)
SETTINGS_ICON = load_icon(asset("assets", "icons", "settings.png"), 48)

# ======================= MAIN MENU =======================
def main_menu():
    global current_user
    w, h = screen.get_size()

    start_btn = Button("Start Game", pygame.Rect(w//2 - 160, int(h * 0.5), 320, 60),
                       asset("assets", "images", "button.png"))
    exit_btn = Button("Exit", pygame.Rect(w//2 - 160, int(h * 0.65), 320, 60),
                      asset("assets", "images", "button.png"))

    profile_icon = ImageIcon(PROFILE_ICON, w - 70, 30)
    settings_icon = ImageIcon(SETTINGS_ICON, w - 70, 95)

    while True:
        screen.blit(get_menu_video_surface(w, h), (0, 0))

        overlay = pygame.Surface((w, h))
        overlay.fill(BLACK)
        overlay.set_alpha(90)
        screen.blit(overlay, (0, 0))

        start_btn.draw(screen)
        exit_btn.draw(screen)
        profile_icon.draw(screen)
        settings_icon.draw(screen)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"

            if start_btn.clicked(event):
                return "select_play_mode"

            if exit_btn.clicked(event):
                return "quit"

            if profile_icon.clicked(event):
                profile_popup.profile_popup(screen)
                current_user = get_current_user_from_db()
                apply_user_audio_settings(current_user)

            if settings_icon.clicked(event):
                settings_popup.settings_popup(screen, BUTTON_SOUND, EPIC_BG)

        pygame.display.update()
        clock.tick(30)

# ======================= SELECT PLAY MODE =======================
def select_play_mode():
    global play_mode, current_user
    w, h = screen.get_size()

    webcam_btn = Button("Webcam Play", pygame.Rect(w//2 - 160, int(h * 0.42), 320, 60),
                        asset("assets", "images", "button.png"))
    button_btn = Button("Button Play", pygame.Rect(w//2 - 160, int(h * 0.55), 320, 60),
                        asset("assets", "images", "button.png"))
    # back button replaced by top-left back arrow

    profile_icon = ImageIcon(PROFILE_ICON, w - 70, 30)
    settings_icon = ImageIcon(SETTINGS_ICON, w - 70, 95)

    while True:
        screen.blit(get_menu_video_surface(w, h), (0, 0))

        overlay = pygame.Surface((w, h))
        overlay.fill(BLACK)
        overlay.set_alpha(120)
        screen.blit(overlay, (0, 0))

        draw_text("Choose Your Path", story_font, BEIGE, (w//2, int(h * 0.28)))

        webcam_btn.draw(screen)
        button_btn.draw(screen)
        back_rect = draw_back_arrow(screen, 20, 20, 48)
        profile_icon.draw(screen)
        settings_icon.draw(screen)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"

            if webcam_btn.clicked(event):
                play_mode = "webcam"
                return "gameplay"

            if button_btn.clicked(event):
                play_mode = "button"
                return "gameplay"

            if event.type == pygame.MOUSEBUTTONDOWN and back_rect.collidepoint(event.pos):
                BUTTON_SOUND.play()
                return "menu"

            if profile_icon.clicked(event):
                profile_popup.profile_popup(screen)
                current_user = get_current_user_from_db()
                apply_user_audio_settings(current_user)

            if settings_icon.clicked(event):
                settings_popup.settings_popup(screen, BUTTON_SOUND, EPIC_BG)

        pygame.display.update()
        clock.tick(30)

# ======================= STORY =======================
def story_screen():
    video = cv2.VideoCapture(asset("Defendx.mp4"))

    while True:
        ret, frame = video.read()
        if not ret:
            break
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.resize(frame, screen.get_size())
        surface = pygame.Surface(screen.get_size())
        pygame.surfarray.blit_array(surface, frame.swapaxes(0, 1))
        screen.blit(surface, (0, 0))
        pygame.display.update()

        for event in pygame.event.get():
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                video.release()
                return "menu"
            if event.type == pygame.QUIT:
                video.release()
                # Don't play any sounds during cleanup
                pygame.mixer.stop()
                pygame.mixer.music.stop()
                pygame.quit()
                sys.exit()

        clock.tick(30)

    video.release()
    return "menu"

# ======================= GAMEPLAY =======================
def gameplay_page():
    return button_play.run_button_play() if play_mode == "button" else tutorial.run_tutorial(play_mode)

# ======================= PAGE MANAGER =======================
current_page = "story"
running = True

try:
    while running:
        if current_page == "story":
            current_page = story_screen()
        elif current_page == "menu":
            # Ensure music is playing when returning to menu
            if not is_epic_bg_playing():
                play_epic_bg()
            current_page = main_menu()
        elif current_page == "select_play_mode":
            # Ensure music is playing when returning to select play mode
            if not is_epic_bg_playing():
                play_epic_bg()
            current_page = select_play_mode()
        elif current_page == "gameplay":
            current_page = gameplay_page()
        elif current_page == "quit":
            running = False
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    # ▶ STOP MUSIC AND CLOSE DATABASE
    stop_epic_bg()
    db.close()
    pygame.quit()
    sys.exit()
