"""
CARTOMANCER  v3
===============
Controls:
  WASD / Arrows   — Move
  Left Click      — Attack (sword swing  OR  bow shot toward cursor)
  Right Click     — Cast ability (auto-aims at nearest enemy)
  1 / 2 / 3       — Select ability  (Fireball / Ice Spikes / Lightning)
  Q               — Toggle weapon  (Sword / Bow)
  B               — Shop
  E               — Reveal map
  ESC             — Quit

Install:  pip install arcade
"""

import arcade
import math
import random

# ── Screen ───────────────────────────────────────────────────────────────────
SW, SH = 1024, 700
TITLE   = "Cartomancer"

# ── Map ──────────────────────────────────────────────────────────────────────
TILE = 64
COLS = 16
ROWS = 11

# ── Gameplay ──────────────────────────────────────────────────────────────────
PLAYER_SPEED   = 210
PROJ_SPEED     = 450

# ── Tile types ────────────────────────────────────────────────────────────────
T_GRASS, T_LAVA, T_ICE, T_STORM = 1, 2, 3, 4
TILE_COLORS = {
    T_GRASS: (55, 110, 55),
    T_LAVA:  (170, 55, 15),
    T_ICE:   (150, 200, 225),
    T_STORM: (75, 75, 115),
}
AFFINITY = {T_LAVA: "ice", T_ICE: "fire", T_STORM: "lightning", T_GRASS: None}

# ── Abilities ─────────────────────────────────────────────────────────────────
ABILITIES = {
    "fire": {
        "label": "Fireball", "color": (255, 80, 20),
        "radius": 12, "damage": 50, "cooldown": 0.8,
        "speed": PROJ_SPEED, "lifetime": 2.0, "piercing": False,
    },
    "ice": {
        "label": "Ice Spikes", "color": (120, 210, 255),
        "radius": 8, "damage": 38, "cooldown": 0.45,
        "speed": PROJ_SPEED * 1.2, "lifetime": 1.4, "piercing": True,
    },
    "lightning": {
        "label": "Lightning", "color": (255, 240, 60),
        "radius": 10, "damage": 70, "cooldown": 1.3,
        "speed": PROJ_SPEED * 1.7, "lifetime": 0.6, "piercing": False,
    },
}
ABILITY_KEYS = ["fire", "ice", "lightning"]

# ── Boss abilities (fired at player) ──────────────────────────────────────────
BOSS_MOVES = {
    "slam": {
        "label": "Ground Slam", "color": (200, 50, 50),
        "radius": 18, "damage": 22, "speed": PROJ_SPEED * 0.6, "lifetime": 2.5,
    },
    "volley": {
        "label": "Volley", "color": (220, 130, 30),
        "radius": 10, "damage": 14, "speed": PROJ_SPEED * 0.9, "lifetime": 2.0,
    },
    "beam": {
        "label": "Dark Beam", "color": (180, 0, 255),
        "radius": 14, "damage": 30, "speed": PROJ_SPEED * 1.1, "lifetime": 1.8,
    },
}

# ── Sword tiers ───────────────────────────────────────────────────────────────
SWORDS = [
    {"name": "Rusty Sword",      "damage": 15, "range": 62,  "price": 0  },
    {"name": "Iron Sword",       "damage": 28, "range": 72,  "price": 80 },
    {"name": "Silver Sword",     "damage": 44, "range": 82,  "price": 200},
    {"name": "Enchanted Blade",  "damage": 65, "range": 92,  "price": 450},
    {"name": "Dragon Fang",      "damage": 95, "range": 104, "price": 900},
]

# ── Bow tiers ─────────────────────────────────────────────────────────────────
BOWS = [
    {"name": "Wooden Bow",   "damage": 18, "cooldown": 0.7, "price": 0  },
    {"name": "Hunter's Bow", "damage": 32, "cooldown": 0.55,"price": 100},
    {"name": "Elven Bow",    "damage": 50, "cooldown": 0.4, "price": 260},
    {"name": "Shadow Bow",   "damage": 72, "cooldown": 0.3, "price": 550},
    {"name": "Arcane Bow",   "damage":105, "cooldown": 0.22,"price":1000},
]


# ─────────────────────────────────────────────────────────────────────────────
#  Utility
# ─────────────────────────────────────────────────────────────────────────────
def norm(dx, dy):
    d = math.hypot(dx, dy) or 1
    return dx / d, dy / d

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ─────────────────────────────────────────────────────────────────────────────
#  Projectile  (player abilities + bow arrows)
# ─────────────────────────────────────────────────────────────────────────────
class Projectile(arcade.SpriteCircle):
    def __init__(self, x, y, dx, dy, key, source="player"):
        """source = 'player' | 'boss'"""
        if source == "player":
            a = ABILITIES[key]
        else:
            a = BOSS_MOVES[key]
        super().__init__(a["radius"], a["color"])
        self.center_x = x;  self.center_y = y
        self.vel_x    = dx; self.vel_y    = dy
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
#  Arrow  (bow projectile)
# ─────────────────────────────────────────────────────────────────────────────
class Arrow(arcade.SpriteCircle):
    def __init__(self, x, y, dx, dy, damage):
        super().__init__(5, (210, 180, 100))
        self.center_x = x;  self.center_y = y
        self.vel_x = dx;    self.vel_y = dy
        self.damage   = damage
        self.lifetime = 1.8

    def tick(self, dt):
        self.center_x += self.vel_x * dt
        self.center_y += self.vel_y * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.remove_from_sprite_lists()


