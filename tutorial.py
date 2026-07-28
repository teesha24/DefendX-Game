import pygame
import cv2
import numpy as np
import os
import sys
from webgame.main_game import run_game
from database import db
import settings_popup

# Mediapipe pose landmarks constants
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12
LEFT_ELBOW = 13
RIGHT_ELBOW = 14
LEFT_WRIST = 15
RIGHT_WRIST = 16
LEFT_HIP = 23
RIGHT_HIP = 24
LEFT_KNEE = 25
RIGHT_KNEE = 26
LEFT_ANKLE = 27
RIGHT_ANKLE = 28

# ================= INITIALIZATION =================
pygame.init()
pygame.mixer.init()
WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("DefendX Webcam Tutorial")
clock = pygame.time.Clock()

# ================= COLORS =================
BLACK = (0, 0, 0)
GREEN = (0, 200, 0)
GRAY = (120, 120, 120)
LIGHT_GRAY = (220, 220, 220)
WHITE = (255, 255, 255)

# ================= FONTS =================
title_font = pygame.font.SysFont("arial", 36, bold=True)
text_font = pygame.font.SysFont("arial", 22)

# ================= PATHS =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def asset(*paths):
    return os.path.join(BASE_DIR, *paths)

def load_scaled(path, scale=(240, 320)):
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.smoothscale(img, scale)

# ================= GROUND =================
GROUND_HEIGHT = int(HEIGHT * 0.4)
GROUND_Y = HEIGHT - GROUND_HEIGHT

# ================= MEDIAPIPE INITIALIZATION (DELAYED) =================
def init_mediapipe():
    import mediapipe as mp
    mp_pose = mp.solutions.pose
    mp_draw = mp.solutions.drawing_utils
    pose = mp_pose.Pose(
        min_detection_confidence=0.8,
        min_tracking_confidence=0.8
    )
    return mp_pose, mp_draw, pose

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

# ================= FIGHTER =================
class Fighter:
    def __init__(self, x):
        self.scale = (240, 320)
        self.animations = {
            "idle": [load_scaled(asset("assets","walk","walk0.png"), self.scale)],
            "punch": [
                load_scaled(asset("assets","punch","rightpunch1.png"), self.scale),
                load_scaled(asset("assets","punch","rightpunch2.png"), self.scale),
            ],
            "block": [load_scaled(asset("assets","block","block.png"), self.scale)],
            "kick":  [load_scaled(asset("assets","kick","kick.png"), self.scale)],
            "dodge": [load_scaled(asset("assets","dodge","dodge.png"), self.scale)],
        }
        self.action = "idle"
        self.frame = 0
        self.cooldown = 0
        self.update_time = pygame.time.get_ticks()
        self.image = self.animations["idle"][0]
        self.rect = self.image.get_rect(midbottom=(x, GROUND_Y))

    def play(self, action):
        if self.cooldown == 0:
            self.action = action
            self.frame = 0
            self.cooldown = 10
            self.update_time = pygame.time.get_ticks()

    def update(self):
        if self.cooldown > 0:
            self.cooldown -= 1

        if pygame.time.get_ticks() - self.update_time > 120:
            self.frame += 1
            self.update_time = pygame.time.get_ticks()

        if self.frame >= len(self.animations[self.action]):
            self.frame = 0
            self.action = "idle"

        self.image = self.animations[self.action][self.frame]
        self.rect = self.image.get_rect(midbottom=self.rect.midbottom)

    def draw(self):
        screen.blit(self.image, self.rect)

# ================= DETECTION =================
def dist(a, b):
    return np.sqrt((a.x-b.x)**2 + (a.y-b.y)**2)

