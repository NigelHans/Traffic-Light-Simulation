import random
import pygame

# Initialize
pygame.init()

# Screen
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Intersection Traffic Light Simulation")

# Colors
WHITE = (245, 245, 245)
BLACK = (0, 0, 0)
RED = (220, 30, 30)
YELLOW = (240, 190, 20)
GREEN = (30, 180, 60)
GRAY = (60, 60, 60)
DARK_GRAY = (35, 35, 35)
LIGHT_GRAY = (180, 180, 180)
BLUE = (35, 110, 220)
ORANGE = (235, 130, 30)
PURPLE = (120, 80, 180)
CENTER_X, CENTER_Y = WIDTH // 2, HEIGHT // 2
ROAD_WIDTH = 180
ROAD_HALF = ROAD_WIDTH // 2
STOP_LINE_OFFSET = 20

clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 16, bold=True)
small_font = pygame.font.SysFont("arial", 13, bold=True)
FPS = 60

# Standard 4-phase + all-red controller (timed loop)
# Phases: NS_GREEN -> NS_YELLOW -> ALL_RED -> EW_GREEN -> EW_YELLOW -> ALL_RED
PHASES = [
    "NS_GREEN",
    "NS_YELLOW",
    "ALL_RED_1",
    "EW_GREEN",
    "EW_YELLOW",
    "ALL_RED_2",
]

# Editable timing in seconds
NS_GREEN_SEC = 15
NS_YELLOW_SEC = 5
ALL_RED_SEC = 2
EW_GREEN_SEC = 15
EW_YELLOW_SEC = 5

# Durations in frames
PHASE_DURATIONS = {
    "NS_GREEN": NS_GREEN_SEC * FPS,
    "NS_YELLOW": NS_YELLOW_SEC * FPS,
    "ALL_RED_1": ALL_RED_SEC * FPS,
    "EW_GREEN": EW_GREEN_SEC * FPS,
    "EW_YELLOW": EW_YELLOW_SEC * FPS,
    "ALL_RED_2": ALL_RED_SEC * FPS,
}

phase = "NS_GREEN"
timer = 0

# Yellow behavior tuning
YELLOW_SLOW_THRESHOLD = 120  # px: cars farther than this should begin slowing
YELLOW_DECEL = 0.08  # speed reduction per frame while deciding to stop

# Rush hour toggle (affects spawn rate)
rush_hour = False

# Button geometry
BUTTON_RECT = pygame.Rect(WIDTH - 160, 8, 150, 30)



class TrafficLight:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.state = "RED"

    def set_state(self, state):
        self.state = state

    def draw(self, countdown_text=None):
        housing = pygame.Rect(self.x, self.y, 32, 84)
        pygame.draw.rect(screen, DARK_GRAY, housing, border_radius=6)
        pygame.draw.rect(screen, BLACK, housing, 2, border_radius=6)

        bulbs = [
            (self.x + 16, self.y + 16, "RED"),
            (self.x + 16, self.y + 42, "YELLOW"),
            (self.x + 16, self.y + 68, "GREEN"),
        ]

        for bx, by, color_name in bulbs:
            if color_name == "RED":
                bulb_color = RED if self.state == "RED" else (90, 30, 30)
            elif color_name == "YELLOW":
                bulb_color = YELLOW if self.state == "YELLOW" else (95, 80, 25)
            else:
                bulb_color = GREEN if self.state == "GREEN" else (25, 80, 40)
            pygame.draw.circle(screen, bulb_color, (bx, by), 9)
            pygame.draw.circle(screen, BLACK, (bx, by), 9, 1)

        if countdown_text is not None:
            timer_surface = small_font.render(str(countdown_text), True, BLACK)
            screen.blit(timer_surface, (self.x + 6, self.y + 88))