# ─────────────────────────────────────────────────────────────────────────────
#  Sword swing visual
# ─────────────────────────────────────────────────────────────────────────────
class SwordSwing:
    def __init__(self, cx, cy, angle_deg, reach):
        self.cx = cx;  self.cy = cy
        self.angle = angle_deg;  self.reach = reach
        self.lifetime = 0.14;    self.age = 0

    def update(self, dt): self.age += dt

    @property
    def alive(self): return self.age < self.lifetime

    def draw(self):
        alpha = max(0, int(220 * (1 - self.age / self.lifetime)))
        for off in range(-40, 41, 8):
            rad = math.radians(self.angle + off)
            arcade.draw_line(
                self.cx, self.cy,
                self.cx + math.cos(rad) * self.reach,
                self.cy + math.sin(rad) * self.reach,
                (220, 220, 140, alpha), 3)


# ─────────────────────────────────────────────────────────────────────────────
#  Particle
# ─────────────────────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        self.x  = x + random.uniform(-8, 8)
        self.y  = y + random.uniform(-8, 8)
        self.dx = random.uniform(-100, 100)
        self.dy = random.uniform(-100, 100)
        self.color    = color[:3]
        self.lifetime = random.uniform(0.25, 0.55)
        self.age = 0

    def update(self, dt):
        self.x += self.dx * dt;  self.y += self.dy * dt;  self.age += dt

    @property
    def alive(self): return self.age < self.lifetime

    def draw(self):
        alpha = max(0, min(255, int(255 * (1 - self.age / self.lifetime))))
        r, g, b = self.color
        arcade.draw_circle_filled(self.x, self.y, 4, (r, g, b, alpha))


# ─────────────────────────────────────────────────────────────────────────────
#  Regular enemy
# ─────────────────────────────────────────────────────────────────────────────
class Enemy(arcade.SpriteCircle):
    def __init__(self, x, y, tile_type, game_level):
        base  = TILE_COLORS.get(tile_type, (140, 40, 40))
        color = tuple(max(0, c - 55) for c in base)
        super().__init__(18, color)
        self.center_x  = x;  self.center_y = y
        self.tile_type = tile_type
        scale          = 1 + (game_level - 1) * 0.18
        self.max_hp    = int(45 * scale)
        self.hp        = self.max_hp
        self.speed     = random.uniform(50, 95) * min(scale, 3.0)
        self.coin_drop = random.randint(4, 10) + game_level
        self.contact_dmg = 10 + game_level * 2

    def move_toward(self, px, py, dt):
        dx, dy = px - self.center_x, py - self.center_y
        dist   = math.hypot(dx, dy)
        if dist > 5:
            self.center_x += (dx / dist) * self.speed * dt
            self.center_y += (dy / dist) * self.speed * dt

    def draw_hp_bar(self):
        bw, bh = 36, 5
        x, y   = self.center_x - bw / 2, self.center_y + 24
        arcade.draw_lrbt_rectangle_filled(x, x + bw, y, y + bh, (100, 0, 0))
        f = bw * max(0, self.hp / self.max_hp)
        if f > 0:
            arcade.draw_lrbt_rectangle_filled(x, x + f, y, y + bh, (60, 210, 60))


