import pygame
import math
import random
from init_map import map_data_blocks, map_data_doors
import time

pygame.init()
pygame.font.init()
pygame.mixer.init()

# -------------------- CONFIG --------------------
WIDTH, HEIGHT = 1920, 1080
WORLD_CELLS_X = 1000
WORLD_CELLS_Y = 1000
CHUNK_SIZE = 32  # requested
TILE_SIZE = 50

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
x_center, y_center = WIDTH // 2, HEIGHT // 2

FONT = pygame.font.SysFont("consolas", 18)
BIG_FONT = pygame.font.SysFont("impact", 30)
Clock = pygame.time.Clock()

# -------------------- Chunk / World implementation --------------------
class Chunk:
    def __init__(self):
        # blocks: (lx,ly) -> Block
        self.blocks = {}
        # entities: (lx,ly) -> [Entity,...]
        self.entities = {}

class World:
    def __init__(self, width, height, chunk_size):
        self.width = width
        self.height = height
        self.chunk_size = chunk_size
        self.chunks = {}  # (cx,cy) -> Chunk

    def _in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def get_chunk_coords(self, x, y):
        return x // self.chunk_size, y // self.chunk_size

    def get_local_coords(self, x, y):
        return x % self.chunk_size, y % self.chunk_size

    def get_chunk(self, cx, cy, create=False):
        if not (0 <= cx * self.chunk_size < self.width) or not (0 <= cy * self.chunk_size < self.height):
            # chunk outside world bounds
            return None
        key = (cx, cy)
        if key not in self.chunks:
            if create:
                self.chunks[key] = Chunk()
            else:
                return None
        return self.chunks[key]

    # Blocks API
    def get_block(self, x, y):
        if not self._in_bounds(x, y):
            return None
        cx, cy = self.get_chunk_coords(x, y)
        chunk = self.get_chunk(cx, cy, create=False)
        if not chunk:
            return None
        lx, ly = self.get_local_coords(x, y)
        return chunk.blocks.get((lx, ly))

    def set_block(self, x, y, block):
        if not self._in_bounds(x, y):
            return
        cx, cy = self.get_chunk_coords(x, y)
        chunk = self.get_chunk(cx, cy, create=True)
        lx, ly = self.get_local_coords(x, y)
        if block is None:
            # delete
            if (lx, ly) in chunk.blocks:
                del chunk.blocks[(lx, ly)]
        else:
            chunk.blocks[(lx, ly)] = block

    # Entities API
    def _get_entity_list(self, x, y, create=False):
        if not self._in_bounds(x, y):
            return [] if not create else None
        cx, cy = self.get_chunk_coords(x, y)
        chunk = self.get_chunk(cx, cy, create=create)
        if not chunk:
            return []
        lx, ly = self.get_local_coords(x, y)
        if (lx, ly) not in chunk.entities:
            if create:
                chunk.entities[(lx, ly)] = []
            else:
                return []
        return chunk.entities[(lx, ly)]

    def add_entity(self, x, y, entity):
        lst = self._get_entity_list(x, y, create=True)
        if lst is not None and entity not in lst:
            lst.append(entity)

    def remove_entity(self, x, y, entity):
        lst = self._get_entity_list(x, y, create=False)
        if lst and entity in lst:
            lst.remove(entity)

    def get_entities(self, x, y):
        return list(self._get_entity_list(x, y, create=False))

# Proxy objects so existing indexing game_map[x][y] and entities[x][y] still work
class ColumnProxy:
    def __init__(self, world, x):
        self.world = world
        self.x = x
    def __getitem__(self, y):
        return self.world.get_block(self.x, y)
    def __setitem__(self, y, value):
        self.world.set_block(self.x, y, value)

class GameMapProxy:
    def __init__(self, world):
        self.world = world
    def __getitem__(self, x):
        return ColumnProxy(self.world, x)

class EntitiesCellProxy:
    def __init__(self, world, x, y):
        self.world = world
        self.x = x
        self.y = y
    def _list(self, create=False):
        return self.world._get_entity_list(self.x, self.y, create=create)
    def append(self, item):
        self.world.add_entity(self.x, self.y, item)
    def remove(self, item):
        self.world.remove_entity(self.x, self.y, item)
    def __iter__(self):
        return iter(self._list(create=False))
    def __len__(self):
        return len(self._list(create=False))
    def __getitem__(self, idx):
        return self._list(create=False)[idx]
    def __contains__(self, item):
        return item in self._list(create=False)
    def copy(self):
        return list(self._list(create=False))
    def __repr__(self):
        return repr(self._list(create=False))
    def __getslice__(self, i, j):
        return self._list(create=False)[i:j]

class EntitiesColumnProxy:
    def __init__(self, world, x):
        self.world = world
        self.x = x
    def __getitem__(self, y):
        return EntitiesCellProxy(self.world, self.x, y)

class EntitiesGridProxy:
    def __init__(self, world):
        self.world = world
    def __getitem__(self, x):
        return EntitiesColumnProxy(self.world, x)

# create world and proxies
world = World(WORLD_CELLS_X, WORLD_CELLS_Y, CHUNK_SIZE)
game_map = GameMapProxy(world)  # preserve game_map[x][y] syntax
entities = EntitiesGridProxy(world)  # preserve entities[x][y] syntax

# keep entities_list for easy iteration over all entities
entities_list = []
lines = []
rockets = set()
particles = set()
vehicles = set()

# -------------------- Assets & UI --------------------
opacity_50 = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
opacity_50.set_alpha(128)

# sounds (wrap in try/except to avoid crashes if files missing)
def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None

pistol_shoot_sound = load_sound("assets/sounds/shoot_pistol.mp3")
rifle_shoot_sound = load_sound("assets/sounds/shoot_rifle.wav")
rifle_reload_sound = load_sound("assets/sounds/rifle_reload.mp3")
pistol_reload_sound = load_sound("assets/sounds/pistol_reload.mp3")
empty_ammo_sound = load_sound("assets/sounds/empty_ammo.mp3")
punch_sound = load_sound("assets/sounds/punch.mp3")
rpg_shoot_sound = load_sound("assets/sounds/shoot_rpg.mp3")
rpg_reload_sound = load_sound("assets/sounds/rpg_reload.mp3")
explosion_sound = load_sound("assets/sounds/explosion.mp3")

