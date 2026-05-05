"""
CARTOMANCER  v6
===============
Controls:
  WASD / Arrows       — Move
  Left Click          — Attack (fast sword swing OR auto-aim bow)
  Right Click         — Cast selected elemental ability (auto-aims visible enemies)
  1 / 2 / 3           — Select + instantly fire elemental ability
  Q                   — Toggle weapon (Sword / Bow)
  4–9                 — Cast unlocked special abilities
  B                   — Shop  (TAB = switch pages; T/Y/U/I/O/P = buy specials on page 2)
  D / [Dungeon btn]   — Enter / exit dungeon
  N                   — Next dungeon floor (when floor cleared)
  E                   — Reveal map
  R                   — Restart (game over screen)
  ESC                 — Quit / close shop

Install:  pip install arcade
"""

import arcade, math, random

# ── Screen ───────────────────────────────────────────────────────────────────
SW, SH = 1280, 800
TITLE   = "Cartomancer"

# ── Map ──────────────────────────────────────────────────────────────────────
TILE = 64
COLS = 40
ROWS = 30
MAP_PX_W = COLS * TILE
MAP_PX_H = ROWS * TILE

# ── Gameplay ──────────────────────────────────────────────────────────────────
PLAYER_SPEED   = 230
PROJ_SPEED     = 460
BASE_SPAWN_INT = 2.0
BASE_ENEMY_CAP = 12

# ── Tile types ────────────────────────────────────────────────────────────────
T_GRASS, T_LAVA, T_ICE, T_STORM = 1, 2, 3, 4
TILE_COLORS = {T_GRASS:(55,110,55), T_LAVA:(170,55,15), T_ICE:(150,200,225), T_STORM:(75,75,115)}
AFFINITY    = {T_LAVA:"ice", T_ICE:"fire", T_STORM:"lightning", T_GRASS:None}

# ── Elemental abilities ───────────────────────────────────────────────────────
ELEM_AB = {
    "fire": {
        "label":"Fireball","color":(255,80,20),"radius":13,"damage":55,
        "cooldown":2.0,"speed":PROJ_SPEED,"lifetime":2.2,"piercing":False,"key":"1",
        "icon":"fireball",
    },
    "ice": {
        "label":"Ice Spikes","color":(120,210,255),"radius":8,"damage":40,
        "cooldown":1.2,"speed":PROJ_SPEED*1.25,"lifetime":1.5,"piercing":True,"key":"2",
        "icon":"ice",
    },
    "lightning": {
        "label":"Lightning","color":(255,240,60),"radius":11,"damage":75,
        "cooldown":3.5,"speed":PROJ_SPEED*1.8,"lifetime":0.6,"piercing":False,"key":"3",
        "icon":"lightning",
    },
}
ELEM_KEYS = ["fire","ice","lightning"]

# ── Boss moves ────────────────────────────────────────────────────────────────
BOSS_MOVES = {
    "slam":   {"label":"Ground Slam","color":(200,50,50), "radius":20,"damage":30,"speed":PROJ_SPEED*0.55,"lifetime":3.0},
    "volley": {"label":"Volley",     "color":(220,130,30),"radius":12,"damage":18,"speed":PROJ_SPEED*0.9, "lifetime":2.2},
    "beam":   {"label":"Dark Beam",  "color":(180,0,255), "radius":16,"damage":38,"speed":PROJ_SPEED*1.2, "lifetime":1.8},
    "nova":   {"label":"Death Nova", "color":(255,20,100),"radius":14,"damage":45,"speed":PROJ_SPEED*0.7, "lifetime":2.5},
}

# ── Sword tiers ───────────────────────────────────────────────────────────────
SWORDS = [
    {"name":"Rusty Sword",     "damage":35,  "range":65, "price":0,   "color":(140,120,100),"hilt":(100,80,60)},
    {"name":"Iron Sword",      "damage":60,  "range":75, "price":80,  "color":(180,185,195),"hilt":(120,90,60)},
    {"name":"Silver Sword",    "damage":95,  "range":85, "price":200, "color":(210,215,230),"hilt":(180,160,60)},
    {"name":"Enchanted Blade", "damage":145, "range":95, "price":450, "color":(120,200,255),"hilt":(200,120,200)},
    {"name":"Dragon Fang",     "damage":220, "range":108,"price":900, "color":(255,80,30),  "hilt":(200,40,20)},
]
BOWS = [
    {"name":"Wooden Bow",  "damage":20, "cooldown":0.45,"price":0,   "color":(160,110,60),"string":(200,180,120)},
    {"name":"Hunter's Bow","damage":36, "cooldown":0.32,"price":100, "color":(130,80,40), "string":(190,170,100)},
    {"name":"Elven Bow",   "damage":55, "cooldown":0.22,"price":260, "color":(60,180,80), "string":(160,255,160)},
    {"name":"Shadow Bow",  "damage":80, "cooldown":0.15,"price":550, "color":(80,60,120), "string":(160,120,255)},
    {"name":"Arcane Bow",  "damage":115,"cooldown":0.10,"price":1000,"color":(200,60,200),"string":(255,120,255)},
]

ARMOUR = [
    {"name":"Cloth Robe",      "defense":2,  "price":0,   "color":(160,140,120)},
    {"name":"Leather Armour",  "defense":5,  "price":120, "color":(140,90,50)},
    {"name":"Chain Mail",      "defense":10, "price":280, "color":(170,175,185)},
    {"name":"Plate Armour",    "defense":18, "price":500, "color":(200,210,220)},
    {"name":"Dragon Scale",    "defense":30, "price":950, "color":(80,200,120)},
]

# ── Special abilities ─────────────────────────────────────────────────────────
SPECIALS = {
    "clone":     {"label":"Shadow Clone",  "desc":"Summons a fighting clone (low HP)",       "color":(140,80,220), "price":150,"cooldown":12.0,"key":"4","buy_key":"T"},
    "vortex":    {"label":"Vortex",        "desc":"Crushes enemies into you — 120 dmg each", "color":(60,200,200), "price":200,"cooldown":14.0,"key":"5","buy_key":"Y"},
    "meteor":    {"label":"Meteor Strike", "desc":"5–8 meteors fall on enemies",             "color":(255,120,0),  "price":250,"cooldown":16.0,"key":"6","buy_key":"U"},
    "blizzard":  {"label":"Blizzard",      "desc":"Freezes all enemies solid for 6s",        "color":(180,230,255),"price":220,"cooldown":18.0,"key":"7","buy_key":"I"},
    "bloodlust": {"label":"Bloodlust",     "desc":"Kills heal 25 HP for 10s",                "color":(220,30,60),  "price":180,"cooldown":20.0,"key":"8","buy_key":"O"},
    "timewarp":  {"label":"Time Warp",     "desc":"Stops all enemies for 5s (you move free)","color":(200,200,60), "price":300,"cooldown":22.0,"key":"9","buy_key":"P"},
}
SPECIAL_KEYS = ["clone","vortex","meteor","blizzard","bloodlust","timewarp"]


# ─────────────────────────────────────────────────────────────────────────────
#  Utility
# ─────────────────────────────────────────────────────────────────────────────
def norm(dx,dy):
    d = math.hypot(dx,dy) or 1
    return dx/d, dy/d

def clamp(v,lo,hi): return max(lo,min(hi,v))


