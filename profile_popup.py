import pygame
import sys
import os
import re
from database import db

pygame.font.init()

# ======================= COLORS =======================
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BEIGE = (230, 215, 180)
BROWN = (120, 75, 40)
LIGHT_BLUE = (173, 216, 230)
RED = (255, 50, 50)
GREEN = (34, 139, 34)

# ======================= FONTS =======================
FONT = pygame.font.SysFont("arial", 16)
TITLE_FONT = pygame.font.SysFont("arial", 28, bold=True)

# ======================= BASE DIR =======================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ======================= DB HELPERS =======================
def get_current_user():
    """Get current logged-in username."""
    _, username = db.get_current_user()
    return username

def set_current_user(username):
    """Set current user during login."""
    if username:
        user = db.get_user_by_username(username)
        if user:
            db.set_current_user(user[0], username)
    else:
        db.logout_user()

def is_password_complex(password):
    if len(password) < 6:
        return False, "Min 6 characters required"
    if not re.search(r"[A-Z]", password):
        return False, "Need 1 Uppercase letter"
    if not re.search(r"[a-z]", password):
        return False, "Need 1 Lowercase letter"
    if not re.search(r"\d", password):
        return False, "Need 1 Number"
    return True, ""

# ======================= INPUT BOX =======================
class InputBox:
    def __init__(self, x, y, w, h, text="", is_password=False):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = (80, 80, 80)
        self.text = str(text)   # ✅ ENSURE STRING
        self.is_password = is_password
        self.show_text = not is_password
        self.active = False
        self.toggle_rect = pygame.Rect(x + w + 5, y, 50, h)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)

            if self.is_password and self.toggle_rect.collidepoint(event.pos):
                self.show_text = not self.show_text

            self.color = (100, 100, 100) if self.active else (80, 80, 80)

        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif len(self.text) < 18:
                self.text += event.unicode

    def draw(self, screen):
        pygame.draw.rect(screen, (60, 60, 60), self.rect)
        pygame.draw.rect(screen, (180, 180, 180), self.rect, 2)

        display = self.text if self.show_text else "*" * len(self.text)
        txt = FONT.render(str(display), True, (210, 210, 210))  # Light gray text
        screen.blit(txt, (self.rect.x + 5, self.rect.y + 7))

        if self.is_password:
            pygame.draw.rect(screen, (70, 70, 70), self.toggle_rect)
            pygame.draw.rect(screen, (180, 180, 180), self.toggle_rect, 1)
            label = "Hide" if self.show_text else "Show"
            lbl = FONT.render(label, True, (210, 210, 210))
            screen.blit(lbl, lbl.get_rect(center=self.toggle_rect.center))

# ======================= BUTTON =======================
class Button:
    def __init__(self, x, y, w, h, text):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text

    def draw(self, screen):
        pygame.draw.rect(screen, (70, 70, 70), self.rect)
        pygame.draw.rect(screen, (180, 180, 180), self.rect, 2)
        txt = FONT.render(self.text, True, (210, 210, 210))
        screen.blit(txt, txt.get_rect(center=self.rect.center))

    def clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos)

# ======================= PROFILE POPUP =======================
def profile_popup(screen):
    current_user = get_current_user()
    w, h = screen.get_size()
    popup_rect = pygame.Rect((w - 500)//2, (h - 350)//2, 500, 350)

    # ---------------- CLOSE (❌) ICON ----------------
    close_icon = pygame.transform.scale(
        pygame.image.load(os.path.join(BASE_DIR, "assets", "icons", "close.png")).convert_alpha(),
        (32, 32)
    )
    close_rect = close_icon.get_rect(
        topright=(popup_rect.right - 10, popup_rect.top + 10)
    )

    # ---------------- PROFILE ICON ----------------
    try:
        profile_icon = pygame.transform.scale(
            pygame.image.load(os.path.join(BASE_DIR, "assets", "icons", "profile.png")).convert_alpha(),
            (80, 80)
        )
        profile_icon_rect = profile_icon.get_rect(center=(w//2, popup_rect.y + 100))
    except Exception:
        profile_icon = None
        profile_icon_rect = None

    # ---------------- INPUTS ----------------
    username_box = InputBox(popup_rect.x + 150, popup_rect.y + 100, 200, 32)
    password_box = InputBox(
        popup_rect.x + 150,
        popup_rect.y + 160,
        200,
        32,
        is_password=True
    )

    login_btn = Button(popup_rect.x + 80, popup_rect.y + 260, 120, 40, "Login")
    register_btn = Button(popup_rect.x + 250, popup_rect.y + 260, 150, 40, "Register")
    logout_btn = Button(popup_rect.x + 175, popup_rect.y + 260, 150, 40, "Logout")

    message = ""
    msg_color = RED
    clock = pygame.time.Clock()
    running = True

    while running:
        # ----------- DIM BACKGROUND -----------
        overlay = pygame.Surface((w, h))
        overlay.set_alpha(150)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))

        # ----------- POPUP BOX -----------
        pygame.draw.rect(screen, (40, 40, 40), popup_rect, border_radius=12)
        pygame.draw.rect(screen, (180, 180, 180), popup_rect, 4, border_radius=12)

        # ----------- CLOSE ICON -----------
        screen.blit(close_icon, close_rect)

        # ----------- TITLE -----------
        title = TITLE_FONT.render("User Profile", True, (230, 230, 230))
        screen.blit(title, title.get_rect(center=(w//2, popup_rect.y + 20)))

        # ----------- CONTENT -----------
        if current_user:
            # Draw profile icon
            if profile_icon and profile_icon_rect:
                screen.blit(profile_icon, profile_icon_rect)
            
            # Draw username
            username_text = TITLE_FONT.render(current_user, True, (210, 210, 210))
            screen.blit(username_text, username_text.get_rect(center=(w//2, popup_rect.y + 160)))
            
            # Draw logout button
            logout_btn.draw(screen)
        else:
            screen.blit(FONT.render("Username:", True, (210, 210, 210)),
                        (popup_rect.x + 40, popup_rect.y + 105))
            screen.blit(FONT.render("Password:", True, (210, 210, 210)),
                        (popup_rect.x + 40, popup_rect.y + 165))

            username_box.draw(screen)
            password_box.draw(screen)
            login_btn.draw(screen)
            register_btn.draw(screen)

        if message:
            msg = FONT.render(message, True, msg_color)
            screen.blit(msg, msg.get_rect(center=(w//2, popup_rect.y + 225)))

        # ----------- EVENTS -----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # ❌ CLOSE POPUP
            if event.type == pygame.MOUSEBUTTONDOWN:
                if close_rect.collidepoint(event.pos):
                    running = False

            if not current_user:
                username_box.handle_event(event)
                password_box.handle_event(event)

                if login_btn.clicked(event):
                    user_id = db.login_user(username_box.text, password_box.text)
                    if user_id:
                        current_user = username_box.text
                        running = False
                    else:
                        message = "Invalid Credentials"
                        msg_color = RED

                if register_btn.clicked(event):
                    valid, err = is_password_complex(password_box.text)
                    if not valid:
                        message = err
                        msg_color = RED
                    else:
                        user_id = db.register_user(username_box.text, password_box.text)
                        if user_id:
                            message = "Registered! Now Login."
                            msg_color = GREEN
                        else:
                            message = "User already exists"
                            msg_color = RED
            else:
                if logout_btn.clicked(event):
                    db.logout_user()
                    current_user = None
                    running = False

        pygame.display.update()
        clock.tick(30)

    return current_user