if explosion_sound:
    explosion_sound.play()
    pygame.time.wait(200)

# -------------------- Game objects (Block, Pickup, Door, Entity, etc) --------------------
class Pickup:
    def __init__(self, x, y, type="", to=(0, 0)):
        self.x = x
        self.y = y
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        self.collideable = False
        self.interactable = False
        self.surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        self.surf.fill((0, 0, 0, 0))
        self.last_picked_up = 0
        self.type = type
        self.opacity = 255
        self.opacity_going_down = True

        if type.lower() == "health":
            points = [
                (25, 40),
                (10, 25),
                (10, 15),
                (15, 10),
                (25, 20),
                (35, 10),
                (40, 15),
                (40, 25),
            ]
            pygame.draw.polygon(self.surf, (220, 20, 60), points)
        if type.lower() == "tp":
            points = [
                (15, 10),
                (35, 10),
                (25, 50)
            ]
            self.to = to
            pygame.draw.polygon(self.surf, (227, 237, 28), points)
        # place into the world
        world.set_block(x, y, self)

    def on_pickup(self, entity):
        #if entity is not Player:
        #    return
        if self.type == "health":
            if time.time() - self.last_picked_up < 60:
                return
            entity.hp = entity.max_hp
            self.last_picked_up = time.time()
            # deleting
            world.set_block(self.x, self.y, None)
            
        if self.type == "tp":
            entity.x = self.to[0] * TILE_SIZE
            entity.y = self.to[1] * TILE_SIZE

    def draw(self):
        self.surf.set_alpha(self.opacity)
        screen.blit(self.surf, (self.x * TILE_SIZE + cam[0], self.y * TILE_SIZE + cam[1]))
        if self.opacity_going_down:
            self.opacity -= 3
            if self.opacity == 3:
                self.opacity_going_down = False
        else:
            self.opacity += 3
            if self.opacity > 250:
                self.opacity_going_down = True

    def draw_for_minimap(self, surf):
        return

class Block:
    def __init__(self, x, y, colour=(100, 100, 100)):
        self.x = x
        self.y = y
        self.colour = colour
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        self.interactable = False
        self.collideable = True
        # store reference somewhere if needed
        # place into world
        world.set_block(x, y, self)

    def draw(self):
        pygame.draw.rect(screen, self.colour, (self.x * TILE_SIZE + cam[0], self.y * TILE_SIZE + cam[1], TILE_SIZE, TILE_SIZE))

    def draw_for_minimap(self, surf):
        pygame.draw.rect(surf, self.colour, (150 + self.x * 2, 150 + self.y * 2, 2, 2))

class Door(Block):
    def __init__(self, x, y, anchor="top", colour=(145, 94, 39)):
        super().__init__(x, y, colour)
        self.interactable = True
        self.open = False
        self.anchor = anchor
        self.base_x, self.base_y = x * TILE_SIZE, y * TILE_SIZE
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, 10)

    def interact(self):
        if self.open:
            future_rect = pygame.Rect(self.base_x, self.base_y, 10, TILE_SIZE)
        else:
            future_rect = pygame.Rect(self.base_x, self.base_y, TILE_SIZE, 10)

        min_cx = future_rect.left // TILE_SIZE
        max_cx = (future_rect.right - 1) // TILE_SIZE
        min_cy = future_rect.top // TILE_SIZE
        max_cy = (future_rect.bottom - 1) // TILE_SIZE

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if 0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y:
                    for entity in entities[cx][cy]:
                        if entity.check_collision_rect(future_rect):
                            return False

        self.rect = future_rect
        self.open = not self.open
        return True

    def draw(self):
        pygame.draw.rect(screen, self.colour, (self.rect.x + cam[0], self.rect.y + cam[1], self.rect.width, self.rect.height))

# --- place initial blocks/doors ---
for block in map_data_blocks:
    Block(*block)
for door in map_data_doors:
    Door(*door)

# -------------------- Weapons, Rocket, Particle (kept mostly same) --------------------
class Weapon:
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo <= 0:
            self.cooldown = 0.3
            if empty_ammo_sound:
                empty_ammo_sound.play()
            if shooter is not Player:
                self.reload()
            return
        if self.shoot_sound:
            self.shoot_sound.play()
        angle = get_degrees(shooter.looking_towards[0] - shooter.x, shooter.looking_towards[1] - shooter.y)
        angle += random.uniform(-self.recoil - int(self.recoil), self.recoil + int(self.recoil))
        result = raycast((shooter.x, shooter.y), angle, shooter=shooter)
        if result:
            target, distance = result
            if isinstance(target, Entity):
                if target is Player:
                    target.hp -= self.damage / 2
                else:
                    target.hp -= self.damage
                if target.hp <= 0:
                    target.remove()
            a = circularize(angle, distance)
            lines.append({
                "x": shooter.x, "y": shooter.y,
                "end_x": shooter.x + a[0],
                "end_y": shooter.y + a[1],
                "time_left": 0.5
            })
        else:
            end = circularize(angle, 2000)
            lines.append({
                "x": shooter.x, "y": shooter.y,
                "end_x": shooter.x + end[0],
                "end_y": shooter.y + end[1],
                "time_left": 0.5
            })
        self.cooldown = self.rate_of_fire
        shooter.recoil += 1.2
        self.ammo -= 1
    def reload(self):
        if self.magazines > 0:
            self.magazines -= 1
            if self.reload_sound:
                self.reload_sound.play()
            self.cooldown = self.reload_time
            self.ammo = self.magazine_size

class Pistol(Weapon):
    def __init__(self, magazines=2):
        self.damage = 10
        self.rate_of_fire = 0.2
        self.recoil = 1
        self.cooldown = 0
        self.shoot_sound = pistol_shoot_sound
        self.reload_sound = pistol_reload_sound
        self.magazine_size = 12
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 1.3