# ─────────────────────────────────────────────────────────────────────────────
#  Camera
# ─────────────────────────────────────────────────────────────────────────────
class Camera:
    def __init__(self): self.x=0.0; self.y=0.0
    def update(self,px,py):
        self.x=clamp(px-SW//2,0,MAP_PX_W-SW)
        self.y=clamp(py-SH//2,0,MAP_PX_H-SH)
    def w2s(self,wx,wy): return wx-self.x, wy-self.y
    def s2w(self,sx,sy): return sx+self.x, sy+self.y


# ─────────────────────────────────────────────────────────────────────────────
#  Weapon art helpers
# ─────────────────────────────────────────────────────────────────────────────
def draw_sword(sx, sy, sword_data, scale=1.0):
    """Draw a small sword icon at screen coords sx,sy."""
    c  = sword_data["color"]
    h  = sword_data["hilt"]
    L  = int(28 * scale)
    bw = int(5  * scale)
    # Blade
    arcade.draw_lrbt_rectangle_filled(sx-1, sx+bw, sy, sy+L, c)
    # Tip
    arcade.draw_triangle_filled(sx-1, sy+L, sx+bw, sy+L,
                                 sx+bw//2, sy+L+int(8*scale), c)
    # Guard
    arcade.draw_lrbt_rectangle_filled(sx-int(7*scale), sx+bw+int(7*scale),
                                       sy-2, sy+int(4*scale), h)
    # Grip
    arcade.draw_lrbt_rectangle_filled(sx+1, sx+bw-1,
                                       sy-int(10*scale), sy, (80,55,35))

def draw_bow(sx, sy, bow_data, scale=1.0):
    """Draw a small bow icon at screen coords sx,sy."""
    c  = bow_data["color"]
    sc = bow_data["string"]
    R  = int(22 * scale)
    # Bow arc (3 segments approximating a curve)
    pts = [(sx - R, sy),
           (sx - R//2, sy + R),
           (sx,        sy + R*2),
           (sx - R//2, sy + R*3),
           (sx - R,    sy + R*4)]
    for i in range(len(pts)-1):
        arcade.draw_line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], c, int(4*scale))
    # String
    arcade.draw_line(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1], sc, int(2*scale))
    # Arrow on string
    mid_y = pts[0][1] + (pts[-1][1]-pts[0][1])//2
    arcade.draw_line(sx-R+4, mid_y, sx+int(10*scale), mid_y, (210,180,100), int(2*scale))
    arcade.draw_triangle_filled(sx+int(10*scale), mid_y-2,
                                 sx+int(10*scale), mid_y+2,
                                 sx+int(16*scale), mid_y, (210,180,100))


def draw_ability_icon(sx, sy, key, size=28, t=0):
    """Draw a themed icon for each elemental ability."""
    if key == "fireball":
        # Fireball: layered orange/red/yellow circles with flicker
        flicker = math.sin(t * 8) * 3
        arcade.draw_circle_filled(sx, sy, int(size*0.55)+int(flicker), (255,60,10))
        arcade.draw_circle_filled(sx, sy, int(size*0.38), (255,140,20))
        arcade.draw_circle_filled(sx, sy, int(size*0.22), (255,230,80))
        # Flame wisps
        for a in [30,90,150,210,270,330]:
            rad = math.radians(a + t*40)
            fx = sx + math.cos(rad)*(size*0.5+flicker*0.5)
            fy = sy + math.sin(rad)*(size*0.5+flicker*0.5)
            arcade.draw_circle_filled(fx, fy, int(size*0.14), (255,100,0,180))
    elif key == "ice":
        # Ice spikes: hexagonal snowflake
        arcade.draw_circle_filled(sx, sy, int(size*0.2), (200,240,255))
        for a in range(0,360,60):
            rad = math.radians(a)
            ex = sx + math.cos(rad)*size*0.45
            ey = sy + math.sin(rad)*size*0.45
            arcade.draw_line(sx, sy, ex, ey, (160,220,255), 3)
            # Crossbars
            mid_x = sx + math.cos(rad)*size*0.28
            mid_y = sy + math.sin(rad)*size*0.28
            perp  = math.radians(a+90)
            arcade.draw_line(
                mid_x+math.cos(perp)*size*0.12, mid_y+math.sin(perp)*size*0.12,
                mid_x-math.cos(perp)*size*0.12, mid_y-math.sin(perp)*size*0.12,
                (180,230,255), 2)
    elif key == "lightning":
        # Lightning bolt zigzag
        pts = [
            (sx,        sy+size*0.5),
            (sx-size*0.2, sy+size*0.1),
            (sx+size*0.08, sy+size*0.1),
            (sx-size*0.22, sy-size*0.5),
            (sx+size*0.1, sy-size*0.02),
            (sx-size*0.08, sy-size*0.02),
            (sx,        sy+size*0.5),
        ]
        for i in range(len(pts)-1):
            arcade.draw_line(pts[i][0],pts[i][1],pts[i+1][0],pts[i+1][1],(255,240,60),3)
        # Glow core
        arcade.draw_circle_filled(sx, sy, int(size*0.12), (255,255,200,160))


# ─────────────────────────────────────────────────────────────────────────────
#  Projectile
# ─────────────────────────────────────────────────────────────────────────────
class Projectile(arcade.SpriteCircle):
    def __init__(self,wx,wy,dx,dy,key,source="player"):
        a = ELEM_AB[key] if source=="player" else BOSS_MOVES[key]
        super().__init__(a["radius"],a["color"])
        self.center_x=wx; self.center_y=wy
        self.vel_x=dx;    self.vel_y=dy
        self.ability=key; self.damage=a["damage"]
        self.lifetime=a["lifetime"]; self.piercing=a.get("piercing",False)
        self.source=source
    def tick(self,dt):
        self.center_x+=self.vel_x*dt; self.center_y+=self.vel_y*dt
        self.lifetime-=dt
        if self.lifetime<=0: self.remove_from_sprite_lists()

class Arrow(arcade.SpriteCircle):
    def __init__(self,wx,wy,dx,dy,damage):
        super().__init__(5,(210,180,100))
        self.center_x=wx; self.center_y=wy
        self.vel_x=dx;    self.vel_y=dy
        self.damage=damage; self.lifetime=2.0
    def tick(self,dt):
        self.center_x+=self.vel_x*dt; self.center_y+=self.vel_y*dt
        self.lifetime-=dt
        if self.lifetime<=0: self.remove_from_sprite_lists()

class Meteor:
    def __init__(self,wx,wy):
        self.wx=wx; self.wy=wy
        self.delay=random.uniform(0.3,1.2); self.age=0
        self.exploded=False; self.damage=80
    def update(self,dt): self.age+=dt
    @property
    def ready(self): return self.age>=self.delay
    def draw(self,cam):
        if self.exploded: return
        sx,sy=cam.w2s(self.wx,self.wy)
        if not(-60<sx<SW+60 and -60<sy<SH+60): return
        alpha=max(40,int(200*(self.age/self.delay)))
        arcade.draw_circle_outline(sx,sy,30,(255,80,0,alpha),border_width=3)
        if self.ready: arcade.draw_circle_filled(sx,sy,22,(255,120,20))

class SwordSwing:
    """Animated slash arc — sweeps from -50° to +50° around the aim direction."""
    def __init__(self,wx,wy,angle,reach):
        self.wx=wx; self.wy=wy; self.angle=angle; self.reach=reach
        self.lifetime=0.18; self.age=0
    def update(self,dt): self.age+=dt
    @property
    def alive(self): return self.age<self.lifetime
    def draw(self,cam):
        prog=self.age/self.lifetime  # 0→1
        alpha=max(0,int(255*(1-prog)))
        sx,sy=cam.w2s(self.wx,self.wy)
        # Sweep arc: from angle-50 to current swept position
        sweep_end=self.angle-50+100*prog
        steps=20
        for step in range(steps):
            frac=step/steps
            a_deg=self.angle-50+100*frac
            if a_deg>sweep_end: break
            rad=math.radians(a_deg)
            # Outer point
            ox=sx+math.cos(rad)*self.reach
            oy=sy+math.sin(rad)*self.reach
            # Inner point (sword base)
            inner=self.reach*0.35
            ix=sx+math.cos(rad)*inner
            iy=sy+math.sin(rad)*inner
            # Colour: bright white-yellow core fading to orange
            brightness=1-frac*0.5
            r=int(255*brightness); g=int(230*brightness); b=int(80*brightness)
            width=max(1,int((1-frac)*6))
            arcade.draw_line(ix,iy,ox,oy,(r,g,b,alpha),width)
        # Leading edge: bright flash line
        lead_rad=math.radians(sweep_end)
        arcade.draw_line(sx,sy,
                         sx+math.cos(lead_rad)*self.reach,
                         sy+math.sin(lead_rad)*self.reach,
                         (255,255,200,min(255,alpha+80)),4)


class BowShot:
    """Visual trail for bow shot."""
    def __init__(self,wx,wy,angle):
        self.wx=wx; self.wy=wy; self.angle=angle
        self.lifetime=0.12; self.age=0
    def update(self,dt): self.age+=dt
    @property
    def alive(self): return self.age<self.lifetime
    def draw(self,cam):
        alpha=max(0,int(200*(1-self.age/self.lifetime)))
        sx,sy=cam.w2s(self.wx,self.wy)
        rad=math.radians(self.angle)
        length=60
        ex=sx+math.cos(rad)*length; ey=sy+math.sin(rad)*length
        arcade.draw_line(sx,sy,ex,ey,(210,180,100,alpha),3)
        # Arrowhead
        arcade.draw_triangle_filled(
            ex+math.cos(rad)*8,ey+math.sin(rad)*8,
            ex+math.cos(rad+2.4)*6,ey+math.sin(rad+2.4)*6,
            ex+math.cos(rad-2.4)*6,ey+math.sin(rad-2.4)*6,
            (210,180,100,alpha))

class Particle:
    def __init__(self,wx,wy,color):
        self.wx=wx+random.uniform(-8,8); self.wy=wy+random.uniform(-8,8)
        self.dx=random.uniform(-110,110); self.dy=random.uniform(-110,110)
        self.color=color[:3]; self.lifetime=random.uniform(0.25,0.55); self.age=0
    def update(self,dt): self.wx+=self.dx*dt; self.wy+=self.dy*dt; self.age+=dt
    @property
    def alive(self): return self.age<self.lifetime
    def draw(self,cam):
        alpha=max(0,min(255,int(255*(1-self.age/self.lifetime))))
        r,g,b=self.color; sx,sy=cam.w2s(self.wx,self.wy)
        arcade.draw_circle_filled(sx,sy,4,(r,g,b,alpha))


# ─────────────────────────────────────────────────────────────────────────────
#  Treasure
# ─────────────────────────────────────────────────────────────────────────────
class Treasure:
    SIZE=24
    def __init__(self,wx,wy):
        self.wx=wx; self.wy=wy
        self.coins=random.randint(20,60); self.opened=False
    def draw(self,cam,game_map):
        if self.opened: return
        tc,tr=int(self.wx//TILE),int(self.wy//TILE)
        if not(0<=tr<ROWS and 0<=tc<COLS and game_map.explored[tr][tc]): return
        sx,sy=cam.w2s(self.wx,self.wy)
        if not(-40<sx<SW+40 and -40<sy<SH+40): return
        S=self.SIZE
        arcade.draw_lrbt_rectangle_filled(sx-S,sx+S,sy-S//2,sy+S//2,(140,90,20))
        arcade.draw_lrbt_rectangle_outline(sx-S,sx+S,sy-S//2,sy+S//2,(220,180,60),border_width=2)
        arcade.draw_lrbt_rectangle_filled(sx-S,sx+S,sy,sy+6,(180,140,40))
        arcade.draw_circle_filled(sx,sy+2,5,(255,210,0))
    def check_pickup(self,px,py):
        return not self.opened and math.hypot(px-self.wx,py-self.wy)<40


# ─────────────────────────────────────────────────────────────────────────────
#  Enemy
# ─────────────────────────────────────────────────────────────────────────────
class Enemy(arcade.SpriteCircle):
    def __init__(self,wx,wy,tile_type,stage,dungeon_floor=0):
        base=TILE_COLORS.get(tile_type,(140,40,40))
        color=tuple(max(0,c-55) for c in base)
        super().__init__(18,color)
        self.center_x=wx; self.center_y=wy; self.tile_type=tile_type
        scale=1+(stage-1)*0.18+(dungeon_floor*0.1)
        self.max_hp=int(50*scale); self.hp=self.max_hp
        self.base_speed=random.uniform(55,100)*min(scale,3.0); self.speed=self.base_speed
        self.coin_drop=random.randint(4,12)+stage+dungeon_floor
        self.contact_dmg=12+stage*2+dungeon_floor*3
        self.frozen_timer=0.0; self.slow_timer=0.0; self.xp_val=20+stage*4+dungeon_floor*5
    def move_toward(self,px,py,dt):
        spd=self.speed*(0.2 if self.slow_timer>0 else(0.0 if self.frozen_timer>0 else 1.0))
        dx,dy=px-self.center_x,py-self.center_y; dist=math.hypot(dx,dy)
        if dist>5: self.center_x+=(dx/dist)*spd*dt; self.center_y+=(dy/dist)*spd*dt
    def tick_status(self,dt):
        self.frozen_timer=max(0,self.frozen_timer-dt); self.slow_timer=max(0,self.slow_timer-dt)
    def draw_hp_bar(self,cam,game_map=None):
        if game_map:
            ec,er=int(self.center_x//TILE),int(self.center_y//TILE)
            if not(0<=er<ROWS and 0<=ec<COLS and game_map.explored[er][ec]): return
        bw,bh=36,5; sx,sy=cam.w2s(self.center_x,self.center_y)
        x,y=sx-bw/2,sy+24
        arcade.draw_lrbt_rectangle_filled(x,x+bw,y,y+bh,(100,0,0))
        f=bw*max(0,self.hp/self.max_hp)
        if f>0:
            col=(100,160,255) if self.frozen_timer>0 else(60,210,60)
            arcade.draw_lrbt_rectangle_filled(x,x+f,y,y+bh,col)


# ─────────────────────────────────────────────────────────────────────────────
#  Clone
# ─────────────────────────────────────────────────────────────────────────────
class Clone(arcade.SpriteCircle):
    def __init__(self,wx,wy):
        super().__init__(14,(140,80,220))
        self.center_x=wx; self.center_y=wy
        self.max_hp=40; self.hp=40; self.atk_cd=0.0; self.lifetime=15.0; self.age=0
    @property
    def alive(self): return self.hp>0 and self.age<self.lifetime
    def update(self,enemies,boss,dt):
        self.age+=dt; self.atk_cd=max(0,self.atk_cd-dt)
        target=self._nearest(enemies,boss)
        if target:
            dx,dy=target.center_x-self.center_x,target.center_y-self.center_y
            dist=math.hypot(dx,dy)
            if dist>8: self.center_x+=(dx/dist)*160*dt; self.center_y+=(dy/dist)*160*dt
        return target
    def _nearest(self,enemies,boss):
        best,bd=None,9999
        for e in ([boss] if boss else [])+list(enemies):
            if e is None: continue
            d=math.hypot(e.center_x-self.center_x,e.center_y-self.center_y)
            if d<bd: best,bd=e,d
        return best
    def try_attack(self,target):
        if self.atk_cd>0 or target is None: return None
        if math.hypot(target.center_x-self.center_x,target.center_y-self.center_y)<55:
            self.atk_cd=0.6; return 12
        return None
    def draw(self,cam):
        sx,sy=cam.w2s(self.center_x,self.center_y)
        arcade.draw_circle_filled(sx,sy,14,(140,80,220))
        arcade.draw_circle_outline(sx,sy,16,(200,160,255),border_width=2)
        bw=28; bx,by=sx-bw//2,sy+18
        arcade.draw_lrbt_rectangle_filled(bx,bx+bw,by,by+4,(80,0,80))
        f=bw*max(0,self.hp/self.max_hp)
        if f>0: arcade.draw_lrbt_rectangle_filled(bx,bx+f,by,by+4,(200,120,255))
        arcade.draw_lrbt_rectangle_filled(bx,bx+bw,by+6,by+8,(40,40,40))
        lf=bw*max(0,1-self.age/self.lifetime)
        arcade.draw_lrbt_rectangle_filled(bx,bx+lf,by+6,by+8,(140,80,220))


# ─────────────────────────────────────────────────────────────────────────────
#  Boss  (overworld + dungeon lord)
# ─────────────────────────────────────────────────────────────────────────────
class Boss(arcade.SpriteCircle):
    PHASE_NAMES=["Awakened","Enraged","Desperate"]
    PHASE_COLORS=[(180,30,30),(220,90,10),(140,0,200)]

    def __init__(self,stage,dungeon_floor=0,spawn_wx=None,spawn_wy=None,is_dungeon_lord=False):
        super().__init__(44,(180,30,30))
        self.center_x=spawn_wx or MAP_PX_W//2
        self.center_y=spawn_wy or MAP_PX_H-200
        tier=max(1,stage//5)
        scale=1+(tier-1)*0.6+(dungeon_floor*0.15)
        self.max_hp=int(6000*scale); self.hp=self.max_hp
        self.speed=75+stage*5+dungeon_floor*8
        self.base_contact_dmg=30+stage*4+dungeon_floor*5
        self.stage=stage; self.phase=0
        self.atk_timer=0.0; self.atk_cd=max(0.4,1.8-stage*0.05)
        self.move_timer=0.0; self.target_wx=self.center_x; self.target_wy=self.center_y
        self.coin_drop=80+stage*12+dungeon_floor*20
        self.is_dungeon_lord=is_dungeon_lord
        self.name=f"Dungeon Lord Lv{dungeon_floor}" if is_dungeon_lord else f"Stage {stage} Boss"
        self.spawn_cd=0.0  # dungeon lord: time until next enemy spawn
        self._upd_phase()

    def _upd_phase(self):
        ratio=self.hp/self.max_hp; new=0 if ratio>0.6 else(1 if ratio>0.25 else 2)
        if new!=self.phase: self.phase=new; self.atk_cd=max(0.3,self.atk_cd*0.7)

    @property
    def contact_dmg(self): return self.base_contact_dmg*(1+self.phase*0.5)

    def update_ai(self,px,py,dt):
        self._upd_phase(); self.move_timer-=dt
        if self.move_timer<=0:
            self.move_timer=random.uniform(0.8,2.0)
            sp=180-self.phase*50
            self.target_wx=clamp(px+random.uniform(-sp,sp),60,MAP_PX_W-60)
            self.target_wy=clamp(py+random.uniform(-sp,sp),60,MAP_PX_H-60)
        dx,dy=self.target_wx-self.center_x,self.target_wy-self.center_y
        dist=math.hypot(dx,dy); spd=self.speed*(1+self.phase*0.35)
        if dist>10: self.center_x+=(dx/dist)*spd*dt; self.center_y+=(dy/dist)*spd*dt
        if self.is_dungeon_lord: self.spawn_cd=max(0,self.spawn_cd-dt)

    def choose_attack(self):
        if self.phase==0: return[("slam",0,0)]
        if self.phase==1: return[("volley",0,0)]*3
        return[("beam",0,0)]*4+[("nova",0,0)]

    def draw(self,cam):
        sx,sy=cam.w2s(self.center_x,self.center_y)
        col=self.PHASE_COLORS[self.phase]
        arcade.draw_circle_filled(sx,sy,44,col)
        arcade.draw_circle_outline(sx,sy,48,(255,255,255,130),border_width=3)
        lbl="DUNGEON LORD" if self.is_dungeon_lord else "BOSS"
        arcade.draw_text(lbl,sx,sy+52,(255,80,80),13,anchor_x="center",bold=True)
        arcade.draw_text(self.PHASE_NAMES[self.phase],sx,sy+66,(255,200,200),11,anchor_x="center")

    def draw_hp_bar(self):
        bw,bh=400,22; x=(SW-bw)//2; y=SH-44
        arcade.draw_lrbt_rectangle_filled(x,x+bw,y,y+bh,(80,0,0))
        f=bw*max(0,self.hp/self.max_hp); col=self.PHASE_COLORS[self.phase]
        if f>0: arcade.draw_lrbt_rectangle_filled(x,x+f,y,y+bh,col)
        arcade.draw_lrbt_rectangle_outline(x,x+bw,y,y+bh,(220,220,220),border_width=2)
        arcade.draw_text(f"{self.name}  [{self.PHASE_NAMES[self.phase]}]  {self.hp}/{self.max_hp}",
                         SW//2,y+4,(255,255,255),13,anchor_x="center")


# ─────────────────────────────────────────────────────────────────────────────
#  Player
# ─────────────────────────────────────────────────────────────────────────────
class Player(arcade.SpriteCircle):
    def __init__(self):
        super().__init__(20,(80,130,220))
        self.center_x=MAP_PX_W//2; self.center_y=MAP_PX_H//2
        self.max_hp=120; self.hp=120
        self.xp=0; self.level=1; self.xp_next=50  # reduced XP to level up
        self.coins=0; self.sword_tier=0; self.bow_tier=0; self.armour_tier=0
        self.weapon="sword"; self.elem_idx=0
        self.elem_cds={k:0.0 for k in ELEM_KEYS}
        self.sword_cd=0.0; self.bow_cd=0.0
        self.spec_cds={k:0.0 for k in SPECIAL_KEYS}
        self.spec_unlocked=set()
        self.bloodlust_timer=0.0
        self.moving_up=self.moving_down=self.moving_left=self.moving_right=False

    @property
    def sword(self): return SWORDS[self.sword_tier]
    @property
    def bow(self):   return BOWS[self.bow_tier]
    @property
    def armour(self): return ARMOUR[self.armour_tier]
    @property
    def cur_elem(self): return ELEM_KEYS[self.elem_idx]

    def gain_xp(self,amount):
        self.xp+=amount
        if self.xp>=self.xp_next:
            self.xp-=self.xp_next; self.level+=1
            self.xp_next=int(self.xp_next*1.3)  # slower XP curve (was 1.5)
            self.max_hp+=20; self.hp=min(self.hp+20,self.max_hp)
            return True
        return False

    def update_movement(self,dt):
        cx=cy=0
        if self.moving_right: cx=PLAYER_SPEED
        if self.moving_left:  cx=-PLAYER_SPEED
        if self.moving_up:    cy=PLAYER_SPEED
        if self.moving_down:  cy=-PLAYER_SPEED
        if cx and cy: cx*=0.707; cy*=0.707
        self.center_x=clamp(self.center_x+cx*dt,20,MAP_PX_W-20)
        self.center_y=clamp(self.center_y+cy*dt,20,MAP_PX_H-20)
        self.sword_cd=max(0,self.sword_cd-dt)
        self.bow_cd=max(0,self.bow_cd-dt)
        for k in ELEM_KEYS: self.elem_cds[k]=max(0,self.elem_cds[k]-dt)
        for k in SPECIAL_KEYS: self.spec_cds[k]=max(0,self.spec_cds[k]-dt)
        self.bloodlust_timer=max(0,self.bloodlust_timer-dt)


# ─────────────────────────────────────────────────────────────────────────────
#  Map
# ─────────────────────────────────────────────────────────────────────────────
class GameMap:
    def __init__(self):
        self.tiles=[[T_GRASS]*COLS for _ in range(ROWS)]
        self.explored=[[False]*COLS for _ in range(ROWS)]
        self._gen()
    def _gen(self):
        for r in range(ROWS):
            for c in range(COLS):
                if random.random()<0.14: self.tiles[r][c]=random.choice([T_LAVA,T_ICE,T_STORM])
        sc,sr=COLS//2,ROWS//2
        for r in range(sr-3,sr+3):
            for c in range(sc-3,sc+3):
                self.tiles[r][c]=T_GRASS; self.explored[r][c]=True
    def reveal(self,wx,wy,radius=3):
        col,row=int(wx//TILE),int(wy//TILE)
        for dr in range(-radius,radius+1):
            for dc in range(-radius,radius+1):
                r,c=row+dr,col+dc
                if 0<=r<ROWS and 0<=c<COLS: self.explored[r][c]=True
    def tile_at(self,wx,wy):
        c,r=int(wx//TILE),int(wy//TILE)
        return self.tiles[r][c] if 0<=r<ROWS and 0<=c<COLS else T_GRASS
    def draw(self,cam):
        c0=max(0,int(cam.x//TILE)); c1=min(COLS,c0+SW//TILE+2)
        r0=max(0,int(cam.y//TILE)); r1=min(ROWS,r0+SH//TILE+2)
        for r in range(r0,r1):
            for c in range(c0,c1):
                wx=c*TILE; wy=r*TILE; sx,sy=cam.w2s(wx,wy)
                if not self.explored[r][c]:
                    arcade.draw_lrbt_rectangle_filled(sx,sx+TILE,sy,sy+TILE,(10,10,20))
                else:
                    arcade.draw_lrbt_rectangle_filled(sx,sx+TILE,sy,sy+TILE,TILE_COLORS[self.tiles[r][c]])
                    arcade.draw_lrbt_rectangle_outline(sx,sx+TILE,sy,sy+TILE,(0,0,0,30),border_width=1)


# ─────────────────────────────────────────────────────────────────────────────
#  Dungeon
# ─────────────────────────────────────────────────────────────────────────────
DUNGEON_W = SW
DUNGEON_H = SH
DUNGEON_ROOMS = [(200,150,880,500)]  # single arena room ltrb

class DungeonFloor:
    def __init__(self,floor):
        self.floor=floor
        self.is_lord_floor=(floor%10==0 and floor>0)
        self.enemies=arcade.SpriteList()
        self.boss=None
        self.cleared=False
        self.wave_timer=0.0
        self.enemies_to_spawn=self._count()
        self.spawned=0
        self._spawn_wave()

    def _count(self):
        return 4+self.floor*1 if not self.is_lord_floor else 0  # fewer enemies per floor

    def _spawn_wave(self):
        count=min(3,self.enemies_to_spawn-self.spawned)  # max 3 at a time
        for _ in range(count):
            self._spawn_one()
        self.spawned+=count

    def _spawn_one(self,wx=None,wy=None):
        if wx is None:
            wx=random.randint(220,860); wy=random.randint(170,480)
        e=Enemy(wx,wy,random.choice([T_GRASS,T_LAVA,T_ICE,T_STORM]),1,self.floor)
        self.enemies.append(e); return e

    def spawn_from_lord(self):
        """Called by dungeon lord to spawn minion."""
        wx=random.randint(220,860); wy=random.randint(170,480)
        self._spawn_one(wx,wy)

    def update(self,dt):
        if self.cleared: return
        # Check if more to spawn
        if self.spawned<self.enemies_to_spawn and len(self.enemies)<8:
            self.wave_timer+=dt
            if self.wave_timer>=2.0:
                self.wave_timer=0; self._spawn_wave()
        # Check cleared
        if not self.is_lord_floor:
            if self.spawned>=self.enemies_to_spawn and len(self.enemies)==0:
                self.cleared=True
        else:
            if self.boss and self.boss.hp<=0:
                self.cleared=True
            elif self.boss is None:
                self.cleared=True  # shouldn't happen but safety

    @property
    def all_dead(self):
        return len(self.enemies)==0 and (self.boss is None or self.boss.hp<=0)


# ─────────────────────────────────────────────────────────────────────────────
#  Shop
# ─────────────────────────────────────────────────────────────────────────────
class Shop:
    W,H=660,580; X,Y=(SW-660)//2,(SH-580)//2
    PAGE_WEAPONS=0; PAGE_SPECIALS=1; PAGE_ARMOUR=2
    def __init__(self): self.page=0

    def draw(self,player,t=0):
        arcade.draw_lrbt_rectangle_filled(self.X,self.X+self.W,self.Y,self.Y+self.H,(15,15,30))
        arcade.draw_lrbt_rectangle_outline(self.X,self.X+self.W,self.Y,self.Y+self.H,(180,160,60),border_width=3)
        tabs=["WEAPONS","SPECIALS","ARMOUR"]
        for i,lbl in enumerate(tabs):
            tx=self.X+14+i*148; ty=self.Y+self.H-34
            bg=(50,50,80) if i==self.page else(25,25,40)
            arcade.draw_lrbt_rectangle_filled(tx,tx+138,ty-4,ty+20,bg)
            arcade.draw_lrbt_rectangle_outline(tx,tx+138,ty-4,ty+20,(160,140,50),border_width=1)
            arcade.draw_text(lbl,tx+69,ty+2,(220,200,120),11,anchor_x="center",bold=(i==self.page))
        arcade.draw_text(f"Coins: {player.coins}   [TAB] switch",
                         self.X+self.W-14,self.Y+self.H-20,(255,215,0),13,anchor_x="right")
        if self.page==self.PAGE_WEAPONS: self._draw_weapons(player,t)
        elif self.page==self.PAGE_SPECIALS: self._draw_specials(player)
        else: self._draw_armour(player)
        arcade.draw_text("ESC/B: close",self.X+self.W//2,self.Y+12,(100,100,100),11,anchor_x="center")

    def _draw_weapons(self,player,t):
        arcade.draw_text("SWORDS",self.X+self.W//4,self.Y+self.H-64,(200,200,200),13,anchor_x="center",bold=True)
        arcade.draw_text("BOWS",  self.X+self.W//4*3,self.Y+self.H-64,(200,200,200),13,anchor_x="center",bold=True)
        for i,sw in enumerate(SWORDS):
            rx=self.X+14; ry=self.Y+self.H-90-i*52; rw=self.W//2-28
            owned=i==player.sword_tier; buyable=not owned and i==player.sword_tier+1 and player.coins>=sw["price"]
            bg=(28,60,28) if owned else((38,38,15) if buyable else(20,20,32))
            border=(60,180,60) if owned else((190,170,50) if buyable else(55,55,75))
            arcade.draw_lrbt_rectangle_filled(rx,rx+rw,ry-18,ry+30,bg)
            arcade.draw_lrbt_rectangle_outline(rx,rx+rw,ry-18,ry+30,border,border_width=1)
            # Draw sword icon
            draw_sword(rx+20,ry-10,sw,scale=0.9)
            tag="EQUIPPED" if owned else(f"{sw['price']}c" if i>player.sword_tier else"owned")
            arcade.draw_text(f"[S{i+1}] {sw['name']}",rx+52,ry+10,(210,210,210),12)
            arcade.draw_text(f"DMG {sw['damage']}  RNG {sw['range']}  {tag}",rx+52,ry-6,(150,150,150),11)

        for i,bw in enumerate(BOWS):
            rx=self.X+self.W//2+14; ry=self.Y+self.H-90-i*52; rw=self.W//2-28
            owned=i==player.bow_tier; buyable=not owned and i==player.bow_tier+1 and player.coins>=bw["price"]
            bg=(28,60,28) if owned else((38,38,15) if buyable else(20,20,32))
            border=(60,180,60) if owned else((190,170,50) if buyable else(55,55,75))
            arcade.draw_lrbt_rectangle_filled(rx,rx+rw,ry-18,ry+30,bg)
            arcade.draw_lrbt_rectangle_outline(rx,rx+rw,ry-18,ry+30,border,border_width=1)
            draw_bow(rx+14,ry-14,bw,scale=0.7)
            tag="EQUIPPED" if owned else(f"{bw['price']}c" if i>player.bow_tier else"owned")
            arcade.draw_text(f"[B{i+1}] {bw['name']}",rx+52,ry+10,(210,210,210),12)
            arcade.draw_text(f"DMG {bw['damage']}  CD {bw['cooldown']}s  {tag}",rx+52,ry-6,(150,150,150),11)

    def _draw_specials(self,player):
        arcade.draw_text("Buy once — permanent unlock",self.X+self.W//2,self.Y+self.H-64,(180,180,180),12,anchor_x="center")
        for i,key in enumerate(SPECIAL_KEYS):
            sp=SPECIALS[key]; row=i//2; col=i%2
            rx=self.X+14+col*(self.W//2); ry=self.Y+self.H-100-row*96; rw=self.W//2-28
            owned=key in player.spec_unlocked; affordable=player.coins>=sp["price"] and not owned
            bg=(20,50,20) if owned else((35,35,15) if affordable else(18,18,30))
            border=sp["color"] if owned else((180,160,50) if affordable else(55,55,70))
            arcade.draw_lrbt_rectangle_filled(rx,rx+rw,ry-66,ry+16,bg)
            arcade.draw_lrbt_rectangle_outline(rx,rx+rw,ry-66,ry+16,border,border_width=2 if owned else 1)
            status=f"[{sp['key']}] to use" if owned else f"{sp['price']} coins"
            arcade.draw_text(f"[{sp['key']}] {sp['label']}",rx+10,ry,sp["color"],13,bold=True)
            arcade.draw_text(sp["desc"],rx+10,ry-18,(170,170,170),11)
            arcade.draw_text(f"CD {sp['cooldown']}s   {status}",rx+10,ry-36,(140,140,140),11)
            buy_label=f"[{sp['buy_key']}] to buy" if not owned else "UNLOCKED ✓"
            arcade.draw_text(buy_label,rx+10,ry-54,(200,180,60) if not owned else(80,200,80),10)

    def _draw_armour(self,player):
        arcade.draw_text("ARMOUR — reduces all damage taken",self.X+self.W//2,self.Y+self.H-64,(180,180,180),12,anchor_x="center")
        arcade.draw_text("Current Defence: "+str(player.armour["defense"])+"%",
                         self.X+self.W//2,self.Y+self.H-84,(100,200,255),13,anchor_x="center",bold=True)
        for i,arm in enumerate(ARMOUR):
            rx=self.X+80; ry=self.Y+self.H-110-i*60; rw=self.W-160
            owned=i==player.armour_tier; buyable=not owned and i==player.armour_tier+1 and player.coins>=arm["price"]
            bg=(28,60,28) if owned else((38,38,15) if buyable else(20,20,32))
            border=(60,180,60) if owned else((190,170,50) if buyable else(55,55,75))
            arcade.draw_lrbt_rectangle_filled(rx,rx+rw,ry-18,ry+34,bg)
            arcade.draw_lrbt_rectangle_outline(rx,rx+rw,ry-18,ry+34,border,border_width=2 if owned else 1)
            # Armour icon (shield shape)
            ac=arm["color"]
            arcade.draw_triangle_filled(rx+28,ry+26,rx+42,ry+26,rx+35,ry-10,ac)
            arcade.draw_lrbt_rectangle_filled(rx+26,rx+44,ry+10,ry+28,ac)
            tag="EQUIPPED" if owned else(f"{arm['price']}c" if i>player.armour_tier else"owned")
            arcade.draw_text(f"[A{i+1}] {arm['name']}",rx+58,ry+12,(210,210,210),13,bold=owned)
            arcade.draw_text(f"Defence {arm['defense']}%   {tag}",rx+58,ry-6,(150,150,150),11)

    def try_buy_sword(self,slot,player): return self._buy(slot,SWORDS,player,"sword_tier","sword")
    def try_buy_bow(self,slot,player):   return self._buy(slot,BOWS,  player,"bow_tier",  "bow")
    def try_buy_armour(self,slot,player): return self._buy(slot,ARMOUR,player,"armour_tier","armour")
    def try_buy_special(self,slot,player):
        if slot>=len(SPECIAL_KEYS): return None
        key=SPECIAL_KEYS[slot]; sp=SPECIALS[key]
        if key in player.spec_unlocked: return f"{sp['label']} already unlocked!"
        if player.coins<sp["price"]: return f"Need {sp['price']-player.coins} more coins."
        player.coins-=sp["price"]; player.spec_unlocked.add(key)
        return f"Unlocked {sp['label']}!"
    def _buy(self,slot,table,player,tier_attr,kind):
        if slot>=len(table): return None
        item=table[slot]; cur=getattr(player,tier_attr)
        if slot==cur: return"Already equipped!"
        if slot<cur: return f"You own a better {kind}."
        if slot>cur+1: return"Buy the previous tier first."
        if player.coins<item["price"]: return f"Need {item['price']-player.coins} more coins."
        player.coins-=item["price"]; setattr(player,tier_attr,slot)
        return f"Equipped {item['name']}!"


# ─────────────────────────────────────────────────────────────────────────────
#  Stage Manager
# ─────────────────────────────────────────────────────────────────────────────
class StageMgr:
    def __init__(self):
        self.stage=1; self.is_boss=False; self.kills_needed=10; self.kills_done=0
    def enemy_cap(self): return BASE_ENEMY_CAP+self.stage*2
    def spawn_interval(self): return max(0.5,BASE_SPAWN_INT-self.stage*0.08)
    def register_kill(self): self.kills_done+=1; return self.kills_done>=self.kills_needed
    def next_stage(self):
        self.stage+=1; self.kills_done=0
        self.kills_needed=10+self.stage*3; self.is_boss=(self.stage%5==0)
        return self.is_boss


# ─────────────────────────────────────────────────────────────────────────────
#  Main Window
# ─────────────────────────────────────────────────────────────────────────────
class CartomancerGame(arcade.Window):
    def __init__(self):
        super().__init__(SW,SH,TITLE)
        self.background_color=(15,15,25)
        self.game_over=False
        self.start_screen=True   # show start screen first
        self.t=0.0

    def setup(self):
        self.game_map=GameMap(); self.camera=Camera()
        self.player=Player(); self.player_list=arcade.SpriteList(); self.player_list.append(self.player)
        self.proj_list=arcade.SpriteList(); self.arrow_list=arcade.SpriteList()
        self.boss_proj=arcade.SpriteList(); self.enemy_list=arcade.SpriteList()
        self.boss=None
        self.particles=[]; self.swings=[]; self.bow_shots=[]; self.meteors=[]; self.clones=[]; self.messages=[]
        self.treasures=[]
        self.shop=Shop(); self.shop_open=False
        self.stage_mgr=StageMgr()
        self.spawn_timer=0.0; self.score=0
        self.mouse_wx=self.player.center_x; self.mouse_wy=self.player.center_y
        self.stage_flash=0.0; self.stage_flash_txt=""
        self.game_over=False; self.t=0.0; self.start_screen=False
        # Dungeon state
        self.in_dungeon=False; self.dungeon_floor=0; self.dungeon=None
        self.dungeon_cam=Camera()  # fixed cam for dungeon (no scroll)
        self.dungeon_cam.x=0; self.dungeon_cam.y=0
        self.dungeon_proj=arcade.SpriteList()
        self.dungeon_arrows=arcade.SpriteList()
        self.dungeon_boss_proj=arcade.SpriteList()
        self.dungeon_cleared_timer=0.0  # countdown after floor cleared
        self.camera.update(self.player.center_x,self.player.center_y)
        self.game_map.reveal(self.player.center_x,self.player.center_y,4)
        self._place_treasures(20)
        self._show_flash(f"Stage {self.stage_mgr.stage}  —  Survive!")
        for _ in range(5): self._spawn_enemy()

    # ── helpers ───────────────────────────────────────────────────────────────
    def _msg(self,t,ttl=2.0): self.messages.append([t,ttl])
    def _show_flash(self,t,d=2.5): self.stage_flash=d; self.stage_flash_txt=t
    def _check_death(self):
        if self.player.hp<=0: self.player.hp=0; self.game_over=True

    def _take_damage(self,amount):
        """Apply armour mitigation then deal damage."""
        defence=self.player.armour["defense"]
        reduced=max(1,int(amount*(1-defence/100)))
        self.player.hp=max(0,self.player.hp-reduced)
        self._check_death()
    def _place_treasures(self,n):
        for _ in range(n):
            for _ in range(20):
                c=random.randint(1,COLS-2); r=random.randint(1,ROWS-2)
                wx=c*TILE+TILE//2; wy=r*TILE+TILE//2
                if math.hypot(wx-self.player.center_x,wy-self.player.center_y)>300:
                    self.treasures.append(Treasure(wx,wy)); break

    def _nearest(self,enemy_list=None,boss=None):
        if enemy_list is None: enemy_list=self.enemy_list
        if boss is None:       boss=self.boss
        if boss: return boss
        best,bd=None,99999
        for e in enemy_list:
            if self.in_dungeon:  # dungeon: all visible (no fog)
                pass
            else:
                ec,er=int(e.center_x//TILE),int(e.center_y//TILE)
                if not(0<=er<ROWS and 0<=ec<COLS and self.game_map.explored[er][ec]): continue
            d=math.hypot(e.center_x-self.player.center_x,e.center_y-self.player.center_y)
            if d<bd: best,bd=e,d
        return best

    def _dir_to_mouse(self): return norm(self.mouse_wx-self.player.center_x,self.mouse_wy-self.player.center_y)

    # ── enter / exit dungeon ──────────────────────────────────────────────────
    def _enter_dungeon(self):
        self.in_dungeon=True
        self.dungeon_floor+=1
        self.dungeon=DungeonFloor(self.dungeon_floor)
        if self.dungeon.is_lord_floor:
            b=Boss(self.stage_mgr.stage,self.dungeon_floor,SW//2,SH//2,is_dungeon_lord=True)
            self.dungeon.boss=b
        self.dungeon_proj=arcade.SpriteList()
        self.dungeon_arrows=arcade.SpriteList()
        self.dungeon_boss_proj=arcade.SpriteList()
        self.dungeon_cleared_timer=0.0
        # Move player to dungeon start position
        self.player.center_x=SW//2; self.player.center_y=120
        self._show_flash(f"Dungeon Floor {self.dungeon_floor}" +
                         ("  ★  DUNGEON LORD!" if self.dungeon.is_lord_floor else ""),3.0)
        self._msg(f"Floor {self.dungeon_floor}: kill all enemies!",2.0)

    def _exit_dungeon(self):
        self.in_dungeon=False
        self.dungeon_proj.clear(); self.dungeon_arrows.clear(); self.dungeon_boss_proj.clear()
        self.player.center_x=MAP_PX_W//2; self.player.center_y=MAP_PX_H//2
        self.camera.update(self.player.center_x,self.player.center_y)
        self._msg("Returned to overworld.",1.5)

    # ── combat ────────────────────────────────────────────────────────────────
    def _sword_attack(self):
        if self.player.sword_cd>0: return
        self.player.sword_cd=0.15  # FAST: 6-7 swings per second
        s=self.player.sword; nx,ny=self._dir_to_mouse()
        angle=math.degrees(math.atan2(ny,nx))
        # use dungeon cam for swings if in dungeon
        wx=self.player.center_x; wy=self.player.center_y
        self.swings.append(SwordSwing(wx,wy,angle,s["range"]))
        elist=list(self.dungeon.enemies if self.in_dungeon else self.enemy_list)
        bref=self.dungeon.boss if self.in_dungeon else self.boss
        targets=[bref]+elist if bref else elist
        for e in targets:
            if e is None: continue
            dx=e.center_x-self.player.center_x; dy=e.center_y-self.player.center_y
            reach=s["range"]+(44 if e is bref else 18)
            if math.hypot(dx,dy)<=reach:
                ea=math.degrees(math.atan2(dy,dx)); diff=abs((ea-angle+180)%360-180)
                if diff<=45:
                    e.hp-=s["damage"]
                    for _ in range(6): self.particles.append(Particle(e.center_x,e.center_y,(220,200,80)))
                    if e.hp<=0:
                        if e is bref: self._kill_boss(dungeon=self.in_dungeon)
                        else: self._kill_enemy(e,dungeon=self.in_dungeon)

    def _bow_shoot(self):
        if self.player.bow_cd>0: return
        self.player.bow_cd=self.player.bow["cooldown"]
        elist=self.dungeon.enemies if self.in_dungeon else None
        bref=self.dungeon.boss if self.in_dungeon else None
        target=self._nearest(elist,bref)
        if target: nx,ny=norm(target.center_x-self.player.center_x,target.center_y-self.player.center_y)
        else:      nx,ny=self._dir_to_mouse()
        angle=math.degrees(math.atan2(ny,nx))
        self.bow_shots.append(BowShot(self.player.center_x,self.player.center_y,angle))
        alist=self.dungeon_arrows if self.in_dungeon else self.arrow_list
        alist.append(Arrow(self.player.center_x,self.player.center_y,nx*PROJ_SPEED*1.3,ny*PROJ_SPEED*1.3,self.player.bow["damage"]))

    def _fire_elem(self,idx=None):
        if idx is not None: self.player.elem_idx=idx
        key=self.player.cur_elem
        if self.player.elem_cds[key]>0: return
        a=ELEM_AB[key]; self.player.elem_cds[key]=a["cooldown"]
        elist=self.dungeon.enemies if self.in_dungeon else None
        bref=self.dungeon.boss if self.in_dungeon else None
        target=self._nearest(elist,bref)
        if target: nx,ny=norm(target.center_x-self.player.center_x,target.center_y-self.player.center_y)
        else:      nx,ny=self._dir_to_mouse()
        plist=self.dungeon_proj if self.in_dungeon else self.proj_list
        plist.append(Projectile(self.player.center_x,self.player.center_y,nx*a["speed"],ny*a["speed"],key,"player"))

    # ── specials ──────────────────────────────────────────────────────────────
    def _use_special(self,key):
        if key not in self.player.spec_unlocked:
            self._msg(f"{SPECIALS[key]['label']} not unlocked!",1.5); return
        if self.player.spec_cds[key]>0:
            self._msg(f"{SPECIALS[key]['label']} on CD: {self.player.spec_cds[key]:.1f}s",1.2); return
        self.player.spec_cds[key]=SPECIALS[key]["cooldown"]
        elist=self.dungeon.enemies if self.in_dungeon else list(self.enemy_list)
        bref=self.dungeon.boss if self.in_dungeon else self.boss
        if key=="clone":
            self.clones.append(Clone(self.player.center_x+random.uniform(-40,40),self.player.center_y+random.uniform(-40,40)))
            self._msg("Shadow Clone summoned!",1.5)
        elif key=="vortex":
            cx,cy=self.player.center_x,self.player.center_y
            targets=([bref] if bref else[])+list(elist)
            for e in targets:
                if e is None: continue
                dx,dy=cx-e.center_x,cy-e.center_y; dist=math.hypot(dx,dy) or 1
                # Pull ALL the way to player + deal big damage
                e.center_x=cx+random.uniform(-30,30); e.center_y=cy+random.uniform(-30,30)
                e.hp-=120
                for _ in range(14): self.particles.append(Particle(e.center_x,e.center_y,(60,200,200)))
                if e.hp<=0:
                    if e is bref: self._kill_boss(dungeon=self.in_dungeon)
                    else: self._kill_enemy(e,dungeon=self.in_dungeon)
            self._msg("VORTEX! — enemies crushed!",1.5)
        elif key=="meteor":
            targets=([bref] if bref else list(elist)) or [None]
            for _ in range(8 if bref else 5):
                t=random.choice(targets) if targets[0] else None
                wx=(t.center_x+random.uniform(-60,60)) if t else(self.player.center_x+random.uniform(-200,200))
                wy=(t.center_y+random.uniform(-60,60)) if t else(self.player.center_y+random.uniform(-200,200))
                self.meteors.append(Meteor(wx,wy))
            self._msg("METEOR STRIKE!",1.5)
        elif key=="blizzard":
            targets=([bref] if bref else list(elist))
            for e in targets:
                if e is None: continue
                e.frozen_timer=6.0   # buffed from 3s to 6s
                e.slow_timer=0.0     # frozen overrides slow
                for _ in range(12): self.particles.append(Particle(e.center_x,e.center_y,(180,230,255)))
            self._msg("BLIZZARD — enemies frozen solid for 6s!",2.0)
        elif key=="bloodlust":
            self.player.bloodlust_timer=10.0   # buffed from 8s to 10s
            self._msg("BLOODLUST active — kills heal 25 HP!",2.0)
        elif key=="timewarp":
            # TRUE time stop — set frozen_timer very high (enemies can't move at all)
            targets=([bref] if bref else list(elist))
            for e in targets:
                if e is None: continue
                e.frozen_timer=5.0   # complete stop for 5s
            self._msg("TIME WARP — time stopped!",2.0)

    # ── kills ─────────────────────────────────────────────────────────────────
    def _kill_enemy(self,e,dungeon=False):
        # Bloodlust: heal on kill (check BEFORE removing enemy)
        if self.player.bloodlust_timer>0:
            self.player.hp=min(self.player.max_hp,self.player.hp+25)
            # Small heal particle burst
            for _ in range(5): self.particles.append(Particle(self.player.center_x,self.player.center_y,(220,30,60)))
        levelled=self.player.gain_xp(e.xp_val)
        self.player.coins+=e.coin_drop; self.score+=10*self.stage_mgr.stage
        for _ in range(12): self.particles.append(Particle(e.center_x,e.center_y,(220,180,50)))
        e.remove_from_sprite_lists()
        if levelled: self._msg(f"LEVEL UP!  Player level {self.player.level}",2.0)
        if dungeon:
            self.dungeon.update(0)  # refresh cleared state
        else:
            if self.stage_mgr.register_kill(): self._advance_stage()

    def _kill_boss(self,dungeon=False):
        b=self.dungeon.boss if dungeon else self.boss
        if b is None: return
        self.player.gain_xp(400+self.stage_mgr.stage*25+(self.dungeon_floor*30 if dungeon else 0))
        coins=b.coin_drop+(self.dungeon_floor*15 if dungeon else 0)
        self.player.coins+=coins; self.score+=600
        for _ in range(50): self.particles.append(Particle(b.center_x,b.center_y,(255,200,0)))
        b.remove_from_sprite_lists()
        if dungeon:
            self.dungeon.boss=None; self.dungeon.cleared=True
            self._msg(f"DUNGEON LORD DEFEATED! +{coins} coins!",3.0)
        else:
            self.boss=None; self.boss_proj.clear()
            self._msg(f"BOSS DEFEATED! +{coins} coins!",3.0)
            self._advance_stage()

    def _advance_stage(self):
        is_boss=self.stage_mgr.next_stage(); s=self.stage_mgr.stage
        if is_boss:
            for e in list(self.enemy_list): e.remove_from_sprite_lists()
            self.boss=Boss(s); self._show_flash(f"STAGE {s}  ★  BOSS FIGHT!",3.0)
        else:
            self._show_flash(f"Stage {s}  —  Kill {self.stage_mgr.kills_needed}",2.5)

    def _spawn_enemy(self):
        if self.stage_mgr.is_boss: return
        if len(self.enemy_list)>=self.stage_mgr.enemy_cap(): return
        for _ in range(30):
            c=random.randint(0,COLS-1); r=random.randint(0,ROWS-1)
            wx=c*TILE+TILE//2; wy=r*TILE+TILE//2
            if math.hypot(wx-self.player.center_x,wy-self.player.center_y)>250:
                self.enemy_list.append(Enemy(wx,wy,self.game_map.tiles[r][c],self.stage_mgr.stage))
                return

    # ── HIT PROCESSING ───────────────────────────────────────────────────────
    def _process_proj_hits(self,proj_list,arrow_list,enemy_list,boss_ref,boss_proj_list,dt,dungeon=False):
        for proj in list(proj_list):
            if boss_ref and arcade.check_for_collision(proj,boss_ref):
                aff=AFFINITY.get(T_GRASS)
                dmg=int(proj.damage*1.5) if proj.ability==aff else proj.damage
                boss_ref.hp-=dmg
                for _ in range(8): self.particles.append(Particle(proj.center_x,proj.center_y,ELEM_AB[proj.ability]["color"]))
                if not proj.piercing: proj.remove_from_sprite_lists()
                if boss_ref.hp<=0: self._kill_boss(dungeon=dungeon)
                continue
            for e in list(enemy_list):
                if arcade.check_for_collision(proj,e):
                    aff=AFFINITY.get(e.tile_type)
                    dmg=int(proj.damage*1.5) if proj.ability==aff else proj.damage
                    e.hp-=dmg
                    for _ in range(8): self.particles.append(Particle(proj.center_x,proj.center_y,ELEM_AB[proj.ability]["color"]))
                    if not proj.piercing: proj.remove_from_sprite_lists()
                    if e.hp<=0: self._kill_enemy(e,dungeon=dungeon)
                    break

        for arr in list(arrow_list):
            if boss_ref and arcade.check_for_collision(arr,boss_ref):
                boss_ref.hp-=arr.damage
                for _ in range(5): self.particles.append(Particle(arr.center_x,arr.center_y,(210,180,100)))
                arr.remove_from_sprite_lists()
                if boss_ref.hp<=0: self._kill_boss(dungeon=dungeon)
                continue
            for e in list(enemy_list):
                if arcade.check_for_collision(arr,e):
                    e.hp-=arr.damage
                    for _ in range(5): self.particles.append(Particle(arr.center_x,arr.center_y,(210,180,100)))
                    arr.remove_from_sprite_lists()
                    if e.hp<=0: self._kill_enemy(e,dungeon=dungeon)
                    break

        for bp in list(boss_proj_list):
            if arcade.check_for_collision(bp,self.player):
                self._take_damage(bp.damage); bp.remove_from_sprite_lists()
                for _ in range(6): self.particles.append(Particle(self.player.center_x,self.player.center_y,(220,60,60)))

    def _boss_fire(self,b,proj_list):
        shots=b.choose_attack()
        spreads={1:[0],3:[-22,0,22],4:[-30,-10,10,30],5:[-40,-20,0,20,40]}
        angs=spreads.get(len(shots),[0])
        bx,by=norm(self.player.center_x-b.center_x,self.player.center_y-b.center_y)
        base=math.degrees(math.atan2(by,bx))
        for idx,(mk,_,_) in enumerate(shots):
            ang=base+angs[idx%len(angs)]; rad=math.radians(ang)
            nx,ny=math.cos(rad),math.sin(rad); spd=BOSS_MOVES[mk]["speed"]
            proj_list.append(Projectile(b.center_x,b.center_y,nx*spd,ny*spd,mk,"boss"))

    # ── DRAW ─────────────────────────────────────────────────────────────────
    def on_draw(self):
        self.clear()
        if self.start_screen:
            self._draw_start_screen(); return
        if self.in_dungeon:
            self._draw_dungeon()
        else:
            self._draw_overworld()
        self._draw_hud()
        for i,(msg,_) in enumerate(self.messages):
            arcade.draw_text(msg,SW//2,SH//2+80+i*30,(255,255,255),18,anchor_x="center",bold=True)
        if self.stage_flash>0:
            alpha=min(255,int(255*self.stage_flash))
            arcade.draw_text(self.stage_flash_txt,SW//2,SH//2+160,(255,220,60,alpha),34,anchor_x="center",bold=True)
        if self.shop_open: self.shop.draw(self.player,self.t)
        if self.game_over:
            arcade.draw_lrbt_rectangle_filled(0,SW,0,SH,(0,0,0,190))
            arcade.draw_text("YOU DIED",SW//2,SH//2+80,(220,30,30),64,anchor_x="center",bold=True)
            arcade.draw_text(f"Score: {self.score}   Stage: {self.stage_mgr.stage}   Level: {self.player.level}",
                             SW//2,SH//2+20,(220,220,220),22,anchor_x="center")
            arcade.draw_text("R — Restart     ESC — Quit",SW//2,SH//2-40,(180,180,180),18,anchor_x="center")
            arcade.draw_lrbt_rectangle_outline(SW//2-270,SW//2+270,SH//2-60,SH//2+110,(180,30,30),border_width=3)

    def _draw_overworld(self):
        self.game_map.draw(self.camera)
        for tr in self.treasures: tr.draw(self.camera,self.game_map)
        for proj in self.proj_list:
            sx,sy=self.camera.w2s(proj.center_x,proj.center_y)
            arcade.draw_circle_filled(sx,sy,ELEM_AB[proj.ability]["radius"],ELEM_AB[proj.ability]["color"])
        for arr in self.arrow_list:
            sx,sy=self.camera.w2s(arr.center_x,arr.center_y)
            arcade.draw_circle_filled(sx,sy,5,(210,180,100))
        for bp in self.boss_proj:
            sx,sy=self.camera.w2s(bp.center_x,bp.center_y)
            arcade.draw_circle_filled(sx,sy,BOSS_MOVES[bp.ability]["radius"],BOSS_MOVES[bp.ability]["color"])
        for e in self.enemy_list:
            ec,er=int(e.center_x//TILE),int(e.center_y//TILE)
            if not(0<=er<ROWS and 0<=ec<COLS and self.game_map.explored[er][ec]): continue
            sx,sy=self.camera.w2s(e.center_x,e.center_y)
            col=(100,160,255) if e.frozen_timer>0 else tuple(max(0,c-55) for c in TILE_COLORS.get(e.tile_type,(140,40,40)))
            arcade.draw_circle_filled(sx,sy,18,col)
            e.draw_hp_bar(self.camera,self.game_map)
        if self.boss: self.boss.draw(self.camera); self.boss.draw_hp_bar()
        for m in self.meteors: m.draw(self.camera)
        for cl in self.clones: cl.draw(self.camera)
        for sw in self.swings: sw.draw(self.camera)
        for bs in self.bow_shots: bs.draw(self.camera)
        for p in self.particles: p.draw(self.camera)
        psx,psy=self.camera.w2s(self.player.center_x,self.player.center_y)
        arcade.draw_circle_filled(psx,psy,20,(80,130,220))
        ring_col=(200,180,100) if self.player.weapon=="sword" else(100,200,120)
        arcade.draw_circle_outline(psx,psy,27,ring_col,border_width=2)
        arcade.draw_circle_outline(psx,psy,22,ELEM_AB[self.player.cur_elem]["color"],border_width=1)

    def _draw_dungeon(self):
        # Dark stone background
        arcade.draw_lrbt_rectangle_filled(0,SW,0,SH,(25,20,30))
        # Room
        l,b,r,t=DUNGEON_ROOMS[0]
        arcade.draw_lrbt_rectangle_filled(l,r,b,t,(50,45,55))
        arcade.draw_lrbt_rectangle_outline(l,r,b,t,(100,80,120),border_width=4)
        # Floor pattern
        for rx in range(l,r,64):
            for ry in range(b,t,64):
                arcade.draw_lrbt_rectangle_outline(rx,rx+64,ry,ry+64,(40,36,44),border_width=1)
        # Dungeon lord spawn circle if lord floor
        if self.dungeon and self.dungeon.is_lord_floor and self.dungeon.boss:
            arcade.draw_circle_outline(SW//2,SH//2,80,(180,0,200,80),border_width=3)

        cam=self.dungeon_cam
        # Projectiles
        for proj in self.dungeon_proj:
            sx,sy=cam.w2s(proj.center_x,proj.center_y)
            arcade.draw_circle_filled(sx,sy,ELEM_AB[proj.ability]["radius"],ELEM_AB[proj.ability]["color"])
        for arr in self.dungeon_arrows:
            sx,sy=cam.w2s(arr.center_x,arr.center_y)
            arcade.draw_circle_filled(sx,sy,5,(210,180,100))
        for bp in self.dungeon_boss_proj:
            sx,sy=cam.w2s(bp.center_x,bp.center_y)
            arcade.draw_circle_filled(sx,sy,BOSS_MOVES[bp.ability]["radius"],BOSS_MOVES[bp.ability]["color"])
        for e in list(self.dungeon.enemies):
            sx,sy=cam.w2s(e.center_x,e.center_y)
            col=(100,160,255) if e.frozen_timer>0 else tuple(max(0,c-55) for c in TILE_COLORS.get(e.tile_type,(140,40,40)))
            arcade.draw_circle_filled(sx,sy,18,col)
            e.draw_hp_bar(cam)
        if self.dungeon.boss:
            self.dungeon.boss.draw(cam); self.dungeon.boss.draw_hp_bar()
        for m in self.meteors: m.draw(cam)
        for cl in self.clones: cl.draw(cam)
        for sw in self.swings: sw.draw(cam)
        for bs in self.bow_shots: bs.draw(cam)
        for p in self.particles: p.draw(cam)
        # Player
        arcade.draw_circle_filled(self.player.center_x,self.player.center_y,20,(80,130,220))
        ring_col=(200,180,100) if self.player.weapon=="sword" else(100,200,120)
        arcade.draw_circle_outline(self.player.center_x,self.player.center_y,27,ring_col,border_width=2)

        # Dungeon UI overlay
        floor_lbl=f"Dungeon Floor {self.dungeon_floor}"
        if self.dungeon.is_lord_floor: floor_lbl+="  ★  DUNGEON LORD"
        arcade.draw_text(floor_lbl,SW//2,SH-28,(200,160,255),16,anchor_x="center",bold=True)
        if not self.dungeon.is_lord_floor:
            alive=len(self.dungeon.enemies); rem=max(0,self.dungeon.enemies_to_spawn-self.dungeon.spawned)
            arcade.draw_text(f"Enemies: {alive} alive  |  {rem} incoming",SW//2,SH-50,(180,180,180),13,anchor_x="center")
        if self.dungeon.cleared:
            arcade.draw_lrbt_rectangle_filled(SW//2-220,SW//2+220,SH//2-30,SH//2+30,(20,50,20,200))
            arcade.draw_lrbt_rectangle_outline(SW//2-220,SW//2+220,SH//2-30,SH//2+30,(60,200,60),border_width=2)
            arcade.draw_text("FLOOR CLEARED!  [N] Next floor   [X] Leave dungeon",
                             SW//2,SH//2,(100,255,100),15,anchor_x="center",bold=True)
            arcade.draw_text(f"+{50+self.dungeon_floor*20} coins reward already added!",
                             SW//2,SH//2-20,(200,200,100),12,anchor_x="center")

        # Dungeon button (bottom-left)
        self._draw_dungeon_button()

    def _draw_dungeon_button(self):
        bx,by,bw,bh=8,8,130,34
        col=(100,60,160) if not self.in_dungeon else(60,120,60)
        lbl="[X] Leave Dungeon" if self.in_dungeon else f"[L] Dungeon (F{self.dungeon_floor+1})"
        arcade.draw_lrbt_rectangle_filled(bx,bx+bw,by,by+bh,col)
        arcade.draw_lrbt_rectangle_outline(bx,bx+bw,by,by+bh,(180,140,220),border_width=2)
        arcade.draw_text(lbl,bx+bw//2,by+9,(220,200,255),10,anchor_x="center")

    def _draw_start_screen(self):
        """Full start screen drawn before game begins."""
        # Background gradient effect
        arcade.draw_lrbt_rectangle_filled(0,SW,0,SH,(8,8,20))
        # Animated star particles (use t for shimmer)
        random.seed(42)
        for _ in range(80):
            sx=random.randint(0,SW); sy=random.randint(0,SH)
            sz=random.randint(1,3)
            flicker=abs(math.sin(self.t*random.uniform(0.5,2)+random.random()*6))
            alpha=int(100+155*flicker)
            arcade.draw_circle_filled(sx,sy,sz,(200,200,255,alpha))
        random.seed()

        # Title
        arcade.draw_text("CARTOMANCER",SW//2,SH//2+180,(255,200,50),72,anchor_x="center",bold=True)
        arcade.draw_text("Map the world. Master the elements. Survive.",
                         SW//2,SH//2+120,(180,160,120),18,anchor_x="center")

        # Animated glow ring behind button
        pulse=0.8+0.2*math.sin(self.t*3)
        arcade.draw_circle_outline(SW//2,SH//2-30,int(70*pulse),(255,200,50,80),border_width=int(8*pulse))

        # START button
        bx,by=SW//2-100,SH//2-60; bw,bh=200,60
        arcade.draw_lrbt_rectangle_filled(bx,bx+bw,by,by+bh,(60,140,60))
        arcade.draw_lrbt_rectangle_outline(bx,bx+bw,by,by+bh,(120,255,120),border_width=3)
        arcade.draw_text("START",SW//2,by+18,(255,255,255),26,anchor_x="center",bold=True)

        # Controls preview
        arcade.draw_text("WASD: Move   LClick: Attack   RClick: Ability   B: Shop   L: Dungeon",
                         SW//2,SH//2-110,(130,130,130),13,anchor_x="center")
        arcade.draw_text("Press  ENTER  or  SPACE  or  click  START",
                         SW//2,SH//2-140,(100,100,120),12,anchor_x="center")

    # ── HUD ──────────────────────────────────────────────────────────────────
    def _draw_hud(self):
        pad=12; bw=180

        # HP bar
        arcade.draw_lrbt_rectangle_filled(pad,pad+bw,SH-30,SH-14,(90,0,0))
        arcade.draw_lrbt_rectangle_filled(pad,pad+bw*max(0,self.player.hp/self.player.max_hp),SH-30,SH-14,(60,200,60))
        arcade.draw_text(f"HP {self.player.hp}/{self.player.max_hp}",pad+4,SH-29,(255,255,255),11)
        # XP bar
        arcade.draw_lrbt_rectangle_filled(pad,pad+bw,SH-46,SH-33,(28,28,90))
        arcade.draw_lrbt_rectangle_filled(pad,pad+bw*(self.player.xp/self.player.xp_next),SH-46,SH-33,(110,70,210))
        arcade.draw_text(f"LVL {self.player.level}  XP {self.player.xp}/{self.player.xp_next}",pad+4,SH-45,(255,255,255),11)
        # Coins + weapon + armour
        arcade.draw_text(f"Coins: {self.player.coins}",pad,SH-64,(255,215,0),14,bold=True)
        if self.player.weapon=="sword":
            winfo=f"[Q] {self.player.sword['name']}  DMG {self.player.sword['damage']}"
        else:
            winfo=f"[Q] {self.player.bow['name']}  DMG {self.player.bow['damage']}"
        if self.player.bloodlust_timer>0: winfo+=f"  ♥{self.player.bloodlust_timer:.0f}s"
        arcade.draw_text(winfo,pad,SH-82,(200,200,200),12)
        arcade.draw_text(f"Armour: {self.player.armour['name']}  DEF {self.player.armour['defense']}%",
                         pad,SH-98,(100,180,255),11)

        # ── Elemental ability cards ────────────────────────────────────────────
        cw=160; ch=74; gap=6
        total_w=len(ELEM_KEYS)*(cw+gap)-gap
        ax=(SW-total_w)//2; ay=pad

        for i,key in enumerate(ELEM_KEYS):
            a=ELEM_AB[key]; sx=ax+i*(cw+gap); sel=(i==self.player.elem_idx)
            cd=self.player.elem_cds[key]; ready=cd<=0

            # Shadow
            arcade.draw_lrbt_rectangle_filled(sx+3,sx+cw+3,ay-3,ay+ch-3,(0,0,0,70))
            # Card bg
            bg=(48,44,12) if sel else(26,26,28)
            arcade.draw_lrbt_rectangle_filled(sx,sx+cw,ay,ay+ch,bg)
            # Left colour strip
            arcade.draw_lrbt_rectangle_filled(sx,sx+5,ay,ay+ch,a["color"])
            # Top glow if selected
            if sel: arcade.draw_lrbt_rectangle_filled(sx,sx+cw,ay+ch-4,ay+ch,a["color"])
            # Border
            arcade.draw_lrbt_rectangle_outline(sx,sx+cw,ay,ay+ch,a["color"] if sel else(45,45,50),border_width=2 if sel else 1)

            # Ability icon  (right side of card)
            icon_x=sx+cw-30; icon_y=ay+ch//2
            draw_ability_icon(icon_x,icon_y,a["icon"],size=22,t=self.t)

            # Key badge
            arcade.draw_lrbt_rectangle_filled(sx+8,sx+28,ay+ch-18,ay+ch-4,a["color"] if sel else(42,42,48))
            arcade.draw_text(f"[{a['key']}]",sx+10,ay+ch-17,(255,255,255),10,bold=True)
            # Name
            arcade.draw_text(a["label"],sx+32,ay+ch-17,a["color"] if sel else(155,155,160),12,bold=sel)
            # Stats
            arcade.draw_text(f"DMG {a['damage']}  CD {a['cooldown']}s",sx+8,ay+ch-34,(110,110,110),10)
            # Cooldown bar + status
            bar_x=sx+8; bar_w=cw-16; bar_y=ay+6; bar_h=14
            arcade.draw_lrbt_rectangle_filled(bar_x,bar_x+bar_w,bar_y,bar_y+bar_h,(35,35,35))
            if cd>0:
                filled=int(bar_w*(1-cd/a["cooldown"]))
                arcade.draw_lrbt_rectangle_filled(bar_x,bar_x+filled,bar_y,bar_y+bar_h,a["color"])
                arcade.draw_lrbt_rectangle_filled(sx,sx+cw,ay,ay+ch,(0,0,0,80))
                arcade.draw_text(f"{cd:.1f}s",sx+cw//2-10,ay+ch//2-8,(220,220,220),15,bold=True)
            else:
                arcade.draw_lrbt_rectangle_filled(bar_x,bar_x+bar_w,bar_y,bar_y+bar_h,(30,80,30))
                arcade.draw_text("READY",bar_x+bar_w//2-18,bar_y+1,(80,230,80),11,bold=True)

        # ── Special ability mini-cards ─────────────────────────────────────────
        sw=66; sh=58; sp_y=pad
        sp_x=SW-pad-len(SPECIAL_KEYS)*(sw+4)
        for i,key in enumerate(SPECIAL_KEYS):
            sp=SPECIALS[key]; sx=sp_x+i*(sw+4)
            owned=key in self.player.spec_unlocked; cd=self.player.spec_cds[key]
            bg=(22,22,35) if not owned else((26,48,26) if cd<=0 else(40,24,24))
            arcade.draw_lrbt_rectangle_filled(sx,sx+sw,sp_y,sp_y+sh,bg)
            border=(55,55,75) if not owned else(sp["color"] if cd<=0 else(90,40,40))
            arcade.draw_lrbt_rectangle_outline(sx,sx+sw,sp_y,sp_y+sh,border,border_width=2 if owned else 1)
            badge=sp["color"] if owned else(55,55,65)
            arcade.draw_lrbt_rectangle_filled(sx+4,sx+24,sp_y+sh-16,sp_y+sh-4,badge)
            arcade.draw_text(f"[{sp['key']}]",sx+6,sp_y+sh-15,(255,255,255) if owned else(100,100,100),9,bold=True)
            arcade.draw_text(sp["label"][:8],sx+4,sp_y+sh-30,(195,195,195) if owned else(65,65,65),9)
            if owned:
                bar_x=sx+4; bar_w2=sw-8; bar_y2=sp_y+4; bar_h2=10
                arcade.draw_lrbt_rectangle_filled(bar_x,bar_x+bar_w2,bar_y2,bar_y2+bar_h2,(35,35,35))
                if cd>0:
                    arcade.draw_lrbt_rectangle_filled(sx,sx+sw,sp_y,sp_y+sh,(0,0,0,140))
                    arcade.draw_text(f"{cd:.0f}s",sx+sw//2-10,sp_y+sh//2-10,(220,220,220),14,bold=True)
                    filled2=int(bar_w2*(1-cd/sp["cooldown"]))
                    arcade.draw_lrbt_rectangle_filled(bar_x,bar_x+filled2,bar_y2,bar_y2+bar_h2,sp["color"])
                else:
                    arcade.draw_lrbt_rectangle_filled(bar_x,bar_x+bar_w2,bar_y2,bar_y2+bar_h2,(28,70,28))
                    arcade.draw_text("RDY",sx+sw//2-10,sp_y+5,(80,220,80),11,bold=True)
            else:
                arcade.draw_text("LOCKED",sx+4,sp_y+8,(65,65,65),9)

        # Stage / score
        sm=self.stage_mgr
        stg=f"Stage {sm.stage}"
        if sm.is_boss: stg+="  [BOSS]"
        elif not self.in_dungeon: stg+=f"  {sm.kills_done}/{sm.kills_needed}"
        arcade.draw_text(stg,SW-pad,SH-30,(200,200,255),13,anchor_x="right")
        arcade.draw_text(f"Score: {self.score}",SW-pad,SH-50,(255,255,255),13,anchor_x="right")

        # Zone info (overworld only)
        if not self.in_dungeon:
            tile=self.game_map.tile_at(self.player.center_x,self.player.center_y)
            names={T_GRASS:"Grassland",T_LAVA:"Lava Fields",T_ICE:"Frozen Wastes",T_STORM:"Stormlands"}
            info=f"Zone: {names.get(tile,'?')}"
            aff=AFFINITY.get(tile)
            if aff: info+=f"  ·  Weak to {aff.capitalize()}"
            arcade.draw_text(info,SW//2,SH-16,(130,130,130),12,anchor_x="center")

        # Dungeon button (overworld)
        if not self.in_dungeon: self._draw_dungeon_button()

        # Controls
        arcade.draw_text(
            "LClick: attack   RClick/1-3: spell   Q: weapon   4-9: specials   B: shop   D: dungeon",
            SW//2,SH-30,(70,70,70),10,anchor_x="center")

    # ── UPDATE ───────────────────────────────────────────────────────────────
    def on_update(self,dt):
        if self.start_screen: self.t+=dt; return
        if self.game_over: return
        if self.shop_open: return
        self.t+=dt

        if self.stage_flash>0: self.stage_flash=max(0,self.stage_flash-dt)
        self.messages=[[m,t-dt] for m,t in self.messages if t-dt>0]

        if self.in_dungeon:
            self._update_dungeon(dt)
        else:
            self._update_overworld(dt)

        # Swings / bow_shots / particles (shared)
        for sw in self.swings: sw.update(dt)
        self.swings=[s for s in self.swings if s.alive]
        for bs in self.bow_shots: bs.update(dt)
        self.bow_shots=[bs for bs in self.bow_shots if bs.alive]
        for p in self.particles: p.update(dt)
        self.particles=[p for p in self.particles if p.alive]

    def _update_overworld(self,dt):
        self.player.update_movement(dt)
        self.camera.update(self.player.center_x,self.player.center_y)
        self.game_map.reveal(self.player.center_x,self.player.center_y,3)

        for t in self.treasures:
            if t.check_pickup(self.player.center_x,self.player.center_y):
                t.opened=True; self.player.coins+=t.coins; self._msg(f"Treasure! +{t.coins} coins",1.5)

        for p in list(self.proj_list):   p.tick(dt)
        for a in list(self.arrow_list):  a.tick(dt)
        for b in list(self.boss_proj):   b.tick(dt)

        for m in list(self.meteors):
            m.update(dt)
            if m.ready and not m.exploded:
                m.exploded=True
                for e in list(self.enemy_list)+([self.boss] if self.boss else[]):
                    if e and math.hypot(e.center_x-m.wx,e.center_y-m.wy)<55:
                        e.hp-=m.damage
                        for _ in range(10): self.particles.append(Particle(m.wx,m.wy,(255,120,0)))
                        if e.hp<=0:
                            self._kill_boss() if(self.boss and e is self.boss) else self._kill_enemy(e)
        self.meteors=[m for m in self.meteors if not m.exploded or m.age<m.delay+0.3]

        for cl in list(self.clones):
            target=cl.update(self.enemy_list,self.boss,dt)
            dmg=cl.try_attack(target)
            if dmg and target:
                target.hp-=dmg
                for _ in range(4): self.particles.append(Particle(target.center_x,target.center_y,(180,100,255)))
                if target.hp<=0:
                    self._kill_boss() if(self.boss and target is self.boss) else self._kill_enemy(target)
            if not cl.alive: self.clones.remove(cl)

        # Boss or enemies
        if self.boss:
            self.boss.update_ai(self.player.center_x,self.player.center_y,dt)
            self.boss.atk_timer-=dt
            if self.boss.atk_timer<=0: self.boss.atk_timer=self.boss.atk_cd; self._boss_fire(self.boss,self.boss_proj)
            if arcade.check_for_collision(self.boss,self.player):
                self._take_damage(int(self.boss.contact_dmg*dt))
        else:
            for e in list(self.enemy_list):
                e.tick_status(dt); e.move_toward(self.player.center_x,self.player.center_y,dt)
                if arcade.check_for_collision(e,self.player):
                    self._take_damage(int(e.contact_dmg*dt))
            self.spawn_timer+=dt
            if self.spawn_timer>=self.stage_mgr.spawn_interval(): self.spawn_timer=0.0; self._spawn_enemy()

        self._process_proj_hits(self.proj_list,self.arrow_list,self.enemy_list,self.boss,self.boss_proj,dt,dungeon=False)

    def _update_dungeon(self,dt):
        self.player.update_movement(dt)
        # Clamp player to dungeon room
        l,b,r,t=DUNGEON_ROOMS[0]
        self.player.center_x=clamp(self.player.center_x,l+22,r-22)
        self.player.center_y=clamp(self.player.center_y,b+22,t-22)
        self.player.sword_cd=max(0,self.player.sword_cd-dt)
        self.player.bow_cd=max(0,self.player.bow_cd-dt)
        for k in ELEM_KEYS: self.player.elem_cds[k]=max(0,self.player.elem_cds[k]-dt)
        for k in SPECIAL_KEYS: self.player.spec_cds[k]=max(0,self.player.spec_cds[k]-dt)
        self.player.bloodlust_timer=max(0,self.player.bloodlust_timer-dt)

        for p in list(self.dungeon_proj):   p.tick(dt)
        for a in list(self.dungeon_arrows): a.tick(dt)
        for b in list(self.dungeon_boss_proj): b.tick(dt)

        for m in list(self.meteors):
            m.update(dt)
            if m.ready and not m.exploded:
                m.exploded=True
                targets=list(self.dungeon.enemies)+([self.dungeon.boss] if self.dungeon.boss else[])
                for e in targets:
                    if e and math.hypot(e.center_x-m.wx,e.center_y-m.wy)<55:
                        e.hp-=m.damage
                        for _ in range(10): self.particles.append(Particle(m.wx,m.wy,(255,120,0)))
                        if e.hp<=0:
                            self._kill_boss(dungeon=True) if(self.dungeon.boss and e is self.dungeon.boss) else self._kill_enemy(e,dungeon=True)
        self.meteors=[m for m in self.meteors if not m.exploded or m.age<m.delay+0.3]

        for cl in list(self.clones):
            target=cl.update(self.dungeon.enemies,self.dungeon.boss,dt)
            dmg=cl.try_attack(target)
            if dmg and target:
                target.hp-=dmg
                for _ in range(4): self.particles.append(Particle(target.center_x,target.center_y,(180,100,255)))
                if target.hp<=0:
                    self._kill_boss(dungeon=True) if(self.dungeon.boss and target is self.dungeon.boss) else self._kill_enemy(target,dungeon=True)
            if not cl.alive: self.clones.remove(cl)

        db=self.dungeon.boss
        if db:
            db.update_ai(self.player.center_x,self.player.center_y,dt)
            db.atk_timer-=dt
            if db.atk_timer<=0: db.atk_timer=db.atk_cd; self._boss_fire(db,self.dungeon_boss_proj)
            # Dungeon lord spawns enemies
            if db.spawn_cd<=0:
                db.spawn_cd=max(3.0,8.0-self.dungeon_floor*0.3)
                if len(self.dungeon.enemies)<10: self.dungeon.spawn_from_lord()
            if arcade.check_for_collision(db,self.player):
                self._take_damage(int(db.contact_dmg*dt))

        for e in list(self.dungeon.enemies):
            e.tick_status(dt); e.move_toward(self.player.center_x,self.player.center_y,dt)
            if arcade.check_for_collision(e,self.player):
                self._take_damage(int(e.contact_dmg*dt))

        self._process_proj_hits(self.dungeon_proj,self.dungeon_arrows,self.dungeon.enemies,
                                 self.dungeon.boss,self.dungeon_boss_proj,dt,dungeon=True)
        self.dungeon.update(dt)

        # Reward on clear
        if self.dungeon.cleared and self.dungeon_cleared_timer==0.0:
            reward=50+self.dungeon_floor*20
            self.player.coins+=reward
            self.dungeon_cleared_timer=0.01  # mark rewarded

    # ── INPUT ─────────────────────────────────────────────────────────────────
    def on_mouse_motion(self,x,y,dx,dy):
        if self.in_dungeon: self.mouse_wx,self.mouse_wy=x,y
        else:               self.mouse_wx,self.mouse_wy=self.camera.s2w(x,y)

    def on_mouse_press(self,x,y,button,modifiers):
        if self.start_screen:
            # clicking START button
            if button==arcade.MOUSE_BUTTON_LEFT:
                bx,by=SW//2-100,SH//2-60
                if bx<x<bx+200 and by<y<by+60: self.setup()
            return
        if self.shop_open or self.game_over: return
        if button==arcade.MOUSE_BUTTON_LEFT:
            if self.player.weapon=="sword": self._sword_attack()
            else:                            self._bow_shoot()
        elif button==arcade.MOUSE_BUTTON_RIGHT:
            self._fire_elem()

    def on_key_press(self,key,modifiers):
        k=key
        # Start screen — any key or ENTER starts
        if self.start_screen:
            if k in(arcade.key.RETURN,arcade.key.SPACE,arcade.key.ESCAPE):
                if k==arcade.key.ESCAPE: arcade.exit()
                else: self.setup()
            return
        if self.game_over:
            if k==arcade.key.R: self.setup()
            elif k==arcade.key.ESCAPE: arcade.exit()
            return
        if k in(arcade.key.W,arcade.key.UP):    self.player.moving_up=True
        if k in(arcade.key.S,arcade.key.DOWN):  self.player.moving_down=True
        if k in(arcade.key.A,arcade.key.LEFT):  self.player.moving_left=True
        if k in(arcade.key.D,arcade.key.RIGHT): self.player.moving_right=True

        # Block all combat/ability keys when shop is open
        if not self.shop_open:
            if k==arcade.key.KEY_1: self._fire_elem(0)
            if k==arcade.key.KEY_2: self._fire_elem(1)
            if k==arcade.key.KEY_3: self._fire_elem(2)
            if k==arcade.key.KEY_4: self._use_special("clone")
            if k==arcade.key.KEY_5: self._use_special("vortex")
            if k==arcade.key.KEY_6: self._use_special("meteor")
            if k==arcade.key.KEY_7: self._use_special("blizzard")
            if k==arcade.key.KEY_8: self._use_special("bloodlust")
            if k==arcade.key.KEY_9: self._use_special("timewarp")
            if k==arcade.key.Q:
                self.player.weapon="bow" if self.player.weapon=="sword" else"sword"
                self._msg(f"Switched to {self.player.weapon.capitalize()}!",1.0)

        if k==arcade.key.B: self.shop_open=not self.shop_open
        if k==arcade.key.TAB and self.shop_open: self.shop.page=(self.shop.page+1)%3
        if k==arcade.key.E and not self.shop_open:
            self.game_map.reveal(self.player.center_x,self.player.center_y,5)
            self._msg("Atlas updated...",1.2)
        # Dungeon: L key (not D)
        if k==arcade.key.L and not self.shop_open:
            if self.in_dungeon: self._exit_dungeon()
            else:               self._enter_dungeon()
        if k==arcade.key.X and self.in_dungeon: self._exit_dungeon()
        if k==arcade.key.N and self.in_dungeon and self.dungeon and self.dungeon.cleared:
            self._enter_dungeon()
        if k==arcade.key.ESCAPE:
            if self.shop_open: self.shop_open=False
            elif self.in_dungeon: self._exit_dungeon()
            else: arcade.exit()

    def on_text(self,text):
        if not self.shop_open: return
        t=text.lower()
        if len(t)==2 and t[1].isdigit():
            slot=int(t[1])-1
            if t[0]=="s":   msg=self.shop.try_buy_sword(slot,self.player)
            elif t[0]=="b": msg=self.shop.try_buy_bow(slot,self.player)
            elif t[0]=="a": msg=self.shop.try_buy_armour(slot,self.player)
            else: msg=None
            if msg: self._msg(msg,2.0)
        buy_map={"t":0,"y":1,"u":2,"i":3,"o":4,"p":5}
        if t in buy_map and self.shop.page==1:
            msg=self.shop.try_buy_special(buy_map[t],self.player)
            if msg: self._msg(msg,2.0)

    def on_key_release(self,key,modifiers):
        k=key
        if k in(arcade.key.W,arcade.key.UP):    self.player.moving_up=False
        if k in(arcade.key.S,arcade.key.DOWN):  self.player.moving_down=False
        if k in(arcade.key.A,arcade.key.LEFT):  self.player.moving_left=False
        if k in(arcade.key.D,arcade.key.RIGHT): self.player.moving_right=False


def main():
    w=CartomancerGame(); w.setup(); arcade.run()

if __name__=="__main__":
    main()
