"""
CARTOMANCER  v5
===============
Controls:
  WASD / Arrows       — Move
  Left Click          — Attack (sword swing OR auto-aim bow shot)
  Right Click         — Cast selected elemental ability (auto-aims visible enemies)
  1 / 2 / 3           — Select + instantly fire elemental ability
  Q                   — Toggle weapon (Sword / Bow)
  4 / 5 / 6 / 7 / 8 / 9  — Cast unlocked special abilities
  B                   — Shop  (TAB inside shop to switch pages)
  T/Y/U/I/O/P         — Buy special abilities (on shop page 2)
  E                   — Reveal map around you
  R                   — Restart (on game over screen)
  ESC                 — Quit

Install:  pip install arcade
"""

import arcade
import math
import random

# ── Screen ───────────────────────────────────────────────────────────────────
SW, SH = 1280, 800
TITLE   = "Cartomancer"

# ── Map ──────────────────────────────────────────────────────────────────────
TILE      = 64
COLS      = 40        # BIG MAP
ROWS      = 30
MAP_PX_W  = COLS * TILE
MAP_PX_H  = ROWS * TILE

# ── Gameplay ──────────────────────────────────────────────────────────────────
PLAYER_SPEED    = 230
PROJ_SPEED      = 460
MAX_ARROWS      = 8        # rapid fire
BASE_SPAWN_INT  = 2.0      # seconds between spawns (reduced from 4)
BASE_ENEMY_CAP  = 12       # starting cap

# ── Tile types ────────────────────────────────────────────────────────────────
T_GRASS, T_LAVA, T_ICE, T_STORM = 1, 2, 3, 4
TILE_COLORS = {
    T_GRASS: (55, 110, 55),
    T_LAVA:  (170, 55, 15),
    T_ICE:   (150, 200, 225),
    T_STORM: (75, 75, 115),
}
AFFINITY = {T_LAVA: "ice", T_ICE: "fire", T_STORM: "lightning", T_GRASS: None}

# ── Elemental abilities ───────────────────────────────────────────────────────
ELEM_AB = {
    "fire": {
        "label": "Fireball",     "color": (255, 80, 20),
        "radius": 13, "damage": 55, "cooldown": 2.0,
        "speed": PROJ_SPEED, "lifetime": 2.2, "piercing": False,
        "key": "1",
    },
    "ice": {
        "label": "Ice Spikes",   "color": (120, 210, 255),
        "radius": 8,  "damage": 40, "cooldown": 1.2,
        "speed": PROJ_SPEED * 1.25, "lifetime": 1.5, "piercing": True,
        "key": "2",
    },
    "lightning": {
        "label": "Lightning",    "color": (255, 240, 60),
        "radius": 11, "damage": 75, "cooldown": 3.5,
        "speed": PROJ_SPEED * 1.8, "lifetime": 0.6, "piercing": False,
        "key": "3",
    },
}
ELEM_KEYS = ["fire", "ice", "lightning"]

# ── Boss moves ────────────────────────────────────────────────────────────────
BOSS_MOVES = {
    "slam":   {"label": "Ground Slam", "color": (200, 50, 50),   "radius": 20, "damage": 30, "speed": PROJ_SPEED * 0.55, "lifetime": 3.0},
    "volley": {"label": "Volley",      "color": (220, 130, 30),  "radius": 12, "damage": 18, "speed": PROJ_SPEED * 0.9,  "lifetime": 2.2},
    "beam":   {"label": "Dark Beam",   "color": (180, 0, 255),   "radius": 16, "damage": 38, "speed": PROJ_SPEED * 1.2,  "lifetime": 1.8},
    "nova":   {"label": "Death Nova",  "color": (255, 20, 100),  "radius": 14, "damage": 45, "speed": PROJ_SPEED * 0.7,  "lifetime": 2.5},
}

# ── Sword tiers ───────────────────────────────────────────────────────────────
SWORDS = [
    {"name": "Rusty Sword",      "damage": 18,  "range": 65,  "price": 0  },
    {"name": "Iron Sword",       "damage": 32,  "range": 75,  "price": 80 },
    {"name": "Silver Sword",     "damage": 50,  "range": 85,  "price": 200},
    {"name": "Enchanted Blade",  "damage": 75,  "range": 95,  "price": 450},
    {"name": "Dragon Fang",      "damage": 110, "range": 108, "price": 900},
]

# ── Bow tiers ─────────────────────────────────────────────────────────────────
BOWS = [
    {"name": "Wooden Bow",   "damage": 20,  "cooldown": 0.50, "price": 0  },
    {"name": "Hunter's Bow", "damage": 36,  "cooldown": 0.38, "price": 100},
    {"name": "Elven Bow",    "damage": 55,  "cooldown": 0.28, "price": 260},
    {"name": "Shadow Bow",   "damage": 80,  "cooldown": 0.20, "price": 550},
    {"name": "Arcane Bow",   "damage": 115, "cooldown": 0.14, "price":1000},
]

# ── Special abilities (bought in shop, permanent unlock) ─────────────────────
SPECIALS = {
    "clone": {
        "label": "Shadow Clone",
        "desc":  "Spawns a clone that fights for you (low HP)",
        "color": (140, 80, 220),
        "price": 150,
        "cooldown": 12.0,
        "key": "4",
        "buy_key": "T",
    },
    "vortex": {
        "label": "Vortex",
        "desc":  "Pulls all enemies inward and deals damage",
        "color": (60, 200, 200),
        "price": 200,
        "cooldown": 14.0,
        "key": "5",
        "buy_key": "Y",
    },
    "meteor": {
        "label": "Meteor Strike",
        "desc":  "Calls down 5 meteors on random enemies",
        "color": (255, 120, 0),
        "price": 250,
        "cooldown": 16.0,
        "key": "6",
        "buy_key": "U",
    },
    "blizzard": {
        "label": "Blizzard",
        "desc":  "Freezes and slows all enemies for 3 seconds",
        "color": (180, 230, 255),
        "price": 220,
        "cooldown": 18.0,
        "key": "7",
        "buy_key": "I",
    },
    "bloodlust": {
        "label": "Bloodlust",
        "desc":  "Every kill heals 15 HP for 8 seconds",
        "color": (220, 30, 60),
        "price": 180,
        "cooldown": 20.0,
        "key": "8",
        "buy_key": "O",
    },
    "timewarp": {
        "label": "Time Warp",
        "desc":  "Slows all enemies to 20% speed for 5 seconds",
        "color": (200, 200, 60),
        "price": 300,
        "cooldown": 22.0,
        "key": "9",
        "buy_key": "P",
    },
}
SPECIAL_KEYS = ["clone", "vortex", "meteor", "blizzard", "bloodlust", "timewarp"]


