"""
Asteroid Avoidance Game
=======================
矢印キーで宇宙船を操作し、上から降ってくる隕石を避けるゲーム。
時間経過とともに難易度が上昇する。

操作:
  矢印キー ← → ↑ ↓ : 宇宙船の移動
  Rキー              : ゲームオーバー後のリスタート
  ESCキー            : 終了
"""

import math
import random
import sys

import pygame

# ---------------------------------------------------------------------------
# 定数
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 800
FPS = 60

# 色
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 255, 0)
RED = (255, 60, 60)
ORANGE = (255, 160, 40)
GRAY = (160, 160, 160)
DARK_GRAY = (80, 80, 80)
CYAN = (0, 220, 255)
LIGHT_BLUE = (100, 160, 255)

# 宇宙船
SHIP_WIDTH = 40
SHIP_HEIGHT = 50
SHIP_SPEED = 360  # ピクセル/秒

# 隕石
ASTEROID_MIN_SIZE = 20
ASTEROID_MAX_SIZE = 50
ASTEROID_BASE_SPEED = 120.0  # ピクセル/秒
ASTEROID_BASE_SPAWN_INTERVAL = 0.75  # 秒

# 難易度上昇
DIFFICULTY_INTERVAL = 5  # 秒ごとに難易度上昇
SPEED_INCREMENT = 18.0  # ピクセル/秒 ずつ加速
SPAWN_DECREMENT = 0.05  # 秒 ずつスポーン間隔を短縮
MIN_SPAWN_INTERVAL = 0.15  # 秒

# 星の背景
NUM_STARS = 120

# 衝突判定用 (宇宙船の当たり判定半径)
SHIP_COLLISION_RADIUS = 14


# ---------------------------------------------------------------------------
# ヘルパー: ポリゴンで宇宙船を描画
# ---------------------------------------------------------------------------
def draw_ship(surface, x, y, w, h):
    """三角形ベースの宇宙船を描画する。"""
    nose = (x + w // 2, y)
    left = (x, y + h)
    right = (x + w, y + h)
    pygame.draw.polygon(surface, CYAN, [nose, left, right])
    # コックピット
    cx, cy = x + w // 2, y + h // 3
    pygame.draw.circle(surface, LIGHT_BLUE, (cx, cy), 6)
    # エンジン炎
    flame_h = random.randint(8, 16)
    flame_w = w // 3
    fl_x = x + w // 2 - flame_w // 2
    fl_y = y + h
    pygame.draw.polygon(
        surface,
        ORANGE,
        [(fl_x, fl_y), (fl_x + flame_w, fl_y), (fl_x + flame_w // 2, fl_y + flame_h)],
    )


# ---------------------------------------------------------------------------
# ヘルパー: 隕石をポリゴンで描画
# ---------------------------------------------------------------------------
def make_asteroid_shape(size):
    """不規則な多角形の頂点リストを生成する。"""
    num_vertices = random.randint(7, 12)
    points = []
    for i in range(num_vertices):
        angle = (2 * math.pi / num_vertices) * i
        r = size // 2 * random.uniform(0.7, 1.0)
        px = math.cos(angle) * r
        py = math.sin(angle) * r
        points.append((px, py))
    return points


def circles_collide(x1, y1, r1, x2, y2, r2):
    """2つの円の衝突判定。"""
    dx = x1 - x2
    dy = y1 - y2
    dist_sq = dx * dx + dy * dy
    radii = r1 + r2
    return dist_sq < radii * radii


# ---------------------------------------------------------------------------
# クラス: 隕石
# ---------------------------------------------------------------------------
class Asteroid:
    def __init__(self, speed_multiplier):
        self.size = random.randint(ASTEROID_MIN_SIZE, ASTEROID_MAX_SIZE)
        self.x = random.randint(self.size, SCREEN_WIDTH - self.size)
        self.y = -self.size
        self.speed = (ASTEROID_BASE_SPEED + speed_multiplier) * random.uniform(0.8, 1.4)
        self.dx = random.uniform(-30.0, 30.0)  # ピクセル/秒
        self.shape = make_asteroid_shape(self.size)
        self.rotation = random.uniform(0, 2 * math.pi)
        self.rot_speed = random.uniform(-2.0, 2.0)  # ラジアン/秒
        shade = random.randint(100, 180)
        self.color = (shade, shade - 20, shade - 40)
        self.collision_radius = self.size * 0.4  # ポリゴンより少し小さく

    def update(self, dt):
        self.y += self.speed * dt
        self.x += self.dx * dt
        self.rotation += self.rot_speed * dt

    def draw(self, surface):
        cos_r = math.cos(self.rotation)
        sin_r = math.sin(self.rotation)
        transformed = []
        for px, py in self.shape:
            rx = px * cos_r - py * sin_r + self.x
            ry = px * sin_r + py * cos_r + self.y
            transformed.append((rx, ry))
        pygame.draw.polygon(surface, self.color, transformed)
        pygame.draw.polygon(surface, WHITE, transformed, 1)

    def is_off_screen(self):
        return self.y > SCREEN_HEIGHT + self.size

    def collides_with(self, cx, cy, cr):
        """円形の衝突判定。"""
        return circles_collide(self.x, self.y, self.collision_radius, cx, cy, cr)


# ---------------------------------------------------------------------------
# クラス: 爆発パーティクル
# ---------------------------------------------------------------------------
class Particle:
    def __init__(self, x, y):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(90.0, 300.0)  # ピクセル/秒
        self.x = x
        self.y = y
        self.dx = math.cos(angle) * speed
        self.dy = math.sin(angle) * speed
        self.lifetime = random.uniform(0.3, 0.7)  # 秒
        self.age = 0.0
        self.color = random.choice([RED, ORANGE, YELLOW, WHITE])
        self.radius = random.randint(2, 5)

    def update(self, dt):
        self.x += self.dx * dt
        self.y += self.dy * dt
        self.dy += 150.0 * dt  # 重力 (ピクセル/秒^2)
        self.age += dt

    def draw(self, surface):
        alpha = max(0.0, 1.0 - self.age / self.lifetime)
        r = max(1, int(self.radius * alpha))
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), r)

    def is_dead(self):
        return self.age >= self.lifetime


# ---------------------------------------------------------------------------
# クラス: 背景の星
# ---------------------------------------------------------------------------
class Star:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.speed = random.uniform(18.0, 90.0)  # ピクセル/秒
        self.brightness = random.randint(100, 255)
        self.size = 1 if self.speed < 50.0 else 2

    def update(self, dt):
        self.y += self.speed * dt
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, surface):
        c = self.brightness
        pygame.draw.circle(surface, (c, c, c), (int(self.x), int(self.y)), self.size)


