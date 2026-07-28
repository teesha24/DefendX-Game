"""
User state management - wrapper around database module for backward compatibility
All functions accept username and internally work with user_id
"""

from database import db

# ================= CURRENT USER =================
def get_current_user():
    """Get current logged-in username. Returns None if no user logged in."""
    user_id, username = db.get_current_user()
    return username


# ================= TUTORIAL FLAGS =================
def is_webcam_tutorial_done(username):
    """Check if webcam tutorial is done for given username."""
    user = db.get_user_by_username(username)
    if not user:
        return False
    user_id = user[0]
    return db.is_webcam_tutorial_done(user_id)


def is_button_tutorial_done(username):
    """Check if button tutorial is done for given username."""
    user = db.get_user_by_username(username)
    if not user:
        return False
    user_id = user[0]
    return db.is_button_tutorial_done(user_id)


def set_webcam_tutorial_done(username):
    """Mark webcam tutorial as completed for given username."""
    user = db.get_user_by_username(username)
    if user:
        db.set_webcam_tutorial_done(user[0])


def set_button_tutorial_done(username):
    """Mark button tutorial as completed for given username."""
    user = db.get_user_by_username(username)
    if user:
        db.set_button_tutorial_done(user[0])


# ================= AUDIO SETTINGS =================
def get_user_settings(username):
    """Return tuple (music_enabled: bool, sfx_enabled: bool). If user not found, return (True, True)."""
    user = db.get_user_by_username(username)
    if not user:
        return True, True
    user_id = user[0]
    return db.get_settings(user_id)


def set_user_settings(username, music_enabled=True, sfx_enabled=True):
    """Persist music and sfx enabled flags for user."""
    user = db.get_user_by_username(username)
    if user:
        db.set_settings(user[0], music_enabled, sfx_enabled)


# ================= WIN COUNTERS =================
def add_win(username, mode="button"):
    """Increment the win counter for username. mode should be 'button' or 'webcam'."""
    user = db.get_user_by_username(username)
    if user:
        db.add_win(user[0], mode)


def get_wins(username):
    """Return a tuple (button_wins, webcam_wins) for the given user. Defaults to (0,0)."""
    user = db.get_user_by_username(username)
    if not user:
        return 0, 0
    user_id = user[0]
    return db.get_wins(user_id)


def get_total_wins(username):
    """Return total wins (button_wins + webcam_wins) for the given user."""
    user = db.get_user_by_username(username)
    if not user:
        return 0
    user_id = user[0]
    return db.get_total_wins(user_id)
