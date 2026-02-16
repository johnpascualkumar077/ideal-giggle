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

import pygame
import random
import sys
import math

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
SHIP_SPEED = 6

# 隕石
ASTEROID_MIN_SIZE = 20
ASTEROID_MAX_SIZE = 50
ASTEROID_BASE_SPEED = 2.0
ASTEROID_BASE_SPAWN_INTERVAL = 45  # フレーム数

# 難易度上昇
DIFFICULTY_INTERVAL = 5  # 秒ごとに難易度上昇
SPEED_INCREMENT = 0.3
SPAWN_DECREMENT = 3  # スポーン間隔を減らすフレーム数
MIN_SPAWN_INTERVAL = 10

# 星の背景
NUM_STARS = 120


# ---------------------------------------------------------------------------
# ヘルパー: ポリゴンで宇宙船を描画
# ---------------------------------------------------------------------------
def draw_ship(surface, x, y, w, h):
    """三角形ベースの宇宙船を描画する。"""
    # 本体 (三角形)
    nose = (x + w // 2, y)
    left = (x, y + h)
    right = (x + w, y + h)
    pygame.draw.polygon(surface, CYAN, [nose, left, right])
    # コックピット
    cx, cy = x + w // 2, y + h // 3
    pygame.draw.circle(surface, LIGHT_BLUE, (cx, cy), 6)
    # エンジン炎 (ランダムにゆらめく)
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


# ---------------------------------------------------------------------------
# クラス: 隕石
# ---------------------------------------------------------------------------
class Asteroid:
    def __init__(self, speed_multiplier):
        self.size = random.randint(ASTEROID_MIN_SIZE, ASTEROID_MAX_SIZE)
        self.x = random.randint(self.size, SCREEN_WIDTH - self.size)
        self.y = -self.size
        self.speed = (ASTEROID_BASE_SPEED + speed_multiplier) * random.uniform(0.8, 1.4)
        self.dx = random.uniform(-0.5, 0.5)
        self.shape = make_asteroid_shape(self.size)
        self.rotation = random.uniform(0, 2 * math.pi)
        self.rot_speed = random.uniform(-0.03, 0.03)
        shade = random.randint(100, 180)
        self.color = (shade, shade - 20, shade - 40)

    def update(self):
        self.y += self.speed
        self.x += self.dx
        self.rotation += self.rot_speed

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

    def get_rect(self):
        half = self.size // 2
        return pygame.Rect(self.x - half, self.y - half, self.size, self.size)


# ---------------------------------------------------------------------------
# クラス: 爆発パーティクル
# ---------------------------------------------------------------------------
class Particle:
    def __init__(self, x, y):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.5, 5.0)
        self.x = x
        self.y = y
        self.dx = math.cos(angle) * speed
        self.dy = math.sin(angle) * speed
        self.lifetime = random.randint(20, 40)
        self.age = 0
        self.color = random.choice([RED, ORANGE, YELLOW, WHITE])
        self.radius = random.randint(2, 5)

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.dy += 0.05  # 重力
        self.age += 1

    def draw(self, surface):
        alpha = max(0, 1 - self.age / self.lifetime)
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
        self.speed = random.uniform(0.3, 1.5)
        self.brightness = random.randint(100, 255)
        self.size = 1 if self.speed < 1.0 else 2

    def update(self):
        self.y += self.speed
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
        self.ship_x = SCREEN_WIDTH // 2 - SHIP_WIDTH // 2
        self.ship_y = SCREEN_HEIGHT - 100
        self.asteroids: list[Asteroid] = []
        self.particles: list[Particle] = []
        self.score = 0
        self.level = 1
        self.frame_count = 0
        self.spawn_timer = 0
        self.speed_bonus = 0.0
        self.spawn_interval = ASTEROID_BASE_SPAWN_INTERVAL
        self.game_over = False
        self.game_over_timer = 0

    # ----- 更新 -----
    def update(self):
        self.frame_count += 1

        # 難易度上昇チェック
        elapsed_sec = self.frame_count / FPS
        new_level = int(elapsed_sec // DIFFICULTY_INTERVAL) + 1
        if new_level > self.level:
            self.level = new_level
            self.speed_bonus += SPEED_INCREMENT
            self.spawn_interval = max(
                MIN_SPAWN_INTERVAL, ASTEROID_BASE_SPAWN_INTERVAL - (self.level - 1) * SPAWN_DECREMENT
            )

        # スコア (生存フレームに基づく)
        self.score = int(elapsed_sec * 10) + (self.level - 1) * 50

        # 隕石スポーン
        self.spawn_timer += 1
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_timer = 0
            self.asteroids.append(Asteroid(self.speed_bonus))

        # 隕石更新
        for a in self.asteroids:
            a.update()
        self.asteroids = [a for a in self.asteroids if not a.is_off_screen()]

        # 衝突判定
        ship_rect = pygame.Rect(
            self.ship_x + 5, self.ship_y + 10, SHIP_WIDTH - 10, SHIP_HEIGHT - 15
        )
        for a in self.asteroids:
            if ship_rect.colliderect(a.get_rect()):
                self.trigger_game_over()
                return

    def trigger_game_over(self):
        self.game_over = True
        self.game_over_timer = 0
        # 爆発パーティクル
        cx = self.ship_x + SHIP_WIDTH // 2
        cy = self.ship_y + SHIP_HEIGHT // 2
        for _ in range(50):
            self.particles.append(Particle(cx, cy))

    def handle_input(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            self.ship_x -= SHIP_SPEED
        if keys[pygame.K_RIGHT]:
            self.ship_x += SHIP_SPEED
        if keys[pygame.K_UP]:
            self.ship_y -= SHIP_SPEED
        if keys[pygame.K_DOWN]:
            self.ship_y += SHIP_SPEED

        # 画面内に制限
        self.ship_x = max(0, min(SCREEN_WIDTH - SHIP_WIDTH, self.ship_x))
        self.ship_y = max(0, min(SCREEN_HEIGHT - SHIP_HEIGHT, self.ship_y))

    # ----- 描画 -----
    def draw(self):
        self.screen.fill(BLACK)

        # 星の背景
        for star in self.stars:
            star.update()
            star.draw(self.screen)

        if not self.game_over:
            # 隕石
            for a in self.asteroids:
                a.draw(self.screen)
            # 宇宙船
            draw_ship(self.screen, self.ship_x, self.ship_y, SHIP_WIDTH, SHIP_HEIGHT)
        else:
            # 隕石は描画し続ける
            for a in self.asteroids:
                a.draw(self.screen)

        # パーティクル
        for p in self.particles:
            p.update()
            p.draw(self.screen)
        self.particles = [p for p in self.particles if not p.is_dead()]

        # HUD
        self.draw_hud()

        # ゲームオーバー画面
        if self.game_over:
            self.draw_game_over()

        pygame.display.flip()

    def draw_hud(self):
        # スコア (左上)
        score_text = self.font_small.render(f"SCORE: {self.score}", True, WHITE)
        self.screen.blit(score_text, (15, 15))

        # レベル (右上)
        level_text = self.font_small.render(f"LEVEL: {self.level}", True, YELLOW)
        self.screen.blit(level_text, (SCREEN_WIDTH - level_text.get_width() - 15, 15))

    def draw_game_over(self):
        self.game_over_timer += 1

        # 半透明オーバーレイ
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        alpha = min(160, self.game_over_timer * 4)
        overlay.fill((0, 0, 0, alpha))
        self.screen.blit(overlay, (0, 0))

        if self.game_over_timer > 30:
            # GAME OVER テキスト
            go_text = self.font_large.render("GAME OVER", True, RED)
            go_rect = go_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 60))
            self.screen.blit(go_text, go_rect)

            # 最終スコア
            sc_text = self.font_medium.render(f"Score: {self.score}", True, WHITE)
            sc_rect = sc_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 10))
            self.screen.blit(sc_text, sc_rect)

            # レベル
            lv_text = self.font_small.render(f"Reached Level {self.level}", True, YELLOW)
            lv_rect = lv_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 55))
            self.screen.blit(lv_text, lv_rect)

            # リスタート案内
            if self.game_over_timer % 60 < 40:  # 点滅
                r_text = self.font_small.render("Press R to Restart", True, GRAY)
                r_rect = r_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 110))
                self.screen.blit(r_text, r_rect)

    # ----- メインループ -----
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if event.key == pygame.K_r and self.game_over:
                        self.reset()

            if not self.game_over:
                self.handle_input()
                self.update()

            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


# ---------------------------------------------------------------------------
# エントリーポイント
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    game = Game()
    game.run()