class Rifle(Weapon):
    def __init__(self, magazines=2):
        self.damage = 20
        self.rate_of_fire = 0.1
        self.recoil = 2
        self.cooldown = 0
        self.shoot_sound = rifle_shoot_sound
        self.reload_sound = rifle_reload_sound
        self.magazine_size = 30
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 2

class Punch(Weapon):
    def __init__(self):
        self.cooldown = 0
        self.ammo = 1
        self.magazine_size = 1
        self.magazines = 0
    def shoot(self, shooter):
        if self.cooldown <= 0:
            if punch_sound:
                punch_sound.play()
            self.cooldown = 0.5
            dx, dy = circularize(shooter.rotation, 40)
            end_x, end_y = shooter.x + dx, shooter.y + dy
            lines.append({
                "x": shooter.x, "y": shooter.y,
                "end_x": end_x,
                "end_y": end_y,
                "time_left": 0.5
            })
            for e in entities[int(shooter.x // TILE_SIZE)][int(shooter.y // TILE_SIZE)][:]:
                if e.check_collision_point(end_x, end_y):
                    e.hp -= 10
    def reload(self):
        return None

class RPG(Weapon):
    def __init__(self, magazines=5):
        self.damage = 1000
        self.rate_of_fire = 3
        self.recoil = 2
        self.cooldown = 0
        self.shoot_sound = rpg_shoot_sound
        self.reload_sound = rpg_reload_sound
        self.magazine_size = 1
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 3
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo <= 0:
            self.cooldown = 0.3
            if empty_ammo_sound:
                empty_ammo_sound.play()
            return
        else:
            if rpg_shoot_sound:
                rpg_shoot_sound.play()
            Rocket(shooter.x, shooter.y, shooter.rotation)
            self.cooldown = self.rate_of_fire
            shooter.recoil += 20
            self.ammo -= 1

class Rocket:
    def __init__(self, x, y, angle, target=None):
        self.speed = 20
        self.x = x
        self.y = y
        self.target = target
        self.dx, self.dy = circularize(angle, self.speed)
        self.x += self.dx * 2
        self.y += self.dy * 2
        self.angle = angle
        self.surf = pygame.Surface((100, 20), pygame.SRCALPHA)
        pygame.draw.rect(self.surf, (74, 74, 74), (0, 0, 50, 10))
        pygame.draw.rect(self.surf, (255, 0, 0), (50, 0, 10, 10))
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        rockets.add(self)
    def update(self):
        Particle(self.x, self.y, colour=random.choice(((223, 230, 30), (219, 180, 24), (212, 56, 13))),
                 size=10, dx=random.randint(-1, 1), dy=random.randint(-1, 1), sizechange=1, opacity=200, opacitychange=-5)
        self.x += self.dx
        self.y += self.dy
        self.rect = self.rotated.get_rect(center=(self.x + cam[0], self.y + cam[1]))
        if self.target:
            self.angle = get_degrees(self.target.x - self.x, self.target.y - self.y)
            self.dx, self.dy = circularize(self.angle, self.speed)
            self.rotated = pygame.transform.rotate(self.surf, self.angle)
        head_x = self.x + self.dx * 2
        head_y = self.y + self.dy * 2
        int_x = int(head_x // TILE_SIZE)
        int_y = int(head_y // TILE_SIZE)
        if not (0 <= int_x < WORLD_CELLS_X and 0 <= int_y < WORLD_CELLS_Y):
            rockets.remove(self)
            return
        cell_block = world.get_block(int_x, int_y)
        if cell_block and cell_block.collideable:
            result = cell_block.rect.collidepoint(self.x, self.y)
            if result:
                create_Explosion(self.x, self.y, precise=True)
                rockets.remove(self)
                return
        for e in entities[int_x][int_y][:]:
            if e.check_collision_point(head_x, head_y):
                create_Explosion(self.x, self.y, precise=True)
                rockets.remove(self)
                e.hp -= 1000
                return
    def draw(self):
        screen.blit(self.rotated, self.rect)

# -------------------- Entities --------------------
class Entity:
    def __init__(self, x, y, colour=(255, 255, 255)):
        self.x = x
        self.y = y
        self.colour = colour
        self.hp = 100
        self.max_hp = 100
        self.looking_towards = [0, 0]
        self.start_speed = 2
        self.speed = 2
        self.size = 15
        self.range = 40
        self.weapon = None
        self.name = None
        self.chat = []
        self.goal = None
        self.goals = []
        self.cur_goal_index = 0
        self.goals_loop = False
        self.current_cells = []
        self.recoil = 0
        self._running = False
        self._crouching = False
        self.armour = 100
        self.follow_player = False
        self.aggresive = False
        self.pistol = None
        self.rifle = None
        self.rotation = 0
        self.vehicle = None
        self.money = 0
        #self.fatigue = 0

        entities_list.append(self)
        self.current_cells = self.get_overlapped_cells()
        for cx, cy in self.current_cells:
            if 0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y:
                entities[cx][cy].append(self)

    @property
    def running(self):
        return self._running
    @property
    def crouching(self):
        return self._crouching
    @running.setter
    def running(self, value):
        self._running = bool(value)
        if self._running:
            self._crouching = False
            self.speed = self.start_speed * 1.7
        else:
            if not self._crouching:
                self.speed = self.start_speed
    @crouching.setter
    def crouching(self, value):
        self._crouching = bool(value)
        if self._crouching:
            self._running = False
            self.speed = self.start_speed * 0.7
        else:
            if not self._running:
                self.speed = self.start_speed

    def get_overlapped_cells(self):
        min_cx = int((self.x - self.size) // TILE_SIZE)
        max_cx = int((self.x + self.size) // TILE_SIZE)
        min_cy = int((self.y - self.size) // TILE_SIZE)
        max_cy = int((self.y + self.size) // TILE_SIZE)
        cells = []
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if 0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y:
                    cells.append((cx, cy))
        return cells

    def complete_goal(self):
        if self.goals:
            try:
                self.cur_goal_index += 1
                self.goal = self.goals[self.cur_goal_index]
            except IndexError:
                if self.goals_loop:
                    self.goal = self.goals[0]
        else:
            self.goal = None

    def ai_update(self):
        if self.follow_player:
            self.looking_towards = Player.x, Player.y
            dist = math.hypot(Player.x - self.x, Player.y - self.y)
            if dist < 250:
                self.goal = None
            else:
                self.goal = (Player.x, Player.y)
        if self.goal:
            self.looking_towards = self.goal
            dx = self.goal[0] - self.x
            dy = self.goal[1] - self.y
            dist = math.hypot(dx, dy)
            if dist > 2:
                dx /= dist
                dy /= dist
                move_x = dx * self.speed
                move_y = dy * self.speed
                if not self.try_move(move_x, move_y):
                    if not self.try_move(move_x, 0):
                        self.try_move(0, move_y)
            else:
                self.complete_goal()
        if self.aggresive and raycast((self.x, self.y), self.rotation, self)[0] is self.aggresive_to:
            # so only shoot if the bullet will hit its target
            self.shoot()

    def update(self):
        self.ai_update()
        #if self.fatigue > 0:
        #    self.fatigue -= 1
        if self.recoil > 20:
            self.recoil = 20
        if self.recoil > 0:
            self.recoil -= 0.2
        if self.recoil < 0:
            self.recoil = 0
        if self.hp <= 0:
            self.remove()
        for block_coords in self.current_cells:
            bx, by = block_coords
            map_block = world.get_block(bx, by)
            if map_block and map_block.collideable and circle_rect_collision(self.x, self.y, self.size, map_block.rect):
                center_x, center_y = map_block.rect.center
                dx = self.x - center_x
                dy = self.y - center_y
                self.x += dx * 0.01
                self.y += dy * 0.01
        a = world.get_block(int(self.x // TILE_SIZE), int(self.y // TILE_SIZE))
        if isinstance(a, Pickup):
            a.on_pickup(self)

    def say(self, text):
        if text and text[0] == "/":
            if text == "/hesoyam":
                Player.hp = 100
                Player.armour = 100
                Player.money += 250000
            if text == "/iliketorun":
                Player.start_speed = 20
                Player.speed = 20
            return
        if text:
            self.chat.append((text, 5.0))

    def get_hit_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)
    def check_collision_point(self, px, py):
        dx = self.x - px
        dy = self.y - py
        return dx*dx + dy*dy <= self.size * self.size
    def check_collision_circle(self, cx, cy, radius):
        dx = self.x - cx
        dy = self.y - cy
        return dx*dx + dy*dy <= (self.size + radius) * (self.size + radius)
    def check_collision_rect(self, rect):
        return circle_rect_collision(self.x, self.y, self.size, rect)

    def remove(self):
        for cx, cy in self.current_cells:
            world.remove_entity(cx, cy, self)
        if self in entities_list:
            entities_list.remove(self)

    def shoot(self):
        if self.weapon:
            self.weapon.shoot(self)
        if self is Player:
            a.aggresive = True
            a.aggresive_to = Player

    def try_move(self, mx, my):
        if self.vehicle:
            self.vehicle.drive(mx, -my)
            return True
        if mx and my:
            mx *= 0.7071
            my *= 0.7071
        """if self.fatigue > 200:
            if self.running:
                self.running = False"""
        if self.running:
            # only fatiguing if actually running not if standing with running turned on
            #self.fatigue += 2
            mx *= 2
            my *= 2
        if self.crouching:
            mx *= 0.5
            my *= 0.5
        new_x = self.x + mx
        new_y = self.y + my
        min_cx = int((new_x - self.size) // TILE_SIZE)
        max_cx = int((new_x + self.size) // TILE_SIZE)
        min_cy = int((new_y - self.size) // TILE_SIZE)
        max_cy = int((new_y + self.size) // TILE_SIZE)

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if not (0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y):
                    return False
                cell_block = world.get_block(cx, cy)
                if cell_block and cell_block.collideable:
                    if not circle_rect_collision(self.x, self.y, self.size, cell_block.rect):
                        pass
                    else:
                        return False

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if not (0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y):
                    continue
                for entity in entities[cx][cy]:
                    if entity == self:
                        continue
                    if entity.check_collision_circle(new_x, new_y, self.size):
                        return False

        old_cells = self.current_cells[:]
        self.x = new_x
        self.y = new_y
        new_cells = self.get_overlapped_cells()

        for cx, cy in old_cells:
            if (cx, cy) not in new_cells:
                world.remove_entity(cx, cy, self)
        for cx, cy in new_cells:
            if (cx, cy) not in old_cells:
                world.add_entity(cx, cy, self)
        self.current_cells = new_cells
        if self.crouching:
            self.recoil += 0.1
        elif self.running:
            self.recoil += 0.3
        else:
            self.recoil += 0.2
        return True

    def draw(self):
        try:
            if self.looking_towards:
                degrees = get_degrees(self.looking_towards[0] - self.x, self.looking_towards[1] - self.y)
                lx, ly = circularize(degrees, self.range)
                pygame.draw.line(opacity_50, (0, 255, 0),
                                 (self.x + cam[0], self.y + cam[1]),
                                 (self.x + cam[0] + lx, self.y + cam[1] + ly), 5)
            self.rotation = degrees
            if not isinstance(self, Vehicle):
                pygame.draw.circle(screen, self.colour, (int(self.x + cam[0]), int(self.y + cam[1])), self.size)
            if self.chat:
                for i in range(len(self.chat) - 1, -1, -1):
                    msg, time_left = self.chat[i]
                    time_left -= dt
                    if time_left <= 0:
                        del self.chat[i]
                        continue
                    self.chat[i] = (msg, time_left)
                    text = FONT.render(msg, True, (255, 255, 255))
                    rect = text.get_rect()
                    opacity_rect = pygame.Surface((rect.width + 4, rect.height + 4), pygame.SRCALPHA)
                    opacity_rect.fill((0, 0, 0, 128))
                    offset = 60 if self.name else 40
                    rect.center = (int(self.x + cam[0]), int(self.y - offset + cam[1] - (len(self.chat) - i - 1) * 30))
                    screen.blit(opacity_rect, (rect.x - 2, rect.y - 2))
                    screen.blit(text, rect)
            if self.name:
                name_surf = FONT.render(self.name, 1, (255, 255, 255))
                rect = name_surf.get_rect()
                rect.midtop = (int(self.x + cam[0]), int(self.y - 40 + cam[1]))
                screen.blit(name_surf, rect)
        except pygame.error:
            pass

# -------------------- Vehicle --------------------
DRIVE_SENSETIVITY = 1
class Vehicle(Entity):
    def __init__(self, grid_x, grid_y, angle=90, colour=(255,255,255), type=""):
        world_x = grid_x * TILE_SIZE
        world_y = grid_y * TILE_SIZE
        super().__init__(world_x, world_y, colour)
        self.hp = 1000
        self.max_hp = 1000
        vehicles.add(self)
        self.angle = angle
        self.acceleration = 0
        self.speed = 0
        self.max_speed = 20
        self.friction = 0.9
        self.size = 60
        self.driver = None
        self.surf = pygame.Surface((100, 200), pygame.SRCALPHA)
        if not type:
            pygame.draw.rect(self.surf, colour, (0, 0, 100, 200))
            pygame.draw.rect(self.surf, (81, 166, 232), (5, 50, 90, 5))
            pygame.draw.rect(self.surf, (81, 166, 232), (5, 200-50, 90, 5))
            self.rotated = pygame.transform.rotate(self.surf, -self.angle)
            self.rect = self.rotated.get_rect(center=(self.x, self.y))
        if type == "police":
            pygame.draw.rect(self.surf, (10, 10, 10), (0, 0, 100, 200))
            pygame.draw.rect(self.surf, (220, 220, 220), (2, 50, 100-4, 100))
            pygame.draw.rect(self.surf, (0, 0, 255), (60, 90, 35, 10))
            pygame.draw.rect(self.surf, (255, 255, 255), (5+35, 90, 20, 10))
            pygame.draw.rect(self.surf, (255, 0, 0), (5, 90, 35, 10))
            shadow = BIG_FONT.render("POLICE", True, (0, 0, 0))
            shadow_rect = shadow.get_rect(center=(50, 125))
            self.surf.blit(shadow, shadow_rect)
            self.rotated = pygame.transform.rotate(self.surf, -self.angle)
            self.rect = self.rotated.get_rect(center=(self.x, self.y))
        self.current_cells = self.get_overlapped_cells()
        for cx, cy in self.current_cells:
            if 0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y:
                entities[cx][cy].append(self)

    def get_hit_rect(self):
        return self.rect
    def check_collision_point(self, px, py):
        return self.rect.collidepoint(px, py)
    def check_collision_circle(self, cx, cy, radius):
        return circle_rect_collision(cx, cy, radius, self.rect)
    def check_collision_rect(self, rect):
        return self.rect.colliderect(rect)
    def drive(self, dx, dy):
        self.acceleration += -dy * DRIVE_SENSETIVITY
        self.angle -= dx * DRIVE_SENSETIVITY * min(abs(self.speed), 3) * (1 if self.speed >= 0 else -1)
    def try_move(self, dx, dy):
        new_x = self.x + dx
        new_y = self.y + dy
        block = world.get_block(int(new_x // TILE_SIZE), int(new_y // TILE_SIZE))
        if block and block.collideable:
            return False
        if self.check_collision_rect(pygame.Rect(new_x - self.size//2, new_y - self.size//2, self.size, self.size)):
            return False
        for entity in entities[int(new_x // TILE_SIZE)][int(new_y // TILE_SIZE)]:
            if entity in (self, self.driver):
                continue
            if entity.check_collision_circle(new_x, new_y, self.size):
                return False
        self.x = new_x
        self.y = new_y
        if self.driver:
            self.driver.x = self.x
            self.driver.y = self.y
        return True
    def update(self):
        global debug_text
        debug_text += f"\nx: {self.x}, y: {self.y}\nspeed: {self.speed}\nangle: {self.angle}\nacceleration: {self.acceleration}\n"
        self.speed += self.acceleration
        self.speed = max(-self.max_speed, min(self.speed, self.max_speed))
        self.speed *= self.friction
        if abs(self.speed) < 0.05:
            self.speed = 0
        if self.speed != 0:
            move_dx, move_dy = circularize(self.angle + 90, self.speed)
            self.try_move(move_dx, move_dy)
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        if self.hp <= 0:
            self.remove()
            create_Explosion(self.x, self.y, precise=True)
        self.acceleration = 0
    def remove(self):
        for cx, cy in self.current_cells:
            world.remove_entity(cx, cy, self)
        if self in vehicles:
            vehicles.remove(self)
        if self in entities_list:
            entities_list.remove(self)
        try:
            del self
        except Exception:
            pass
    def draw(self):
        try:
            screen_x = self.x + cam[0]
            screen_y = self.y + cam[1]
            self.rect = self.rotated.get_rect(center=(screen_x, screen_y))
            screen.blit(self.rotated, self.rect)
            dx, dy = circularize(self.angle - 90, 200)
        except pygame.error:
            pass
        super().draw()

# -------------------- Particles & explosion --------------------
particles_surf = pygame.Surface((1920, 1080), pygame.SRCALPHA)
class Particle:
    def __init__(self, x, y, colour=(255,255,255), size=10, dx=1, dy=1, sizechange=1, opacity=200, opacitychange=-1):
        self.rect = pygame.Rect(x, y, size, size)
        self.opacity = opacity
        self.colour = colour
        self.dx = dx
        self.dy = dy
        self.sizechange = 0.2
        self.opacitychange = opacitychange
        particles.add(self)
    def draw(self):
        if abs(self.rect.x - Player.x) > 2000 or abs(self.rect.y - Player.y) > 2000:
            if self in particles:
                particles.remove(self)
            return
        self.rect.x += self.dx
        self.rect.y += self.dy
        self.rect.width += self.sizechange
        self.rect.height += self.sizechange
        self.opacity += self.opacitychange
        try:
            if self.rect.x + cam[0] < -300 or self.rect.x + cam[0] > 2200:
                return
            if self.rect.y + cam[1] < -300 or self.rect.y + cam[1] > 1500:
                return
            pygame.draw.rect(particles_surf, (*self.colour, int(self.opacity)), (self.rect.x + cam[0], self.rect.y + cam[1], self.rect.width, self.rect.height))
        except ValueError:
            if self in particles:
                particles.remove(self)


def create_Explosion(x, y, destructive=False, damaging=True, precise=False):
    explosion_sound.play()
    if destructive:
        for neib in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            map[neib[0]+x][neib[1]+y] = None
    if damaging:
        for dx in range(-1, 2):      # -1, 0, +1
            for dy in range(-1, 2):  # -1, 0, +1
                nx = x + dx
                ny = y + dy
                
                if not (0 <= nx < 100 and 0 <= ny < 100):
                    continue
                    
                for entity in entities[nx][ny]:
                    if entity is None or not hasattr(entity, 'hp'):
                        continue
                        
                    if entity is Player:
                        entity.hp -= 50          # гравцю менше шкоди
                    else:
                        entity.hp -= 100         # всім іншим повна
    if not precise:
        x, y = x * 50, y * 50
    for i in [0, 1]: # шоб бипо побільше партіклів
        Particle(x-15, y-15, (255, 255, 255), 20, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=50)

        Particle(x-15, y-15, (242, 245, 66), 50, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=-2)
        Particle(x-15, y-15, (242, 245, 66), 50, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=-2)
        Particle(x-15, y-15, (242, 245, 66), 50, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=-2)

        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-2, 2), dy=random.randint(-2, 2), sizechange=0, opacitychange=-1)
        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-2, 2), dy=random.randint(-2, 2), sizechange=0, opacitychange=-1)
        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-2, 2), dy=random.randint(-2, 2), sizechange=0, opacitychange=-1)
        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-2, 2), dy=random.randint(-2, 2), sizechange=0, opacitychange=-1)

        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (219, 89, 37), 20, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)
        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (219, 89, 37), 20, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)
        Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (219, 89, 37), 20, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)


# -------------------- Raycasting & helpers --------------------

def get_degrees(dx, dy):
    return math.degrees(math.atan2(dy, dx))

def circularize(degrees, radius):
    radians = math.radians(degrees)
    return math.cos(radians) * radius, math.sin(radians) * radius

def circle_rect_collision(circle_x, circle_y, radius, rect):
    closest_x = max(rect.left, min(circle_x, rect.right))
    closest_y = max(rect.top, min(circle_y, rect.bottom))
    dx = circle_x - closest_x
    dy = circle_y - closest_y
    return dx * dx + dy * dy <= radius * radius

def _line_circle_intersection(px, py, dx, dy, cx, cy, r):
    fx = px - cx
    fy = py - cy
    a = dx*dx + dy*dy
    b = 2 * (dx*fx + dy*fy)
    c = fx*fx + fy*fy - r*r
    disc = b*b - 4*a*c
    if disc < 0:
        return None
    disc_s = math.sqrt(disc)
    t1 = (-b - disc_s) / (2*a)
    t2 = (-b + disc_s) / (2*a)
    t = None
    if t1 >= 0:
        t = t1
    elif t2 >= 0:
        t = t2
    return t

def raycast(start, angle, shooter=None, max_dist=2000):
    cell_size = TILE_SIZE
    dx, dy = circularize(angle, 1)
    x0, y0 = start
    gx = int(x0 // cell_size)
    gy = int(y0 // cell_size)
    step_x = 1 if dx > 0 else -1
    step_y = 1 if dy > 0 else -1
    if dx != 0:
        next_vert = ((gx + (1 if step_x > 0 else 0)) * cell_size - x0) / dx
        delta_dist_x = cell_size / abs(dx)
    else:
        next_vert = float('inf')
        delta_dist_x = float('inf')
    if dy != 0:
        next_hor = ((gy + (1 if step_y > 0 else 0)) * cell_size - y0) / dy
        delta_dist_y = cell_size / abs(dy)
    else:
        next_hor = float('inf')
        delta_dist_y = float('inf')
    dist = 0.0
    while dist < max_dist:
        next_step = min(next_vert, next_hor)
        if 0 <= gx < WORLD_CELLS_X and 0 <= gy < WORLD_CELLS_Y:
            for e in entities[gx][gy][:]:
                if e is shooter:
                    continue
                t = _line_circle_intersection(x0, y0, dx, dy, e.x, e.y, e.size)
                if t is not None and dist - 1e-6 <= t <= next_step + 1e-6 and t <= max_dist:
                    e.recoil += 0.7
                    return e, t
            cell_block = world.get_block(gx, gy)
            if cell_block and cell_block.collideable:
                if not (isinstance(cell_block, Door) and cell_block.open):
                    seg_end_x = x0 + dx * next_step
                    seg_end_y = y0 + dy * next_step
                    try:
                        clipped = cell_block.rect.clipline((int(x0), int(y0)), (int(seg_end_x), int(seg_end_y)))
                    except Exception:
                        clipped = ()
                    if clipped:
                        ix, iy = clipped[0]
                        hit_dist = math.hypot(ix - x0, iy - y0)
                        return cell_block, hit_dist
        if next_vert < next_hor:
            dist = next_vert
            next_vert += delta_dist_x
            gx += step_x
        else:
            dist = next_hor
            next_hor += delta_dist_y
            gy += step_y
        if not (0 <= gx < WORLD_CELLS_X and 0 <= gy < WORLD_CELLS_Y):
            return None
    return None

# -------------------- Game state update & input --------------------

def update_game_state():
    global dt
    update_player()
    for entity in entities_list[:]:
        entity.update()
        if entity.weapon and entity.weapon.cooldown > 0:
            entity.weapon.cooldown = max(0, entity.weapon.cooldown - dt)
    for rocket in list(rockets):
        rocket.update()
    for vehicle in list(vehicles):
        vehicle.update()


def update_player():
    global chat, chatOpen, mx, my, blocks, crosshair_colour, debug_text
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_t:
                if not chatOpen:
                    chatOpen = True
                    chat = ""
            if event.key in (pygame.K_F6, pygame.K_SLASH):
                chatOpen = not chatOpen
                chat = "/" if event.key == pygame.K_SLASH else ""
                continue
            if event.key == pygame.K_ESCAPE:
                chatOpen = False
            if event.key == pygame.K_BACKSPACE and chatOpen:
                chat = chat[:-1]
                continue
            if event.key == pygame.K_RETURN and chatOpen:
                Player.say(chat)
                chat = ""
                chatOpen = False
            if chatOpen and len(chat) < 50:
                chat += event.unicode
                continue
            if event.key == pygame.K_LSHIFT:
                Player.running = True
            if event.key == pygame.K_r:
                Player.weapon.reload()
            if event.key == pygame.K_e:
                lx = int(Player.looking_towards[0] // TILE_SIZE)
                ly = int(Player.looking_towards[1] // TILE_SIZE)
                if 0 <= lx < WORLD_CELLS_X and 0 <= ly < WORLD_CELLS_Y:
                    block = world.get_block(lx, ly)
                    if block and block.interactable:
                        bx = block.rect.centerx
                        by = block.rect.centery
                        if math.hypot(Player.x - bx, Player.y - by) < 120:
                            block.interact()
                            continue
                x = int(Player.x // TILE_SIZE)
                y = int(Player.y // TILE_SIZE)
                neighbors = [
                    (x-1, y-1), (x, y-1), (x+1, y-1),
                    (x-1, y),   (x, y),   (x+1, y),
                    (x-1, y+1), (x, y+1), (x+1, y+1)
                ]
                for neib in neighbors:
                    nx, ny = neib
                    if 0 <= nx < WORLD_CELLS_X and 0 <= ny < WORLD_CELLS_Y:
                        block = world.get_block(nx, ny)
                        if block and block.interactable:
                            block.interact()
                            break
            if event.key == pygame.K_f:
                if Player.vehicle:
                    if Player.vehicle.driver is Player:
                        Player.vehicle.driver = None
                    Player.vehicle = None
                else:
                    int_x = int(Player.x // TILE_SIZE)
                    int_y = int(Player.y // TILE_SIZE)
                    if 0 <= int_x < WORLD_CELLS_X and 0 <= int_y < WORLD_CELLS_Y:
                        for e in entities[int_x][int_y]:
                            if isinstance(e, Vehicle):
                                Player.vehicle = e
                                e.driver = Player
                                Player.x = e.x
                                Player.y = e.y
                                break
            if event.key == pygame.K_1:
                Player.weapon = Player.rifle if Player.rifle else Player.weapon
            if event.key == pygame.K_2:
                Player.weapon = Player.pistol if Player.pistol else Player.weapon
            if event.key == pygame.K_3:
                Player.weapon = Player.punch
            if event.key == pygame.K_4:
                Player.weapon = Player.RPG if Player.RPG else Player.weapon
        if event.type == pygame.KEYUP:
            if event.key == pygame.K_LSHIFT:
                Player.running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:
                Player.crouching = not Player.crouching
    left, right, middle = pygame.mouse.get_pressed()
    if left and not chatOpen:
        Player.shoot()
    if right:
        if not world.get_block(int((mx + cam[0]) // TILE_SIZE), int((my + cam[1]) // TILE_SIZE)):
            bx = int((mx + cam[0]) // TILE_SIZE)
            by = int((my + cam[1]) // TILE_SIZE)
            Block(bx, by)
    keys = pygame.key.get_pressed()
    mx = my = 0
    Player.running = keys[pygame.K_LSHIFT]
    if keys[pygame.K_d]:
        mx = Player.speed
    if keys[pygame.K_a]:
        mx -= Player.speed
    if keys[pygame.K_w]:
        my -= Player.speed
    if keys[pygame.K_s]:
        my += Player.speed
    if mx or my:
        if not Player.try_move(mx, my):
            if not Player.try_move(mx, 0):
                Player.try_move(0, my)
    cam[0] = -Player.x + x_center
    cam[1] = -Player.y + y_center
    mx, my = pygame.mouse.get_pos()
    lx = int(Player.looking_towards[0] // TILE_SIZE)
    ly = int(Player.looking_towards[1] // TILE_SIZE)
    debug_text += f"looking at cell: {(lx, ly)}\n"
    if 0 <= lx < WORLD_CELLS_X and 0 <= ly < WORLD_CELLS_Y:
        block = world.get_block(lx, ly)
    else:
        block = None
    if block and block.interactable:
        bx = block.rect.centerx
        by = block.rect.centery
        if math.hypot(Player.x - bx, Player.y - by) < 120:
            crosshair_colour = (100, 255, 100)
        else:
            crosshair_colour = (255, 255, 255)
    else:
        crosshair_colour = (255, 255, 255)
    dx = mx - (Player.x + cam[0])
    dy = my - (Player.y + cam[1])
    Player.looking_towards = [Player.x + dx, Player.y + dy]

# -------------------- Rendering --------------------

def render():
    screen.fill((20, 20, 20))
    px = int(Player.x // TILE_SIZE)
    py = int(Player.y // TILE_SIZE)
    for line in lines[:]:
        line["time_left"] -= dt
        if line["time_left"] <= 0:
            lines.remove(line)
            continue
        alpha = 255
        if line["time_left"] < 0.2:
            alpha = int(255 * (line["time_left"] / 0.2))
        pygame.draw.line(opacity_50, (200, 200, 0, alpha), (line["x"] + cam[0], line["y"] + cam[1]), (line["end_x"] + cam[0], line["end_y"] + cam[1]), 3)
    screen.blit(opacity_50, (0, 0))
    opacity_50.fill((0, 0, 0, 0))
    for x in range(px - 30, px + 30):
        for y in range(py - 30, py + 30):
            if 0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y:
                block = world.get_block(x, y)
                if block:
                    block.draw()
    for rocket in list(rockets):
        rocket.draw()
    for entity in entities_list:
        entity.draw()
    for particle in list(particles):
        particle.draw()
    screen.blit(particles_surf, (0, 0))
    particles_surf.fill((0, 0, 0, 0))
    draw_UI(px, py)
    pygame.display.flip()

# -------------------- Minimap & UI --------------------
minimap_surf = pygame.Surface((2000, 2000), pygame.SRCALPHA)

minimap_surf.fill((0, 0, 0))
# draw only first 100x100 cells like before to avoid heavy work
# com atleast 300
for x in range(min(1000, WORLD_CELLS_X)):
    for y in range(min(1000, WORLD_CELLS_Y)):
        b = world.get_block(x, y)
        if b:
            b.draw_for_minimap(minimap_surf)

def draw_UI(px, py):
    global debug_text
    # Chat input
    pygame.draw.rect(screen, (50, 50, 50), (5, HEIGHT-320-5, 310, 330))

    pygame.draw.rect(screen, (0, 125, 73), (10-2, HEIGHT-16, 150, 7))
    pygame.draw.rect(screen, (16, 199, 123), (10-2, HEIGHT-16, Player.hp*1.5, 7))

    pygame.draw.rect(screen, (7, 67, 107), (10+150+2, HEIGHT-16, 150, 7))
    if Player.armour:
        pygame.draw.rect(screen, (10, 105, 168), (10+150+2, HEIGHT-16, Player.armour*1.5, 7))

    screen.blit(minimap_surf, (10, HEIGHT-320), (-cam[0]*0.04+35, -cam[1]*0.04+20, 300, 300))

    map_y_center = 300//2+HEIGHT-310
    map_x_center = 300//2+10

    #pygame.draw.circle(screen, (255, 0, 0), (map_x_center, map_y_center), 5)

    angle = get_degrees(Player.looking_towards[0] - Player.x, Player.looking_towards[1] - Player.y)
    a = circularize(angle, 10)
    b = circularize(angle-120, 5)
    c = circularize(angle+120, 5)

    point_a = map_x_center+a[0], map_y_center+a[1]
    point_b = map_x_center+b[0], map_y_center+b[1]
    point_c = map_x_center+c[0], map_y_center+c[1]


    pygame.draw.polygon(screen, (100, 200, 100), (point_a, point_b, point_c), 0)



    shadow = BIG_FONT.render(f"{Player.money}$", 1, (27, 150, 40))
    a = BIG_FONT.render(f"{Player.money}$", 1, (38, 212, 56))
    location = a.get_rect(topright=(WIDTH-20, 10))
    for x in (-2, 0, 2):
        for y in (-2, 0, 2):
            screen.blit(shadow, (location.x+x, location.y+y))
    screen.blit(a, location)

    last_i = 0
    for i in range(Player.weapon.magazines):
        pygame.draw.rect(screen, (255, 255, 255), (WIDTH-i*30-60, HEIGHT-80, 20, 50))
        last_i = i
    
    pygame.draw.rect(screen, (255, 255, 255), (WIDTH-(last_i+1)*30-60, HEIGHT-80, 20, 50), 2)
    size = Player.weapon.ammo / Player.weapon.magazine_size
    size = size * 50
    pygame.draw.rect(screen, (255, 255, 255), (WIDTH-(last_i+1)*30-60, HEIGHT-size-30, 20, size))

    if chatOpen:
        pygame.draw.rect(screen, (255, 255, 255), (8, 398, 604, 39))
        pygame.draw.rect(screen, (0, 0, 0), (10, 400, 600, 35))
        text = FONT.render(chat, True, (255, 255, 255))
        screen.blit(text, (15, 405))
    else: # drawing cursor only when not chatOpen
        mx, my = pygame.mouse.get_pos()
        pygame.draw.circle(screen, (0, 0, 0), (mx, my), int(Player.recoil+5+3))
        pygame.draw.circle(screen, (crosshair_colour), (mx, my), int(Player.recoil+5))
    

    for key, value in Player.__dict__.items():
        debug_text += f"{key}: {value}\n"

    debug_text_surf = FONT.render(debug_text, 1, (255, 255, 255))
    screen.blit(debug_text_surf, (1500, 200))

    debug_text = ""


# -------------------- Initialization & sample objects --------------------

debug_text = ""
chat = ""
chatOpen = False
rt = 0

dt = 0.0
pygame.mouse.set_visible(False)
crosshair_colour = (255, 255, 255)
cam = [0, 0]



# Instantiate player and some NPCs
Player = Entity(x_center, y_center)
Player.ai_update = lambda: None
Player.pistol = Pistol(magazines=5)
Player.rifle = Rifle(magazines=5)
Player.punch = Punch()
Player.RPG = RPG()
Player.weapon = Player.pistol

# Example NPCs
test = Entity(500, 800)
test.goal = (700, 500)
test.name = "test"
looped = Entity(600, 700)
looped.name = "loop"
looped.goals = [(600, 600), (500, 600), (500, 700)]
looped.goal = (600, 600)
looped.goals_loop = True

a = Entity(800, 500)
a.follow_player = True
a.weapon = Pistol()
a.name = "fires back"

# Place a couple pickups
Pickup(7, 2, type="health")
Pickup(9, 6, type="tp", to=(20, 20))

# Place blocks and doors from your init lists
for block in map_data_blocks:
    Block(*block)
for door in map_data_doors:
    Door(*door)

# -------------------- Main loop --------------------
while True:
    update_game_state()
    render()
    dt = Clock.tick(60) / 1000.0