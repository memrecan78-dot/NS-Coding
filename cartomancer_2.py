"""
CARTOMANCER - Starter Project
==============================
Controls:
  WASD / Arrow keys  - Move
  1 / 2 / 3          - Select spell (Fire / Ice / Lightning)
  SPACE              - Cast selected spell
  E                  - Interact / reveal map tile
  ESC                - Quit

Install dependency:
  pip install arcade
"""

import arcade
import math
import random

# --- Constants ---
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
SCREEN_TITLE = "Cartomancer"

TILE_SIZE = 64
MAP_COLS = 20
MAP_ROWS = 14

PLAYER_SPEED = 200
SPELL_SPEED = 400

# Elemental colors
SPELL_COLORS = {
    "fire":      arcade.color.ORANGE_RED,
    "ice":       arcade.color.LIGHT_BLUE,
    "lightning": arcade.color.YELLOW,
}

SPELL_NAMES = ["fire", "ice", "lightning"]

# Tile types
TILE_UNKNOWN  = 0  # unexplored (black fog)
TILE_GRASS    = 1
TILE_LAVA     = 2
TILE_ICE      = 3
TILE_STORM    = 4

TILE_COLORS = {
    TILE_GRASS:   (60,  120,  60),
    TILE_LAVA:    (180,  60,  20),
    TILE_ICE:     (160, 210, 230),
    TILE_STORM:   (80,   80, 120),
}

ELEMENTAL_AFFINITY = {
    # tile_type : spell that deals bonus damage here
    TILE_LAVA:  "ice",
    TILE_ICE:   "fire",
    TILE_STORM: "lightning",
    TILE_GRASS: None,
}


# ─────────────────────────────────────────────
#  Helper: simple circle sprite
# ─────────────────────────────────────────────
def make_circle_sprite(radius: int, color) -> arcade.SpriteCircle:
    return arcade.SpriteCircle(radius, color)


# ─────────────────────────────────────────────
#  Spell projectile
# ─────────────────────────────────────────────
class Spell(arcade.SpriteCircle):
    def __init__(self, x, y, dx, dy, element: str):
        color = SPELL_COLORS[element]
        super().__init__(8, color)
        self.center_x = x
        self.center_y = y
        self.change_x = dx
        self.change_y = dy
        self.element  = element
        self.lifetime = 1.5   # seconds before disappearing

    def update_lifetime(self, delta_time):
        self.lifetime -= delta_time
        if self.lifetime <= 0:
            self.remove_from_sprite_lists()


# ─────────────────────────────────────────────
#  Enemy
# ─────────────────────────────────────────────
class Enemy(arcade.SpriteCircle):
    def __init__(self, x, y, tile_type: int):
        # Color based on home tile
        color = TILE_COLORS.get(tile_type, (150, 50, 50))
        # Make enemies a darker shade
        color = tuple(max(0, c - 60) for c in color)
        super().__init__(18, color)
        self.center_x  = x
        self.center_y  = y
        self.tile_type = tile_type
        self.max_hp    = 40
        self.hp        = 40
        self.speed     = random.uniform(40, 80)

    def move_toward(self, px, py, delta_time):
        dx = px - self.center_x
        dy = py - self.center_y
        dist = math.hypot(dx, dy)
        if dist > 5:
            self.center_x += (dx / dist) * self.speed * delta_time
            self.center_y += (dy / dist) * self.speed * delta_time

    def draw_hp_bar(self):
        bar_w = 36
        bar_h = 5
        x = self.center_x - bar_w / 2
        y = self.center_y + 24
        # background
        arcade.draw_lrbt_rectangle_filled(x, x + bar_w, y, y + bar_h, arcade.color.DARK_RED)
        # fill
        fill = bar_w * (self.hp / self.max_hp)
        if fill > 0:
            arcade.draw_lrbt_rectangle_filled(x, x + fill, y, y + bar_h, arcade.color.LIME_GREEN)


