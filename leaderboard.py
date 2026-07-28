import pygame
from database import db

# ======================= COLORS =======================
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BEIGE = (230, 215, 180)
BROWN = (120, 75, 40)
GOLD = (255, 215, 0)
SILVER = (192, 192, 192)
BRONZE = (205, 127, 50)
DARK_GRAY = (50, 50, 50)


def get_leaderboard_data():
    """
    Fetch leaderboard data sorted by combined wins (button_wins + webcam_wins) in descending order.
    Only includes users who have won at least 1 game.
    Returns list of tuples: (username, button_wins, webcam_wins, total_wins)
    """
    return db.get_leaderboard()


def get_user_total_wins(username):
    """Get combined wins (button + webcam) for a user."""
    user = db.get_user_by_username(username)
    if not user:
        return 0
    user_id = user[0]
    return db.get_total_wins(user_id)


def draw_leaderboard(surface, screen_width=1280, screen_height=720, match_result=None):
    """
    Draw the game end screen with result, leaderboard, and OK button prompt.
    match_result: "PLAYER" for win, "ENEMY" for loss, or None
    """
    leaderboard = get_leaderboard_data()
    
    # Colors and fonts
    result_font = pygame.font.Font(None, 72)
    title_font = pygame.font.Font(None, 40)
    header_font = pygame.font.Font(None, 26)
    row_font = pygame.font.Font(None, 22)
    footer_font = pygame.font.Font(None, 20)
    
    # Draw background
    surface.fill(BLACK)
    
    # Draw result at the very top
    if match_result:
        if match_result == "PLAYER":
            result_text = "YOU WIN!"
            result_color = GOLD
        else:
            result_text = "YOU LOSE!"
            result_color = (220, 50, 50)  # Red for loss
        
        result_surf = result_font.render(result_text, True, result_color)
        result_rect = result_surf.get_rect(center=(screen_width // 2, 40))
        surface.blit(result_surf, result_rect)
    
    # Draw leaderboard title
    title_surf = title_font.render("LEADERBOARD", True, GOLD)
    title_rect = title_surf.get_rect(center=(screen_width // 2, 100))
    surface.blit(title_surf, title_rect)
    
    # Check if leaderboard is empty
    if not leaderboard:
        empty_text = row_font.render("No wins recorded yet!", True, BEIGE)
        empty_rect = empty_text.get_rect(center=(screen_width // 2, screen_height // 2))
        surface.blit(empty_text, empty_rect)
        return
    
    # Draw header row
    header_y = 155
    padding = 80
    col_rank_width = 100
    col_name_width = 400
    col_wins_width = 200
    
    # Header background
    pygame.draw.rect(surface, BROWN, (padding, header_y, screen_width - 2*padding, 40))
    pygame.draw.rect(surface, GOLD, (padding, header_y, screen_width - 2*padding, 40), 3)
    
    # Header text
    rank_header = header_font.render("Rank", True, GOLD)
    name_header = header_font.render("Player", True, GOLD)
    wins_header = header_font.render("Total Wins", True, GOLD)
    
    surface.blit(rank_header, (padding + 20, header_y + 6))
    surface.blit(name_header, (padding + col_rank_width + 20, header_y + 6))
    surface.blit(wins_header, (padding + col_rank_width + col_name_width + 20, header_y + 6))
    
    # Draw leaderboard rows
    row_height = 40
    start_y = header_y + 45
    max_rows = min(8, len(leaderboard))  # Reduced to 8 rows to fit OK button
    
    for idx, row_data in enumerate(leaderboard[:max_rows]):
        username, button_wins, webcam_wins, total_wins = row_data
        row_y = start_y + (idx * row_height)
        
        # Alternate row colors
        if idx % 2 == 0:
            pygame.draw.rect(surface, (60, 60, 60), 
                           (padding, row_y, screen_width - 2*padding, row_height))
        else:
            pygame.draw.rect(surface, (40, 40, 40), 
                           (padding, row_y, screen_width - 2*padding, row_height))
        
        # Rank (numerical)
        rank = idx + 1
        rank_text = str(rank)
        rank_color = WHITE
        
        rank_surf = row_font.render(rank_text, True, rank_color)
        surface.blit(rank_surf, (padding + 25, row_y + 8))
        
        # Username
        username_surf = row_font.render(username, True, BEIGE)
        surface.blit(username_surf, (padding + col_rank_width + 20, row_y + 8))
        
        # Total wins
        wins_text = f"{total_wins} wins"
        wins_surf = row_font.render(wins_text, True, GOLD)
        surface.blit(wins_surf, (padding + col_rank_width + col_name_width + 20, row_y + 8))
    
    # # Draw footer with total players and OK button prompt
    # footer_y = screen_height - 50
    # total_players_text = f"Total Players: {len(leaderboard)}"
    # footer_surf = footer_font.render(total_players_text, True, BEIGE)
    # surface.blit(footer_surf, (padding, footer_y))
    
    # # Draw continue instruction
    # continue_text = "Press OK to continue..."
    # continue_surf = footer_font.render(continue_text, True, GOLD)
    # surface.blit(continue_surf, (screen_width - padding - 250, footer_y))