class Car:
    def __init__(self, direction):
        self.direction = direction
        self.base_speed = random.uniform(2.2, 3.8)
        self.speed = self.base_speed
        self.has_crossed_stop_line = False

        if direction == "E":
            self.x = -50
            self.y = CENTER_Y + 28
            self.width, self.height = 38, 20
            self.color = BLACK
        elif direction == "W":
            self.x = WIDTH + 50
            self.y = CENTER_Y - 48
            self.width, self.height = 38, 20
            self.color = ORANGE
        elif direction == "S":
            self.x = CENTER_X - 48
            self.y = -50
            self.width, self.height = 20, 38
            self.color = PURPLE
        else:  # "N"
            self.x = CENTER_X + 28
            self.y = HEIGHT + 50
            self.width, self.height = 20, 38
            self.color = BLUE

    def apply_direction_geometry(self):
        if self.direction in ("E", "W"):
            self.width, self.height = 38, 20
        else:
            self.width, self.height = 20, 38

    def axis(self):
        return "EW" if self.direction in ("E", "W") else "NS"

    def stop_line(self):
        if self.direction == "E":
            return CENTER_X - ROAD_HALF - STOP_LINE_OFFSET
        if self.direction == "W":
            return CENTER_X + ROAD_HALF + STOP_LINE_OFFSET
        if self.direction == "S":
            return CENTER_Y - ROAD_HALF - STOP_LINE_OFFSET
        return CENTER_Y + ROAD_HALF + STOP_LINE_OFFSET

    def movement_vector(self):
        if self.direction == "E":
            return self.speed, 0
        if self.direction == "W":
            return -self.speed, 0
        if self.direction == "S":
            return 0, self.speed
        return 0, -self.speed

    def can_advance(self, axis_state):
        if axis_state == "GREEN":
            return True

        line = self.stop_line()
        if self.direction == "E":
            return self.x + self.width < line
        if self.direction == "W":
            return self.x > line
        if self.direction == "S":
            return self.y + self.height < line
        return self.y > line

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)

    def projected_rect(self, dx, dy):
        return pygame.Rect(int(self.x + dx), int(self.y + dy), self.width, self.height)

    def _update_stop_line_crossing(self):
        line = self.stop_line()
        if self.direction == "E":
            self.has_crossed_stop_line = self.has_crossed_stop_line or (self.x + self.width >= line)
        elif self.direction == "W":
            self.has_crossed_stop_line = self.has_crossed_stop_line or (self.x <= line)
        elif self.direction == "S":
            self.has_crossed_stop_line = self.has_crossed_stop_line or (self.y + self.height >= line)
        else:
            self.has_crossed_stop_line = self.has_crossed_stop_line or (self.y <= line)
    

    def blocked_by_car_ahead(self, cars, dx, dy):
        min_gap = 16
        for other in cars:
            if other is self:
                continue
            if self.direction == "E" and other.x > self.x:
                if other.x - (self.x + self.width + dx) < min_gap and abs(other.y - self.y) < 6:
                    return True
            elif self.direction == "W" and other.x < self.x:
                if (self.x + dx) - (other.x + other.width) < min_gap and abs(other.y - self.y) < 6:
                    return True
            elif self.direction == "S" and other.y > self.y:
                if other.y - (self.y + self.height + dy) < min_gap and abs(other.x - self.x) < 6:
                    return True
            elif self.direction == "N" and other.y < self.y:
                if (self.y + dy) - (other.y + other.height) < min_gap and abs(other.x - self.x) < 6:
                    return True

            if self.projected_rect(dx, dy).colliderect(other.rect()):
                return True
        return False

    def move(self, current_phase, cars):
        # current_phase controls whether axis is GREEN/YELLOW/RED
        axis_states = get_axis_states(current_phase)
        axis_state = axis_states[self.axis()]

        # base movement vector from current speed
        dx, dy = self.movement_vector()

        # handle YELLOW: cars near intersection proceed, far cars slow and stop
        line = self.stop_line()
        front = self.x + self.width if self.direction == "E" else (self.x if self.direction == "W" else (self.y + self.height if self.direction == "S" else self.y))

        # compute distance to stop line (positive if before the line)
        if self.direction == "E":
            dist = line - (self.x + self.width)
        elif self.direction == "W":
            dist = (self.x) - line
        elif self.direction == "S":
            dist = line - (self.y + self.height)
        else:  # N
            dist = (self.y) - line

        # If already crossed the stop line, always allow clearing the intersection
        if self.has_crossed_stop_line:
            # recover speed while clearing
            self.speed = min(self.base_speed, self.speed + 0.08)
            can_enter = True
        else:
            can_enter = False
            if axis_state == "GREEN":
                # Recover cruising speed after previous yellow deceleration.
                self.speed = min(self.base_speed, self.speed + 0.08)
                can_enter = True
            elif axis_state == "YELLOW":
                # if very close, allow to clear the intersection
                if dist <= 0 or dist <= YELLOW_SLOW_THRESHOLD:
                    can_enter = True
                else:
                    # begin to slow down
                    self.speed = max(0.5, self.speed - YELLOW_DECEL)
                    can_enter = False
            else:  # RED
                can_enter = False

        # Strictly prevent crossing the stop line when intersection entry not permitted
        # but allow cars that already entered the intersection to clear it.
        if not can_enter and not self.has_crossed_stop_line:
            if self.direction == "E":
                front = self.x + self.width
                projected_front = front + dx
                if projected_front > line:
                    dx = max(0, line - front - 0.01)
                    if front > line:
                        self.x = line - self.width - 0.01
                        dx = 0
            elif self.direction == "W":
                front = self.x
                projected_front = front + dx
                if projected_front < line:
                    dx = min(0, line - front + 0.01)
                    if front < line:
                        self.x = line + 0.01
                        dx = 0
            elif self.direction == "S":
                front = self.y + self.height
                projected_front = front + dy
                if projected_front > line:
                    dy = max(0, line - front - 0.01)
                    if front > line:
                        self.y = line - self.height - 0.01
                        dy = 0
            else:  # N
                front = self.y
                projected_front = front + dy
                if projected_front < line:
                    dy = min(0, line - front + 0.01)
                    if front < line:
                        self.y = line + 0.01
                        dy = 0

        # Anti-collision check with projected move
        if self.blocked_by_car_ahead(cars, dx, dy):
            return

        if dx == 0 and dy == 0:
            return

        self.x += dx
        self.y += dy
        self._update_stop_line_crossing()

    def offscreen(self):
        return (
            self.x > WIDTH + 80
            or self.x + self.width < -80
            or self.y > HEIGHT + 80
            or self.y + self.height < -80
        )

    def draw(self):
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height), border_radius=4)
        pygame.draw.rect(screen, BLACK, (self.x, self.y, self.width, self.height), 1, border_radius=4)



