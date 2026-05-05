"""
CARTOMANCER
===========
Controls:
  WASD / Arrow keys  — Move
  Left Click         — Sword attack (toward cursor)
  Right Click        — Cast selected ability (toward cursor)
  1 / 2 / 3          — Select ability  (Fireball / Ice Spikes / Lightning Strike)
  B                  — Open / close shop
  E                  — Reveal map
  ESC                — Quit

Install:
  pip install arcade
"""

import arcade
import math
import random

# ── Screen ───────────────────────────────────────────────────────────────────
SCREEN_W = 1024
SCREEN_H = 700
TITLE    = "Cartomancer"

# ── Map ──────────────────────────────────────────────────────────────────────
TILE = 64
COLS = 16
ROWS = 11

# ── Gameplay ──────────────────────────────────────────────────────────────────
PLAYER_SPEED   = 210
PROJ_SPEED     = 440
MAX_ENEMIES    = 5
SPAWN_INTERVAL = 4.0

# ── Tile types ────────────────────────────────────────────────────────────────
T_GRASS = 1
T_LAVA  = 2
T_ICE   = 3
T_STORM = 4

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
        "label":    "Fireball",
        "color":    (255, 80, 20),
        "radius":   12,
        "damage":   45,
        "cooldown": 0.8,
        "speed":    PROJ_SPEED,
        "lifetime": 1.6,
        "piercing": False,
    },
    "ice": {
        "label":    "Ice Spikes",
        "color":    (120, 210, 255),
        "radius":   8,
        "damage":   35,
        "cooldown": 0.5,
        "speed":    PROJ_SPEED * 1.2,
        "lifetime": 1.2,
        "piercing": True,
    },
    "lightning": {
        "label":    "Lightning",
        "color":    (255, 240, 60),
        "radius":   10,
        "damage":   60,
        "cooldown": 1.4,
        "speed":    PROJ_SPEED * 1.6,
        "lifetime": 0.7,
        "piercing": False,
    },
}
ABILITY_KEYS = ["fire", "ice", "lightning"]

# ── Sword tiers ───────────────────────────────────────────────────────────────
SWORDS = [
    {"name": "Rusty Sword",     "damage": 15, "range": 60,  "price": 0  },
    {"name": "Iron Sword",      "damage": 25, "range": 70,  "price": 80 },
    {"name": "Silver Sword",    "damage": 40, "range": 80,  "price": 200},
    {"name": "Enchanted Blade", "damage": 60, "range": 90,  "price": 450},
    {"name": "Dragon Fang",     "damage": 90, "range": 100, "price": 900},
]


# ─────────────────────────────────────────────────────────────────────────────
#  Projectile
# ─────────────────────────────────────────────────────────────────────────────
class Projectile(arcade.SpriteCircle):
    def __init__(self, x, y, dx, dy, ability_key):
        a = ABILITIES[ability_key]
        super().__init__(a["radius"], a["color"])
        self.center_x = x
        self.center_y = y
        self.vel_x    = dx
        self.vel_y    = dy
        self.ability  = ability_key
        self.damage   = a["damage"]
        self.lifetime = a["lifetime"]
        self.piercing = a["piercing"]

    def tick(self, dt):
        self.center_x += self.vel_x * dt
        self.center_y += self.vel_y * dt
        self.lifetime  -= dt
        if self.lifetime <= 0:
            self.remove_from_sprite_lists()


# ─────────────────────────────────────────────────────────────────────────────
#  Sword swing visual
# ─────────────────────────────────────────────────────────────────────────────
class SwordSwing:
    def __init__(self, cx, cy, angle_deg, reach):
        self.cx       = cx
        self.cy       = cy
        self.angle    = angle_deg
        self.reach    = reach
        self.lifetime = 0.14
        self.age      = 0

    def update(self, dt):
        self.age += dt

    @property
    def alive(self):
        return self.age < self.lifetime

    def draw(self):
        alpha = max(0, int(220 * (1 - self.age / self.lifetime)))
        for off in range(-40, 41, 8):
            rad = math.radians(self.angle + off)
            ex  = self.cx + math.cos(rad) * self.reach
            ey  = self.cy + math.sin(rad) * self.reach
            arcade.draw_line(self.cx, self.cy, ex, ey, (220, 220, 140, alpha), 3)


