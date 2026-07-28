import cv2
import time
from collections import deque

# ================= MEDIAPIPE INITIALIZATION (DELAYED) =================
mediapipe_initialized = False
mp_pose = None
mp_hands = None
mp_draw = None
pose = None
hands = None
POSE_STYLE = None
JOINT_STYLE = None

def init_mediapipe():
    global mediapipe_initialized, mp_pose, mp_hands, mp_draw, pose, hands, POSE_STYLE, JOINT_STYLE
    if not mediapipe_initialized:
        import mediapipe as mp
        mp_pose = mp.solutions.pose
        mp_hands = mp.solutions.hands
        mp_draw = mp.solutions.drawing_utils

        pose = mp_pose.Pose(
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
            model_complexity=1
        )

        hands = mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        mediapipe_initialized = True

        POSE_STYLE = mp_draw.DrawingSpec(color=(0, 255, 0), thickness=2)
        JOINT_STYLE = mp_draw.DrawingSpec(color=(0, 0, 255), thickness=3)

# ================= CAMERA =================
cap = None

def init_camera():
    global cap
    if cap is None or not cap.isOpened():
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap

# ================= STATE =================
prev_lm = None
last_action = None
last_action_time = 0

# Punch timing (allow rapid repeated punches)
last_right_punch_time = 0
last_left_punch_time = 0
PUNCH_COOLDOWN = 0.12

# Gesture smoothing buffer (movement) — smaller window for quicker response
finger_history = deque(maxlen=3)

# Cooldown for kick/block/dodge to prevent spam (shorter for snappier gameplay)
last_kick_time = 0
last_block_time = 0
last_dodge_time = 0
KICK_COOLDOWN = 0.25
BLOCK_COOLDOWN = 0.05
DODGE_COOLDOWN = 0.25

# ================= DRAW STYLES =================
# (Initialized in init_mediapipe)