def draw_intersection():
    screen.fill(WHITE)

    # Crossroads
    pygame.draw.rect(screen, GRAY, (0, CENTER_Y - ROAD_HALF, WIDTH, ROAD_WIDTH))
    pygame.draw.rect(screen, GRAY, (CENTER_X - ROAD_HALF, 0, ROAD_WIDTH, HEIGHT))

    # Lane separators
    pygame.draw.line(screen, LIGHT_GRAY, (0, CENTER_Y), (WIDTH, CENTER_Y), 2)
    pygame.draw.line(screen, LIGHT_GRAY, (CENTER_X, 0), (CENTER_X, HEIGHT), 2)

    # (Pedestrian crosswalks removed - focusing on vehicle behavior)

    # Stop lines around intersection
    pygame.draw.line(
        screen,
        WHITE,
        (CENTER_X - ROAD_HALF - STOP_LINE_OFFSET, CENTER_Y - ROAD_HALF),
        (CENTER_X - ROAD_HALF - STOP_LINE_OFFSET, CENTER_Y + ROAD_HALF),
        3,
    )
    pygame.draw.line(
        screen,
        WHITE,
        (CENTER_X + ROAD_HALF + STOP_LINE_OFFSET, CENTER_Y - ROAD_HALF),
        (CENTER_X + ROAD_HALF + STOP_LINE_OFFSET, CENTER_Y + ROAD_HALF),
        3,
    )
    pygame.draw.line(
        screen,
        WHITE,
        (CENTER_X - ROAD_HALF, CENTER_Y - ROAD_HALF - STOP_LINE_OFFSET),
        (CENTER_X + ROAD_HALF, CENTER_Y - ROAD_HALF - STOP_LINE_OFFSET),
        3,
    )
    pygame.draw.line(
        screen,
        WHITE,
        (CENTER_X - ROAD_HALF, CENTER_Y + ROAD_HALF + STOP_LINE_OFFSET),
        (CENTER_X + ROAD_HALF, CENTER_Y + ROAD_HALF + STOP_LINE_OFFSET),
        3,
    )

    # Draw rush-hour toggle button
    btn_color = (200, 80, 80) if rush_hour else (80, 200, 80)
    pygame.draw.rect(screen, btn_color, BUTTON_RECT, border_radius=6)
    pygame.draw.rect(screen, BLACK, BUTTON_RECT, 2, border_radius=6)
    status = "RUSH: ON" if rush_hour else "RUSH: OFF"
    btn_text = small_font.render(status, True, BLACK)
    text_rect = btn_text.get_rect(center=BUTTON_RECT.center)
    screen.blit(btn_text, text_rect)



def get_axis_states(current_phase):
    # Map phase name to axis states
    if current_phase == "NS_GREEN":
        return {"NS": "GREEN", "EW": "RED"}
    if current_phase == "NS_YELLOW":
        return {"NS": "YELLOW", "EW": "RED"}
    if current_phase == "ALL_RED_1" or current_phase == "ALL_RED_2":
        return {"NS": "RED", "EW": "RED"}
    if current_phase == "EW_GREEN":
        return {"NS": "RED", "EW": "GREEN"}
    # EW_YELLOW
    return {"NS": "RED", "EW": "YELLOW"}



