import pygame
import math
import random

# === Pygame Setup ===
pygame.init()
WIDTH, HEIGHT = 1000, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Vehicle Simulator with Deviation Indicator")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 20)

FPS = 60
G = 1
PLANET_MASS = 10000
PLANET_RADIUS = 30
PLANET_POS = pygame.Vector2(WIDTH // 2, HEIGHT // 2)
PREDICTION_STEPS = 300

# Restart button
BUTTON_RECT = pygame.Rect(WIDTH - 160, 20, 140, 40)
BUTTON_COLOR = (50, 150, 50)

def draw_text(text, x, y, color=(255, 255, 255)):
    surf = font.render(text, True, color)
    screen.blit(surf, (x, y))

class Spacecraft:
    def __init__(self, x, y):
        self.start_pos = pygame.Vector2(x, y)
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(0, 0)
        self.acc = pygame.Vector2(0, 0)
        self.angle = 90
        self.mass = 10
        self.fuel = 100
        self.burn_rate = 0.4
        self.thrust_power = 0.8
        self.trail = []
        self.particles = []
        self.launched = False
        self.crashed = False
        self.explosion_timer = 0

    def rotate(self, direction):
        if not self.crashed:
            self.angle = (self.angle + direction) % 360

    def apply_thrust(self):
        if self.fuel <= 0 or self.crashed:
            return
        rad = math.radians(self.angle)
        thrust = pygame.Vector2(math.cos(rad), -math.sin(rad)) * self.thrust_power
        self.vel += thrust
        self.fuel -= self.burn_rate
        self.generate_particles()

    def apply_gravity(self):
        delta = PLANET_POS - self.pos
        d2 = delta.length_squared()
        if d2 == 0:
            return
        f = G * PLANET_MASS * self.mass / d2
        delta.scale_to_length(f / self.mass)
        self.acc = delta

    def update(self):
        if self.crashed:
            return
        self.apply_gravity()
        self.vel += self.acc
        self.pos += self.vel
        self.trail.append(self.pos.copy())
        if len(self.trail) > 500:
            self.trail.pop(0)
        # Crash check
        if (self.pos - PLANET_POS).length() <= PLANET_RADIUS + 10:
            self.crashed = True
            self.explosion_timer = 60

    def generate_particles(self):
        for _ in range(3):
            off = pygame.Vector2(random.randint(-2, 2), random.randint(-2, 2))
            self.particles.append({'pos': self.pos + off, 'life': random.randint(10, 20)})

    def draw(self):
        if self.crashed:
            if self.explosion_timer > 0:
                for _ in range(10):
                    off = pygame.Vector2(random.randint(-20,20), random.randint(-20,20))
                    color = (255, random.randint(100,200), 0)
                    pygame.draw.circle(screen, color,
                                       (int(self.pos.x+off.x), int(self.pos.y+off.y)),
                                       random.randint(3,6))
                self.explosion_timer -= 1
            return

        # Rocket
        surf = pygame.Surface((20,60), pygame.SRCALPHA)
        surf.fill((180,220,255))
        rot = pygame.transform.rotate(surf, self.angle-90)
        rect = rot.get_rect(center=self.pos)
        screen.blit(rot, rect.topleft)

        # Trail
        for i in range(1, len(self.trail)):
            pygame.draw.line(screen, (0,100,255),
                             self.trail[i-1], self.trail[i], 1)

        # Exhaust
        for p in self.particles:
            p['life'] -= 1
            pygame.draw.circle(screen, (255,150,0),
                               (int(p['pos'].x), int(p['pos'].y)), 2)
        self.particles = [p for p in self.particles if p['life']>0]

    def predict_orbit(self):
        if self.crashed:
            return []
        temp_pos = self.pos.copy()
        temp_vel = self.vel.copy()
        pts = []
        for _ in range(PREDICTION_STEPS):
            delta = PLANET_POS - temp_pos
            d2 = delta.length_squared()
            if d2 == 0: break
            force = G * PLANET_MASS * self.mass / d2
            delta.scale_to_length(force/self.mass)
            temp_vel += delta
            temp_pos += temp_vel
            pts.append(temp_pos.copy())
        return pts

    def draw_deviation(self):
        # Only before launch
        if not self.launched and not self.crashed:
            # angle of radial vector from planet to start pos
            radial = self.start_pos - PLANET_POS
            radial_ang = math.degrees(math.atan2(-radial.y, radial.x)) % 360
            dev = (self.angle - radial_ang + 540) % 360 - 180
            label = f"Deviation: {dev:.1f}°"
            # position below the ship sprite
            x = self.start_pos.x - 50
            y = self.start_pos.y + 40
            draw_text(label, x, y, (255,255,0))

def create_ship():
    return Spacecraft(WIDTH//2, HEIGHT-100)

def draw_restart_button():
    pygame.draw.rect(screen, BUTTON_COLOR, BUTTON_RECT)
    draw_text("RESTART (R)", BUTTON_RECT.x+10, BUTTON_RECT.y+10)

def run_game():
    ship = create_ship()
    paused = False
    running = True

    while running:
        screen.fill((0,0,15))
        clock.tick(FPS)

        # Events
        for e in pygame.event.get():
            if e.type==pygame.QUIT:
                running=False
            elif e.type==pygame.KEYDOWN:
                if e.key==pygame.K_r:
                    ship = create_ship()
                    paused=False
                elif e.key==pygame.K_SPACE:
                    paused = not paused
            elif e.type==pygame.MOUSEBUTTONDOWN:
                if BUTTON_RECT.collidepoint(e.pos):
                    ship = create_ship()
                    paused=False

        # Controls
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            ship.rotate(-2)
        if keys[pygame.K_RIGHT]:
            ship.rotate(2)
        if keys[pygame.K_UP] and not paused:
            ship.apply_thrust()
            ship.launched = True

        # Update physics
        if ship.launched and not paused:
            ship.update()

        # Draw planet
        pygame.draw.circle(screen, (200,100,0),
                           PLANET_POS, PLANET_RADIUS)

        # Orbit prediction (always updated live)
        pred = ship.predict_orbit()
        if len(pred)>1:
            for i in range(1,len(pred)):
                pygame.draw.line(screen, (255,255,100),
                                 pred[i-1], pred[i], 1)

        # Draw ship, trail, explosion
        ship.draw()
        # Draw deviation before launch
        ship.draw_deviation()

        # UI
        draw_restart_button()
        draw_text(f"Velocity: {ship.vel.length():.2f}", 10,10)
        draw_text(f"Fuel: {ship.fuel:.1f}", 10,35)
        draw_text(f"Angle: {ship.angle:.1f}", 10,60)
        draw_text("←/→ Rotate | ↑ Thrust | Space Pause | R Restart", 
                  10, HEIGHT-30)
        if paused:
            draw_text("PAUSED", WIDTH//2-40, HEIGHT//2, (255,255,0))

        pygame.display.flip()

    pygame.quit()

run_game()