# ─────────────────────────────────────────────────────────────────────────────
#  Utility
# ─────────────────────────────────────────────────────────────────────────────
def norm(dx, dy):
    d = math.hypot(dx, dy) or 1
    return dx / d, dy / d

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ─────────────────────────────────────────────────────────────────────────────
#  Camera  (scrolls the big map)
# ─────────────────────────────────────────────────────────────────────────────
class Camera:
    def __init__(self):
        self.x = 0.0   # top-left of viewport in world coords
        self.y = 0.0

    def update(self, px, py):
        self.x = clamp(px - SW // 2, 0, MAP_PX_W - SW)
        self.y = clamp(py - SH // 2, 0, MAP_PX_H - SH)

    def world_to_screen(self, wx, wy):
        return wx - self.x, wy - self.y

    def screen_to_world(self, sx, sy):
        return sx + self.x, sy + self.y


# ─────────────────────────────────────────────────────────────────────────────
#  Treasure chest
# ─────────────────────────────────────────────────────────────────────────────
class Treasure:
    def __init__(self, wx, wy):
        self.wx = wx;  self.wy = wy
        self.coins = random.randint(20, 60)
        self.opened = False
        self.SIZE = 24

    def draw(self, cam: Camera, game_map):
        if self.opened: return
        sx, sy = cam.world_to_screen(self.wx, self.wy)
        if not (-40 < sx < SW + 40 and -40 < sy < SH + 40): return
        # Only show in explored tiles
        tc, tr = int(self.wx // TILE), int(self.wy // TILE)
        if not (0 <= tr < ROWS and 0 <= tc < COLS and game_map.explored[tr][tc]):
            return
        arcade.draw_lrbt_rectangle_filled(
            sx - self.SIZE, sx + self.SIZE,
            sy - self.SIZE // 2, sy + self.SIZE // 2, (140, 90, 20))
        arcade.draw_lrbt_rectangle_outline(
            sx - self.SIZE, sx + self.SIZE,
            sy - self.SIZE // 2, sy + self.SIZE // 2,
            (220, 180, 60), border_width=2)
        arcade.draw_lrbt_rectangle_filled(
            sx - self.SIZE, sx + self.SIZE,
            sy, sy + 6, (180, 140, 40))
        arcade.draw_circle_filled(sx, sy + 2, 5, (255, 210, 0))

    def check_pickup(self, px, py):
        return (not self.opened and
                math.hypot(px - self.wx, py - self.wy) < 40)


# ─────────────────────────────────────────────────────────────────────────────
#  Projectile
# ─────────────────────────────────────────────────────────────────────────────
class Projectile(arcade.SpriteCircle):
    def __init__(self, wx, wy, dx, dy, key, source="player"):
        a = ELEM_AB[key] if source == "player" else BOSS_MOVES[key]
        super().__init__(a["radius"], a["color"])
        self.center_x = wx;  self.center_y = wy
        self.vel_x = dx;     self.vel_y = dy
        self.ability  = key
        self.damage   = a["damage"]
        self.lifetime = a["lifetime"]
        self.piercing = a.get("piercing", False)
        self.source   = source

    def tick(self, dt):
        self.center_x += self.vel_x * dt
        self.center_y += self.vel_y * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.remove_from_sprite_lists()


# ─────────────────────────────────────────────────────────────────────────────
#  Arrow
# ─────────────────────────────────────────────────────────────────────────────
class Arrow(arcade.SpriteCircle):
    def __init__(self, wx, wy, dx, dy, damage):
        super().__init__(5, (210, 180, 100))
        self.center_x = wx;  self.center_y = wy
        self.vel_x = dx;     self.vel_y = dy
        self.damage = damage
        self.lifetime = 2.0

    def tick(self, dt):
        self.center_x += self.vel_x * dt
        self.center_y += self.vel_y * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.remove_from_sprite_lists()


# ─────────────────────────────────────────────────────────────────────────────
#  Meteor (delayed impact)
# ─────────────────────────────────────────────────────────────────────────────
class Meteor:
    def __init__(self, wx, wy):
        self.wx = wx;  self.wy = wy
        self.delay = random.uniform(0.3, 1.2)
        self.age = 0
        self.exploded = False
        self.damage = 80

    def update(self, dt): self.age += dt

    @property
    def ready(self): return self.age >= self.delay

    def draw(self, cam: Camera):
        if self.exploded: return
        sx, sy = cam.world_to_screen(self.wx, self.wy)
        if not (-60 < sx < SW + 60 and -60 < sy < SH + 60): return
        # Warning circle
        alpha = max(40, int(200 * (self.age / self.delay)))
        arcade.draw_circle_outline(sx, sy, 30, (255, 80, 0, alpha), border_width=3)
        if self.ready:
            arcade.draw_circle_filled(sx, sy, 22, (255, 120, 20))


# ─────────────────────────────────────────────────────────────────────────────
#  Sword swing visual
# ─────────────────────────────────────────────────────────────────────────────
class SwordSwing:
    def __init__(self, wx, wy, angle_deg, reach):
        self.wx = wx;  self.wy = wy
        self.angle = angle_deg;  self.reach = reach
        self.lifetime = 0.14;    self.age = 0

    def update(self, dt): self.age += dt

    @property
    def alive(self): return self.age < self.lifetime

    def draw(self, cam: Camera):
        alpha = max(0, int(220 * (1 - self.age / self.lifetime)))
        sx, sy = cam.world_to_screen(self.wx, self.wy)
        for off in range(-40, 41, 8):
            rad = math.radians(self.angle + off)
            arcade.draw_line(
                sx, sy,
                sx + math.cos(rad) * self.reach,
                sy + math.sin(rad) * self.reach,
                (220, 220, 140, alpha), 3)


# ─────────────────────────────────────────────────────────────────────────────
#  Particle
# ─────────────────────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, wx, wy, color):
        self.wx = wx + random.uniform(-8, 8)
        self.wy = wy + random.uniform(-8, 8)
        self.dx = random.uniform(-110, 110)
        self.dy = random.uniform(-110, 110)
        self.color    = color[:3]
        self.lifetime = random.uniform(0.25, 0.55)
        self.age = 0

    def update(self, dt):
        self.wx += self.dx * dt;  self.wy += self.dy * dt;  self.age += dt

    @property
    def alive(self): return self.age < self.lifetime

    def draw(self, cam: Camera):
        alpha = max(0, min(255, int(255 * (1 - self.age / self.lifetime))))
        r, g, b = self.color
        sx, sy = cam.world_to_screen(self.wx, self.wy)
        arcade.draw_circle_filled(sx, sy, 4, (r, g, b, alpha))


# ─────────────────────────────────────────────────────────────────────────────
#  Enemy
# ─────────────────────────────────────────────────────────────────────────────
class Enemy(arcade.SpriteCircle):
    def __init__(self, wx, wy, tile_type, stage):
        base  = TILE_COLORS.get(tile_type, (140, 40, 40))
        color = tuple(max(0, c - 55) for c in base)
        super().__init__(18, color)
        self.center_x  = wx;  self.center_y = wy
        self.tile_type = tile_type
        scale          = 1 + (stage - 1) * 0.18
        self.max_hp    = int(50 * scale)
        self.hp        = self.max_hp
        self.base_speed = random.uniform(55, 100) * min(scale, 3.0)
        self.speed      = self.base_speed
        self.coin_drop  = random.randint(4, 12) + stage
        self.contact_dmg = 12 + stage * 2
        self.frozen_timer = 0.0
        self.slow_timer   = 0.0

    def move_toward(self, px, py, dt):
        spd = self.speed * (0.2 if self.slow_timer > 0 else
                            (0.0 if self.frozen_timer > 0 else 1.0))
        dx, dy = px - self.center_x, py - self.center_y
        dist   = math.hypot(dx, dy)
        if dist > 5:
            self.center_x += (dx / dist) * spd * dt
            self.center_y += (dy / dist) * spd * dt

    def tick_status(self, dt):
        self.frozen_timer = max(0, self.frozen_timer - dt)
        self.slow_timer   = max(0, self.slow_timer - dt)

    def draw_hp_bar(self, cam: Camera, game_map):
        # Only draw in explored tiles
        ec, er = int(self.center_x // TILE), int(self.center_y // TILE)
        if not (0 <= er < ROWS and 0 <= ec < COLS and game_map.explored[er][ec]):
            return
        bw, bh = 36, 5
        sx, sy = cam.world_to_screen(self.center_x, self.center_y)
        x, y   = sx - bw / 2, sy + 24
        arcade.draw_lrbt_rectangle_filled(x, x + bw, y, y + bh, (100, 0, 0))
        f = bw * max(0, self.hp / self.max_hp)
        if f > 0:
            col = (100, 160, 255) if self.frozen_timer > 0 else (60, 210, 60)
            arcade.draw_lrbt_rectangle_filled(x, x + f, y, y + bh, col)


# ─────────────────────────────────────────────────────────────────────────────
#  Clone (player ally)
# ─────────────────────────────────────────────────────────────────────────────
class Clone(arcade.SpriteCircle):
    def __init__(self, wx, wy):
        super().__init__(14, (140, 80, 220))
        self.center_x = wx;  self.center_y = wy
        self.max_hp = 40;    self.hp = 40
        self.atk_cd = 0.0
        self.lifetime = 15.0
        self.age = 0

    @property
    def alive(self): return self.hp > 0 and self.age < self.lifetime

    def update(self, enemies, boss, dt):
        self.age += dt
        self.atk_cd = max(0, self.atk_cd - dt)
        # Move toward nearest enemy
        target = self._nearest(enemies, boss)
        if target:
            dx, dy = target.center_x - self.center_x, target.center_y - self.center_y
            dist   = math.hypot(dx, dy)
            spd    = 160
            if dist > 8:
                self.center_x += (dx / dist) * spd * dt
                self.center_y += (dy / dist) * spd * dt
        return target

    def _nearest(self, enemies, boss):
        best, bd = None, 9999
        candidates = ([boss] if boss else []) + list(enemies)
        for e in candidates:
            if e is None: continue
            d = math.hypot(e.center_x - self.center_x, e.center_y - self.center_y)
            if d < bd: best, bd = e, d
        return best

    def try_attack(self, target):
        if self.atk_cd > 0 or target is None: return None
        dist = math.hypot(target.center_x - self.center_x,
                          target.center_y - self.center_y)
        if dist < 55:
            self.atk_cd = 0.6
            return 12  # damage
        return None

    def draw(self, cam: Camera):
        sx, sy = cam.world_to_screen(self.center_x, self.center_y)
        arcade.draw_circle_filled(sx, sy, 14, (140, 80, 220))
        arcade.draw_circle_outline(sx, sy, 16, (200, 160, 255), border_width=2)
        # HP bar
        bw = 28
        bx, by = sx - bw // 2, sy + 18
        arcade.draw_lrbt_rectangle_filled(bx, bx + bw, by, by + 4, (80, 0, 80))
        f = bw * max(0, self.hp / self.max_hp)
        if f > 0:
            arcade.draw_lrbt_rectangle_filled(bx, bx + f, by, by + 4, (200, 120, 255))
        # Lifetime bar
        arcade.draw_lrbt_rectangle_filled(bx, bx + bw, by + 6, by + 8, (40, 40, 40))
        lf = bw * max(0, 1 - self.age / self.lifetime)
        arcade.draw_lrbt_rectangle_filled(bx, bx + lf, by + 6, by + 8, (140, 80, 220))


# ─────────────────────────────────────────────────────────────────────────────
#  Boss
# ─────────────────────────────────────────────────────────────────────────────
class Boss(arcade.SpriteCircle):
    PHASE_NAMES  = ["Awakened", "Enraged", "Desperate"]
    PHASE_COLORS = [(180, 30, 30), (220, 90, 10), (140, 0, 200)]

    def __init__(self, stage):
        super().__init__(44, (180, 30, 30))
        self.center_x = MAP_PX_W // 2
        self.center_y = MAP_PX_H - 200
        tier          = max(1, stage // 5)
        scale         = 1 + (tier - 1) * 0.6
        self.max_hp   = int(6000 * scale)      # Very high HP
        self.hp       = self.max_hp
        self.speed    = 75 + stage * 5
        self.base_contact_dmg = 30 + stage * 4  # MUCH more damage
        self.stage    = stage
        self.phase    = 0
        self.atk_timer  = 0.0
        self.atk_cd     = max(0.4, 1.8 - stage * 0.05)
        self.move_timer = 0.0
        self.target_wx  = MAP_PX_W // 2
        self.target_wy  = MAP_PX_H // 2
        self.coin_drop  = 80 + stage * 12
        self.name       = f"Stage {stage} Boss"
        self._upd_phase()

    def _upd_phase(self):
        ratio = self.hp / self.max_hp
        new   = 0 if ratio > 0.6 else (1 if ratio > 0.25 else 2)
        if new != self.phase:
            self.phase   = new
            self.atk_cd  = max(0.3, self.atk_cd * 0.7)

    @property
    def contact_dmg(self):
        return self.base_contact_dmg * (1 + self.phase * 0.5)

    def update_ai(self, px, py, dt):
        self._upd_phase()
        self.move_timer -= dt
        if self.move_timer <= 0:
            self.move_timer = random.uniform(0.8, 2.0)
            sp = 180 - self.phase * 50
            self.target_wx = clamp(px + random.uniform(-sp, sp), 60, MAP_PX_W - 60)
            self.target_wy = clamp(py + random.uniform(-sp, sp), 60, MAP_PX_H - 60)
        dx, dy = self.target_wx - self.center_x, self.target_wy - self.center_y
        dist   = math.hypot(dx, dy)
        spd    = self.speed * (1 + self.phase * 0.35)
        if dist > 10:
            self.center_x += (dx / dist) * spd * dt
            self.center_y += (dy / dist) * spd * dt

    def choose_attack(self):
        if self.phase == 0: return [("slam", 0, 0)]
        if self.phase == 1: return [("volley", 0, 0)] * 3
        return [("beam", 0, 0)] * 4 + [("nova", 0, 0)]

    def draw(self, cam: Camera):
        sx, sy = cam.world_to_screen(self.center_x, self.center_y)
        col = self.PHASE_COLORS[self.phase]
        arcade.draw_circle_filled(sx, sy, 44, col)
        arcade.draw_circle_outline(sx, sy, 48, (255, 255, 255, 130), border_width=3)
        arcade.draw_text("BOSS", sx, sy + 52, (255, 80, 80), 13,
                         anchor_x="center", bold=True)
        arcade.draw_text(self.PHASE_NAMES[self.phase], sx, sy + 66,
                         (255, 200, 200), 11, anchor_x="center")

    def draw_hp_bar(self):
        bw, bh = 400, 22
        x = (SW - bw) // 2
        y = SH - 44
        arcade.draw_lrbt_rectangle_filled(x, x + bw, y, y + bh, (80, 0, 0))
        f   = bw * max(0, self.hp / self.max_hp)
        col = self.PHASE_COLORS[self.phase]
        if f > 0:
            arcade.draw_lrbt_rectangle_filled(x, x + f, y, y + bh, col)
        arcade.draw_lrbt_rectangle_outline(x, x + bw, y, y + bh,
                                           (220, 220, 220), border_width=2)
        lbl = f"{self.name}  [{self.PHASE_NAMES[self.phase]}]  {self.hp}/{self.max_hp}"
        arcade.draw_text(lbl, SW // 2, y + 4, (255, 255, 255), 13,
                         anchor_x="center")


# ─────────────────────────────────────────────────────────────────────────────
#  Player
# ─────────────────────────────────────────────────────────────────────────────
class Player(arcade.SpriteCircle):
    def __init__(self):
        super().__init__(20, (80, 130, 220))
        self.center_x = MAP_PX_W // 2
        self.center_y = MAP_PX_H // 2
        self.max_hp   = 120;  self.hp = 120
        self.xp = 0;  self.level = 1;  self.xp_next = 100
        self.coins = 0
        self.sword_tier = 0;  self.bow_tier = 0
        self.weapon     = "sword"
        self.elem_idx   = 0
        self.elem_cds   = {k: 0.0 for k in ELEM_KEYS}
        self.sword_cd   = 0.0
        self.bow_cd     = 0.0
        self.spec_cds   = {k: 0.0 for k in SPECIAL_KEYS}
        self.spec_unlocked = set()
        self.bloodlust_timer = 0.0
        self.moving_up = self.moving_down = False
        self.moving_left = self.moving_right = False

    @property
    def sword(self):       return SWORDS[self.sword_tier]
    @property
    def bow(self):         return BOWS[self.bow_tier]
    @property
    def cur_elem(self):    return ELEM_KEYS[self.elem_idx]

    def gain_xp(self, amount):
        self.xp += amount
        if self.xp >= self.xp_next:
            self.xp    -= self.xp_next
            self.level += 1
            self.xp_next = int(self.xp_next * 1.5)
            self.max_hp += 20
            self.hp = min(self.hp + 20, self.max_hp)
            return True
        return False

    def update_movement(self, dt):
        cx = cy = 0
        if self.moving_right: cx =  PLAYER_SPEED
        if self.moving_left:  cx = -PLAYER_SPEED
        if self.moving_up:    cy =  PLAYER_SPEED
        if self.moving_down:  cy = -PLAYER_SPEED
        if cx and cy: cx *= 0.707; cy *= 0.707
        self.center_x = clamp(self.center_x + cx * dt, 20, MAP_PX_W - 20)
        self.center_y = clamp(self.center_y + cy * dt, 20, MAP_PX_H - 20)
        self.sword_cd = max(0, self.sword_cd - dt)
        self.bow_cd   = max(0, self.bow_cd   - dt)
        for k in ELEM_KEYS:
            self.elem_cds[k] = max(0, self.elem_cds[k] - dt)
        for k in SPECIAL_KEYS:
            self.spec_cds[k] = max(0, self.spec_cds[k] - dt)
        self.bloodlust_timer = max(0, self.bloodlust_timer - dt)


# ─────────────────────────────────────────────────────────────────────────────
#  Map
# ─────────────────────────────────────────────────────────────────────────────
class GameMap:
    def __init__(self):
        self.tiles    = [[T_GRASS] * COLS for _ in range(ROWS)]
        self.explored = [[False]   * COLS for _ in range(ROWS)]
        self._gen()

    def _gen(self):
        for r in range(ROWS):
            for c in range(COLS):
                if random.random() < 0.14:
                    self.tiles[r][c] = random.choice([T_LAVA, T_ICE, T_STORM])
        # clear starting zone
        sc, sr = COLS // 2, ROWS // 2
        for r in range(sr - 3, sr + 3):
            for c in range(sc - 3, sc + 3):
                self.tiles[r][c]    = T_GRASS
                self.explored[r][c] = True

    def reveal(self, wx, wy, radius=3):
        col, row = int(wx // TILE), int(wy // TILE)
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                r, c = row + dr, col + dc
                if 0 <= r < ROWS and 0 <= c < COLS:
                    self.explored[r][c] = True

    def tile_at(self, wx, wy):
        c, r = int(wx // TILE), int(wy // TILE)
        return self.tiles[r][c] if 0 <= r < ROWS and 0 <= c < COLS else T_GRASS

    def draw(self, cam: Camera):
        # Only draw visible tiles
        c0 = max(0, int(cam.x // TILE))
        c1 = min(COLS, c0 + SW // TILE + 2)
        r0 = max(0, int(cam.y // TILE))
        r1 = min(ROWS, r0 + SH // TILE + 2)
        for r in range(r0, r1):
            for c in range(c0, c1):
                wx = c * TILE;  wy = r * TILE
                sx, sy = cam.world_to_screen(wx, wy)
                if not self.explored[r][c]:
                    arcade.draw_lrbt_rectangle_filled(sx, sx + TILE, sy, sy + TILE, (10, 10, 20))
                else:
                    arcade.draw_lrbt_rectangle_filled(sx, sx + TILE, sy, sy + TILE,
                                                      TILE_COLORS[self.tiles[r][c]])
                    arcade.draw_lrbt_rectangle_outline(sx, sx + TILE, sy, sy + TILE,
                                                       (0, 0, 0, 30), border_width=1)


# ─────────────────────────────────────────────────────────────────────────────
#  Shop (2 pages)
# ─────────────────────────────────────────────────────────────────────────────
class Shop:
    W, H = 620, 520
    X, Y = (SW - 620) // 2, (SH - 520) // 2
    PAGE_WEAPONS  = 0
    PAGE_SPECIALS = 1

    def __init__(self):
        self.page = 0

    def draw(self, player: Player):
        arcade.draw_lrbt_rectangle_filled(self.X, self.X + self.W,
                                          self.Y, self.Y + self.H, (15, 15, 30))
        arcade.draw_lrbt_rectangle_outline(self.X, self.X + self.W,
                                           self.Y, self.Y + self.H,
                                           (180, 160, 60), border_width=3)

        # Page tabs
        for i, lbl in enumerate(["WEAPONS", "SPECIAL ABILITIES"]):
            tx = self.X + 14 + i * 200
            ty = self.Y + self.H - 34
            bg = (50, 50, 80) if i == self.page else (25, 25, 40)
            arcade.draw_lrbt_rectangle_filled(tx, tx + 180, ty - 4, ty + 20, bg)
            arcade.draw_lrbt_rectangle_outline(tx, tx + 180, ty - 4, ty + 20,
                                               (160, 140, 50), border_width=1)
            arcade.draw_text(lbl, tx + 90, ty + 2, (220, 200, 120), 12,
                             anchor_x="center", bold=(i == self.page))

        arcade.draw_text(f"Coins: {player.coins}   [TAB] switch page",
                         self.X + self.W - 14, self.Y + self.H - 20,
                         (255, 215, 0), 13, anchor_x="right")

        if self.page == self.PAGE_WEAPONS:
            self._draw_weapons(player)
        else:
            self._draw_specials(player)

        arcade.draw_text("ESC / B: close",
                         self.X + self.W // 2, self.Y + 12,
                         (100, 100, 100), 11, anchor_x="center")

    def _draw_weapons(self, player):
        # Left: swords   Right: bows
        arcade.draw_text("SWORDS", self.X + self.W // 4, self.Y + self.H - 64,
                         (200, 200, 200), 13, anchor_x="center", bold=True)
        arcade.draw_text("BOWS",   self.X + self.W // 4 * 3, self.Y + self.H - 64,
                         (200, 200, 200), 13, anchor_x="center", bold=True)
        for i, sw in enumerate(SWORDS):
            self._item(self.X + 14, self.Y + self.H - 90 - i * 44,
                       self.W // 2 - 28, f"[S{i+1}] {sw['name']}",
                       f"DMG {sw['damage']}  RNG {sw['range']}",
                       sw["price"], player.sword_tier, i, player.coins)
        for i, bw in enumerate(BOWS):
            self._item(self.X + self.W // 2 + 14, self.Y + self.H - 90 - i * 44,
                       self.W // 2 - 28, f"[B{i+1}] {bw['name']}",
                       f"DMG {bw['damage']}  CD {bw['cooldown']}s",
                       bw["price"], player.bow_tier, i, player.coins)

    def _draw_specials(self, player):
        arcade.draw_text("Buy once — unlocked permanently",
                         self.X + self.W // 2, self.Y + self.H - 64,
                         (180, 180, 180), 12, anchor_x="center")
        for i, key in enumerate(SPECIAL_KEYS):
            sp  = SPECIALS[key]
            row = i // 2
            col = i % 2
            rx  = self.X + 14 + col * (self.W // 2)
            ry  = self.Y + self.H - 96 - row * 90
            rw  = self.W // 2 - 28

            owned    = key in player.spec_unlocked
            affordable = player.coins >= sp["price"] and not owned
            bg     = (20, 50, 20) if owned else ((35, 35, 15) if affordable else (18, 18, 30))
            border = sp["color"] if owned else ((180, 160, 50) if affordable else (55, 55, 70))

            arcade.draw_lrbt_rectangle_filled(rx, rx + rw, ry - 60, ry + 16, bg)
            arcade.draw_lrbt_rectangle_outline(rx, rx + rw, ry - 60, ry + 16,
                                               border, border_width=2)
            status = f"[{sp['key']}] to use" if owned else f"{sp['price']} coins"
            arcade.draw_text(f"[{sp['key']}] {sp['label']}", rx + 10, ry,
                             sp["color"], 13, bold=True)
            arcade.draw_text(sp["desc"], rx + 10, ry - 18, (170, 170, 170), 11)
            arcade.draw_text(f"CD {sp['cooldown']}s   {status}",
                             rx + 10, ry - 36, (140, 140, 140), 11)
            buy_label = f"[{sp['buy_key']}] to buy" if not owned else "UNLOCKED"
            arcade.draw_text(buy_label, rx + 10, ry - 54,
                             (200, 180, 60) if not owned else (80, 200, 80), 10)

    def _item(self, x, y, w, name, stats, price, owned_tier, slot, coins):
        owned   = slot == owned_tier
        buyable = not owned and slot == owned_tier + 1 and coins >= price
        bg     = (28, 60, 28) if owned else ((38, 38, 15) if buyable else (20, 20, 32))
        border = (60, 180, 60) if owned else ((190, 170, 50) if buyable else (55, 55, 75))
        arcade.draw_lrbt_rectangle_filled(x, x + w, y - 16, y + 22, bg)
        arcade.draw_lrbt_rectangle_outline(x, x + w, y - 16, y + 22, border, border_width=1)
        tag = "EQUIPPED" if owned else (f"{price}c" if slot > owned_tier else "owned")
        arcade.draw_text(f"{name}  {tag}", x + 8, y + 4, (210, 210, 210), 12)
        arcade.draw_text(stats, x + 8, y - 10, (150, 150, 150), 11)

    def try_buy_sword(self, slot, player):
        return self._buy(slot, SWORDS, player, "sword_tier", "sword")

    def try_buy_bow(self, slot, player):
        return self._buy(slot, BOWS,   player, "bow_tier",   "bow")

    def try_buy_special(self, slot, player):
        if slot >= len(SPECIAL_KEYS): return None
        key = SPECIAL_KEYS[slot]
        sp  = SPECIALS[key]
        if key in player.spec_unlocked: return f"{sp['label']} already unlocked!"
        if player.coins < sp["price"]:
            return f"Need {sp['price'] - player.coins} more coins."
        player.coins -= sp["price"]
        player.spec_unlocked.add(key)
        return f"Unlocked {sp['label']}!"

    def _buy(self, slot, table, player, tier_attr, kind):
        if slot >= len(table): return None
        item = table[slot]
        cur  = getattr(player, tier_attr)
        if slot == cur:       return "Already equipped!"
        if slot < cur:        return f"You own a better {kind}."
        if slot > cur + 1:    return "Buy the previous tier first."
        if player.coins < item["price"]:
            return f"Need {item['price'] - player.coins} more coins."
        player.coins -= item["price"]
        setattr(player, tier_attr, slot)
        return f"Equipped {item['name']}!"


# ─────────────────────────────────────────────────────────────────────────────
#  Stage Manager
# ─────────────────────────────────────────────────────────────────────────────
class StageMgr:
    def __init__(self):
        self.stage        = 1
        self.is_boss      = False
        self.kills_needed = 10
        self.kills_done   = 0

    def enemy_cap(self):
        return BASE_ENEMY_CAP + self.stage * 2

    def spawn_interval(self):
        return max(0.5, BASE_SPAWN_INT - self.stage * 0.08)

    def register_kill(self):
        self.kills_done += 1
        return self.kills_done >= self.kills_needed

    def next_stage(self):
        self.stage       += 1
        self.kills_done   = 0
        self.kills_needed = 10 + self.stage * 3
        self.is_boss      = (self.stage % 5 == 0)
        return self.is_boss


# ─────────────────────────────────────────────────────────────────────────────
#  Main Window
# ─────────────────────────────────────────────────────────────────────────────
class CartomancerGame(arcade.Window):
    def __init__(self):
        super().__init__(SW, SH, TITLE)
        self.background_color = (15, 15, 25)
        self.game_over = False

    def setup(self):
        self.game_map   = GameMap()
        self.camera     = Camera()
        self.player     = Player()
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)

        self.proj_list  = arcade.SpriteList()
        self.arrow_list = arcade.SpriteList()
        self.boss_proj  = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.boss       = None

        self.particles: list[Particle]  = []
        self.swings:    list[SwordSwing] = []
        self.meteors:   list[Meteor]    = []
        self.clones:    list[Clone]     = []
        self.messages:  list            = []
        self.treasures: list[Treasure]  = []

        self.shop      = Shop()
        self.shop_open = False
        self.stage_mgr = StageMgr()
        self.spawn_timer   = 0.0
        self.score         = 0
        self.mouse_wx      = self.player.center_x
        self.mouse_wy      = self.player.center_y
        self.stage_flash   = 0.0
        self.stage_flash_txt = ""
        self.game_over     = False

        self.camera.update(self.player.center_x, self.player.center_y)
        self.game_map.reveal(self.player.center_x, self.player.center_y, 4)
        self._place_treasures(20)
        self._show_flash(f"Stage {self.stage_mgr.stage}  —  Survive!")
        for _ in range(5):
            self._spawn_enemy()

    # ── misc ─────────────────────────────────────────────────────────────────

    def _msg(self, t, ttl=2.0): self.messages.append([t, ttl])
    def _show_flash(self, t, d=2.5): self.stage_flash = d; self.stage_flash_txt = t
    def _check_death(self):
        if self.player.hp <= 0:
            self.player.hp = 0
            self.game_over = True

    def _place_treasures(self, count):
        for _ in range(count):
            for _ in range(20):
                c = random.randint(1, COLS - 2)
                r = random.randint(1, ROWS - 2)
                wx = c * TILE + TILE // 2
                wy = r * TILE + TILE // 2
                if math.hypot(wx - self.player.center_x,
                              wy - self.player.center_y) > 300:
                    self.treasures.append(Treasure(wx, wy))
                    break

    # ── nearest enemy ─────────────────────────────────────────────────────────

    def _nearest(self):
        best, bd = None, 99999
        if self.boss:
            # Boss is always targetable (it's on screen fighting you)
            return self.boss
        for e in self.enemy_list:
            # Only auto-aim at enemies in explored (visible) tiles
            ec, er = int(e.center_x // TILE), int(e.center_y // TILE)
            if not (0 <= er < ROWS and 0 <= ec < COLS and self.game_map.explored[er][ec]):
                continue
            d = math.hypot(e.center_x - self.player.center_x,
                           e.center_y - self.player.center_y)
            if d < bd: best, bd = e, d
        return best

    def _screen_to_world(self, sx, sy):
        return self.camera.screen_to_world(sx, sy)

    def _dir_to_mouse(self):
        return norm(self.mouse_wx - self.player.center_x,
                    self.mouse_wy - self.player.center_y)

    # ── combat ────────────────────────────────────────────────────────────────

    def _sword_attack(self):
        if self.player.sword_cd > 0: return
        self.player.sword_cd = 0.32
        s     = self.player.sword
        nx,ny = self._dir_to_mouse()
        angle = math.degrees(math.atan2(ny, nx))
        self.swings.append(SwordSwing(
            self.player.center_x, self.player.center_y, angle, s["range"]))
        targets = [self.boss] if self.boss else list(self.enemy_list)
        for e in targets:
            if e is None: continue
            dx = e.center_x - self.player.center_x
            dy = e.center_y - self.player.center_y
            reach = s["range"] + (44 if self.boss and e is self.boss else 18)
            if math.hypot(dx, dy) <= reach:
                ea   = math.degrees(math.atan2(dy, dx))
                diff = abs((ea - angle + 180) % 360 - 180)
                if diff <= 45:
                    e.hp -= s["damage"]
                    for _ in range(6):
                        self.particles.append(
                            Particle(e.center_x, e.center_y, (220, 200, 80)))
                    if e.hp <= 0:
                        self._kill_boss() if (self.boss and e is self.boss) \
                            else self._kill_enemy(e)

    def _bow_shoot(self):
        if self.player.bow_cd > 0: return
        self.player.bow_cd = self.player.bow["cooldown"]
        target = self._nearest()
        if target:
            nx, ny = norm(target.center_x - self.player.center_x,
                          target.center_y - self.player.center_y)
        else:
            nx, ny = self._dir_to_mouse()
        self.arrow_list.append(
            Arrow(self.player.center_x, self.player.center_y,
                  nx * PROJ_SPEED * 1.3, ny * PROJ_SPEED * 1.3,
                  self.player.bow["damage"]))

    def _fire_elem(self, idx=None):
        if idx is not None:
            self.player.elem_idx = idx
        key = self.player.cur_elem
        if self.player.elem_cds[key] > 0: return
        a = ELEM_AB[key]
        self.player.elem_cds[key] = a["cooldown"]
        target = self._nearest()
        if target:
            nx, ny = norm(target.center_x - self.player.center_x,
                          target.center_y - self.player.center_y)
        else:
            nx, ny = self._dir_to_mouse()
        self.proj_list.append(
            Projectile(self.player.center_x, self.player.center_y,
                       nx * a["speed"], ny * a["speed"], key, "player"))

    # ── specials ──────────────────────────────────────────────────────────────

    def _use_special(self, key):
        if key not in self.player.spec_unlocked:
            self._msg(f"{SPECIALS[key]['label']} not unlocked yet!", 1.5)
            return
        if self.player.spec_cds[key] > 0:
            self._msg(f"{SPECIALS[key]['label']} on cooldown: "
                      f"{self.player.spec_cds[key]:.1f}s", 1.2)
            return
        self.player.spec_cds[key] = SPECIALS[key]["cooldown"]

        if key == "clone":
            c = Clone(self.player.center_x + random.uniform(-40, 40),
                      self.player.center_y + random.uniform(-40, 40))
            self.clones.append(c)
            self._msg("Shadow Clone summoned!", 1.5)

        elif key == "vortex":
            cx, cy = self.player.center_x, self.player.center_y
            targets = ([self.boss] if self.boss else list(self.enemy_list))
            for e in targets:
                if e is None: continue
                dx, dy = cx - e.center_x, cy - e.center_y
                dist   = math.hypot(dx, dy) or 1
                pull   = min(dist, 300)
                e.center_x += (dx / dist) * pull * 0.6
                e.center_y += (dy / dist) * pull * 0.6
                e.hp -= 40
                for _ in range(10):
                    self.particles.append(Particle(e.center_x, e.center_y, (60, 200, 200)))
                if e.hp <= 0:
                    self._kill_boss() if (self.boss and e is self.boss) \
                        else self._kill_enemy(e)
            self._msg("VORTEX!", 1.5)

        elif key == "meteor":
            targets = ([self.boss] if self.boss else list(self.enemy_list))
            if not targets:
                targets = [None]
            count = 8 if self.boss else 5
            for _ in range(count):
                t = random.choice(targets) if targets[0] else None
                if t:
                    wx = t.center_x + random.uniform(-60, 60)
                    wy = t.center_y + random.uniform(-60, 60)
                else:
                    wx = self.player.center_x + random.uniform(-200, 200)
                    wy = self.player.center_y + random.uniform(-200, 200)
                self.meteors.append(Meteor(wx, wy))
            self._msg("METEOR STRIKE!", 1.5)

        elif key == "blizzard":
            targets = ([self.boss] if self.boss else list(self.enemy_list))
            for e in targets:
                if e is None: continue
                e.frozen_timer = 3.0
                for _ in range(8):
                    self.particles.append(Particle(e.center_x, e.center_y, (180, 230, 255)))
            self._msg("BLIZZARD — enemies frozen!", 2.0)

        elif key == "bloodlust":
            self.player.bloodlust_timer = 8.0
            self._msg("BLOODLUST active — kills heal!", 2.0)

        elif key == "timewarp":
            targets = ([self.boss] if self.boss else list(self.enemy_list))
            for e in targets:
                if e is None: continue
                e.slow_timer = 5.0
            self._msg("TIME WARP — enemies slowed!", 2.0)

    # ── kills ─────────────────────────────────────────────────────────────────

    def _kill_enemy(self, e: Enemy):
        levelled = self.player.gain_xp(20 + self.stage_mgr.stage * 4)
        self.player.coins += e.coin_drop
        self.score        += 10 * self.stage_mgr.stage
        if self.player.bloodlust_timer > 0:
            self.player.hp = min(self.player.max_hp, self.player.hp + 15)
        for _ in range(12):
            self.particles.append(Particle(e.center_x, e.center_y, (220, 180, 50)))
        e.remove_from_sprite_lists()
        if levelled: self._msg(f"LEVEL UP!  Player level {self.player.level}", 2.0)
        if self.stage_mgr.register_kill():
            self._advance_stage()

    def _kill_boss(self):
        b = self.boss
        self.player.gain_xp(400 + self.stage_mgr.stage * 25)
        self.player.coins += b.coin_drop
        self.score        += 600 * (self.stage_mgr.stage // 5)
        for _ in range(50):
            self.particles.append(Particle(b.center_x, b.center_y, (255, 200, 0)))
        b.remove_from_sprite_lists()
        self.boss = None
        self.boss_proj.clear()
        self._msg(f"BOSS DEFEATED!  +{b.coin_drop} coins!", 3.0)
        self._advance_stage()

    def _advance_stage(self):
        is_boss = self.stage_mgr.next_stage()
        s = self.stage_mgr.stage
        if is_boss:
            for e in list(self.enemy_list): e.remove_from_sprite_lists()
            self.boss = Boss(s)
            self._show_flash(f"STAGE {s}  ★  BOSS FIGHT!", 3.0)
            self._msg(f"Boss: {self.boss.name} has arrived!", 3.0)
        else:
            self._show_flash(f"Stage {s}  —  Kill {self.stage_mgr.kills_needed}", 2.5)

    # ── spawn ─────────────────────────────────────────────────────────────────

    def _spawn_enemy(self):
        if self.stage_mgr.is_boss: return
        if len(self.enemy_list) >= self.stage_mgr.enemy_cap(): return
        for _ in range(30):
            c = random.randint(0, COLS - 1)
            r = random.randint(0, ROWS - 1)
            wx = c * TILE + TILE // 2
            wy = r * TILE + TILE // 2
            if math.hypot(wx - self.player.center_x,
                          wy - self.player.center_y) > 250:
                self.enemy_list.append(
                    Enemy(wx, wy, self.game_map.tiles[r][c], self.stage_mgr.stage))
                return

    # ── draw ──────────────────────────────────────────────────────────────────

    def on_draw(self):
        self.clear()
        self.game_map.draw(self.camera)

        # Treasures
        for t in self.treasures:
            t.draw(self.camera, self.game_map)

        # Projectiles (draw manually via camera)
        for proj in self.proj_list:
            sx, sy = self.camera.world_to_screen(proj.center_x, proj.center_y)
            a = ELEM_AB[proj.ability]
            arcade.draw_circle_filled(sx, sy, a["radius"], a["color"])

        for arr in self.arrow_list:
            sx, sy = self.camera.world_to_screen(arr.center_x, arr.center_y)
            arcade.draw_circle_filled(sx, sy, 5, (210, 180, 100))

        for bp in self.boss_proj:
            sx, sy = self.camera.world_to_screen(bp.center_x, bp.center_y)
            m = BOSS_MOVES[bp.ability]
            arcade.draw_circle_filled(sx, sy, m["radius"], m["color"])

        # Enemies — only draw in explored tiles
        for e in self.enemy_list:
            ec, er = int(e.center_x // TILE), int(e.center_y // TILE)
            if not (0 <= er < ROWS and 0 <= ec < COLS and self.game_map.explored[er][ec]):
                continue
            sx, sy = self.camera.world_to_screen(e.center_x, e.center_y)
            col = (100, 160, 255) if e.frozen_timer > 0 else \
                  tuple(max(0, c - 55) for c in TILE_COLORS.get(e.tile_type, (140,40,40)))
            arcade.draw_circle_filled(sx, sy, 18, col)
            e.draw_hp_bar(self.camera, self.game_map)

        # Boss
        if self.boss:
            self.boss.draw(self.camera)
            self.boss.draw_hp_bar()

        # Meteors
        for m in self.meteors:
            m.draw(self.camera)

        # Clones
        for cl in self.clones:
            cl.draw(self.camera)

        # Swings
        for sw in self.swings:
            sw.draw(self.camera)

        # Player
        psx, psy = self.camera.world_to_screen(
            self.player.center_x, self.player.center_y)
        arcade.draw_circle_filled(psx, psy, 20, (80, 130, 220))
        ring_col = (200, 180, 100) if self.player.weapon == "sword" else (100, 200, 120)
        arcade.draw_circle_outline(psx, psy, 27, ring_col, border_width=2)
        ab_col = ELEM_AB[self.player.cur_elem]["color"]
        arcade.draw_circle_outline(psx, psy, 22, ab_col, border_width=1)

        for p in self.particles:
            p.draw(self.camera)

        # HUD
        self._draw_hud()

        # Messages
        for i, (msg, _) in enumerate(self.messages):
            arcade.draw_text(msg, SW // 2, SH // 2 + 80 + i * 30,
                             (255, 255, 255), 18, anchor_x="center", bold=True)

        # Stage flash
        if self.stage_flash > 0:
            alpha = min(255, int(255 * self.stage_flash))
            arcade.draw_text(self.stage_flash_txt,
                             SW // 2, SH // 2 + 160,
                             (255, 220, 60, alpha), 34,
                             anchor_x="center", bold=True)

        if self.shop_open:
            self.shop.draw(self.player)

        # ── Game over overlay ─────────────────────────────────────────────────
        if self.game_over:
            arcade.draw_lrbt_rectangle_filled(0, SW, 0, SH, (0, 0, 0, 180))
            arcade.draw_text("YOU DIED", SW // 2, SH // 2 + 80,
                             (220, 30, 30), 64, anchor_x="center", bold=True)
            arcade.draw_text(f"Score: {self.score}   Stage: {self.stage_mgr.stage}   Level: {self.player.level}",
                             SW // 2, SH // 2 + 20,
                             (220, 220, 220), 22, anchor_x="center")
            arcade.draw_text("Press  R  to restart   or   ESC  to quit",
                             SW // 2, SH // 2 - 40,
                             (180, 180, 180), 18, anchor_x="center")
            # Pulsing hint box
            arcade.draw_lrbt_rectangle_outline(
                SW // 2 - 260, SW // 2 + 260,
                SH // 2 - 60, SH // 2 + 100,
                (180, 30, 30), border_width=3)

    def _draw_hud(self):
        pad = 12

        # ── Left column: bars ────────────────────────────────────────────────
        bw = 180
        # HP
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw, SH - 30, SH - 14, (90, 0, 0))
        arcade.draw_lrbt_rectangle_filled(
            pad, pad + bw * max(0, self.player.hp / self.player.max_hp),
            SH - 30, SH - 14, (60, 200, 60))
        arcade.draw_text(f"HP {self.player.hp}/{self.player.max_hp}",
                         pad + 4, SH - 29, (255, 255, 255), 11)
        # XP
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw, SH - 46, SH - 33, (28, 28, 90))
        arcade.draw_lrbt_rectangle_filled(
            pad, pad + bw * (self.player.xp / self.player.xp_next),
            SH - 46, SH - 33, (110, 70, 210))
        arcade.draw_text(f"LVL {self.player.level}  XP {self.player.xp}/{self.player.xp_next}",
                         pad + 4, SH - 45, (255, 255, 255), 11)

        # Coins / weapon
        arcade.draw_text(f"Coins: {self.player.coins}",
                         pad, SH - 64, (255, 215, 0), 14, bold=True)
        if self.player.weapon == "sword":
            winfo = f"[Q] Sword: {self.player.sword['name']}  DMG {self.player.sword['damage']}"
        else:
            winfo = f"[Q] Bow: {self.player.bow['name']}  DMG {self.player.bow['damage']}"
        if self.player.bloodlust_timer > 0:
            winfo += f"  ♥ BL {self.player.bloodlust_timer:.1f}s"
        arcade.draw_text(winfo, pad, SH - 82, (200, 200, 200), 12)

        # ── Bottom centre: elemental ability bar ──────────────────────────────
        ab_total_w = len(ELEM_KEYS) * 162 + 8
        ab_start_x = (SW - ab_total_w) // 2
        ab_y       = pad

        for i, key in enumerate(ELEM_KEYS):
            a   = ELEM_AB[key]
            sx  = ab_start_x + i * 162
            sel = (i == self.player.elem_idx)
            cd  = self.player.elem_cds[key]
            ready = cd <= 0

            # Card shadow
            arcade.draw_lrbt_rectangle_filled(sx + 3, sx + 157, ab_y - 3, ab_y + 61, (0, 0, 0, 80))
            # Card background
            bg = (50, 45, 14) if sel else (28, 28, 30)
            arcade.draw_lrbt_rectangle_filled(sx, sx + 154, ab_y, ab_y + 58, bg)
            # Left accent strip (full height, coloured)
            arcade.draw_lrbt_rectangle_filled(sx, sx + 6, ab_y, ab_y + 58, a["color"])
            # Top border highlight when selected
            if sel:
                arcade.draw_lrbt_rectangle_filled(sx, sx + 154, ab_y + 54, ab_y + 58, a["color"])
            # Border
            bdr_w = 2 if sel else 1
            bdr_c = a["color"] if sel else (50, 50, 55)
            arcade.draw_lrbt_rectangle_outline(sx, sx + 154, ab_y, ab_y + 58, bdr_c, border_width=bdr_w)

            # Key badge (top-left)
            arcade.draw_lrbt_rectangle_filled(sx + 8, sx + 30, ab_y + 40, ab_y + 54,
                                              a["color"] if sel else (45, 45, 50))
            arcade.draw_text(f"[{a['key']}]", sx + 10, ab_y + 41,
                             (255, 255, 255), 11, bold=True)

            # Ability name
            arcade.draw_text(a["label"], sx + 34, ab_y + 40,
                             a["color"] if sel else (160, 160, 165), 13, bold=sel)

            # Stats line
            arcade.draw_text(f"DMG {a['damage']}   CD {a['cooldown']}s   AUTO-AIM",
                             sx + 10, ab_y + 24, (120, 120, 120), 10)

            # Status line
            if cd > 0:
                # Cooldown progress bar
                cdf = min(1.0, cd / a["cooldown"])
                arcade.draw_lrbt_rectangle_filled(sx, sx + 154, ab_y, ab_y + 58, (0, 0, 0, 130))
                arcade.draw_lrbt_rectangle_filled(sx + 8, sx + 146, ab_y + 5, ab_y + 16, (40, 40, 40))
                filled_w = int(138 * (1 - cdf))
                if filled_w > 0:
                    arcade.draw_lrbt_rectangle_filled(sx + 8, sx + 8 + filled_w,
                                                      ab_y + 5, ab_y + 16, a["color"])
                arcade.draw_text(f"{cd:.1f}s", sx + 54, ab_y + 5, (220, 220, 220), 14, bold=True)
            else:
                arcade.draw_lrbt_rectangle_filled(sx + 8, sx + 146, ab_y + 5, ab_y + 16, (20, 50, 20))
                arcade.draw_text("READY", sx + 42, ab_y + 5, (80, 220, 80), 13, bold=True)

        # ── Bottom right: specials bar ────────────────────────────────────────
        sp_y = pad
        sp_x = SW - pad - len(SPECIAL_KEYS) * 68
        for i, key in enumerate(SPECIAL_KEYS):
            sp  = SPECIALS[key]
            sx  = sp_x + i * 68
            owned = key in self.player.spec_unlocked
            cd    = self.player.spec_cds[key]

            bg = (22, 22, 35) if not owned else \
                 ((28, 50, 28) if cd <= 0 else (35, 28, 28))
            arcade.draw_lrbt_rectangle_filled(sx, sx + 62, sp_y, sp_y + 56, bg)
            border = (60, 60, 80) if not owned else \
                     (sp["color"] if cd <= 0 else (80, 40, 40))
            arcade.draw_lrbt_rectangle_outline(sx, sx + 62, sp_y, sp_y + 56,
                                               border, border_width=2 if owned else 1)
            # Key badge
            key_num = str(4 + i)
            badge_col = sp["color"] if owned else (60, 60, 70)
            arcade.draw_lrbt_rectangle_filled(sx + 4, sx + 22, sp_y + 40, sp_y + 54, badge_col)
            arcade.draw_text(f"[{key_num}]", sx + 6, sp_y + 41,
                             (255, 255, 255) if owned else (120, 120, 120), 10, bold=True)
            # Name (abbreviated)
            arcade.draw_text(sp["label"][:9], sx + 4, sp_y + 26,
                             (200, 200, 200) if owned else (70, 70, 70), 10)
            if owned:
                if cd > 0:
                    cdf = min(1.0, cd / sp["cooldown"])
                    arcade.draw_lrbt_rectangle_filled(
                        sx, sx + int(62 * cdf), sp_y, sp_y + 56, (0, 0, 0, 160))
                    arcade.draw_text(f"{cd:.0f}s", sx + 14, sp_y + 10,
                                     (220, 220, 220), 13, bold=True)
                else:
                    arcade.draw_text("READY", sx + 4, sp_y + 10,
                                     (80, 220, 80), 10, bold=True)
            else:
                arcade.draw_text("LOCKED", sx + 4, sp_y + 10,
                                 (70, 70, 70), 10)

        # ── Top right: stage / score ──────────────────────────────────────────
        sm  = self.stage_mgr
        stg = f"Stage {sm.stage}"
        if sm.is_boss: stg += "  [BOSS]"
        else:          stg += f"  {sm.kills_done}/{sm.kills_needed} kills"
        arcade.draw_text(stg,    SW - pad, SH - 30, (200, 200, 255), 13, anchor_x="right")
        arcade.draw_text(f"Score: {self.score}", SW - pad, SH - 50,
                         (255, 255, 255), 13, anchor_x="right")

        # Zone info
        tile  = self.game_map.tile_at(self.player.center_x, self.player.center_y)
        names = {T_GRASS: "Grassland", T_LAVA: "Lava Fields",
                 T_ICE: "Frozen Wastes", T_STORM: "Stormlands"}
        info  = f"Zone: {names.get(tile, '?')}"
        aff   = AFFINITY.get(tile)
        if aff: info += f"  ·  Weak to {aff.capitalize()}"
        arcade.draw_text(info, SW // 2, SH - 16, (130, 130, 130), 12, anchor_x="center")

        # Controls strip
        arcade.draw_text(
            "LClick: attack   RClick/1-3: elem   Q: weapon   4-9: specials   B: shop (T-P: buy abilities)",
            SW // 2, SH - 30, (75, 75, 75), 10, anchor_x="center")

    # ── update ────────────────────────────────────────────────────────────────

    def on_update(self, dt):
        if self.game_over: return
        if self.shop_open: return

        self.player.update_movement(dt)
        self.camera.update(self.player.center_x, self.player.center_y)
        self.game_map.reveal(self.player.center_x, self.player.center_y, 3)

        if self.stage_flash > 0:
            self.stage_flash = max(0, self.stage_flash - dt)

        # Treasure pickup
        for t in self.treasures:
            if t.check_pickup(self.player.center_x, self.player.center_y):
                t.opened = True
                self.player.coins += t.coins
                self._msg(f"Treasure! +{t.coins} coins", 1.5)

        # Move projectiles
        for p in list(self.proj_list):   p.tick(dt)
        for a in list(self.arrow_list):  a.tick(dt)
        for b in list(self.boss_proj):   b.tick(dt)

        # Meteors
        for m in list(self.meteors):
            m.update(dt)
            if m.ready and not m.exploded:
                m.exploded = True
                targets = ([self.boss] if self.boss else list(self.enemy_list))
                for e in targets:
                    if e is None: continue
                    if math.hypot(e.center_x - m.wx,
                                  e.center_y - m.wy) < 55:
                        e.hp -= m.damage
                        for _ in range(10):
                            self.particles.append(Particle(m.wx, m.wy, (255, 120, 0)))
                        if e.hp <= 0:
                            self._kill_boss() if (self.boss and e is self.boss) \
                                else self._kill_enemy(e)
        self.meteors = [m for m in self.meteors if not m.exploded or m.age < m.delay + 0.3]

        # Clones
        for cl in list(self.clones):
            target = cl.update(self.enemy_list, self.boss, dt)
            dmg = cl.try_attack(target)
            if dmg and target:
                target.hp -= dmg
                for _ in range(4):
                    self.particles.append(Particle(target.center_x, target.center_y, (180, 100, 255)))
                if target.hp <= 0:
                    self._kill_boss() if (self.boss and target is self.boss) \
                        else self._kill_enemy(target)
            if not cl.alive:
                self.clones.remove(cl)

        # Boss
        if self.boss:
            b = self.boss
            b.update_ai(self.player.center_x, self.player.center_y, dt)
            b.atk_timer -= dt
            if b.atk_timer <= 0:
                b.atk_timer = b.atk_cd
                self._boss_fire()

            for bp in list(self.boss_proj):
                if arcade.check_for_collision(bp, self.player):
                    self.player.hp = max(0, self.player.hp - bp.damage)
                    self._check_death()
                    bp.remove_from_sprite_lists()
                    for _ in range(6):
                        self.particles.append(
                            Particle(self.player.center_x, self.player.center_y, (220, 60, 60)))

            for proj in list(self.proj_list):
                if self.boss and arcade.check_for_collision(proj, self.boss):
                    aff = AFFINITY.get(self.game_map.tile_at(
                        self.boss.center_x, self.boss.center_y))
                    dmg = int(proj.damage * 1.5) if proj.ability == aff else proj.damage
                    self.boss.hp -= dmg
                    for _ in range(8):
                        self.particles.append(
                            Particle(proj.center_x, proj.center_y,
                                     ELEM_AB[proj.ability]["color"]))
                    if not proj.piercing:
                        proj.remove_from_sprite_lists()
                    if self.boss and self.boss.hp <= 0:
                        self._kill_boss()
                    break

            for arr in list(self.arrow_list):
                if self.boss and arcade.check_for_collision(arr, self.boss):
                    self.boss.hp -= arr.damage
                    for _ in range(5):
                        self.particles.append(Particle(arr.center_x, arr.center_y, (210, 180, 100)))
                    arr.remove_from_sprite_lists()
                    if self.boss and self.boss.hp <= 0:
                        self._kill_boss()

            if self.boss and arcade.check_for_collision(self.boss, self.player):
                self.player.hp = max(0, self.player.hp - int(self.boss.contact_dmg * dt))
                self._check_death()

        else:
            for e in list(self.enemy_list):
                e.tick_status(dt)
                e.move_toward(self.player.center_x, self.player.center_y, dt)

                for proj in list(self.proj_list):
                    if arcade.check_for_collision(proj, e):
                        aff = AFFINITY.get(e.tile_type)
                        dmg = int(proj.damage * 1.5) if proj.ability == aff else proj.damage
                        e.hp -= dmg
                        for _ in range(8):
                            self.particles.append(
                                Particle(proj.center_x, proj.center_y,
                                         ELEM_AB[proj.ability]["color"]))
                        if not proj.piercing:
                            proj.remove_from_sprite_lists()
                        if e.hp <= 0:
                            self._kill_enemy(e)
                        break

                for arr in list(self.arrow_list):
                    if arcade.check_for_collision(arr, e):
                        e.hp -= arr.damage
                        for _ in range(5):
                            self.particles.append(
                                Particle(arr.center_x, arr.center_y, (210, 180, 100)))
                        arr.remove_from_sprite_lists()
                        if e.hp <= 0:
                            self._kill_enemy(e)
                        break

                if arcade.check_for_collision(e, self.player):
                    self.player.hp = max(0, self.player.hp - int(e.contact_dmg * dt))
                    self._check_death()

            self.spawn_timer += dt
            if self.spawn_timer >= self.stage_mgr.spawn_interval():
                self.spawn_timer = 0.0
                self._spawn_enemy()

        # Particles / swings / messages
        for sw in self.swings: sw.update(dt)
        self.swings = [s for s in self.swings if s.alive]
        for p in self.particles: p.update(dt)
        self.particles = [p for p in self.particles if p.alive]
        self.messages  = [[m, t - dt] for m, t in self.messages if t - dt > 0]

    def _boss_fire(self):
        b = self.boss
        shots = b.choose_attack()
        spreads = {1: [0], 3: [-22, 0, 22], 4: [-30, -10, 10, 30], 5: [-40, -20, 0, 20, 40]}
        angs = spreads.get(len(shots), [0])
        bx, by = norm(self.player.center_x - b.center_x, self.player.center_y - b.center_y)
        base   = math.degrees(math.atan2(by, bx))
        for idx, (mk, _, _) in enumerate(shots):
            ang = base + angs[idx % len(angs)]
            rad = math.radians(ang)
            nx, ny = math.cos(rad), math.sin(rad)
            spd = BOSS_MOVES[mk]["speed"]
            self.boss_proj.append(
                Projectile(b.center_x, b.center_y, nx * spd, ny * spd, mk, "boss"))

    # ── input ─────────────────────────────────────────────────────────────────

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_wx, self.mouse_wy = self.camera.screen_to_world(x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        if self.shop_open: return
        if button == arcade.MOUSE_BUTTON_LEFT:
            if self.player.weapon == "sword": self._sword_attack()
            else:                              self._bow_shoot()
        elif button == arcade.MOUSE_BUTTON_RIGHT:
            self._fire_elem()

    def on_key_press(self, key, modifiers):
        k = key
        # Game over screen — only R and ESC work
        if self.game_over:
            if k == arcade.key.R:
                self.setup()   # full restart
            elif k == arcade.key.ESCAPE:
                arcade.exit()
            return

        if k in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = True
        if k in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = True
        if k in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = True
        if k in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = True

        # Elemental: select + instantly fire
        if k == arcade.key.KEY_1: self._fire_elem(0)
        if k == arcade.key.KEY_2: self._fire_elem(1)
        if k == arcade.key.KEY_3: self._fire_elem(2)

        # Specials on keys 4-9
        if k == arcade.key.KEY_4: self._use_special("clone")
        if k == arcade.key.KEY_5: self._use_special("vortex")
        if k == arcade.key.KEY_6: self._use_special("meteor")
        if k == arcade.key.KEY_7: self._use_special("blizzard")
        if k == arcade.key.KEY_8: self._use_special("bloodlust")
        if k == arcade.key.KEY_9: self._use_special("timewarp")

        if k == arcade.key.Q:
            self.player.weapon = "bow" if self.player.weapon == "sword" else "sword"
            self._msg(f"Switched to {self.player.weapon.capitalize()}!", 1.0)

        if k == arcade.key.B:
            self.shop_open = not self.shop_open

        if k == arcade.key.TAB and self.shop_open:
            self.shop.page = 1 - self.shop.page

        if k == arcade.key.E and not self.shop_open:
            self.game_map.reveal(self.player.center_x, self.player.center_y, 5)
            self._msg("Atlas updated...", 1.2)

        if k == arcade.key.ESCAPE:
            if self.shop_open: self.shop_open = False
            else: arcade.exit()

    def on_text(self, text):
        if not self.shop_open: return
        t = text.lower()
        # Weapon buying: s1-s5 for swords, b1-b5 for bows
        if len(t) == 2 and t[1].isdigit():
            slot = int(t[1]) - 1
            if t[0] == "s":   msg = self.shop.try_buy_sword(slot, self.player)
            elif t[0] == "b": msg = self.shop.try_buy_bow(slot, self.player)
            else: msg = None
            if msg: self._msg(msg, 2.0)
        # Special buying: T/Y/U/I/O/P
        buy_map = {"t": 0, "y": 1, "u": 2, "i": 3, "o": 4, "p": 5}
        if t in buy_map and self.shop.page == 1:
            msg = self.shop.try_buy_special(buy_map[t], self.player)
            if msg: self._msg(msg, 2.0)

    def on_key_release(self, key, modifiers):
        k = key
        if k in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = False
        if k in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = False
        if k in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = False
        if k in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = False


# ─────────────────────────────────────────────────────────────────────────────
def main():
    window = CartomancerGame()
    window.setup()
    arcade.run()

if __name__ == "__main__":
    main()