# ─────────────────────────────────────────────────────────────────────────────
#  Particle
# ─────────────────────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        self.x  = x + random.uniform(-8, 8)
        self.y  = y + random.uniform(-8, 8)
        self.dx = random.uniform(-90, 90)
        self.dy = random.uniform(-90, 90)
        self.color    = color[:3]
        self.lifetime = random.uniform(0.25, 0.55)
        self.age      = 0

    def update(self, dt):
        self.x   += self.dx * dt
        self.y   += self.dy * dt
        self.age += dt

    @property
    def alive(self):
        return self.age < self.lifetime

    def draw(self):
        alpha = max(0, min(255, int(255 * (1 - self.age / self.lifetime))))
        r, g, b = self.color
        arcade.draw_circle_filled(self.x, self.y, 4, (r, g, b, alpha))


# ─────────────────────────────────────────────────────────────────────────────
#  Enemy
# ─────────────────────────────────────────────────────────────────────────────
class Enemy(arcade.SpriteCircle):
    def __init__(self, x, y, tile_type, level):
        base  = TILE_COLORS.get(tile_type, (140, 40, 40))
        color = tuple(max(0, c - 55) for c in base)
        super().__init__(18, color)
        self.center_x  = x
        self.center_y  = y
        self.tile_type = tile_type
        scale          = 1 + (level - 1) * 0.15
        self.max_hp    = int(40 * scale)
        self.hp        = self.max_hp
        self.speed     = random.uniform(45, 85) * min(scale, 2.5)
        self.coin_drop = random.randint(3, 8) + level

    def move_toward(self, px, py, dt):
        dx   = px - self.center_x
        dy   = py - self.center_y
        dist = math.hypot(dx, dy)
        if dist > 5:
            self.center_x += (dx / dist) * self.speed * dt
            self.center_y += (dy / dist) * self.speed * dt

    def draw_hp_bar(self):
        bw, bh = 36, 5
        x = self.center_x - bw / 2
        y = self.center_y + 24
        arcade.draw_lrbt_rectangle_filled(x, x + bw, y, y + bh, (100, 0, 0))
        fill = bw * max(0, self.hp / self.max_hp)
        if fill > 0:
            arcade.draw_lrbt_rectangle_filled(x, x + fill, y, y + bh, (60, 210, 60))


# ─────────────────────────────────────────────────────────────────────────────
#  Player
# ─────────────────────────────────────────────────────────────────────────────
class Player(arcade.SpriteCircle):
    def __init__(self):
        super().__init__(20, (80, 130, 220))
        self.center_x = SCREEN_W // 2
        self.center_y = SCREEN_H // 2
        self.max_hp   = 120
        self.hp       = 120
        self.xp       = 0
        self.level    = 1
        self.xp_next  = 100
        self.coins    = 0
        self.sword_tier  = 0
        self.ability_idx = 0
        self.ab_cooldowns = {k: 0.0 for k in ABILITY_KEYS}
        self.sword_cd     = 0.0
        self.moving_up = self.moving_down = self.moving_left = self.moving_right = False

    @property
    def sword(self):
        return SWORDS[self.sword_tier]

    @property
    def current_ability(self):
        return ABILITY_KEYS[self.ability_idx]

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
        cx, cy = 0, 0
        if self.moving_right: cx =  PLAYER_SPEED
        if self.moving_left:  cx = -PLAYER_SPEED
        if self.moving_up:    cy =  PLAYER_SPEED
        if self.moving_down:  cy = -PLAYER_SPEED
        if cx and cy:
            cx *= 0.707
            cy *= 0.707
        self.center_x = max(20, min(SCREEN_W - 20, self.center_x + cx * dt))
        self.center_y = max(20, min(SCREEN_H - 20, self.center_y + cy * dt))
        self.sword_cd = max(0, self.sword_cd - dt)
        for k in ABILITY_KEYS:
            self.ab_cooldowns[k] = max(0, self.ab_cooldowns[k] - dt)