# ---------------------------------------------------------------------------
# メインゲームクラス
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Asteroid Avoidance")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.SysFont(None, 72)
        self.font_medium = pygame.font.SysFont(None, 48)
        self.font_small = pygame.font.SysFont(None, 32)
        self.stars = [Star() for _ in range(NUM_STARS)]
        self.reset()

    def reset(self):
        """ゲーム状態を初期化する。"""
        self.ship_x = float(SCREEN_WIDTH // 2 - SHIP_WIDTH // 2)
        self.ship_y = float(SCREEN_HEIGHT - 100)
        self.asteroids: list[Asteroid] = []
        self.particles: list[Particle] = []
        self.score = 0
        self.level = 1
        self.elapsed_time = 0.0
        self.spawn_timer = 0.0
        self.speed_bonus = 0.0
        self.spawn_interval = ASTEROID_BASE_SPAWN_INTERVAL
        self.game_over = False
        self.game_over_timer = 0.0

    # ----- 入力処理 -----
    def handle_input(self, dt):
        keys = pygame.key.get_pressed()
        dx = 0.0
        dy = 0.0
        if keys[pygame.K_LEFT]:
            dx -= 1.0
        if keys[pygame.K_RIGHT]:
            dx += 1.0
        if keys[pygame.K_UP]:
            dy -= 1.0
        if keys[pygame.K_DOWN]:
            dy += 1.0

        # 斜め移動の正規化
        length = math.sqrt(dx * dx + dy * dy)
        if length > 0.0:
            dx /= length
            dy /= length
            self.ship_x += dx * SHIP_SPEED * dt
            self.ship_y += dy * SHIP_SPEED * dt

        # 画面内に制限
        self.ship_x = max(0.0, min(float(SCREEN_WIDTH - SHIP_WIDTH), self.ship_x))
        self.ship_y = max(0.0, min(float(SCREEN_HEIGHT - SHIP_HEIGHT), self.ship_y))

    # ----- 更新 -----
    def update(self, dt):
        self.elapsed_time += dt

        # 難易度上昇チェック
        new_level = int(self.elapsed_time // DIFFICULTY_INTERVAL) + 1
        if new_level > self.level:
            self.level = new_level
            self.speed_bonus += SPEED_INCREMENT
            self.spawn_interval = max(
                MIN_SPAWN_INTERVAL,
                ASTEROID_BASE_SPAWN_INTERVAL - (self.level - 1) * SPAWN_DECREMENT,
            )

        # スコア (生存時間に基づく)
        self.score = int(self.elapsed_time * 10) + (self.level - 1) * 50

        # 隕石スポーン
        self.spawn_timer += dt
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_timer -= self.spawn_interval
            self.asteroids.append(Asteroid(self.speed_bonus))

        # 隕石更新
        for a in self.asteroids:
            a.update(dt)
        self.asteroids = [a for a in self.asteroids if not a.is_off_screen()]

        # 衝突判定 (円形)
        ship_cx = self.ship_x + SHIP_WIDTH / 2
        ship_cy = self.ship_y + SHIP_HEIGHT * 0.45  # 三角形の重心あたり
        for a in self.asteroids:
            if a.collides_with(ship_cx, ship_cy, SHIP_COLLISION_RADIUS):
                self.trigger_game_over()
                return

    def update_background(self, dt):
        """背景・パーティクルなど常に更新するもの。"""
        for star in self.stars:
            star.update(dt)
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if not p.is_dead()]
        # ゲームオーバー中も隕石を動かす
        if self.game_over:
            for a in self.asteroids:
                a.update(dt)
            self.asteroids = [a for a in self.asteroids if not a.is_off_screen()]
            self.game_over_timer += dt

    def trigger_game_over(self):
        self.game_over = True
        self.game_over_timer = 0.0
        cx = self.ship_x + SHIP_WIDTH / 2
        cy = self.ship_y + SHIP_HEIGHT / 2
        for _ in range(50):
            self.particles.append(Particle(cx, cy))

    # ----- 描画 -----
    def draw(self):
        self.screen.fill(BLACK)

        # 星の背景
        for star in self.stars:
            star.draw(self.screen)

        # 隕石 (常に描画)
        for a in self.asteroids:
            a.draw(self.screen)

        # 宇宙船 (ゲームオーバーでなければ)
        if not self.game_over:
            draw_ship(self.screen, int(self.ship_x), int(self.ship_y), SHIP_WIDTH, SHIP_HEIGHT)

        # パーティクル
        for p in self.particles:
            p.draw(self.screen)

        # HUD
        self.draw_hud()

        # ゲームオーバー画面
        if self.game_over:
            self.draw_game_over()

        pygame.display.flip()

    def draw_hud(self):
        score_text = self.font_small.render(f"SCORE: {self.score}", True, WHITE)
        self.screen.blit(score_text, (15, 15))

        level_text = self.font_small.render(f"LEVEL: {self.level}", True, YELLOW)
        self.screen.blit(level_text, (SCREEN_WIDTH - level_text.get_width() - 15, 15))

    def draw_game_over(self):
        # 半透明オーバーレイ
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        alpha = min(160, int(self.game_over_timer * 240))
        overlay.fill((0, 0, 0, alpha))
        self.screen.blit(overlay, (0, 0))

        if self.game_over_timer > 0.5:
            go_text = self.font_large.render("GAME OVER", True, RED)
            go_rect = go_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 60))
            self.screen.blit(go_text, go_rect)

            sc_text = self.font_medium.render(f"Score: {self.score}", True, WHITE)
            sc_rect = sc_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 10))
            self.screen.blit(sc_text, sc_rect)

            lv_text = self.font_small.render(f"Reached Level {self.level}", True, YELLOW)
            lv_rect = lv_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 55))
            self.screen.blit(lv_text, lv_rect)

            # リスタート案内 (点滅)
            if int(self.game_over_timer * 1.5) % 2 == 0:
                r_text = self.font_small.render("Press R to Restart", True, GRAY)
                r_rect = r_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 110))
                self.screen.blit(r_text, r_rect)

    # ----- メインループ -----
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0  # 秒に変換
            # dtが大きすぎる場合はクランプ (タブ切り替え等)
            dt = min(dt, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if event.key == pygame.K_r and self.game_over:
                        self.reset()

            if not self.game_over:
                self.handle_input(dt)
                self.update(dt)

            self.update_background(dt)
            self.draw()

        pygame.quit()
        sys.exit()


# ---------------------------------------------------------------------------
# エントリーポイント
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    game = Game()
    game.run()
