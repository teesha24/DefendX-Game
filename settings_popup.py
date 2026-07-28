import pygame
import os
from database import db
import instructions

# ======================= GLOBAL AUDIO STATE =======================
# Persist while game is running
SFX_ENABLED = True
MUSIC_ENABLED = True

SFX_VOLUME = 0.6
MUSIC_VOLUME = 0.3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def asset(*paths):
    return os.path.join(BASE_DIR, *paths)

# ======================= TOGGLE ICON =======================
class ToggleIcon:
    def __init__(self, on_img, off_img, pos, size=64, state=True):
        self.on_img = pygame.transform.scale(
            pygame.image.load(on_img).convert_alpha(), (size, size)
        )
        self.off_img = pygame.transform.scale(
            pygame.image.load(off_img).convert_alpha(), (size, size)
        )
        self.state = state
        self.rect = self.on_img.get_rect(center=pos)

    def draw(self, surface):
        surface.blit(self.on_img if self.state else self.off_img, self.rect)

    def clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            self.state = not self.state
            return True
        return False

# ======================= SETTINGS POPUP =======================
def settings_popup(screen, button_sound, bg_music):
    """
    screen       : pygame.Surface
    button_sound : pygame.mixer.Sound (UI sound effects)
    bg_music     : pygame.mixer.Sound (looping background music)
    """

    global SFX_ENABLED, MUSIC_ENABLED

    # Load persisted settings for current user (if any)
    user_id, current_username = db.get_current_user()
    if user_id:
        music_val, sfx_val = db.get_settings(user_id)
        MUSIC_ENABLED = music_val
        SFX_ENABLED = sfx_val
        # apply to provided audio objects
        try:
            button_sound.set_volume(SFX_VOLUME if SFX_ENABLED else 0)
        except Exception:
            pass
        try:
            bg_music.set_volume(MUSIC_VOLUME if MUSIC_ENABLED else 0)
        except Exception:
            pass
        try:
            pygame.mixer.music.set_volume(MUSIC_VOLUME if MUSIC_ENABLED else 0)
        except Exception:
            pass

    w, h = screen.get_size()
    clock = pygame.time.Clock()

    popup_rect = pygame.Rect(w // 2 - 200, h // 2 - 210, 400, 420)

    # ======================= FONTS =======================
    title_font = pygame.font.SysFont("arial", 28, bold=True)
    section_font = pygame.font.SysFont("arial", 18, bold=True)
    label_font = pygame.font.SysFont("arial", 16)
    credit_font = pygame.font.SysFont("arial", 20, bold=True)

    # ======================= TOGGLES =======================
    sound_toggle = ToggleIcon(
        asset("assets", "icons", "sound_on.png"),
        asset("assets", "icons", "sound_off.png"),
        (popup_rect.centerx - 100, popup_rect.top + 140),
        state=SFX_ENABLED
    )

    music_toggle = ToggleIcon(
        asset("assets", "icons", "music_on.png"),
        asset("assets", "icons", "music_off.png"),
        (popup_rect.centerx, popup_rect.top + 140),
        state=MUSIC_ENABLED
    )

    # ======================= INSTRUCTION ICON =======================
    instruction_icon = pygame.transform.scale(
        pygame.image.load(asset("assets", "icons", "instructions.png")).convert_alpha(),
        (64, 64)
    )
    instruction_rect = instruction_icon.get_rect(center=(popup_rect.centerx + 100, popup_rect.top + 140))

    # ======================= CLOSE BUTTON =======================
    close_icon = pygame.transform.scale(
        pygame.image.load(asset("assets", "icons", "close.png")).convert_alpha(),
        (32, 32)
    )
    close_rect = close_icon.get_rect(
        topright=(popup_rect.right - 10, popup_rect.top + 10)
    )

    running = True
    while running:

        # -------- Dim Background --------
        dim = pygame.Surface((w, h))
        dim.set_alpha(150)
        dim.fill((0, 0, 0))
        screen.blit(dim, (0, 0))

        # -------- Popup Panel --------
        pygame.draw.rect(screen, (40, 40, 40), popup_rect, border_radius=16)
        pygame.draw.rect(screen, (180, 180, 180), popup_rect, 2, border_radius=16)

        # -------- Title --------
        title_surf = title_font.render("SETTINGS", True, (230, 230, 230))
        screen.blit(
            title_surf,
            title_surf.get_rect(center=(popup_rect.centerx, popup_rect.top + 35))
        )

        # -------- Section --------
        section_surf = section_font.render("Audio Settings", True, (200, 200, 200))
        screen.blit(
            section_surf,
            section_surf.get_rect(center=(popup_rect.centerx, popup_rect.top + 80))
        )

        # -------- Icons --------
        screen.blit(close_icon, close_rect)
        sound_toggle.draw(screen)
        music_toggle.draw(screen)
        screen.blit(instruction_icon, instruction_rect)

        # -------- Labels --------
        sound_label = label_font.render("Sound Effects", True, (210, 210, 210))
        music_label = label_font.render("Music", True, (210, 210, 210))
        instruction_label = label_font.render("Instructions", True, (210, 210, 210))

        screen.blit(
            sound_label,
            sound_label.get_rect(center=(sound_toggle.rect.centerx,
                                         sound_toggle.rect.bottom + 18))
        )

        screen.blit(
            music_label,
            music_label.get_rect(center=(music_toggle.rect.centerx,
                                         music_toggle.rect.bottom + 18))
        )

        screen.blit(
            instruction_label,
            instruction_label.get_rect(center=(instruction_rect.centerx,
                                         instruction_rect.bottom + 18))
        )

        # -------- Divider --------
        pygame.draw.line(
            screen, (100, 100, 100),
            (popup_rect.left + 50, popup_rect.top + 250),
            (popup_rect.right - 50, popup_rect.top + 250), 1
        )

        # -------- Credits --------
        created_by = section_font.render("Developed By", True, (200, 200, 200))
        screen.blit(
            created_by,
            created_by.get_rect(center=(popup_rect.centerx, popup_rect.top + 285))
        )

        names = credit_font.render("Alisha and Teesha", True, (255, 215, 0))
        screen.blit(
            names,
            names.get_rect(center=(popup_rect.centerx, popup_rect.top + 320))
        )

        thanks = label_font.render("Thank you for playing!", True, (150, 150, 150))
        screen.blit(
            thanks,
            thanks.get_rect(center=(popup_rect.centerx, popup_rect.top + 360))
        )

        # ======================= EVENTS =======================
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return

            if event.type == pygame.MOUSEBUTTONDOWN:

                if close_rect.collidepoint(event.pos):
                    running = False

                # � Instructions
                if instruction_rect.collidepoint(event.pos):
                    instructions.show_instructions(screen)

                # �🔊 Sound Effects Toggle
                if sound_toggle.clicked(event):
                    SFX_ENABLED = sound_toggle.state
                    button_sound.set_volume(SFX_VOLUME if SFX_ENABLED else 0)
                    # persist
                    user_id, _ = db.get_current_user()
                    if user_id:
                        db.set_settings(user_id, music_enabled=MUSIC_ENABLED, sfx_enabled=SFX_ENABLED)

                # 🎵 Music Toggle
                if music_toggle.clicked(event):
                    MUSIC_ENABLED = music_toggle.state
                    bg_music.set_volume(MUSIC_VOLUME if MUSIC_ENABLED else 0)
                    try:
                        pygame.mixer.music.set_volume(MUSIC_VOLUME if MUSIC_ENABLED else 0)
                    except:
                        pass
                    # persist
                    user_id, _ = db.get_current_user()
                    if user_id:
                        db.set_settings(user_id, music_enabled=MUSIC_ENABLED, sfx_enabled=SFX_ENABLED)

        pygame.display.update()
        clock.tick(30)