def detect_punch(lm, prev):
    if not prev:
        return False
    
    # Check both hands for punch motion
    # Wrist acceleration - need quick movement
    right_speed = dist(lm[RIGHT_WRIST], prev[RIGHT_WRIST])
    left_speed = dist(lm[LEFT_WRIST], prev[LEFT_WRIST])
    
    # Arm extension - arm should be extended when punching
    right_we = dist(lm[RIGHT_WRIST], lm[RIGHT_ELBOW])
    right_es = dist(lm[RIGHT_ELBOW], lm[RIGHT_SHOULDER])
    right_ext = right_we / (right_es + 1e-5)
    
    left_we = dist(lm[LEFT_WRIST], lm[LEFT_ELBOW])
    left_es = dist(lm[LEFT_ELBOW], lm[LEFT_SHOULDER])
    left_ext = left_we / (left_es + 1e-5)
    
    # Punch detected with higher threshold and arm extension check
    return (right_speed > 0.08 and right_ext > 1.0) or (left_speed > 0.08 and left_ext > 1.0)

def detect_block(lm, prev):
    
    left_wrist = lm[LEFT_WRIST]
    right_wrist = lm[RIGHT_WRIST]
    left_shoulder = lm[LEFT_SHOULDER]
    right_shoulder = lm[RIGHT_SHOULDER]
    
    # Both wrists should be at or above shoulder level
    left_raised = left_wrist.y < (left_shoulder.y + 0.05)
    right_raised = right_wrist.y < (right_shoulder.y + 0.05)
    
    # Check if wrists are close to face/center area
    center_x = (left_shoulder.x + right_shoulder.x) / 2
    left_near_center = abs(left_wrist.x - center_x) < 0.25
    right_near_center = abs(right_wrist.x - center_x) < 0.25
    
    # Check if hands are close together
    hand_distance = abs(left_wrist.x - right_wrist.x)
    hands_together = hand_distance < 0.35
    
    # Block detected when both hands are raised, near center, and reasonably close
    return (left_raised and right_raised and left_near_center and right_near_center and hands_together)

def detect_kick(lm, prev):
    if not prev:
        return False
    
    # Get positions
    left_hip = lm[LEFT_HIP]
    right_hip = lm[RIGHT_HIP]
    left_knee = lm[LEFT_KNEE]
    right_knee = lm[RIGHT_KNEE]
    left_ankle = lm[LEFT_ANKLE]
    right_ankle = lm[RIGHT_ANKLE]
    
    # Previous ankle positions
    prev_left_ankle = prev[LEFT_ANKLE]
    prev_right_ankle = prev[RIGHT_ANKLE]
    prev_left_knee = prev[LEFT_KNEE]
    prev_right_knee = prev[RIGHT_KNEE]
    
    # Leg extension ratio
    left_leg_ext = dist(left_knee, left_ankle) / (dist(left_hip, left_knee) + 1e-5)
    right_leg_ext = dist(right_knee, right_ankle) / (dist(right_hip, right_knee) + 1e-5)
    
    # Knee movement speed
    left_knee_speed = dist(left_knee, prev_left_knee)
    right_knee_speed = dist(right_knee, prev_right_knee)
    
    # Ankle movement (upward/forward)
    left_ankle_lift = prev_left_ankle.y - lm[LEFT_ANKLE].y
    right_ankle_lift = prev_right_ankle.y - lm[RIGHT_ANKLE].y
    
    # Kick detected when leg extends, knee moves, and ankle lifts
    left_kick = (left_leg_ext > 1.4 and left_knee_speed > 0.05 and left_ankle_lift > 0.04)
    right_kick = (right_leg_ext > 1.4 and right_knee_speed > 0.05 and right_ankle_lift > 0.04)
    
    return left_kick or right_kick

def detect_dodge(lm, prev):
    if not prev:
        return False
    
    # Detect crouching/bending down by checking shoulder drop
    shoulder_y = (lm[LEFT_SHOULDER].y + lm[RIGHT_SHOULDER].y) / 2
    prev_shoulder_y = (prev[LEFT_SHOULDER].y + prev[RIGHT_SHOULDER].y) / 2
    
    # Dodge triggered when body drops significantly
    body_drop = prev_shoulder_y - shoulder_y
    return body_drop > 0.08

# ================= TUTORIAL STEPS =================
STEPS = [
    ("PUNCH", "Punch forward", detect_punch),
    ("BLOCK", "Raise both hands to block", detect_block),
    ("KICK",  "Lift your leg to kick", detect_kick),
    ("DODGE", "Move sideways to dodge", detect_dodge),
]

