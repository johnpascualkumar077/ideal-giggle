"""asteroid_game のゲームロジックに対するユニットテスト。"""

import math

import pytest

from asteroid_game import (
    ASTEROID_BASE_SPAWN_INTERVAL,
    DIFFICULTY_INTERVAL,
    MIN_SPAWN_INTERVAL,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHIP_HEIGHT,
    SHIP_WIDTH,
    SPEED_INCREMENT,
    Asteroid,
    Game,
    Particle,
    Star,
    circles_collide,
    make_asteroid_shape,
)


# -----------------------------------------------------------------------
# circles_collide
# -----------------------------------------------------------------------
class TestCirclesCollide:
    def test_overlapping(self):
        assert circles_collide(0, 0, 10, 5, 0, 10) is True

    def test_touching(self):
        # 正確にくっついている場合は衝突しない (< を使用)
        assert circles_collide(0, 0, 5, 10, 0, 5) is False

    def test_far_apart(self):
        assert circles_collide(0, 0, 5, 100, 100, 5) is False

    def test_same_center(self):
        assert circles_collide(5, 5, 1, 5, 5, 1) is True


# -----------------------------------------------------------------------
# make_asteroid_shape
# -----------------------------------------------------------------------
class TestMakeAsteroidShape:
    def test_returns_points(self):
        shape = make_asteroid_shape(40)
        assert isinstance(shape, list)
        assert len(shape) >= 7
        for pt in shape:
            assert len(pt) == 2

    def test_points_within_radius(self):
        size = 40
        shape = make_asteroid_shape(size)
        for px, py in shape:
            assert math.sqrt(px**2 + py**2) <= size / 2 + 1  # 小さな余裕


# -----------------------------------------------------------------------
# Asteroid
# -----------------------------------------------------------------------
class TestAsteroid:
    def test_initial_position(self):
        a = Asteroid(0)
        assert a.y == -a.size
        assert a.size <= a.x <= SCREEN_WIDTH - a.size

    def test_moves_downward(self):
        a = Asteroid(0)
        old_y = a.y
        a.update(1.0)
        assert a.y > old_y

    def test_off_screen_detection(self):
        a = Asteroid(0)
        a.y = SCREEN_HEIGHT + a.size + 1
        assert a.is_off_screen() is True

    def test_not_off_screen(self):
        a = Asteroid(0)
        a.y = 0
        assert a.is_off_screen() is False

    def test_collision_with_nearby_circle(self):
        a = Asteroid(0)
        a.x = 100
        a.y = 100
        # 中心に巨大な半径をぶつける → 衝突する
        assert a.collides_with(100, 100, 1000) is True

    def test_no_collision_when_far(self):
        a = Asteroid(0)
        a.x = 100
        a.y = 100
        assert a.collides_with(9999, 9999, 1) is False

    def test_speed_increases_with_multiplier(self):
        # ランダム要素があるので 100 回サンプリングして平均で比較
        speeds_slow = [Asteroid(0).speed for _ in range(100)]
        speeds_fast = [Asteroid(500).speed for _ in range(100)]
        assert sum(speeds_fast) / 100 > sum(speeds_slow) / 100


# -----------------------------------------------------------------------
# Particle
# -----------------------------------------------------------------------
class TestParticle:
    def test_ages(self):
        p = Particle(0, 0)
        p.update(0.1)
        assert p.age == pytest.approx(0.1)

    def test_dies_after_lifetime(self):
        p = Particle(0, 0)
        p.update(p.lifetime + 0.01)
        assert p.is_dead() is True

    def test_not_dead_initially(self):
        p = Particle(0, 0)
        assert p.is_dead() is False


# -----------------------------------------------------------------------
# Star
# -----------------------------------------------------------------------
class TestStar:
    def test_wraps_around(self):
        s = Star()
        s.y = SCREEN_HEIGHT + 1
        s.update(0.01)
        assert s.y <= SCREEN_HEIGHT


# -----------------------------------------------------------------------
# Game (モック使用)
# -----------------------------------------------------------------------
class TestGame:
    def test_init_and_reset(self, mock_pygame):
        g = Game()
        assert g.game_over is False
        assert g.score == 0
        assert g.level == 1
        assert len(g.asteroids) == 0

    def test_difficulty_increases_step_by_step(self, mock_pygame):
        """レベルが1ずつ上がると speed_bonus が正しく蓄積される。"""
        g = Game()
        # レベル 1 → 2
        g.elapsed_time = DIFFICULTY_INTERVAL - 0.01
        g.update(0.02)
        assert g.level == 2
        assert g.speed_bonus == pytest.approx(SPEED_INCREMENT)
        # レベル 2 → 3
        g.elapsed_time = DIFFICULTY_INTERVAL * 2 - 0.01
        g.update(0.02)
        assert g.level == 3
        assert g.speed_bonus == pytest.approx(SPEED_INCREMENT * 2)
        assert g.spawn_interval < ASTEROID_BASE_SPAWN_INTERVAL

    def test_spawn_interval_has_minimum(self, mock_pygame):
        g = Game()
        g.elapsed_time = DIFFICULTY_INTERVAL * 100
        g.update(0.01)
        assert g.spawn_interval >= MIN_SPAWN_INTERVAL

    def test_score_based_on_time(self, mock_pygame):
        g = Game()
        g.elapsed_time = 10.0
        g.update(0.01)
        assert g.score > 0

    def test_game_over_creates_particles(self, mock_pygame):
        g = Game()
        g.trigger_game_over()
        assert g.game_over is True
        assert len(g.particles) == 50

    def test_reset_clears_state(self, mock_pygame):
        g = Game()
        g.trigger_game_over()
        g.asteroids.append(Asteroid(0))
        g.reset()
        assert g.game_over is False
        assert len(g.asteroids) == 0
        assert len(g.particles) == 0
        assert g.score == 0

    def test_ship_stays_in_bounds(self, mock_pygame):
        g = Game()
        # 左端を超えようとする
        g.ship_x = -100.0
        g.handle_input(0.0)
        assert g.ship_x >= 0.0

    def test_collision_triggers_game_over(self, mock_pygame):
        g = Game()
        # 隕石を宇宙船の真上に配置
        a = Asteroid(0)
        a.x = g.ship_x + SHIP_WIDTH / 2
        a.y = g.ship_y + SHIP_HEIGHT * 0.45
        a.collision_radius = 999  # 絶対当たるサイズ
        g.asteroids.append(a)
        g.update(0.01)
        assert g.game_over is True