# ─────────────────────────────────────────────
#  Player
# ─────────────────────────────────────────────
class Player(arcade.SpriteCircle):
    def __init__(self):
        super().__init__(20, arcade.color.CORNFLOWER_BLUE)
        self.center_x  = SCREEN_WIDTH  // 2
        self.center_y  = SCREEN_HEIGHT // 2
        self.max_hp    = 100
        self.hp        = 100
        self.xp        = 0
        self.level     = 1
        self.xp_to_next = 100
        self.spell_idx  = 0   # 0=fire, 1=ice, 2=lightning
        # Movement flags
        self.moving_up    = False
        self.moving_down  = False
        self.moving_left  = False
        self.moving_right = False

    @property
    def current_spell(self):
        return SPELL_NAMES[self.spell_idx]

    def gain_xp(self, amount):
        self.xp += amount
        if self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.xp_to_next = int(self.xp_to_next * 1.5)
            self.max_hp += 20
            self.hp = min(self.hp + 20, self.max_hp)
            return True   # levelled up!
        return False

    def update_movement(self, delta_time):
        self.change_x = 0
        self.change_y = 0
        if self.moving_right: self.change_x =  PLAYER_SPEED
        if self.moving_left:  self.change_x = -PLAYER_SPEED
        if self.moving_up:    self.change_y =  PLAYER_SPEED
        if self.moving_down:  self.change_y = -PLAYER_SPEED
        # Normalise diagonal
        if self.change_x and self.change_y:
            self.change_x *= 0.707
            self.change_y *= 0.707
        self.center_x = max(20, min(SCREEN_WIDTH  - 20, self.center_x + self.change_x * delta_time))
        self.center_y = max(20, min(SCREEN_HEIGHT - 20, self.center_y + self.change_y * delta_time))