# ─────────────────────────────────────────────────────────────────────────────
#  Shop
# ─────────────────────────────────────────────────────────────────────────────
class Shop:
    W = 420
    H = 340
    X = (SCREEN_W - W) // 2
    Y = (SCREEN_H - H) // 2

    def draw(self, player):
        arcade.draw_lrbt_rectangle_filled(self.X, self.X + self.W,
                                          self.Y, self.Y + self.H, (20, 20, 35))
        arcade.draw_lrbt_rectangle_outline(self.X, self.X + self.W,
                                           self.Y, self.Y + self.H,
                                           (180, 160, 60), border_width=3)
        arcade.draw_text("SHOP", self.X + self.W // 2, self.Y + self.H - 28,
                         (220, 190, 60), 22, anchor_x="center", bold=True)
        arcade.draw_text(f"Coins: {player.coins}",
                         self.X + self.W // 2, self.Y + self.H - 54,
                         (255, 220, 80), 15, anchor_x="center")

        for i, sword in enumerate(SWORDS):
            ry     = self.Y + self.H - 90 - i * 46
            owned  = (i == player.sword_tier)
            buyable = (not owned and i == player.sword_tier + 1
                       and player.coins >= sword["price"])
            bg     = (30, 70, 30) if owned else ((40, 40, 20) if buyable else (25, 25, 35))
            border = (60, 180, 60) if owned else ((200, 180, 60) if buyable else (70, 70, 90))
            arcade.draw_lrbt_rectangle_filled(self.X + 14, self.X + self.W - 14,
                                              ry - 18, ry + 22, bg)
            arcade.draw_lrbt_rectangle_outline(self.X + 14, self.X + self.W - 14,
                                               ry - 18, ry + 22, border, border_width=1)
            label = f"[{i+1}] {sword['name']}  DMG {sword['damage']}  RNG {sword['range']}"
            if owned:
                label += "   EQUIPPED"
            elif i < player.sword_tier:
                label += "   (owned)"
            else:
                label += f"   Cost: {sword['price']} coins"
            arcade.draw_text(label, self.X + 24, ry, (210, 210, 210), 13)

        arcade.draw_text("Press 1-5 to buy  |  B to close",
                         self.X + self.W // 2, self.Y + 12,
                         (120, 120, 120), 12, anchor_x="center")

    def try_buy(self, slot, player):
        if slot >= len(SWORDS):
            return None
        sword = SWORDS[slot]
        if slot == player.sword_tier:
            return "Already equipped!"
        if slot < player.sword_tier:
            return "You already own a better sword."
        if slot > player.sword_tier + 1:
            return "Buy the previous tier first."
        if player.coins < sword["price"]:
            return f"Need {sword['price'] - player.coins} more coins."
        player.coins      -= sword["price"]
        player.sword_tier  = slot
        return f"Equipped {sword['name']}!"


