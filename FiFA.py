import pygame
import sys
import math

# Initialize pygame
pygame.init()

# Screen setup
WIDTH, HEIGHT = 1000, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("FiFu '25")

# Colors
GREEN = (34, 139, 34)
WHITE = (255, 255, 255)
BLUE = (50, 50, 255)
RED = (200, 50, 50)
YELLOW = (255, 255, 0)

# Player settings
player_radius = 15
player_speed = 1.8
sprint_speed = 3.2
ai_speed = 1.6
gk_speed = 2.0

# Ball settings
ball_radius = 10
ball_x, ball_y = WIDTH // 2, HEIGHT // 2
ball_dx, ball_dy = 0, 0
kick_strength = 6
pass_strength = 4
shoot_strength = 10

# Score
score_left = 0
score_right = 0
font = pygame.font.Font(None, 50)
title_font = pygame.font.Font(None, 100)

# Match settings
match_time = 90  # seconds
half_time = match_time // 2
start_ticks = None
halftime_done = False
kickoff = True
ball_touched = False

# Team formations (4-4-2 + GK)
blue_positions = [
    (80, HEIGHT//2),  # GK
    (200, 150), (200, 450), (300, 100), (300, 500),
    (400, 200), (400, 400), (500, 150), (500, 450), (600, 250), (600, 350)
]

red_positions = [
    (WIDTH-80, HEIGHT//2),  # GK
    (WIDTH-200, 150), (WIDTH-200, 450), (WIDTH-300, 100), (WIDTH-300, 500),
    (WIDTH-400, 200), (WIDTH-400, 400), (WIDTH-500, 150), (WIDTH-500, 450), (WIDTH-600, 250), (WIDTH-600, 350)
]

blue_team = [{"x": x, "y": y, "gk": (i == 0)} for i, (x, y) in enumerate(blue_positions)]
red_team = [{"x": x, "y": y, "gk": (i == 0)} for i, (x, y) in enumerate(red_positions)]

def reset_positions():
    global blue_team, red_team, ball_x, ball_y, ball_dx, ball_dy, kickoff, ball_touched
    blue_team = [{"x": x, "y": y, "gk": (i == 0)} for i, (x, y) in enumerate(blue_positions)]
    red_team = [{"x": x, "y": y, "gk": (i == 0)} for i, (x, y) in enumerate(red_positions)]
    ball_x, ball_y = WIDTH // 2, HEIGHT // 2
    ball_dx, ball_dy = 0, 0
    kickoff = True
    ball_touched = False

def draw_field():
    screen.fill(GREEN)
    pygame.draw.line(screen, WHITE, (WIDTH//2, 0), (WIDTH//2, HEIGHT), 5)
    pygame.draw.circle(screen, WHITE, (WIDTH//2, HEIGHT//2), 80, 5)
    pygame.draw.rect(screen, WHITE, (0, HEIGHT//2 - 100, 10, 200))
    pygame.draw.rect(screen, WHITE, (WIDTH-10, HEIGHT//2 - 100, 10, 200))

def draw_player(x, y, color, active=False, gk=False):
    radius = player_radius + 3 if gk else player_radius
    pygame.draw.circle(screen, color, (int(x), int(y)), radius)
    if active and not gk:
        pygame.draw.polygon(screen, YELLOW, [
            (x, y - player_radius - 10),
            (x - 8, y - player_radius - 25),
            (x + 8, y - player_radius - 25)
        ])

def draw_ball(x, y):
    pygame.draw.circle(screen, WHITE, (int(x), int(y)), ball_radius)

def move_human(keys, player):
    if player["gk"]:  # human never controls GK
        return
    speed = player_speed
    if keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]:
        speed = sprint_speed
    if (keys[pygame.K_a] or keys[pygame.K_LEFT]) and player["x"] - player_radius > 0:
        player["x"] -= speed
    if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) and player["x"] + player_radius < WIDTH:
        player["x"] += speed
    if (keys[pygame.K_w] or keys[pygame.K_UP]) and player["y"] - player_radius > 0:
        player["y"] -= speed
    if (keys[pygame.K_s] or keys[pygame.K_DOWN]) and player["y"] + player_radius < HEIGHT:
        player["y"] += speed

def move_ai(player, left_side=True):
    if player["gk"]:
        # GK patrols goal area, follows ball_y
        if left_side:
            if abs(player["y"] - ball_y) > 5:
                player["y"] += gk_speed if ball_y > player["y"] else -gk_speed
            player["x"] = max(50, min(120, player["x"]))  # stay near left goal
        else:
            if abs(player["y"] - ball_y) > 5:
                player["y"] += gk_speed if ball_y > player["y"] else -gk_speed
            player["x"] = min(WIDTH-50, max(WIDTH-120, player["x"]))  # stay near right goal
    else:
        dx = ball_x - player["x"]
        dy = ball_y - player["y"]
        dist = math.hypot(dx, dy)
        if dist > 0:
            player["x"] += (dx / dist) * ai_speed
            player["y"] += (dy / dist) * ai_speed

def move_ball():
    global ball_x, ball_y, ball_dx, ball_dy
    ball_x += ball_dx
    ball_y += ball_dy
    ball_dx *= 0.94
    ball_dy *= 0.94
    if ball_y - ball_radius <= 0:
        ball_y = ball_radius
        ball_dy *= -1
    elif ball_y + ball_radius >= HEIGHT:
        ball_y = HEIGHT - ball_radius
        ball_dy *= -1
    if ball_x - ball_radius <= 0:
        ball_x = ball_radius
        ball_dx *= -0.5
    elif ball_x + ball_radius >= WIDTH:
        ball_x = WIDTH - ball_radius
        ball_dx *= -0.5

def player_ball_collision(player):
    global ball_dx, ball_dy, ball_touched, kickoff
    dist = math.hypot(player["x"] - ball_x, player["y"] - ball_y)
    if dist < player_radius + ball_radius + (3 if player["gk"] else 0):
        angle = math.atan2(ball_y - player["y"], ball_x - player["x"])
        ball_dx = math.cos(angle) * (kick_strength + (2 if player["gk"] else 0))
        ball_dy = math.sin(angle) * (kick_strength + (2 if player["gk"] else 0))
        ball_touched = True
        kickoff = False

def get_closest_player(team, exclude=None):
    players = [p for p in team if not p["gk"] and p is not exclude]
    return min(players, key=lambda p: math.hypot(p["x"] - ball_x, p["y"] - ball_y))

def check_goal():
    global score_left, score_right
    if ball_x - ball_radius <= 0 and (HEIGHT//2 - 100) < ball_y < (HEIGHT//2 + 100):
        score_right += 1
        reset_positions()
    elif ball_x + ball_radius >= WIDTH and (HEIGHT//2 - 100) < ball_y < (HEIGHT//2 + 100):
        score_left += 1
        reset_positions()

def draw_score():
    text = font.render(f"{score_left} - {score_right}", True, WHITE)
    screen.blit(text, (WIDTH//2 - text.get_width()//2, 20))

def draw_timer():
    global halftime_done
    elapsed_seconds = (pygame.time.get_ticks() - start_ticks) // 1000
    if not halftime_done and elapsed_seconds >= half_time:
        halftime_text = font.render("HALF TIME!", True, WHITE)
        screen.blit(halftime_text, (WIDTH//2 - halftime_text.get_width()//2, HEIGHT//2 - 20))
        reset_positions()
        halftime_done = True
    if elapsed_seconds >= match_time:
        full_text = font.render("FULL TIME!", True, WHITE)
        screen.blit(full_text, (WIDTH//2 - full_text.get_width()//2, HEIGHT//2 - 20))
        return False
    minutes = elapsed_seconds // 60
    seconds = elapsed_seconds % 60
    timer_text = font.render(f"{minutes}:{seconds:02d}", True, WHITE)
    screen.blit(timer_text, (WIDTH//2 - timer_text.get_width()//2, 60))
    return True

def show_menu():
    while True:
        screen.fill(GREEN)
        title = title_font.render("FiFu '25", True, WHITE)
        start_msg = font.render("Press ENTER to Start", True, WHITE)
        quit_msg = font.render("Press ESC to Quit", True, WHITE)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//3))
        screen.blit(start_msg, (WIDTH//2 - start_msg.get_width()//2, HEIGHT//2))
        screen.blit(quit_msg, (WIDTH//2 - quit_msg.get_width()//2, HEIGHT//2 + 50))
        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

# --- MAIN ---
clock = pygame.time.Clock()
show_menu()
reset_positions()
start_ticks = pygame.time.get_ticks()
running = True

while running:
    screen.fill(GREEN)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    keys = pygame.key.get_pressed()
    active_blue = get_closest_player(blue_team)
    active_red = get_closest_player(red_team)
    move_human(keys, active_blue)
    if not kickoff:
        for p in red_team:
            move_ai(p, left_side=False)
        for p in blue_team:
            if p["gk"]:
                move_ai(p, left_side=True)
    move_ball()
    dist = math.hypot(active_blue["x"] - ball_x, active_blue["y"] - ball_y)
    if dist < player_radius + ball_radius + 5:
        if keys[pygame.K_SPACE]:
            goal_x, goal_y = WIDTH-20, HEIGHT//2
            angle = math.atan2(goal_y - ball_y, goal_x - ball_x)
            ball_dx = math.cos(angle) * shoot_strength
            ball_dy = math.sin(angle) * shoot_strength
            kickoff = False
        elif keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            teammate = get_closest_player(blue_team, exclude=active_blue)
            angle = math.atan2(teammate["y"] - ball_y, teammate["x"] - ball_x)
            ball_dx = math.cos(angle) * pass_strength
            ball_dy = math.sin(angle) * pass_strength
            kickoff = False
    for player in blue_team + red_team:
        player_ball_collision(player)
    check_goal()
    draw_field()
    for p in blue_team:
        draw_player(p["x"], p["y"], BLUE, active=(p == active_blue), gk=p["gk"])
    for p in red_team:
        draw_player(p["x"], p["y"], RED, active=(p == active_red), gk=p["gk"])
    draw_ball(ball_x, ball_y)
    draw_score()
    running = draw_timer()
    pygame.display.update()
    clock.tick(60)

pygame.quit()
sys.exit()