def get_phase_countdown_seconds(current_state, current_timer, side_duration_frames=None):
    remaining_frames = max(0, PHASE_DURATIONS.get(current_state, 0) - current_timer)
    return max(0, (remaining_frames + FPS - 1) // FPS)


def phase_index(current_phase):
    return PHASES.index(current_phase)


def next_phase(current_phase):
    idx = phase_index(current_phase)
    return PHASES[(idx + 1) % len(PHASES)]


def get_spawn_interval(frame_count):
    # Dynamic demand profile: morning EW-heavy, midday balanced, evening NS-heavy.
    period = frame_count % 3600
    if period < 1200:
        base = 24
    elif period < 2400:
        base = 32
    else:
        base = 22

    # If rush hour is active, spawn more frequently (smaller interval)
    if rush_hour:
        return max(8, base // 2)
    # When not in rush hour (default), use a longer interval to reduce traffic.
    return max(base, base * 2)



def get_spawn_direction(frame_count):
    period = frame_count % 3600
    if period < 1200:
        return random.choices(["E", "W", "N", "S"], weights=[0.35, 0.35, 0.15, 0.15])[0]
    if period < 2400:
        return random.choice(["E", "W", "N", "S"])
    return random.choices(["E", "W", "N", "S"], weights=[0.15, 0.15, 0.35, 0.35])[0]


def can_spawn_in_direction(direction, cars):
    candidate = Car(direction)
    # Require space near the spawn point so cars do not overlap at entrances.
    candidate_rect = candidate.rect().inflate(18, 18)
    for other in cars:
        if candidate_rect.colliderect(other.rect()):
            return False
    return True


def try_spawn_car(frame_count, cars):
    preferred = get_spawn_direction(frame_count)
    directions = ["E", "W", "N", "S"]
    directions.remove(preferred)
    random.shuffle(directions)
    directions.insert(0, preferred)

    for direction in directions:
        if can_spawn_in_direction(direction, cars):
            cars.append(Car(direction))
            return True
    return False



traffic_lights = {
    "NS_TOP": TrafficLight(CENTER_X + ROAD_HALF + 30, CENTER_Y - ROAD_HALF - 95),
    "NS_BOTTOM": TrafficLight(CENTER_X - ROAD_HALF - 62, CENTER_Y + ROAD_HALF + 10),
    "EW_LEFT": TrafficLight(CENTER_X - ROAD_HALF - 95, CENTER_Y - ROAD_HALF - 62),
    "EW_RIGHT": TrafficLight(CENTER_X + ROAD_HALF + 10, CENTER_Y + ROAD_HALF + 30),
}

cars = []
spawn_timer = 0
frame_count = 0
stall_frames = 0

running = True
while running:
    frame_count += 1
    draw_intersection()

    timer += 1
    if timer >= PHASE_DURATIONS[phase]:
        phase = next_phase(phase)
        timer = 0

    axis_states = get_axis_states(phase)
    phase_seconds = get_phase_countdown_seconds(phase, timer)
    phase_label = phase.replace("_", " ")

    traffic_lights["NS_TOP"].set_state(axis_states["NS"])
    traffic_lights["NS_BOTTOM"].set_state(axis_states["NS"])
    traffic_lights["EW_LEFT"].set_state(axis_states["EW"])
    traffic_lights["EW_RIGHT"].set_state(axis_states["EW"])

    for light in traffic_lights.values():
        light.draw(countdown_text=f"{phase_seconds}s")

    label_surface = small_font.render(phase_label, True, BLACK)
    screen.blit(label_surface, (CENTER_X - 24, CENTER_Y - ROAD_HALF - 56))

    # (Pedestrians removed; focusing on vehicle movements)

    spawn_timer += 1
    spawn_interval = get_spawn_interval(frame_count)
    if spawn_timer >= spawn_interval:
        # Retry every frame until at least one approach has room to spawn.
        if try_spawn_car(frame_count, cars):
            spawn_timer = 0

    # no pedestrian spawning

    # detect movement to avoid deadlocks: record positions before move
    prev_positions = [(car.x, car.y) for car in cars]
    for car in cars:
        car.move(phase, cars)
        car.draw()
    # check if any car moved this frame
    moved = any(
        abs(car.x - px) > 0.1 or abs(car.y - py) > 0.1
        for car, (px, py) in zip(cars, prev_positions)
    ) if cars else False
    if moved:
        stall_frames = 0
    else:
        stall_frames += 1
    # If stalled for >3 seconds (180 frames), force NS_GREEN to recover
    if stall_frames > 180:
        phase = "NS_GREEN"
        timer = 0
        stall_frames = 0

    # no pedestrian countdowns

    cars = [car for car in cars if not car.offscreen()]

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                rush_hour = not rush_hour
                spawn_timer = 0
                print(f"Rush hour set to {rush_hour}")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if BUTTON_RECT.collidepoint(mx, my):
                rush_hour = not rush_hour
                spawn_timer = 0
                print(f"Rush hour set to {rush_hour}")

    pygame.display.update()
    clock.tick(FPS)

pygame.quit()