# ─────────────────────────────────────────────────────────────────────────────
#  Map
# ─────────────────────────────────────────────────────────────────────────────
class GameMap:
    def __init__(self):
        self.tiles    = [[T_GRASS] * COLS for _ in range(ROWS)]
        self.explored = [[False]   * COLS for _ in range(ROWS)]
        self._generate()

    def _generate(self):
        for r in range(ROWS):
            for c in range(COLS):
                if random.random() < 0.12:
                    self.tiles[r][c] = random.choice([T_LAVA, T_ICE, T_STORM])
        for r in range(3, 7):
            for c in range(6, 10):
                self.tiles[r][c]    = T_GRASS
                self.explored[r][c] = True

    def reveal(self, px, py, radius=2):
        col = int(px // TILE)
        row = int(py // TILE)
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                r, c = row + dr, col + dc
                if 0 <= r < ROWS and 0 <= c < COLS:
                    self.explored[r][c] = True

    def tile_at(self, px, py):
        c, r = int(px // TILE), int(py // TILE)
        if 0 <= r < ROWS and 0 <= c < COLS:
            return self.tiles[r][c]
        return T_GRASS

    def draw(self):
        for r in range(ROWS):
            for c in range(COLS):
                l  = c * TILE;  ri = l + TILE
                b  = r * TILE;  t  = b + TILE
                if not self.explored[r][c]:
                    arcade.draw_lrbt_rectangle_filled(l, ri, b, t, (10, 10, 20))
                else:
                    arcade.draw_lrbt_rectangle_filled(l, ri, b, t, TILE_COLORS[self.tiles[r][c]])
                    arcade.draw_lrbt_rectangle_outline(l, ri, b, t, (0, 0, 0, 35), border_width=1)


# ─────────────────────────────────────────────────────────────────────────────
#  Main window
# ─────────────────────────────────────────────────────────────────────────────
class CartomancerGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_W, SCREEN_H, TITLE)
        self.background_color = (15, 15, 25)

    def setup(self):
        self.game_map    = GameMap()
        self.player      = Player()
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)
        self.projectiles = arcade.SpriteList()
        self.enemies     = arcade.SpriteList()
        self.particles   = []
        self.swings      = []
        self.messages    = []
        self.shop        = Shop()
        self.shop_open   = False
        self.spawn_timer = 0.0
        self.score       = 0
        self.mouse_x     = SCREEN_W // 2
        self.mouse_y     = SCREEN_H // 2

        self.game_map.reveal(self.player.center_x, self.player.center_y, radius=3)
        for _ in range(4):
            self._spawn_enemy()

    # ── helpers ───────────────────────────────────────────────────────────────

    def _msg(self, text, ttl=2.0):
        self.messages.append([text, ttl])

    def _spawn_enemy(self):
        if len(self.enemies) >= MAX_ENEMIES:
            return
        for _ in range(30):
            c = random.randint(0, COLS - 1)
            r = random.randint(0, ROWS - 1)
            x = c * TILE + TILE // 2
            y = r * TILE + TILE // 2
            if math.hypot(x - self.player.center_x, y - self.player.center_y) > 220:
                tile = self.game_map.tiles[r][c]
                self.enemies.append(Enemy(x, y, tile, self.player.level))
                return

    def _dir_to_mouse(self):
        dx   = self.mouse_x - self.player.center_x
        dy   = self.mouse_y - self.player.center_y
        dist = math.hypot(dx, dy) or 1
        return dx / dist, dy / dist

    def _sword_attack(self):
        if self.player.sword_cd > 0:
            return
        self.player.sword_cd = 0.35
        s  = self.player.sword
        nx, ny = self._dir_to_mouse()
        angle  = math.degrees(math.atan2(ny, nx))
        self.swings.append(SwordSwing(self.player.center_x, self.player.center_y,
                                       angle, s["range"]))
        for enemy in list(self.enemies):
            dx   = enemy.center_x - self.player.center_x
            dy   = enemy.center_y - self.player.center_y
            dist = math.hypot(dx, dy)
            if dist <= s["range"] + 18:
                ea   = math.degrees(math.atan2(dy, dx))
                diff = abs((ea - angle + 180) % 360 - 180)
                if diff <= 45:
                    enemy.hp -= s["damage"]
                    for _ in range(6):
                        self.particles.append(
                            Particle(enemy.center_x, enemy.center_y, (220, 200, 80)))
                    if enemy.hp <= 0:
                        self._kill_enemy(enemy)

    def _cast_ability(self):
        key = self.player.current_ability
        if self.player.ab_cooldowns[key] > 0:
            return
        a  = ABILITIES[key]
        self.player.ab_cooldowns[key] = a["cooldown"]
        nx, ny = self._dir_to_mouse()
        self.projectiles.append(
            Projectile(self.player.center_x, self.player.center_y,
                       nx * a["speed"], ny * a["speed"], key))

    def _kill_enemy(self, enemy):
        levelled = self.player.gain_xp(25 + self.player.level * 5)
        self.player.coins += enemy.coin_drop
        self.score        += 10 * self.player.level
        for _ in range(14):
            self.particles.append(Particle(enemy.center_x, enemy.center_y, (220, 180, 50)))
        enemy.remove_from_sprite_lists()
        if levelled:
            self._msg(f"LEVEL UP!  Now level {self.player.level}!", 2.5)

    # ── draw ──────────────────────────────────────────────────────────────────

    def on_draw(self):
        self.clear()
        self.game_map.draw()
        self.projectiles.draw()
        self.enemies.draw()
        for e in self.enemies:
            e.draw_hp_bar()
        for sw in self.swings:
            sw.draw()
        self.player_list.draw()
        ab_color = ABILITIES[self.player.current_ability]["color"]
        arcade.draw_circle_outline(self.player.center_x, self.player.center_y,
                                   27, ab_color, border_width=2)
        for p in self.particles:
            p.draw()
        self._draw_hud()
        for i, (msg, _) in enumerate(self.messages):
            arcade.draw_text(msg, SCREEN_W // 2, SCREEN_H // 2 + 60 + i * 30,
                             (255, 255, 255), 18, anchor_x="center", bold=True)
        if self.shop_open:
            self.shop.draw(self.player)

    def _draw_hud(self):
        pad = 12
        bw  = 170

        # HP bar
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw, SCREEN_H - 30, SCREEN_H - 14, (100, 0, 0))
        hf = bw * max(0, self.player.hp / self.player.max_hp)
        arcade.draw_lrbt_rectangle_filled(pad, pad + hf, SCREEN_H - 30, SCREEN_H - 14, (60, 200, 60))
        arcade.draw_text(f"HP {self.player.hp}/{self.player.max_hp}",
                         pad + 4, SCREEN_H - 29, (255, 255, 255), 11)

        # XP bar
        arcade.draw_lrbt_rectangle_filled(pad, pad + bw, SCREEN_H - 46, SCREEN_H - 33, (30, 30, 90))
        xf = bw * (self.player.xp / self.player.xp_next)
        arcade.draw_lrbt_rectangle_filled(pad, pad + xf, SCREEN_H - 46, SCREEN_H - 33, (110, 70, 210))
        arcade.draw_text(f"LVL {self.player.level}  XP {self.player.xp}/{self.player.xp_next}",
                         pad + 4, SCREEN_H - 45, (255, 255, 255), 11)

        # Coins + sword
        arcade.draw_text(f"Coins: {self.player.coins}",
                         pad, SCREEN_H - 65, (255, 215, 0), 14, bold=True)
        arcade.draw_text(f"Sword: {self.player.sword['name']}  (DMG {self.player.sword['damage']})",
                         pad, SCREEN_H - 84, (200, 200, 200), 12)

        # Ability slots
        for i, key in enumerate(ABILITY_KEYS):
            a   = ABILITIES[key]
            sx  = pad + i * 118
            sy  = pad
            sel = (i == self.player.ability_idx)
            cd  = self.player.ab_cooldowns[key]
            bg  = (55, 55, 20) if sel else (40, 40, 40)
            arcade.draw_lrbt_rectangle_filled(sx, sx + 110, sy, sy + 38, bg)
            border = a["color"] if sel else (70, 70, 70)
            arcade.draw_lrbt_rectangle_outline(sx, sx + 110, sy, sy + 38,
                                               border, border_width=2)
            arcade.draw_text(f"[{i+1}] {a['label']}", sx + 6, sy + 20, a["color"], 12, bold=sel)
            arcade.draw_text(f"DMG {a['damage']}  CD {a['cooldown']}s",
                             sx + 6, sy + 5, (160, 160, 160), 10)
            if cd > 0:
                cdf = min(1.0, cd / a["cooldown"])
                arcade.draw_lrbt_rectangle_filled(sx, sx + int(110 * cdf), sy, sy + 38,
                                                  (0, 0, 0, 140))
                arcade.draw_text(f"{cd:.1f}s", sx + 38, sy + 12, (255, 255, 255), 13)

        # Score
        arcade.draw_text(f"Score: {self.score}",
                         SCREEN_W - 140, SCREEN_H - 30, (255, 255, 255), 14)

        # Zone + affinity
        tile  = self.game_map.tile_at(self.player.center_x, self.player.center_y)
        names = {T_GRASS: "Grassland", T_LAVA: "Lava Fields",
                 T_ICE: "Frozen Wastes", T_STORM: "Stormlands"}
        info  = f"Zone: {names.get(tile, '?')}"
        aff   = AFFINITY.get(tile)
        if aff:
            info += f"  |  Weak to: {aff.capitalize()}"
        arcade.draw_text(info, SCREEN_W // 2, 14, (160, 160, 160), 13, anchor_x="center")

        # Controls
        arcade.draw_text(
            "LClick: sword   RClick: cast ability   1/2/3: select   B: shop   E: explore",
            SCREEN_W // 2, SCREEN_H - 16, (90, 90, 90), 11, anchor_x="center")

    # ── update ────────────────────────────────────────────────────────────────

    def on_update(self, dt):
        if self.shop_open:
            return

        self.player.update_movement(dt)
        self.game_map.reveal(self.player.center_x, self.player.center_y, radius=2)

        for proj in list(self.projectiles):
            proj.tick(dt)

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

            if arcade.check_for_collision(enemy, self.player):
                self.player.hp = max(0, self.player.hp - int(12 * dt))

        self.spawn_timer += dt
        if self.spawn_timer >= SPAWN_INTERVAL:
            self.spawn_timer = 0.0
            self._spawn_enemy()

        for sw in self.swings:
            sw.update(dt)
        self.swings = [s for s in self.swings if s.alive]

        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

        self.messages = [[m, t - dt] for m, t in self.messages if t - dt > 0]

    # ── input ─────────────────────────────────────────────────────────────────

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_x = x
        self.mouse_y = y

    def on_mouse_press(self, x, y, button, modifiers):
        if self.shop_open:
            return
        if button == arcade.MOUSE_BUTTON_LEFT:
            self._sword_attack()
        elif button == arcade.MOUSE_BUTTON_RIGHT:
            self._cast_ability()

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = True
        if key in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = True
        if key in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = True
        if key in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = True

        if key == arcade.key.KEY_1: self._select_or_buy(0)
        if key == arcade.key.KEY_2: self._select_or_buy(1)
        if key == arcade.key.KEY_3: self._select_or_buy(2)
        if key == arcade.key.KEY_4: self._select_or_buy(3)
        if key == arcade.key.KEY_5: self._select_or_buy(4)

        if key == arcade.key.B:
            self.shop_open = not self.shop_open

        if key == arcade.key.E and not self.shop_open:
            self.game_map.reveal(self.player.center_x, self.player.center_y, radius=4)
            self._msg("You sketch the area into your atlas...", 1.5)

        if key == arcade.key.ESCAPE:
            arcade.exit()

    def _select_or_buy(self, idx):
        if self.shop_open:
            msg = self.shop.try_buy(idx, self.player)
            if msg:
                self._msg(msg, 2.0)
        else:
            if idx < len(ABILITY_KEYS):
                self.player.ability_idx = idx

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = False
        if key in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = False
        if key in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = False
        if key in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = False


# ─────────────────────────────────────────────────────────────────────────────
def main():
    window = CartomancerGame()
    window.setup()
    arcade.run()

if __name__ == "__main__":
    main()
