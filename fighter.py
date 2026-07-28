import pygame
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ----------------- Sounds -----------------
try:
    import settings_popup
except Exception:
    settings_popup = None

PUNCH_SOUND = None
KICK_SOUND = None
try:
    punch_path = os.path.join(BASE_DIR, "assets", "sounds", "punch.ogg")
    kick_path = os.path.join(BASE_DIR, "assets", "sounds", "kick.ogg")
    if os.path.isfile(punch_path):
        PUNCH_SOUND = pygame.mixer.Sound(punch_path)
    if os.path.isfile(kick_path):
        KICK_SOUND = pygame.mixer.Sound(kick_path)
except Exception:
    PUNCH_SOUND = None
    KICK_SOUND = None

def asset(*paths):
    return os.path.join(BASE_DIR, *paths)

def load_scaled(path, scale=(240, 320)):
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.smoothscale(img, scale)

class Fighter:
    def __init__(self, x, y):
        self.flip = False
        self.ground_y = y
        self.scale = (240, 320)

        self.animations = {
            "idle": [load_scaled(asset("assets", "walk", "walk0.png"), self.scale)],
            "walk": [
                load_scaled(asset("assets", "walk", "walk0.png"), self.scale),
                load_scaled(asset("assets", "walk", "walk1.png"), self.scale),
                load_scaled(asset("assets", "walk", "walk2.png"), self.scale),
            ],
            "punch": [
                load_scaled(asset("assets", "punch", "rightpunch1.png"), self.scale),
                load_scaled(asset("assets", "punch", "rightpunch2.png"), self.scale),
            ],
            "kick": [
                load_scaled(asset("assets", "kick", "kick.png"), self.scale)
            ],
            "block": [
                load_scaled(asset("assets", "block", "block.png"), self.scale)
            ],
            "dodge": [
                load_scaled(asset("assets", "dodge", "dodge.png"), self.scale)
            ]
        }

        self.action = "idle"
        self.frame = 0
        self.image = self.animations[self.action][self.frame]
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.update_time = pygame.time.get_ticks()

        self.speed = 6
        self.running = False

        self.attacking = False
        self.blocking = False
        self.dodging = False
        self.cooldown = 0

    # ================= MOVE =================
    def move(self, screen_width, allowed_keys=None):
        dx = 0
        self.running = False
        keys = pygame.key.get_pressed()

        def is_allowed(key):
            return allowed_keys is None or key in allowed_keys

        if not (self.attacking or self.blocking or self.dodging):

            if keys[pygame.K_a] and is_allowed(pygame.K_a):
                dx = -self.speed
                self.running = True
                self.flip = True

            if keys[pygame.K_d] and is_allowed(pygame.K_d):
                dx = self.speed
                self.running = True
                self.flip = False

            if keys[pygame.K_f] and is_allowed(pygame.K_f):
                self.attack("punch")

            if keys[pygame.K_g] and is_allowed(pygame.K_g):
                self.attack("kick")

            if keys[pygame.K_b] and is_allowed(pygame.K_b):
                self.block()

            if keys[pygame.K_v] and is_allowed(pygame.K_v):
                self.dodge()

        self.rect.x += dx

        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > screen_width:
            self.rect.right = screen_width

        if self.cooldown > 0:
            self.cooldown -= 1

    # ================= ACTIONS =================
    def attack(self, kind):
        if self.cooldown == 0:
            self.attacking = True
            self.set_action(kind)
            self.cooldown = 25
            # play SFX (respect settings_popup mute/volume)
            try:
                vol = settings_popup.SFX_VOLUME if (settings_popup and settings_popup.SFX_ENABLED) else 0
            except Exception:
                vol = 0.6
            try:
                if kind == "punch" and PUNCH_SOUND:
                    PUNCH_SOUND.set_volume(vol)
                    PUNCH_SOUND.play()
                if kind == "kick" and KICK_SOUND:
                    KICK_SOUND.set_volume(vol)
                    KICK_SOUND.play()
            except Exception:
                pass

    def block(self):
        if self.cooldown == 0:
            self.blocking = True
            self.set_action("block")
            self.cooldown = 20

    def dodge(self):
        if self.cooldown == 0:
            self.dodging = True
            self.set_action("dodge")
            self.cooldown = 25

    def set_action(self, action):
        if action != self.action:
            self.action = action
            self.frame = 0
            self.update_time = pygame.time.get_ticks()

    # ================= UPDATE =================
    def update(self):
        if self.attacking or self.blocking or self.dodging:
            pass
        elif self.running:
            self.set_action("walk")
        else:
            self.set_action("idle")

        if pygame.time.get_ticks() - self.update_time > 120:
            self.frame += 1
            self.update_time = pygame.time.get_ticks()

        if self.frame >= len(self.animations[self.action]):
            self.frame = 0
            self.attacking = False
            self.blocking = False
            self.dodging = False

        self.image = self.animations[self.action][self.frame]
        self.rect = self.image.get_rect(
            midbottom=(self.rect.centerx, self.ground_y)
        )

    # ================= DRAW =================
    def draw(self, surface):
        surface.blit(
            pygame.transform.flip(self.image, self.flip, False),
            self.rect
        )
