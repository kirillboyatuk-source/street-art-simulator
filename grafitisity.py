import math
import random
import numpy as np
import pygame

pygame.init()

WIDTH, HEIGHT = 960, 540
HALF_H = HEIGHT // 2
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("3D Street Artist: Creative Mode")
clock = pygame.time.Clock()

CITY_MAP = np.array((
    (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
    (1, 0, 2, 2, 0, 3, 3, 3, 0, 4, 4, 0, 2, 2, 0, 1),
    (1, 0, 2, 2, 0, 3, 3, 3, 0, 4, 4, 0, 2, 2, 0, 1),
    (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
    (1, 0, 4, 4, 0, 1, 1, 0, 2, 2, 2, 0, 3, 3, 0, 1),
    (1, 0, 4, 4, 0, 1, 1, 0, 2, 2, 2, 0, 3, 3, 0, 1),
    (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
    (1, 0, 3, 3, 3, 0, 4, 4, 0, 1, 1, 0, 4, 4, 0, 1),
    (1, 0, 3, 3, 3, 0, 4, 4, 0, 1, 1, 0, 4, 4, 0, 1),
    (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
    (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
), dtype=np.int32)
MAP_H, MAP_W = CITY_MAP.shape

BUILDING_COLORS = {
    1: np.array((130, 145, 165), dtype=np.float32),
    2: np.array((195, 130, 105), dtype=np.float32),
    3: np.array((145, 175, 145), dtype=np.float32),
    4: np.array((185, 165, 125), dtype=np.float32),
}

font_lg = pygame.font.SysFont("Arial", 24, bold=True)
font_sm = pygame.font.SysFont("Arial", 14)

px, py = 4.5, 4.5
p_angle = 0.0
color_idx = 0
score = 0
graffiti_tags = {}

def can_walk(nx, ny):
    margin = 0.25
    for ox in (-margin, margin):
        for oy in (-margin, margin):
            gx, gy = int(nx + ox), int(ny + oy)
            if gx < 0 or gy < 0 or gx >= MAP_W or gy >= MAP_H:
                return False
            if CITY_MAP[gy, gx] != 0:
                return False
    return True

def cast_single_ray(angle):
    sin_a = math.sin(angle) or 1e-6
    cos_a = math.cos(angle) or 1e-6
    map_x, map_y = int(px), int(py)
    delta_x, delta_y = abs(1.0 / cos_a), abs(1.0 / sin_a)

    if cos_a < 0:
        step_x, side_x = -1, (px - map_x) * delta_x
    else:
        step_x, side_x = 1, (map_x + 1.0 - px) * delta_x

    if sin_a < 0:
        step_y, side_y = -1, (py - map_y) * delta_y
    else:
        step_y, side_y = 1, (map_y + 1.0 - py) * delta_y

    side = 0
    wall_type = 1
    for _ in range(32):
        if side_x < side_y:
            side_x += delta_x
            map_x += step_x
            side = 0
        else:
            side_y += delta_y
            map_y += step_y
            side = 1
        if 0 <= map_x < MAP_W and 0 <= map_y < MAP_H:
            w = int(CITY_MAP[map_y, map_x])
            if w != 0:
                wall_type = w
                break

    if side == 0:
        dist = side_x - delta_x
        wall_x = py + dist * sin_a
    else:
        dist = side_y - delta_y
        wall_x = px + dist * cos_a
    wall_x -= math.floor(wall_x)
    return max(0.05, dist), wall_type, side, map_x, map_y, wall_x
CREATIVE_COLORS = (
    ("Cyan", (0, 235, 255)),
    ("Hot Pink", (255, 50, 160)),
    ("Lime", (110, 255, 60)),
    ("Orange", (255, 150, 20)),
    ("Violet", (195, 80, 255)),
    ("Yellow", (255, 235, 40)),
    ("White", (245, 245, 250)),
    ("Black", (25, 25, 30)),
)
brush_size = 1
GRID_RES = 96
last_mouse_pos = None

def paint_point(mx_screen, my_screen, erase=False):
    global score
    ray_idx = int(np.clip(mx_screen // STRIP_W, 0, NUM_RAYS - 1))
    ray_a = p_angle + float(ray_offsets[ray_idx])
    dist, w_type, side, mx, my, wx = cast_single_ray(ray_a)
    corr_dist = dist * float(cos_offsets[ray_idx])

    if corr_dist < 4.5:
        wall_h = min(HEIGHT * 2, int(HEIGHT / max(0.05, corr_dist)))
        top = HALF_H - wall_h // 2
        rel_y = (my_screen - top) / max(1, wall_h)
        if 0.0 <= rel_y <= 1.0:
            gx = int(wx * GRID_RES)
            gy = int(rel_y * GRID_RES)
            _, col = CREATIVE_COLORS[color_idx]

            changed = False
            for ox in range(brush_size):
                for oy in range(brush_size):
                    px_w = min(GRID_RES - 1, gx + ox)
                    py_w = min(GRID_RES - 1, gy + oy)
                    key = (mx, my, side, px_w, py_w)
                    if erase:
                        if key in graffiti_tags:
                            del graffiti_tags[key]
                            changed = True
                    else:
                        if graffiti_tags.get(key) != col:
                            graffiti_tags[key] = col
                            changed = True
            if changed and not erase:
                score += 1

def paint_stroke(x0, y0, x1, y1, erase=False):
    dist_px = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist_px // 2))
    for i in range(steps + 1):
        t = i / steps
        ix = int(x0 + (x1 - x0) * t)
        iy = int(y0 + (y1 - y0) * t)
        paint_point(ix, iy, erase=erase)
FOV = math.pi / 3
NUM_RAYS = 480
STRIP_W = WIDTH // NUM_RAYS
ray_offsets = np.linspace(-FOV / 2, FOV / 2, NUM_RAYS)
cos_offsets = np.cos(ray_offsets)

running = True
while running:
    dt = clock.tick(60) / 1000.0
    mouse_x, mouse_y = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif pygame.K_1 <= event.key <= pygame.K_8:
                color_idx = event.key - pygame.K_1
            elif event.key == pygame.K_b:
                brush_size = (brush_size % 4) + 1
            elif event.key == pygame.K_r:
                graffiti_tags.clear()
                score = 0
            elif event.key == pygame.K_p:
                pygame.image.save(screen, f"graffiti_art_{pygame.time.get_ticks()}.png")
        elif event.type == pygame.MOUSEWHEEL:
            color_idx = (color_idx - event.y) % len(CREATIVE_COLORS)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx in range(len(CREATIVE_COLORS)):
                if pygame.Rect(15 + idx * 34, 48, 28, 22).collidepoint(event.pos):
                    color_idx = idx

    keys = pygame.key.get_pressed()
    mouse_buttons = pygame.mouse.get_pressed()

    rot_speed = 2.5 * dt
    if keys[pygame.K_LEFT]: p_angle -= rot_speed
    if keys[pygame.K_RIGHT]: p_angle += rot_speed

    move_speed = (5.0 if keys[pygame.K_LSHIFT] else 3.2) * dt
    dx, dy = math.cos(p_angle) * move_speed, math.sin(p_angle) * move_speed

    if keys[pygame.K_w] or keys[pygame.K_UP]:
        if can_walk(px + dx, py): px += dx
        if can_walk(px, py + dy): py += dy
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        if can_walk(px - dx, py): px -= dx
        if can_walk(px, py - dy): py -= dy
    if keys[pygame.K_a]:
        sx, sy = math.sin(p_angle) * move_speed, -math.cos(p_angle) * move_speed
        if can_walk(px + sx, py): px += sx
        if can_walk(px, py + sy): py += sy
    if keys[pygame.K_d]:
        sx, sy = -math.sin(p_angle) * move_speed, math.cos(p_angle) * move_speed
        if can_walk(px + sx, py): px += sx
        if can_walk(px, py + sy): py += sy

    spraying = (mouse_buttons[0] and mouse_y > 80) or keys[pygame.K_e]
    erasing = (mouse_buttons[2] and mouse_y > 80) or keys[pygame.K_q]

    if spraying or erasing:
        if last_mouse_pos is None:
            last_mouse_pos = (mouse_x, mouse_y)
        paint_stroke(last_mouse_pos[0], last_mouse_pos[1], mouse_x, mouse_y, erase=erasing)
        last_mouse_pos = (mouse_x, mouse_y)
    else:
        last_mouse_pos = None

    screen.fill((85, 140, 210), (0, 0, WIDTH, HALF_H))
    screen.fill((52, 56, 64), (0, HALF_H, WIDTH, HALF_H))

    ray_angles = p_angle + ray_offsets
    for r in range(NUM_RAYS):
        dist, w_type, side, mx, my, wx = cast_single_ray(float(ray_angles[r]))
        corr_dist = dist * float(cos_offsets[r])
        wall_h = min(HEIGHT * 2, int(HEIGHT / max(0.05, corr_dist)))
        top = HALF_H - wall_h // 2

        shade = 0.82 if side == 1 else 1.0
        fog = max(0.3, 1.0 - corr_dist / 18.0)
        rgb = (BUILDING_COLORS[w_type] * (shade * fog)).astype(np.uint8)
        pygame.draw.rect(screen, tuple(int(v) for v in rgb), (r * STRIP_W, top, STRIP_W, wall_h))

        gx = int(wx * GRID_RES)
        cell_h = wall_h / float(GRID_RES)
        for gy in range(GRID_RES):
            tag_col = graffiti_tags.get((mx, my, side, gx, gy))
            if tag_col:
                t_col = (int(tag_col[0] * fog), int(tag_col[1] * fog), int(tag_col[2] * fog))
                pygame.draw.rect(screen, t_col, (r * STRIP_W, int(top + gy * cell_h), STRIP_W, int(cell_h) + 1))

    c_name, c_rgb = CREATIVE_COLORS[color_idx]
    shake = random.randint(-2, 2) if spraying else 0
    brush_r = brush_size * 2
    if spraying:
        pygame.draw.circle(screen, c_rgb, (mouse_x, mouse_y), brush_r + 5, 2)
    pygame.draw.circle(screen, (255, 255, 255) if erasing else c_rgb, (mouse_x, mouse_y), brush_r, 2)

    can_x = min(WIDTH - 70, max(WIDTH - 220, mouse_x + 40)) + shake
    can_y = HEIGHT - 140 + shake
    pygame.draw.rect(screen, c_rgb, (can_x, can_y, 54, 125), border_radius=10)
    pygame.draw.rect(screen, (235, 235, 240), (can_x + 16, can_y - 16, 22, 18), border_radius=4)

    for idx, (_, p_col) in enumerate(CREATIVE_COLORS):
        rect = pygame.Rect(15 + idx * 34, 48, 28, 22)
        pygame.draw.rect(screen, p_col, rect, border_radius=5)
        if idx == color_idx:
            pygame.draw.rect(screen, (255, 255, 255), rect, 2, border_radius=5)

    for my in range(MAP_H):
        for mx in range(MAP_W):
            m_col = (95, 100, 110) if CITY_MAP[my, mx] else (30, 32, 38)
            pygame.draw.rect(screen, m_col, (15 + mx * 7, 82 + my * 7, 6, 6))
    pygame.draw.circle(screen, (0, 255, 180), (int(15 + px * 7), int(82 + py * 7)), 3)

    screen.blit(font_lg.render(f"Color [1-8]: {c_name} | Brush [B]: {brush_size}x | Pixels: {score}", True, c_rgb), (15, 14))
    hint = "WASD: walk | Arrows: turn | LMB: smooth draw | RMB: erase | B: size | P: screenshot | R: clear"
    screen.blit(font_sm.render(hint, True, (225, 230, 240)), (15, HEIGHT - 28))
    pygame.display.flip()

pygame.quit()