# ─────────────────────────────────────────────────────────────────────────────
#  Boss
# ─────────────────────────────────────────────────────────────────────────────
class Boss(arcade.SpriteCircle):
    PHASE_NAMES  = ["Awakened", "Enraged", "Desperate"]
    PHASE_COLORS = [(180, 30, 30), (220, 90, 10), (140, 0, 200)]

    def __init__(self, game_level):
        super().__init__(38, (180, 30, 30))
        self.center_x = SW // 2
        self.center_y = SH - 120
        scale         = 1 + (game_level // 5 - 1) * 0.35
        self.max_hp   = int(600 * scale)
        self.hp       = self.max_hp
        self.speed    = 60 + game_level * 4
        self.game_level = game_level
        self.phase    = 0          # 0/1/2
        self.atk_timer  = 0.0
        self.atk_cd     = max(0.6, 2.2 - game_level * 0.06)
        self.move_timer = 0.0
        self.target_x   = SW // 2
        self.target_y   = SH // 2
        self.coin_drop  = 60 + game_level * 10
        self.name       = f"Stage {game_level // 5} Boss"
        self._update_phase()

    def _update_phase(self):
        ratio = self.hp / self.max_hp
        new_phase = 0 if ratio > 0.6 else (1 if ratio > 0.25 else 2)
        if new_phase != self.phase:
            self.phase = new_phase
            self.color = self.PHASE_COLORS[self.phase]
            self.atk_cd = max(0.4, self.atk_cd * 0.75)

    def update_ai(self, px, py, dt):
        self._update_phase()
        # Drift toward a random target near the player
        self.move_timer -= dt
        if self.move_timer <= 0:
            self.move_timer = random.uniform(1.0, 2.5)
            spread = 160 - self.phase * 40
            self.target_x = clamp(px + random.uniform(-spread, spread), 50, SW - 50)
            self.target_y = clamp(py + random.uniform(-spread, spread), 50, SH - 50)
        dx, dy = self.target_x - self.center_x, self.target_y - self.center_y
        dist   = math.hypot(dx, dy)
        spd    = self.speed * (1 + self.phase * 0.3)
        if dist > 8:
            self.center_x += (dx / dist) * spd * dt
            self.center_y += (dy / dist) * spd * dt

    def choose_attack(self):
        """Return list of (move_key, nx, ny) tuples for this attack."""
        shots = []
        if self.phase == 0:
            shots = [("slam", 0, 0)]          # single slow ball
        elif self.phase == 1:
            shots = [("volley", 0, 0)] * 3    # 3-way spread
        else:
            shots = [("beam", 0, 0)] * 5      # 5-way spread
        return shots

    def draw_hp_bar(self):
        bw, bh = 300, 20
        x = (SW - bw) // 2
        y = SH - 38
        arcade.draw_lrbt_rectangle_filled(x, x + bw, y, y + bh, (80, 0, 0))
        f = bw * max(0, self.hp / self.max_hp)
        col = self.PHASE_COLORS[self.phase]
        if f > 0:
            arcade.draw_lrbt_rectangle_filled(x, x + f, y, y + bh, col)
        arcade.draw_lrbt_rectangle_outline(x, x + bw, y, y + bh, (200, 200, 200), border_width=2)
        lbl = f"{self.name}  [{self.PHASE_NAMES[self.phase]}]  {self.hp}/{self.max_hp}"
        arcade.draw_text(lbl, SW // 2, y + 4, (255, 255, 255), 13, anchor_x="center")


# ─────────────────────────────────────────────────────────────────────────────
#  Player
# ─────────────────────────────────────────────────────────────────────────────
class Player(arcade.SpriteCircle):
    def __init__(self):
        super().__init__(20, (80, 130, 220))
        self.center_x = SW // 2;  self.center_y = SH // 2
        self.max_hp   = 120;      self.hp = 120
        self.xp = 0;  self.level = 1;  self.xp_next = 100
        self.coins = 0
        self.sword_tier = 0;  self.bow_tier = 0
        self.weapon    = "sword"    # "sword" | "bow"
        self.ability_idx = 0
        self.ab_cds    = {k: 0.0 for k in ABILITY_KEYS}
        self.sword_cd  = 0.0
        self.bow_cd    = 0.0
        self.moving_up = self.moving_down = self.moving_left = self.moving_right = False

    @property
    def sword(self):  return SWORDS[self.sword_tier]
    @property
    def bow(self):    return BOWS[self.bow_tier]
    @property
    def cur_ability(self): return ABILITY_KEYS[self.ability_idx]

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
        self.center_x = clamp(self.center_x + cx * dt, 20, SW - 20)
        self.center_y = clamp(self.center_y + cy * dt, 20, SH - 20)
        self.sword_cd = max(0, self.sword_cd - dt)
        self.bow_cd   = max(0, self.bow_cd   - dt)
        for k in ABILITY_KEYS:
            self.ab_cds[k] = max(0, self.ab_cds[k] - dt)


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
                if random.random() < 0.12:
                    self.tiles[r][c] = random.choice([T_LAVA, T_ICE, T_STORM])
        for r in range(3, 7):
            for c in range(6, 10):
                self.tiles[r][c] = T_GRASS
                self.explored[r][c] = True

    def reveal(self, px, py, radius=2):
        col, row = int(px // TILE), int(py // TILE)
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                r, c = row + dr, col + dc
                if 0 <= r < ROWS and 0 <= c < COLS:
                    self.explored[r][c] = True

    def tile_at(self, px, py):
        c, r = int(px // TILE), int(py // TILE)
        return self.tiles[r][c] if 0 <= r < ROWS and 0 <= c < COLS else T_GRASS

    def draw(self):
        for r in range(ROWS):
            for c in range(COLS):
                l, ri = c * TILE, c * TILE + TILE
                b, t  = r * TILE, r * TILE + TILE
                if not self.explored[r][c]:
                    arcade.draw_lrbt_rectangle_filled(l, ri, b, t, (10, 10, 20))
                else:
                    arcade.draw_lrbt_rectangle_filled(l, ri, b, t, TILE_COLORS[self.tiles[r][c]])
                    arcade.draw_lrbt_rectangle_outline(l, ri, b, t, (0, 0, 0, 35), border_width=1)


# ─────────────────────────────────────────────────────────────────────────────
#  Shop
# ─────────────────────────────────────────────────────────────────────────────
class Shop:
    W, H = 560, 480
    X, Y = (SW - 560) // 2, (SH - 480) // 2

    def draw(self, player):
        arcade.draw_lrbt_rectangle_filled(self.X, self.X + self.W,
                                          self.Y, self.Y + self.H, (18, 18, 32))
        arcade.draw_lrbt_rectangle_outline(self.X, self.X + self.W,
                                           self.Y, self.Y + self.H,
                                           (180, 160, 60), border_width=3)
        arcade.draw_text("SHOP", self.X + self.W // 2, self.Y + self.H - 28,
                         (220, 190, 60), 22, anchor_x="center", bold=True)
        arcade.draw_text(f"Coins: {player.coins}",
                         self.X + self.W // 2, self.Y + self.H - 52,
                         (255, 215, 0), 15, anchor_x="center")

        # Swords
        arcade.draw_text("— SWORDS —", self.X + self.W // 4, self.Y + self.H - 76,
                         (200, 200, 200), 12, anchor_x="center")
        for i, sw in enumerate(SWORDS):
            self._item_row(i, sw["name"], sw["damage"], sw["range"],
                           sw["price"], player.sword_tier, i, "S", player.coins,
                           self.X + 14, self.Y + self.H - 100 - i * 40)

        # Bows
        arcade.draw_text("— BOWS —", self.X + self.W // 4 * 3, self.Y + self.H - 76,
                         (200, 200, 200), 12, anchor_x="center")
        for i, bw in enumerate(BOWS):
            self._item_row(i, bw["name"], bw["damage"], f"CD {bw['cooldown']}s",
                           bw["price"], player.bow_tier, i, "B", player.coins,
                           self.X + self.W // 2 + 14, self.Y + self.H - 100 - i * 40)

        arcade.draw_text("S1-S5: buy sword   B1-B5: buy bow   Esc/B: close",
                         self.X + self.W // 2, self.Y + 12,
                         (110, 110, 110), 11, anchor_x="center")

    def _item_row(self, i, name, dmg, extra, price, owned_tier, slot,
                  prefix, coins, x, y):
        w = self.W // 2 - 28
        owned    = (slot == owned_tier)
        buyable  = (not owned and slot == owned_tier + 1 and coins >= price)
        bg     = (30, 70, 30) if owned else ((40, 40, 18) if buyable else (22, 22, 34))
        border = (60, 180, 60) if owned else ((200, 180, 60) if buyable else (60, 60, 80))
        arcade.draw_lrbt_rectangle_filled(x, x + w, y - 14, y + 22, bg)
        arcade.draw_lrbt_rectangle_outline(x, x + w, y - 14, y + 22, border, border_width=1)
        tag  = "EQUIPPED" if owned else (f"{price}c" if slot > owned_tier else "owned")
        line = f"[{prefix}{i+1}] {name}  DMG {dmg}  {extra}  {tag}"
        arcade.draw_text(line, x + 6, y + 2, (210, 210, 210), 11)

    def try_buy_sword(self, slot, player):
        return self._buy(slot, SWORDS, player, "sword_tier", "sword")

    def try_buy_bow(self, slot, player):
        return self._buy(slot, BOWS, player, "bow_tier", "bow")

    def _buy(self, slot, table, player, tier_attr, kind):
        if slot >= len(table): return None
        item = table[slot]
        cur  = getattr(player, tier_attr)
        if slot == cur:           return "Already equipped!"
        if slot < cur:            return f"You own a better {kind}."
        if slot > cur + 1:        return "Buy the previous tier first."
        if player.coins < item["price"]:
            return f"Need {item['price'] - player.coins} more coins."
        player.coins -= item["price"]
        setattr(player, tier_attr, slot)
        return f"Equipped {item['name']}!"


# ─────────────────────────────────────────────────────────────────────────────
#  Game-level / stage manager
# ─────────────────────────────────────────────────────────────────────────────
class StageManager:
    """
    Tracks the current game-level (stage).
    Every 5 player-levels triggers a boss stage.
    Between bosses: enemies to kill = base + stage * 2
    """
    def __init__(self):
        self.stage        = 1
        self.is_boss      = False
        self.kills_needed = 8
        self.kills_done   = 0
        self.max_enemies  = 6

    def enemy_cap(self):
        return self.max_enemies + self.stage * 1

    def spawn_interval(self):
        return max(1.2, 3.8 - self.stage * 0.15)

    def next_stage(self):
        self.stage       += 1
        self.kills_done   = 0
        self.kills_needed = 8 + self.stage * 2
        self.max_enemies  = 6 + self.stage
        self.is_boss      = (self.stage % 5 == 0)
        return self.is_boss

    def register_kill(self):
        self.kills_done += 1
        return self.kills_done >= self.kills_needed


# ─────────────────────────────────────────────────────────────────────────────
#  Main window
# ─────────────────────────────────────────────────────────────────────────────
class CartomancerGame(arcade.Window):
    def __init__(self):
        super().__init__(SW, SH, TITLE)
        self.background_color = (15, 15, 25)

    # ── setup ────────────────────────────────────────────────────────────────

    def setup(self):
        self.game_map    = GameMap()
        self.player      = Player()
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)

        self.projectiles  = arcade.SpriteList()   # player ability shots
        self.arrows       = arcade.SpriteList()   # bow arrows
        self.boss_projs   = arcade.SpriteList()   # boss shots

        self.enemies      = arcade.SpriteList()
        self.boss         = None

        self.particles: list[Particle]   = []
        self.swings:    list[SwordSwing] = []
        self.messages:  list             = []

        self.shop      = Shop()
        self.shop_open = False
        self.stage_mgr = StageManager()

        self.spawn_timer  = 0.0
        self.score        = 0
        self.mouse_x      = SW // 2
        self.mouse_y      = SH // 2

        # Stage intro overlay
        self.stage_flash  = 0.0   # countdown for big stage text
        self.stage_flash_text = ""

        self.game_map.reveal(self.player.center_x, self.player.center_y, radius=3)
        self._show_stage_flash(f"Stage {self.stage_mgr.stage}  —  Survive!")
        for _ in range(4):
            self._spawn_enemy()

    # ── stage flash ──────────────────────────────────────────────────────────

    def _show_stage_flash(self, text, duration=2.5):
        self.stage_flash      = duration
        self.stage_flash_text = text

    # ── helpers ──────────────────────────────────────────────────────────────

    def _msg(self, text, ttl=2.0):
        self.messages.append([text, ttl])

    def _nearest_enemy(self):
        best, best_d = None, 99999
        targets = ([self.boss] if self.boss else list(self.enemies))
        for e in targets:
            d = math.hypot(e.center_x - self.player.center_x,
                           e.center_y - self.player.center_y)
            if d < best_d:
                best, best_d = e, d
        return best

    def _dir_to_mouse(self):
        return norm(self.mouse_x - self.player.center_x,
                    self.mouse_y - self.player.center_y)

    def _dir_to_target(self, target):
        return norm(target.center_x - self.player.center_x,
                    target.center_y - self.player.center_y)

    # ── combat actions ───────────────────────────────────────────────────────

    def _sword_attack(self):
        if self.player.sword_cd > 0:
            return
        self.player.sword_cd = 0.35
        s     = self.player.sword
        nx,ny = self._dir_to_mouse()
        angle = math.degrees(math.atan2(ny, nx))
        self.swings.append(SwordSwing(
            self.player.center_x, self.player.center_y, angle, s["range"]))

        targets = [self.boss] if self.boss else list(self.enemies)
        for e in targets:
            if e is None: continue
            dx = e.center_x - self.player.center_x
            dy = e.center_y - self.player.center_y
            if math.hypot(dx, dy) <= s["range"] + (38 if self.boss else 18):
                ea   = math.degrees(math.atan2(dy, dx))
                diff = abs((ea - angle + 180) % 360 - 180)
                if diff <= 45:
                    e.hp -= s["damage"]
                    for _ in range(6):
                        self.particles.append(
                            Particle(e.center_x, e.center_y, (220, 200, 80)))
                    if e.hp <= 0:
                        if self.boss and e is self.boss:
                            self._kill_boss()
                        elif not self.boss:
                            self._kill_enemy(e)

    def _bow_shoot(self):
        if self.player.bow_cd > 0:
            return
        self.player.bow_cd = self.player.bow["cooldown"]
        nx, ny = self._dir_to_mouse()
        spd    = PROJ_SPEED * 1.3
        arr    = Arrow(self.player.center_x, self.player.center_y,
                       nx * spd, ny * spd, self.player.bow["damage"])
        self.arrows.append(arr)

    def _cast_ability(self):
        """Auto-aims at nearest enemy / boss."""
        key = self.player.cur_ability
        if self.player.ab_cds[key] > 0:
            return
        a = ABILITIES[key]
        self.player.ab_cds[key] = a["cooldown"]

        target = self._nearest_enemy()
        if target:
            nx, ny = self._dir_to_target(target)
        else:
            nx, ny = self._dir_to_mouse()

        self.projectiles.append(
            Projectile(self.player.center_x, self.player.center_y,
                       nx * a["speed"], ny * a["speed"], key, "player"))

    # ── kill logic ───────────────────────────────────────────────────────────

    def _kill_enemy(self, enemy: Enemy):
        levelled = self.player.gain_xp(20 + self.stage_mgr.stage * 4)
        self.player.coins += enemy.coin_drop
        self.score        += 10 * self.stage_mgr.stage
        for _ in range(12):
            self.particles.append(Particle(enemy.center_x, enemy.center_y, (220, 180, 50)))
        enemy.remove_from_sprite_lists()
        if levelled:
            self._msg(f"LEVEL UP!  Player level {self.player.level}", 2.5)

        stage_done = self.stage_mgr.register_kill()
        if stage_done:
            self._advance_stage()

    def _kill_boss(self):
        b = self.boss
        self.player.gain_xp(300 + self.stage_mgr.stage * 20)
        self.player.coins += b.coin_drop
        self.score        += 500 * (self.stage_mgr.stage // 5)
        for _ in range(40):
            self.particles.append(Particle(b.center_x, b.center_y, (255, 200, 0)))
        b.remove_from_sprite_lists()
        self.boss = None
        self.boss_projs.clear()
        self._msg(f"BOSS DEFEATED!  +{b.coin_drop} coins!", 3.0)
        self._advance_stage()

    def _advance_stage(self):
        is_boss = self.stage_mgr.next_stage()
        s = self.stage_mgr.stage
        if is_boss:
            # Clear all enemies, spawn boss
            for e in list(self.enemies):
                e.remove_from_sprite_lists()
            self.boss = Boss(s)
            self.boss_projs.clear()
            self._show_stage_flash(f"STAGE {s}  —  BOSS FIGHT!", 3.0)
            self._msg(f"BOSS: {self.boss.name} approaches!", 3.0)
        else:
            self._show_stage_flash(f"Stage {s}  —  Kill {self.stage_mgr.kills_needed} enemies", 2.5)
            self._msg(f"Stage {s} — {self.stage_mgr.kills_needed} kills needed", 2.0)

    # ── enemy spawn ──────────────────────────────────────────────────────────

    def _spawn_enemy(self):
        if self.stage_mgr.is_boss:
            return
        if len(self.enemies) >= self.stage_mgr.enemy_cap():
            return
        for _ in range(30):
            c = random.randint(0, COLS - 1)
            r = random.randint(0, ROWS - 1)
            x = c * TILE + TILE // 2
            y = r * TILE + TILE // 2
            if math.hypot(x - self.player.center_x, y - self.player.center_y) > 200:
                self.enemies.append(
                    Enemy(x, y, self.game_map.tiles[r][c], self.stage_mgr.stage))
                return

    # ── draw ─────────────────────────────────────────────────────────────────

    def on_draw(self):
        self.clear()
        self.game_map.draw()

        self.projectiles.draw()
        self.arrows.draw()
        self.boss_projs.draw()

        self.enemies.draw()
        for e in self.enemies:
            e.draw_hp_bar()

        if self.boss:
            self.boss_projs.draw()
            # draw boss manually via sprite list trick
            self._draw_boss()
            self.boss.draw_hp_bar()

        for sw in self.swings:
            sw.draw()

        self.player_list.draw()
        # Weapon ring color
        ring_col = (200, 180, 100) if self.player.weapon == "sword" \
                   else (100, 200, 120)
        arcade.draw_circle_outline(
            self.player.center_x, self.player.center_y, 27,
            ring_col, border_width=2)
        # Ability ring (smaller, inner)
        ab_col = ABILITIES[self.player.cur_ability]["color"]
        arcade.draw_circle_outline(
            self.player.center_x, self.player.center_y, 22,
            ab_col, border_width=1)

        for p in self.particles:
            p.draw()

        self._draw_hud()

        for i, (msg, _) in enumerate(self.messages):
            arcade.draw_text(msg, SW // 2, SH // 2 + 60 + i * 30,
                             (255, 255, 255), 18, anchor_x="center", bold=True)

        if self.stage_flash > 0:
            alpha = min(255, int(255 * self.stage_flash))
            arcade.draw_text(self.stage_flash_text,
                             SW // 2, SH // 2 + 120,
                             (255, 220, 60, alpha), 30,
                             anchor_x="center", bold=True)

        if self.shop_open:
            self.shop.draw(self.player)

    def _draw_boss(self):
        if not self.boss: return
        b = self.boss
        phase_col = Boss.PHASE_COLORS[b.phase]
        arcade.draw_circle_filled(b.center_x, b.center_y, 38, phase_col)
        # Pulsing outer ring
        arcade.draw_circle_outline(b.center_x, b.center_y, 42,
                                   (255, 255, 255, 120), border_width=3)
        arcade.draw_text("BOSS", b.center_x, b.center_y + 46,
                         (255, 80, 80), 13, anchor_x="center", bold=True)

    def _draw_hud(self):
        pad, bw = 12, 170

        # HP
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw, SH - 30, SH - 14, (100, 0, 0))
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw * max(0, self.player.hp / self.player.max_hp),
                                          SH - 30, SH - 14, (60, 200, 60))
        arcade.draw_text(f"HP {self.player.hp}/{self.player.max_hp}",
                         pad + 4, SH - 29, (255, 255, 255), 11)

        # XP
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw, SH - 46, SH - 33, (30, 30, 90))
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw * (self.player.xp / self.player.xp_next),
                                          SH - 46, SH - 33, (110, 70, 210))
        arcade.draw_text(f"LVL {self.player.level}  XP {self.player.xp}/{self.player.xp_next}",
                         pad + 4, SH - 45, (255, 255, 255), 11)

        # Coins / weapon
        arcade.draw_text(f"Coins: {self.player.coins}", pad, SH - 65, (255, 215, 0), 14, bold=True)
        if self.player.weapon == "sword":
            wname = self.player.sword["name"]
            wdmg  = self.player.sword["damage"]
            winfo = f"[Q] Sword: {wname}  DMG {wdmg}"
        else:
            wname = self.player.bow["name"]
            wdmg  = self.player.bow["damage"]
            winfo = f"[Q] Bow: {wname}  DMG {wdmg}"
        arcade.draw_text(winfo, pad, SH - 84, (200, 200, 200), 12)

        # Stage progress
        sm  = self.stage_mgr
        stg = f"Stage {sm.stage}"
        if sm.is_boss:
            stg += "  [BOSS FIGHT]"
        else:
            stg += f"  Kills: {sm.kills_done}/{sm.kills_needed}"
        arcade.draw_text(stg, SW - 10, SH - 30, (200, 200, 255), 13,
                         anchor_x="right")
        arcade.draw_text(f"Score: {self.score}", SW - 10, SH - 50,
                         (255, 255, 255), 13, anchor_x="right")

        # Ability slots
        for i, key in enumerate(ABILITY_KEYS):
            a   = ABILITIES[key]
            sx  = pad + i * 118
            sy  = pad
            sel = (i == self.player.ability_idx)
            cd  = self.player.ab_cds[key]
            arcade.draw_lrbt_rectangle_filled(
                sx, sx + 110, sy, sy + 38,
                (55, 55, 20) if sel else (38, 38, 38))
            arcade.draw_lrbt_rectangle_outline(
                sx, sx + 110, sy, sy + 38,
                a["color"] if sel else (65, 65, 65), border_width=2)
            arcade.draw_text(f"[{i+1}] {a['label']}", sx + 6, sy + 20,
                             a["color"], 12, bold=sel)
            arcade.draw_text(f"DMG {a['damage']}  AUTO-AIM",
                             sx + 6, sy + 5, (150, 150, 150), 10)
            if cd > 0:
                cdf = min(1.0, cd / a["cooldown"])
                arcade.draw_lrbt_rectangle_filled(
                    sx, sx + int(110 * cdf), sy, sy + 38, (0, 0, 0, 145))
                arcade.draw_text(f"{cd:.1f}s", sx + 38, sy + 12,
                                 (255, 255, 255), 13)

        # Zone info
        tile  = self.game_map.tile_at(self.player.center_x, self.player.center_y)
        names = {T_GRASS: "Grassland", T_LAVA: "Lava Fields",
                 T_ICE: "Frozen Wastes", T_STORM: "Stormlands"}
        info  = f"Zone: {names.get(tile, '?')}"
        aff   = AFFINITY.get(tile)
        if aff: info += f"  |  Weak to: {aff.capitalize()}"
        arcade.draw_text(info, SW // 2, 14, (150, 150, 150), 13, anchor_x="center")

        # Controls
        arcade.draw_text(
            "LClick: attack   RClick: ability (auto-aim)   1/2/3: select   Q: weapon   B: shop",
            SW // 2, SH - 16, (85, 85, 85), 11, anchor_x="center")

    # ── update ────────────────────────────────────────────────────────────────

    def on_update(self, dt):
        if self.shop_open:
            return

        self.player.update_movement(dt)
        self.game_map.reveal(self.player.center_x, self.player.center_y, radius=2)

        if self.stage_flash > 0:
            self.stage_flash = max(0, self.stage_flash - dt)

        # --- move projectiles ---
        for proj in list(self.projectiles): proj.tick(dt)
        for arr  in list(self.arrows):      arr.tick(dt)
        for bp   in list(self.boss_projs):  bp.tick(dt)

        # --- boss logic ---
        if self.boss:
            b = self.boss
            b.update_ai(self.player.center_x, self.player.center_y, dt)
            b.atk_timer -= dt
            if b.atk_timer <= 0:
                b.atk_timer = b.atk_cd
                self._boss_fire()

            # Boss proj hits player
            for bp in list(self.boss_projs):
                if arcade.check_for_collision(bp, self.player):
                    self.player.hp = max(0, self.player.hp - bp.damage)
                    bp.remove_from_sprite_lists()
                    for _ in range(6):
                        self.particles.append(
                            Particle(self.player.center_x, self.player.center_y, (220, 60, 60)))

            # Player ability hits boss
            for proj in list(self.projectiles):
                if arcade.check_for_collision(proj, self.boss):
                    aff = AFFINITY.get(self.game_map.tile_at(
                        self.boss.center_x, self.boss.center_y))
                    dmg = int(proj.damage * 1.5) if proj.ability == aff else proj.damage
                    self.boss.hp -= dmg
                    for _ in range(8):
                        self.particles.append(
                            Particle(proj.center_x, proj.center_y,
                                     ABILITIES[proj.ability]["color"]))
                    if not proj.piercing:
                        proj.remove_from_sprite_lists()
                    if self.boss.hp <= 0:
                        self._kill_boss()
                    break

            # Arrow hits boss
            for arr in list(self.arrows):
                if self.boss and arcade.check_for_collision(arr, self.boss):
                    self.boss.hp -= arr.damage
                    for _ in range(5):
                        self.particles.append(
                            Particle(arr.center_x, arr.center_y, (210, 180, 100)))
                    arr.remove_from_sprite_lists()
                    if self.boss and self.boss.hp <= 0:
                        self._kill_boss()

            # Boss contact damage
            if self.boss and arcade.check_for_collision(self.boss, self.player):
                self.player.hp = max(0, self.player.hp - int(20 * dt))

        # --- regular enemies ---
        else:
            for enemy in list(self.enemies):
                enemy.move_toward(self.player.center_x, self.player.center_y, dt)

                for proj in list(self.projectiles):
                    if arcade.check_for_collision(proj, enemy):
                        aff = AFFINITY.get(enemy.tile_type)
                        dmg = int(proj.damage * 1.5) if proj.ability == aff else proj.damage
                        enemy.hp -= dmg
                        for _ in range(8):
                            self.particles.append(
                                Particle(proj.center_x, proj.center_y,
                                         ABILITIES[proj.ability]["color"]))
                        if not proj.piercing:
                            proj.remove_from_sprite_lists()
                        if enemy.hp <= 0:
                            self._kill_enemy(enemy)
                        break

                for arr in list(self.arrows):
                    if arcade.check_for_collision(arr, enemy):
                        enemy.hp -= arr.damage
                        for _ in range(5):
                            self.particles.append(
                                Particle(arr.center_x, arr.center_y, (210, 180, 100)))
                        arr.remove_from_sprite_lists()
                        if enemy.hp <= 0:
                            self._kill_enemy(enemy)
                        break

                if arcade.check_for_collision(enemy, self.player):
                    self.player.hp = max(0, self.player.hp - int(enemy.contact_dmg * dt))

            # Spawn timer
            self.spawn_timer += dt
            if self.spawn_timer >= self.stage_mgr.spawn_interval():
                self.spawn_timer = 0.0
                self._spawn_enemy()

        # --- swings / particles / messages ---
        for sw in self.swings: sw.update(dt)
        self.swings = [s for s in self.swings if s.alive]
        for p in self.particles: p.update(dt)
        self.particles = [p for p in self.particles if p.alive]
        self.messages  = [[m, t - dt] for m, t in self.messages if t - dt > 0]

    def _boss_fire(self):
        b = self.boss
        px, py = self.player.center_x, self.player.center_y
        shots  = b.choose_attack()
        spread_angles = [0] if len(shots) == 1 else \
                        [-20, 0, 20] if len(shots) == 3 else \
                        [-40, -20, 0, 20, 40]
        base_nx, base_ny = norm(px - b.center_x, py - b.center_y)
        base_ang = math.degrees(math.atan2(base_ny, base_nx))

        for idx, (move_key, _, _) in enumerate(shots):
            ang = base_ang + spread_angles[idx % len(spread_angles)]
            rad = math.radians(ang)
            nx, ny = math.cos(rad), math.sin(rad)
            m   = BOSS_MOVES[move_key]
            spd = m["speed"]
            bp  = Projectile(b.center_x, b.center_y,
                              nx * spd, ny * spd, move_key, "boss")
            self.boss_projs.append(bp)

    # ── input ─────────────────────────────────────────────────────────────────

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_x, self.mouse_y = x, y

    def on_mouse_press(self, x, y, button, modifiers):
        if self.shop_open: return
        if button == arcade.MOUSE_BUTTON_LEFT:
            if self.player.weapon == "sword":
                self._sword_attack()
            else:
                self._bow_shoot()
        elif button == arcade.MOUSE_BUTTON_RIGHT:
            self._cast_ability()

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = True
        if key in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = True
        if key in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = True
        if key in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = True

        if key == arcade.key.KEY_1: self._key_action(0)
        if key == arcade.key.KEY_2: self._key_action(1)
        if key == arcade.key.KEY_3: self._key_action(2)
        if key == arcade.key.KEY_4: self._key_action(3)
        if key == arcade.key.KEY_5: self._key_action(4)

        if key == arcade.key.Q:
            self.player.weapon = "bow" if self.player.weapon == "sword" else "sword"
            self._msg(f"Switched to {self.player.weapon.capitalize()}!", 1.2)

        if key == arcade.key.B:
            self.shop_open = not self.shop_open

        if key == arcade.key.E and not self.shop_open:
            self.game_map.reveal(self.player.center_x, self.player.center_y, radius=4)
            self._msg("You sketch the area into your atlas...", 1.4)

        if key == arcade.key.ESCAPE:
            arcade.exit()

    def _key_action(self, idx):
        if self.shop_open:
            # Handled by checking modifiers: no modifier = sword, shift = bow
            # We'll just do sword for 1-5, bow for... actually let's check key name
            # We resolve this by using the last pressed state
            pass
        else:
            if idx < len(ABILITY_KEYS):
                self.player.ability_idx = idx

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = False
        if key in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = False
        if key in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = False
        if key in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = False

    def on_text(self, text):
        """Handle shop purchases: type s1-s5 for swords, b1-b5 for bows."""
        if not self.shop_open:
            return
        t = text.lower()
        if len(t) == 2 and t[0] in ("s", "b") and t[1].isdigit():
            slot = int(t[1]) - 1
            if t[0] == "s":
                msg = self.shop.try_buy_sword(slot, self.player)
            else:
                msg = self.shop.try_buy_bow(slot, self.player)
            if msg:
                self._msg(msg, 2.0)


# ─────────────────────────────────────────────────────────────────────────────
def main():
    window = CartomancerGame()
    window.setup()
    arcade.run()

if __name__ == "__main__":
    main()