# ================= MAIN =================
def run_tutorial(play_mode=None):

    # Initialize mediapipe here to avoid import issues at startup
    mp_pose, mp_draw, pose = init_mediapipe()

    # ⭐ SKIP IF ALREADY DONE
    user_id, user = db.get_current_user()
    if user_id and db.is_webcam_tutorial_done(user_id):
        # stop menu music before entering the game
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
        
        if result == "menu":
            return "menu"
        sys.exit()

    # BUTTON click sound (respect user SFX preference)
    try:
        BUTTON_SOUND = pygame.mixer.Sound("assets/sounds/button.mp3")
    except Exception:
        BUTTON_SOUND = None

    try:
        if user:
            _, sfx_enabled = user_state.get_user_settings(user)
        else:
            sfx_enabled = settings_popup.SFX_ENABLED

        if BUTTON_SOUND:
            BUTTON_SOUND.set_volume(settings_popup.SFX_VOLUME if sfx_enabled else 0)
    except Exception:
        if BUTTON_SOUND:
            BUTTON_SOUND.set_volume(settings_popup.SFX_VOLUME)

    cap = cv2.VideoCapture(0)
    fighter = Fighter(WIDTH // 2)

    current_step = 0
    flash_timer = 0
    landmark_buffer = []

    while True:
        clock.tick(30)
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        screen.fill(BLACK)
        back_rect = draw_back_arrow(20, 20, 48)

        curr, prev = None, None
        if res.pose_landmarks:
            mp_draw.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)
            curr = res.pose_landmarks.landmark
            prev = landmark_buffer[-1] if landmark_buffer else None
            landmark_buffer.append(curr)
            if len(landmark_buffer) > 2:
                landmark_buffer.pop(0)

        if current_step < len(STEPS) and curr:
            name, _, detector = STEPS[current_step]
            if detector(curr, prev):
                fighter.play(name.lower())
                flash_timer = 15
                current_step += 1

                if current_step >= len(STEPS):
                    user_id, user = db.get_current_user()
                    if user_id:
                        db.set_webcam_tutorial_done(user_id)
                    cap.release()
                    # stop menu music before entering the game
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
                    
                    if result == "menu":
                        return "menu"
                    sys.exit()

        fighter.update()
        if flash_timer > 0:
            flash_timer -= 1

        if current_step < len(STEPS):
            fighter.draw()
            title, instruction, _ = STEPS[current_step]
            draw_text("WEBCAM PLAY TUTORIAL", title_font, GREEN, (WIDTH//2, 40))
            draw_text(instruction, text_font, WHITE, (WIDTH//2, 90))

            bar_x = WIDTH//2 - 150
            bar_y = HEIGHT - 160
            pygame.draw.rect(screen, GRAY, (bar_x, bar_y, 300, 20), border_radius=5)

            if flash_timer > 0:
                pygame.draw.rect(screen, GREEN, (bar_x, bar_y, 300, 20), border_radius=5)

            prev_btn = draw_button("Previous", (WIDTH//2 - 110, bar_y + 60))
            next_btn = draw_button("Skip Step", (WIDTH//2 + 110, bar_y + 60))

        small = cv2.resize(frame, (320, 240))
        small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        surf = pygame.surfarray.make_surface(np.transpose(small,(1,0,2)))
        screen.blit(surf, (WIDTH-340, HEIGHT-260))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                cap.release()
                return "quit"

            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                if back_rect.collidepoint(mx, my):
                    if BUTTON_SOUND and BUTTON_SOUND.get_volume() > 0:
                        BUTTON_SOUND.play()
                    cap.release()
                    return "select_play_mode"

                if current_step < len(STEPS):
                    if prev_btn.collidepoint(mx, my):
                        if BUTTON_SOUND and BUTTON_SOUND.get_volume() > 0:
                            BUTTON_SOUND.play()
                        current_step = max(0, current_step-1)
                        flash_timer = 0
                    if next_btn.collidepoint(mx, my):
                        if BUTTON_SOUND and BUTTON_SOUND.get_volume() > 0:
                            BUTTON_SOUND.play()
                        current_step += 1
                        flash_timer = 0

        pygame.display.flip()

# ================= ENTRY =================
if __name__ == "__main__":
    run_tutorial()