# ─────────────────────────────────────────────
#  Map
# ─────────────────────────────────────────────
class GameMap:
    def __init__(self):
        self.cols = MAP_COLS
        self.rows = MAP_ROWS
        self.tiles    = [[TILE_GRASS] * MAP_COLS for _ in range(MAP_ROWS)]
        self.explored = [[False]      * MAP_COLS for _ in range(MAP_ROWS)]
        self._generate()

    def _generate(self):
        special_types = [TILE_LAVA, TILE_ICE, TILE_STORM]
        for r in range(self.rows):
            for c in range(self.cols):
                roll = random.random()
                if roll < 0.12:
                    self.tiles[r][c] = random.choice(special_types)
                else:
                    self.tiles[r][c] = TILE_GRASS
        # Always start area explored + grass
        for r in range(4, 8):
            for c in range(8, 12):
                self.tiles[r][c]    = TILE_GRASS
                self.explored[r][c] = True

    def reveal_around(self, px, py, radius=2):
        """Reveal tiles near pixel position px,py."""
        col = int(px // TILE_SIZE)
        row = int(py // TILE_SIZE)
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                r, c = row + dr, col + dc
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    self.explored[r][c] = True

    def tile_at_pixel(self, px, py) -> int:
        col = int(px // TILE_SIZE)
        row = int(py // TILE_SIZE)
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.tiles[row][col]
        return TILE_GRASS

    def draw(self):
        for r in range(self.rows):
            for c in range(self.cols):
                x = c * TILE_SIZE + TILE_SIZE // 2
                y = r * TILE_SIZE + TILE_SIZE // 2
                left   = c * TILE_SIZE
                right  = left + TILE_SIZE
                bottom = r * TILE_SIZE
                top    = bottom + TILE_SIZE
                if not self.explored[r][c]:
                    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (10, 10, 20))
                else:
                    color = TILE_COLORS[self.tiles[r][c]]
                    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, color)
                    # Grid line
                    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (0, 0, 0, 40), border_width=1)


# ─────────────────────────────────────────────
#  Particle effect (simple)
# ─────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        self.x  = x
        self.y  = y
        self.dx = random.uniform(-80, 80)
        self.dy = random.uniform(-80, 80)
        self.color    = color
        self.lifetime = random.uniform(0.3, 0.7)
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
        r, g, b = self.color[:3]
        arcade.draw_circle_filled(self.x, self.y, 4, (r, g, b, alpha))


# ─────────────────────────────────────────────
#  Main Game Window
# ─────────────────────────────────────────────
class CartomancerGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        self.background_color = (15, 15, 25)

    def setup(self):
        self.game_map     = GameMap()
        self.player       = Player()
        self.player_list  = arcade.SpriteList()
        self.player_list.append(self.player)
        self.spells       = arcade.SpriteList()
        self.enemies      = arcade.SpriteList()
        self.particles: list[Particle] = []
        self.messages: list[tuple[str, float]] = []  # (text, ttl)
        self.score      = 0
        self.spell_cooldown = 0.0

        # Reveal starting area
        self.game_map.reveal_around(self.player.center_x, self.player.center_y, radius=3)

        # Spawn initial enemies
        for _ in range(8):
            self._spawn_enemy()

    def _spawn_enemy(self):
        # Spawn away from player
        for _ in range(20):
            c = random.randint(0, MAP_COLS - 1)
            r = random.randint(0, MAP_ROWS - 1)
            x = c * TILE_SIZE + TILE_SIZE // 2
            y = r * TILE_SIZE + TILE_SIZE // 2
            if math.hypot(x - self.player.center_x, y - self.player.center_y) > 200:
                tile = self.game_map.tiles[r][c]
                e = Enemy(x, y, tile)
                self.enemies.append(e)
                return

    def _add_message(self, text: str, duration=2.0):
        self.messages.append([text, duration])

    def on_draw(self):
        self.clear()

        # Map
        self.game_map.draw()

        # Spells
        self.spells.draw()

        # Enemies + HP bars
        self.enemies.draw()
        for e in self.enemies:
            e.draw_hp_bar()

        # Player
        self.player_list.draw()
        # Glow ring showing selected element
        arcade.draw_circle_outline(
            self.player.center_x, self.player.center_y, 26,
            SPELL_COLORS[self.player.current_spell], border_width=2
        )

        # Particles
        for p in self.particles:
            p.draw()

        # HUD
        self._draw_hud()

        # Floating messages
        for i, (msg, _) in enumerate(self.messages):
            arcade.draw_text(msg,
                SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60 + i * 28,
                arcade.color.WHITE, 18, anchor_x="center", anchor_y="center",
                bold=True)

    def _draw_hud(self):
        pad = 12
        # HP bar
        bar_w = 160
        arcade.draw_lrbt_rectangle_filled(pad, pad + bar_w, SCREEN_HEIGHT - 28, SCREEN_HEIGHT - 14, arcade.color.DARK_RED)
        hp_fill = bar_w * (self.player.hp / self.player.max_hp)
        arcade.draw_lrbt_rectangle_filled(pad, pad + hp_fill, SCREEN_HEIGHT - 28, SCREEN_HEIGHT - 14, arcade.color.LIME_GREEN)
        arcade.draw_text(f"HP {self.player.hp}/{self.player.max_hp}", pad + 4, SCREEN_HEIGHT - 27, arcade.color.WHITE, 11)

        # XP bar
        xp_fill = bar_w * (self.player.xp / self.player.xp_to_next)
        arcade.draw_lrbt_rectangle_filled(pad, pad + bar_w, SCREEN_HEIGHT - 44, SCREEN_HEIGHT - 32, (40, 40, 100))
        arcade.draw_lrbt_rectangle_filled(pad, pad + xp_fill, SCREEN_HEIGHT - 44, SCREEN_HEIGHT - 32, (120, 80, 220))
        arcade.draw_text(f"LVL {self.player.level}  XP {self.player.xp}/{self.player.xp_to_next}",
                         pad + 4, SCREEN_HEIGHT - 43, arcade.color.WHITE, 11)

        # Spell selector
        for i, spell in enumerate(SPELL_NAMES):
            sx = pad + i * 90
            sy = pad
            selected = (i == self.player.spell_idx)
            bg = (60, 60, 60) if not selected else (90, 90, 30)
            arcade.draw_lrbt_rectangle_filled(sx, sx + 80, sy, sy + 34, bg)
            border_color = SPELL_COLORS[spell] if selected else (80, 80, 80)
            arcade.draw_lrbt_rectangle_outline(sx, sx + 80, sy, sy + 34, border_color, border_width=2)
            arcade.draw_text(f"[{i+1}] {spell.capitalize()}", sx + 6, sy + 9,
                             SPELL_COLORS[spell], 12, bold=selected)

        # Score
        arcade.draw_text(f"Score: {self.score}", SCREEN_WIDTH - 140, SCREEN_HEIGHT - 28,
                         arcade.color.WHITE, 14)

        # Tile info
        tile = self.game_map.tile_at_pixel(self.player.center_x, self.player.center_y)
        tile_names = {TILE_GRASS: "Grassland", TILE_LAVA: "Lava Fields",
                      TILE_ICE: "Frozen Wastes", TILE_STORM: "Stormlands"}
        affinity = ELEMENTAL_AFFINITY.get(tile)
        tile_label = tile_names.get(tile, "Unknown")
        info = f"Zone: {tile_label}"
        if affinity:
            info += f"  |  Weak to: {affinity.capitalize()}"
        arcade.draw_text(info, SCREEN_WIDTH // 2, 14, arcade.color.LIGHT_GRAY, 13, anchor_x="center")

        # Controls hint (faded)
        arcade.draw_text("WASD: move   SPACE: cast   1/2/3: spell   E: explore",
                         SCREEN_WIDTH // 2, SCREEN_HEIGHT - 16, (120, 120, 120), 11, anchor_x="center")

    def on_update(self, delta_time):
        self.player.update_movement(delta_time)

        # Auto-reveal map as player moves
        self.game_map.reveal_around(self.player.center_x, self.player.center_y, radius=2)

        # Spell cooldown
        self.spell_cooldown = max(0, self.spell_cooldown - delta_time)

        # Update spells
        for spell in list(self.spells):
            spell.center_x += spell.change_x * delta_time
            spell.center_y += spell.change_y * delta_time
            spell.update_lifetime(delta_time)

        # Update enemies
        for enemy in list(self.enemies):
            enemy.move_toward(self.player.center_x, self.player.center_y, delta_time)

            # Check spell hits
            for spell in list(self.spells):
                if arcade.check_for_collision(spell, enemy):
                    # Bonus damage on matching tile
                    affinity = ELEMENTAL_AFFINITY.get(enemy.tile_type)
                    dmg = 20 if spell.element == affinity else 10
                    enemy.hp -= dmg
                    # Spawn particles
                    for _ in range(8):
                        self.particles.append(Particle(
                            spell.center_x, spell.center_y,
                            SPELL_COLORS[spell.element]
                        ))
                    spell.remove_from_sprite_lists()
                    if enemy.hp <= 0:
                        xp_gain = 30 + self.player.level * 5
                        levelled = self.player.gain_xp(xp_gain)
                        self.score += 10 * self.player.level
                        for _ in range(16):
                            self.particles.append(Particle(
                                enemy.center_x, enemy.center_y, (220, 180, 60)
                            ))
                        enemy.remove_from_sprite_lists()
                        if levelled:
                            self._add_message(f"LEVEL UP!  Now level {self.player.level}!", 2.5)
                        # Respawn a new enemy
                        self._spawn_enemy()
                    break

            # Enemy damages player on contact
            if arcade.check_for_collision(enemy, self.player):
                self.player.hp -= int(15 * delta_time)
                self.player.hp = max(0, self.player.hp)

        # Update particles
        self.particles = [p for p in self.particles if p.alive]
        for p in self.particles:
            p.update(delta_time)

        # Update messages
        self.messages = [[m, t - delta_time] for m, t in self.messages if t - delta_time > 0]

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = True
        if key in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = True
        if key in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = True
        if key in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = True

        if key == arcade.key.KEY_1: self.player.spell_idx = 0
        if key == arcade.key.KEY_2: self.player.spell_idx = 1
        if key == arcade.key.KEY_3: self.player.spell_idx = 2

        if key == arcade.key.SPACE:
            self._cast_spell()

        if key == arcade.key.E:
            self.game_map.reveal_around(self.player.center_x, self.player.center_y, radius=4)
            self._add_message("You sketch the area into your atlas...", 1.5)

        if key == arcade.key.ESCAPE:
            arcade.exit()

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.UP):    self.player.moving_up    = False
        if key in (arcade.key.S, arcade.key.DOWN):  self.player.moving_down  = False
        if key in (arcade.key.A, arcade.key.LEFT):  self.player.moving_left  = False
        if key in (arcade.key.D, arcade.key.RIGHT): self.player.moving_right = False

    def on_mouse_press(self, x, y, button, modifiers):
        """Also allow casting toward mouse cursor."""
        if button == arcade.MOUSE_BUTTON_LEFT:
            self._cast_spell_toward(x, y)

    def _cast_spell(self):
        """Cast spell in the direction the player is moving, or upward as default."""
        dx = self.player.change_x or 0
        dy = self.player.change_y or 1
        dist = math.hypot(dx, dy) or 1
        self._fire_spell(dx / dist, dy / dist)

    def _cast_spell_toward(self, tx, ty):
        dx = tx - self.player.center_x
        dy = ty - self.player.center_y
        dist = math.hypot(dx, dy) or 1
        self._fire_spell(dx / dist, dy / dist)

    def _fire_spell(self, nx, ny):
        if self.spell_cooldown > 0:
            return
        self.spell_cooldown = 0.25
        spell = Spell(
            self.player.center_x,
            self.player.center_y,
            nx * SPELL_SPEED,
            ny * SPELL_SPEED,
            self.player.current_spell,
        )
        self.spells.append(spell)


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────
def main():
    window = CartomancerGame()
    window.setup()
    arcade.run()


if __name__ == "__main__":
    main()
