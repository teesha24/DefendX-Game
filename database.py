"""
Unified Database Management Module
Manages all 4 database tables: profile, settings, leaderboard, tutorials
All tables are linked through user_id
"""

import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "users.db")


class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.init_tables()

    def init_tables(self):
        """Initialize all 4 tables with proper schema."""
        
        # ==================== PROFILE TABLE ====================
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
        """)

        # ==================== SETTINGS TABLE ====================
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            music_enabled INTEGER DEFAULT 1,
            sfx_enabled INTEGER DEFAULT 1,
            FOREIGN KEY(user_id) REFERENCES profile(id) ON DELETE CASCADE
        )
        """)

        # ==================== LEADERBOARD TABLE ====================
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaderboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            button_wins INTEGER DEFAULT 0,
            webcam_wins INTEGER DEFAULT 0,
            games_played INTEGER DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES profile(id) ON DELETE CASCADE
        )
        """)

        # ==================== TUTORIALS TABLE ====================
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS tutorials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            button_tutorials_done INTEGER DEFAULT 0,
            webcam_tutorials_done INTEGER DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES profile(id) ON DELETE CASCADE
        )
        """)

        # ==================== CURRENT USER TABLE ====================
        # Drop old current_user table if it has wrong schema (old username column)
        try:
            self.cursor.execute("PRAGMA table_info(current_user)")
            cols = self.cursor.fetchall()
            col_names = [col[1] for col in cols]
            
            # If table has 'username' column (old schema), drop and recreate
            if 'username' in col_names and 'user_id' not in col_names:
                self.cursor.execute("DROP TABLE IF EXISTS current_user")
        except Exception:
            pass
        
        # Create current_user table with correct schema
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS current_user (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES profile(id) ON DELETE SET NULL
        )
        """)

        self.conn.commit()

    def migrate_old_data(self):
        """Migrate data from old single users table to new structure (one-time)."""
        try:
            # Check if old 'users' table exists
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            if not self.cursor.fetchone():
                return  # No old data to migrate
            
            # Get all users from old table
            self.cursor.execute("""
                SELECT id, username, password, button_wins, webcam_wins, 
                       games_played, music_enabled, sfx_enabled, 
                       button_tutorial_done, webcam_tutorial_done 
                FROM users
            """)
            
            users = self.cursor.fetchall()
            
            for user in users:
                old_id, username, password, button_wins, webcam_wins, games_played, \
                music_enabled, sfx_enabled, button_tutorial_done, webcam_tutorial_done = user
                
                # Insert into new profile table
                self.cursor.execute(
                    "INSERT OR IGNORE INTO profile (id, username, password) VALUES (?, ?, ?)",
                    (old_id, username, password)
                )
                
                # Insert into settings
                self.cursor.execute(
                    "INSERT OR IGNORE INTO settings (user_id, music_enabled, sfx_enabled) VALUES (?, ?, ?)",
                    (old_id, music_enabled or 1, sfx_enabled or 1)
                )
                
                # Insert into leaderboard
                self.cursor.execute(
                    "INSERT OR IGNORE INTO leaderboard (user_id, button_wins, webcam_wins, games_played) VALUES (?, ?, ?, ?)",
                    (old_id, button_wins or 0, webcam_wins or 0, games_played or 0)
                )
                
                # Insert into tutorials
                self.cursor.execute(
                    "INSERT OR IGNORE INTO tutorials (user_id, button_tutorials_done, webcam_tutorials_done) VALUES (?, ?, ?)",
                    (old_id, button_tutorial_done or 0, webcam_tutorial_done or 0)
                )
            
            self.conn.commit()
            print("✓ Data migration completed successfully")
            
        except Exception as e:
            print(f"Migration note: {e}")

    # ==================== PROFILE OPERATIONS ====================
    def register_user(self, username, password):
        """Register a new user. Returns user_id or None if username exists."""
        try:
            self.cursor.execute(
                "INSERT INTO profile (username, password) VALUES (?, ?)",
                (username, password)
            )
            user_id = self.cursor.lastrowid
            
            # Create settings entry for new user
            self.cursor.execute(
                "INSERT INTO settings (user_id, music_enabled, sfx_enabled) VALUES (?, 1, 1)",
                (user_id,)
            )
            
            # Create leaderboard entry for new user
            self.cursor.execute(
                "INSERT INTO leaderboard (user_id, button_wins, webcam_wins, games_played) VALUES (?, 0, 0, 0)",
                (user_id,)
            )
            
            # Create tutorials entry for new user
            self.cursor.execute(
                "INSERT INTO tutorials (user_id, button_tutorials_done, webcam_tutorials_done) VALUES (?, 0, 0)",
                (user_id,)
            )
            
            self.conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            return None
        except Exception as e:
            print(f"Error registering user: {e}")
            return None

    def login_user(self, username, password):
        """Verify login credentials. Returns user_id if successful."""
        try:
            self.cursor.execute(
                "SELECT id FROM profile WHERE username=? AND password=?",
                (username, password)
            )
            row = self.cursor.fetchone()
            if row:
                user_id = row[0]
                self.set_current_user(user_id, username)
                return user_id
            return None
        except Exception as e:
            print(f"Error during login: {e}")
            return None

    def get_user_by_username(self, username):
        """Fetch user by username. Returns (id, username, password) or None."""
        try:
            self.cursor.execute(
                "SELECT id, username, password FROM profile WHERE username=?",
                (username,)
            )
            return self.cursor.fetchone()
        except Exception:
            return None

    def user_exists(self, username):
        """Check if username exists."""
        return self.get_user_by_username(username) is not None

    # ==================== CURRENT USER OPERATIONS ====================
    def set_current_user(self, user_id, username=None):
        """Set the current logged-in user."""
        try:
            self.cursor.execute("DELETE FROM current_user WHERE id=1")
            if user_id:
                self.cursor.execute(
                    "INSERT INTO current_user (id, user_id) VALUES (1, ?)",
                    (user_id,)
                )
            self.conn.commit()
        except Exception as e:
            print(f"Error setting current user: {e}")

    def get_current_user(self):
        """Get current logged-in user. Returns (user_id, username) or (None, None)."""
        try:
            self.cursor.execute("""
                SELECT c.user_id, p.username 
                FROM current_user c
                LEFT JOIN profile p ON c.user_id = p.id
                WHERE c.id=1
            """)
            row = self.cursor.fetchone()
            if row:
                return row[0], row[1]
            return None, None
        except Exception:
            return None, None

    def logout_user(self):
        """Logout current user."""
        self.set_current_user(None)

    # ==================== SETTINGS OPERATIONS ====================
    def get_settings(self, user_id):
        """Get (music_enabled, sfx_enabled) for user. Returns (True, True) by default."""
        try:
            self.cursor.execute(
                "SELECT music_enabled, sfx_enabled FROM settings WHERE user_id=?",
                (user_id,)
            )
            row = self.cursor.fetchone()
            if row:
                return bool(row[0]), bool(row[1])
            return True, True
        except Exception:
            return True, True

    def set_settings(self, user_id, music_enabled=True, sfx_enabled=True):
        """Update settings for user."""
        try:
            self.cursor.execute(
                "UPDATE settings SET music_enabled=?, sfx_enabled=? WHERE user_id=?",
                (1 if music_enabled else 0, 1 if sfx_enabled else 0, user_id)
            )
            self.conn.commit()
        except Exception as e:
            print(f"Error updating settings: {e}")

    # ==================== LEADERBOARD OPERATIONS ====================
    def add_win(self, user_id, mode="button"):
        """Add a win to user. mode='button' or 'webcam'. Updates games_played."""
        try:
            col = "button_wins" if mode == "button" else "webcam_wins"
            self.cursor.execute(
                f"UPDATE leaderboard SET {col} = COALESCE({col}, 0) + 1 WHERE user_id=?",
                (user_id,)
            )
            # Update games_played to total of all wins
            self.cursor.execute(
                "UPDATE leaderboard SET games_played = button_wins + webcam_wins WHERE user_id=?",
                (user_id,)
            )
            self.conn.commit()
        except Exception as e:
            print(f"Error adding win: {e}")

    def get_wins(self, user_id):
        """Get (button_wins, webcam_wins) for user. Returns (0, 0) by default."""
        try:
            self.cursor.execute(
                "SELECT button_wins, webcam_wins FROM leaderboard WHERE user_id=?",
                (user_id,)
            )
            row = self.cursor.fetchone()
            if row:
                return (row[0] or 0, row[1] or 0)
            return (0, 0)
        except Exception:
            return (0, 0)

    def get_total_wins(self, user_id):
        """Get total wins (button + webcam) for user."""
        button_wins, webcam_wins = self.get_wins(user_id)
        return button_wins + webcam_wins

    def get_leaderboard(self):
        """Get all leaderboard data sorted by total wins. Returns list of (username, button_wins, webcam_wins, total_wins)."""
        try:
            self.cursor.execute("""
                SELECT p.username, 
                       l.button_wins, 
                       l.webcam_wins,
                       (l.button_wins + l.webcam_wins) as total_wins
                FROM leaderboard l
                JOIN profile p ON l.user_id = p.id
                WHERE (l.button_wins + l.webcam_wins) > 0
                ORDER BY total_wins DESC
            """)
            return self.cursor.fetchall()
        except Exception as e:
            print(f"Error fetching leaderboard: {e}")
            return []

    # ==================== TUTORIALS OPERATIONS ====================
    def is_button_tutorial_done(self, user_id):
        """Check if button tutorial is completed."""
        try:
            self.cursor.execute(
                "SELECT button_tutorials_done FROM tutorials WHERE user_id=?",
                (user_id,)
            )
            row = self.cursor.fetchone()
            return row and bool(row[0])
        except Exception:
            return False

    def is_webcam_tutorial_done(self, user_id):
        """Check if webcam tutorial is completed."""
        try:
            self.cursor.execute(
                "SELECT webcam_tutorials_done FROM tutorials WHERE user_id=?",
                (user_id,)
            )
            row = self.cursor.fetchone()
            return row and bool(row[0])
        except Exception:
            return False

    def set_button_tutorial_done(self, user_id):
        """Mark button tutorial as completed."""
        try:
            self.cursor.execute(
                "UPDATE tutorials SET button_tutorials_done=1 WHERE user_id=?",
                (user_id,)
            )
            self.conn.commit()
        except Exception as e:
            print(f"Error marking button tutorial done: {e}")

    def set_webcam_tutorial_done(self, user_id):
        """Mark webcam tutorial as completed."""
        try:
            self.cursor.execute(
                "UPDATE tutorials SET webcam_tutorials_done=1 WHERE user_id=?",
                (user_id,)
            )
            self.conn.commit()
        except Exception as e:
            print(f"Error marking webcam tutorial done: {e}")

    def close(self):
        """Close database connection."""
        try:
            self.conn.close()
        except Exception:
            pass


# Global database instance
db = Database()
db.migrate_old_data()