# ================= HELPERS =================
def get_dist(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


# 🔥 IMPROVED PUNCH DETECTION
def detect_punch(curr, prev, wrist, elbow, shoulder, ready=True):
    # Wrist acceleration (movement velocity)
    wrist_speed = get_dist(curr[wrist], prev[wrist])

    # Arm extension ratio (punch = extended arm)
    curr_we = get_dist(curr[wrist], curr[elbow])
    curr_es = get_dist(curr[elbow], curr[shoulder])
    extension_ratio = curr_we / (curr_es + 1e-5)

    # More responsive thresholds for quicker detection
    if wrist_speed > 0.06 and extension_ratio > 0.95:
        return "hit"

    # Reset when arm comes back to resting position (higher threshold to reset sooner)
    if extension_ratio < 0.92:
        return "reset"

    return None


def count_fingers(hand):
    tips = [
        mp_hands.HandLandmark.INDEX_FINGER_TIP,
        mp_hands.HandLandmark.MIDDLE_FINGER_TIP,
        mp_hands.HandLandmark.RING_FINGER_TIP,
        mp_hands.HandLandmark.PINKY_TIP,
    ]
    pips = [
        mp_hands.HandLandmark.INDEX_FINGER_PIP,
        mp_hands.HandLandmark.MIDDLE_FINGER_PIP,
        mp_hands.HandLandmark.RING_FINGER_PIP,
        mp_hands.HandLandmark.PINKY_PIP,
    ]

    fingers = 0
    for tip, pip in zip(tips, pips):
        if hand.landmark[tip].y < hand.landmark[pip].y:
            fingers += 1
    return fingers


# IMPROVED KICK DETECTION: One leg extends forward significantly
def detect_kick(curr, prev, lm_list):
    l = mp_pose.PoseLandmark
    
    # Get positions
    left_hip = curr[l.LEFT_HIP]
    right_hip = curr[l.RIGHT_HIP]
    left_knee = curr[l.LEFT_KNEE]
    right_knee = curr[l.RIGHT_KNEE]
    left_ankle = curr[l.LEFT_ANKLE]
    right_ankle = curr[l.RIGHT_ANKLE]
    
    # Previous positions for speed calculation
    prev_left_knee = prev[l.LEFT_KNEE]
    prev_right_knee = prev[l.RIGHT_KNEE]
    prev_left_ankle = prev[l.LEFT_ANKLE]
    prev_right_ankle = prev[l.RIGHT_ANKLE]
    
    # Leg extension ratio (fully extended leg will have high ratio)
    left_leg_ext = get_dist(left_knee, left_ankle) / (get_dist(left_hip, left_knee) + 1e-5)
    right_leg_ext = get_dist(right_knee, right_ankle) / (get_dist(right_hip, right_knee) + 1e-5)
    
    # Knee movement speed (check if knee is moving)
    left_knee_speed = get_dist(left_knee, prev_left_knee)
    right_knee_speed = get_dist(right_knee, prev_right_knee)
    
    # Ankle movement speed (check if ankle is moving upward - lower Y value)
    left_ankle_lift = prev_left_ankle.y - curr[l.LEFT_ANKLE].y
    right_ankle_lift = prev_right_ankle.y - curr[l.RIGHT_ANKLE].y
    
    # A kick is detected when:
    # 1. Leg is significantly extended (ratio > 1.4)
    # 2. Knee is moving fast > 0.05
    # 3. Ankle is moving upward/forward (lift > 0.04)
    left_kick = (left_leg_ext > 1.4 and left_knee_speed > 0.05 and left_ankle_lift > 0.04)
    right_kick = (right_leg_ext > 1.4 and right_knee_speed > 0.05 and right_ankle_lift > 0.04)
    
    return left_kick or right_kick


# IMPROVED BLOCK DETECTION: Both hands near face level
def detect_block(curr, lm_list):
    l = mp_pose.PoseLandmark
    
    left_wrist = curr[l.LEFT_WRIST]
    right_wrist = curr[l.RIGHT_WRIST]
    left_shoulder = curr[l.LEFT_SHOULDER]
    right_shoulder = curr[l.RIGHT_SHOULDER]
    nose = curr[l.NOSE]
    
    # Both wrists should be at or above shoulder level
    left_raised = left_wrist.y < (left_shoulder.y + 0.05)
    right_raised = right_wrist.y < (right_shoulder.y + 0.05)
    
    # Check if wrists are close to face/center area
    # Hands should be within reasonable distance from center
    center_x = (left_shoulder.x + right_shoulder.x) / 2
    left_near_center = abs(left_wrist.x - center_x) < 0.25
    right_near_center = abs(right_wrist.x - center_x) < 0.25
    
    # Check if hands are close together (crossed or defending position)
    hand_distance = abs(left_wrist.x - right_wrist.x)
    hands_together = hand_distance < 0.35
    
    # Block detected when both hands are raised, near center, and reasonably close
    return (left_raised and right_raised and left_near_center and right_near_center and hands_together)


# ================= MAIN CAMERA FUNCTION =================
def read_camera():
    global prev_lm, last_action, last_action_time
    global last_right_punch_time, last_left_punch_time
    global last_kick_time, last_block_time, last_dodge_time
    global cap

    # Initialize mediapipe if not already done
    init_mediapipe()

    # Reinitialize camera if needed
    init_camera()
    ret, frame = cap.read()
    if not ret:
        return None, None

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    pose_res = pose.process(rgb)
    hand_res = hands.process(rgb)

    action = None
    now = time.time()

    # ================= HAND MOVEMENT (SMOOTH & CONTINUOUS) =================
    if hand_res.multi_hand_landmarks:
        hand = hand_res.multi_hand_landmarks[0]
        mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

        fingers = count_fingers(hand)
        finger_history.append(fingers)

        stable = max(set(finger_history), key=finger_history.count)

        if stable == 2:
            action = "move_forward"
        elif stable == 1:
            action = "move_back"
    else:
        finger_history.clear()

    # ================= POSE ACTIONS =================
    if pose_res.pose_landmarks:
        lm = pose_res.pose_landmarks.landmark
        l = mp_pose.PoseLandmark

        mp_draw.draw_landmarks(
            frame,
            pose_res.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=JOINT_STYLE,
            connection_drawing_spec=POSE_STYLE
        )

        if prev_lm and action is None:
            # RIGHT HAND PUNCH (priority)
            res = detect_punch(
                lm, prev_lm,
                l.RIGHT_WRIST, l.RIGHT_ELBOW, l.RIGHT_SHOULDER,
                True
            )
            if res == "hit":
                # time-based cooldown so repeated punches can be quick
                if now - last_right_punch_time > PUNCH_COOLDOWN:
                    last_right_punch_time = now
                    return "punch", frame

            # LEFT HAND PUNCH
            res = detect_punch(
                lm, prev_lm,
                l.LEFT_WRIST, l.LEFT_ELBOW, l.LEFT_SHOULDER,
                True
            )
            if res == "hit":
                if now - last_left_punch_time > PUNCH_COOLDOWN:
                    last_left_punch_time = now
                    return "punch", frame

            # KICK DETECTION
            if detect_kick(lm, prev_lm, lm):
                if now - last_kick_time > KICK_COOLDOWN:
                    last_kick_time = now
                    return "kick", frame

            # BLOCK DETECTION
            if detect_block(lm, lm):
                if now - last_block_time > BLOCK_COOLDOWN:
                    last_block_time = now
                    return "block", frame

            # DODGE (crouching/bending down)
            shoulder_y = (lm[l.LEFT_SHOULDER].y + lm[l.RIGHT_SHOULDER].y) / 2
            hip_y = (lm[l.LEFT_HIP].y + lm[l.RIGHT_HIP].y) / 2
            prev_shoulder_y = (prev_lm[l.LEFT_SHOULDER].y + prev_lm[l.RIGHT_SHOULDER].y) / 2
            prev_hip_y = (prev_lm[l.LEFT_HIP].y + prev_lm[l.RIGHT_HIP].y) / 2
            
            # Dodge triggered when body drops (both shoulders and hips drop)
            shoulder_drop = prev_shoulder_y - shoulder_y
            hip_drop = prev_hip_y - hip_y
            
            # More sensitive: either shoulders or hips drop significantly, or combined movement
            if (shoulder_drop > 0.05 or hip_drop > 0.05) or (shoulder_drop + hip_drop > 0.08):
                if now - last_dodge_time > DODGE_COOLDOWN:
                    last_dodge_time = now
                    return "dodge", frame

        prev_lm = lm

    # ================= DISPATCH =================
    # Movement → continuous
    if action in ("move_forward", "move_back"):
        return action, frame

    return None, frame


def release_camera():
    global cap
    if cap is not None:
        try:
            if hasattr(cap, 'isOpened') and cap.isOpened():
                cap.release()
        except Exception:
            pass
        cap = None
    cv2.destroyAllWindows()
