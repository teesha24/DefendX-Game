import pygame
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def asset(*paths):
    return os.path.join(BASE_DIR, *paths)

# ======================= INSTRUCTIONS SCREEN =======================
def show_instructions(screen):
    """
    Display game controls and instructions.
    """
    w, h = screen.get_size()
    clock = pygame.time.Clock()

    # ======================= FONTS =======================
    title_font = pygame.font.SysFont("arial", 28, bold=True)
    section_font = pygame.font.SysFont("arial", 18, bold=True)
    control_font = pygame.font.SysFont("arial", 16)
    label_font = pygame.font.SysFont("arial", 14)

    # ======================= COLORS =======================
    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    BEIGE = (230, 215, 180)
    GRAY = (100, 100, 100)
    GOLD = (255, 215, 0)

    # ======================= POPUP RECT =======================
    popup_rect = pygame.Rect(w // 2 - 250, h // 2 - 280, 500, 560)

    # ======================= BACK BUTTON =======================
    back_rect = pygame.Rect(popup_rect.left + 20, popup_rect.top + 20, 80, 35)
    back_font = pygame.font.SysFont("arial", 14, bold=True)

    # ======================= CLOSE BUTTON =======================
    close_icon = pygame.transform.scale(
        pygame.image.load(asset("assets", "icons", "close.png")).convert_alpha(),
        (28, 28)
    )
    close_rect = close_icon.get_rect(
        topright=(popup_rect.right - 15, popup_rect.top + 15)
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
        title_surf = title_font.render("GAME INSTRUCTIONS", True, WHITE)
        screen.blit(
            title_surf,
            title_surf.get_rect(center=(popup_rect.centerx, popup_rect.top + 35))
        )

        # -------- Close Button --------
        screen.blit(close_icon, close_rect)

        # -------- Prepare Content --------
        content_y = popup_rect.top + 80

        # Button Play Controls
        section1 = section_font.render("Button Play Controls", True, BEIGE)
        screen.blit(section1, (popup_rect.left + 30, content_y))
        content_y += 35

        button_controls = [
            ("A", "Move Left"),
            ("D", "Move Right"),
            ("F", "Punch"),
            ("G", "Kick"),
            ("B", "Block"),
            ("V", "Dodge"),
        ]

        for key, action in button_controls:
            key_surf = control_font.render(f"{key}", True, GOLD)
            action_surf = control_font.render(f"- {action}", True, WHITE)
            screen.blit(key_surf, (popup_rect.left + 50, content_y))
            screen.blit(action_surf, (popup_rect.left + 120, content_y))
            content_y += 25

        # Divider
        content_y += 10

        # Webcam Play Controls
        section2 = section_font.render("Webcam Play Controls", True, BEIGE)
        screen.blit(section2, (popup_rect.left + 30, content_y))
        content_y += 35

        webcam_controls = [
            ("2 Fingers Up", "Move Forward"),
            ("1 Finger Up", "Move Backward"),
            ("Right/Left Arm Punch", "Punch"),
            ("Extend Leg Forward", "Kick"),
            ("Both Hands Raised Near Face", "Block"),
            ("Crouch/Bend Down", "Dodge"),
        ]

        for gesture, action in webcam_controls:
            gesture_surf = control_font.render(f"{gesture}", True, GOLD)
            action_surf = control_font.render(f"- {action}", True, WHITE)
            screen.blit(gesture_surf, (popup_rect.left + 50, content_y))
            screen.blit(action_surf, (popup_rect.left + 270, content_y))
            content_y += 25

        # ======================= EVENTS =======================
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return

            if event.type == pygame.MOUSEBUTTONDOWN:
                if back_rect.collidepoint(event.pos) or close_rect.collidepoint(event.pos):
                    running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        pygame.display.update()
        clock.tick(30)