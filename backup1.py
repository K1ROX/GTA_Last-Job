import pygame
import math
import random
from map import map_data_blocks, map_data_doors

pygame.init()
pygame.font.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1920, 1080

screen = pygame.display.set_mode((WIDTH, HEIGHT))
x_center, y_center = WIDTH // 2, HEIGHT // 2

FONT = pygame.font.SysFont("consolas", 18)
Clock = pygame.time.Clock()

opacity_50 = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
opacity_50.set_alpha(128)

pistol_shoot_sound = pygame.mixer.Sound("assets/sounds/shoot_pistol.mp3")
rifle_shoot_sound = pygame.mixer.Sound("assets/sounds/shoot_rifle.wav")
rifle_reload_sound = pygame.mixer.Sound("assets/sounds/rifle_reload.mp3")
pistol_reload_sound = pygame.mixer.Sound("assets/sounds/pistol_reload.mp3")
empty_ammo_sound = pygame.mixer.Sound("assets/sounds/empty_ammo.mp3")
punch_sound = pygame.mixer.Sound("assets/sounds/punch.mp3")
rpg_shoot_sound = pygame.mixer.Sound("assets/sounds/shoot_rpg.mp3")
rpg_reload_sound = pygame.mixer.Sound("assets/sounds/rpg_reload.mp3")
explosion_sound =  pygame.mixer.Sound("assets/sounds/explosion.mp3")


map = []
for x in range(100):
    map.append([])
    for y in range(100):
        map[x].append(None)

entities = []
for x in range(100):
    entities.append([])
    for y in range(100):
        entities[x].append([])

entities_list = []
lines = []

class Block:
    def __init__(self, x, y, colour=(100, 100, 100)):
        self.x = x
        self.y = y
        self.colour = colour
        self.rect = pygame.Rect(x * 50, y * 50, 50, 50)
        self.interactable = False
        map[x][y] = self

    def draw(self):
        pygame.draw.rect(screen, self.colour, (self.x * 50 + cam[0], self.y * 50 + cam[1], 50, 50))
    
    def draw_for_minimap(self, surf):
        pygame.draw.rect(surf, self.colour, (150+self.x * 2, 150+self.y * 2, 2, 2)) # 75 для центрування

class Door(Block):
    def __init__(self, x, y, anchor="top", colour=(145, 94, 39)):
        super().__init__(x, y, colour)
        self.interactable = True
        self.open = False
        self.anchor = anchor
        self.base_x, self.base_y = x*50, y*50
        self.rect = pygame.Rect(x * 50, y * 50, 50, 10)
        # start closed
        """if anchor == "bottom":
            self.rect = pygame.Rect(x * 50, y * 50 + 40, 50, 10)
        else:
            self.rect = pygame.Rect(x * 50, y * 50, 50, 10)"""
        # keep grid reference in map as Door instance (already set by Block.__init__)

    def interact(self):
        # формуємо майбутній прямокутник
        if self.open:
            future_rect = pygame.Rect(self.base_x, self.base_y, 10, 50)
        else:
            future_rect = pygame.Rect(self.base_x, self.base_y, 50, 10)

        # знаходимо всі клітини, які перекриває future_rect
        min_cx = future_rect.left // 50
        max_cx = (future_rect.right - 1) // 50
        min_cy = future_rect.top // 50
        max_cy = (future_rect.bottom - 1) // 50

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if 0 <= cx < 100 and 0 <= cy < 100:
                    for entity in entities[cx][cy]:
                        if circle_rect_collision(entity.x, entity.y, entity.size, future_rect):
                            return False  # хтось у зоні, не можна відкрити

        # ніхто не заважає – оновлюємо rect і стан
        self.rect = future_rect
        self.open = not self.open
        return True

    def draw(self):
        pygame.draw.rect(screen, self.colour, (self.rect.x + cam[0], self.rect.y+cam[1], self.rect.width, self.rect.height))
    

# --- level blocks / doors (kept your placements) ---

for block in map_data_blocks:
    Block(*block)

for door in map_data_doors:
    Door(*door)

# --- Weapons ---

class Weapon:
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo < 0:
            self.cooldown = 0.3 # щоб не спамило звуками
            empty_ammo_sound.play()
            if shooter is not Player:
                self.reload()
                return

        self.shoot_sound.play()
        angle = get_degrees(shooter.looking_towards[0] - shooter.x, shooter.looking_towards[1] - shooter.y)
        angle += random.uniform(-self.recoil-int(self.recoil), self.recoil+int(self.recoil))
        result = raycast((shooter.x, shooter.y), angle, shooter=shooter)
        if result:
            target, distance = result
            if isinstance(target, Entity):
                if target is Player:
                    target.hp -= self.damage/2 # cause yes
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

class Pistol(Weapon):
    def __init__(self, magazines=2):
        self.damage = 10
        self.rate_of_fire = 0.2
        self.recoil = 1
        self.cooldown = 0
        self.shoot_sound = None
        self.magazine_size = 12
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 1.3
        self.shoot_sound = pistol_shoot_sound
        self.reload_sound = pistol_reload_sound
    def reload(self):
        self.magazines -= 1
        self.reload_sound .play()
        self.cooldown = self.reload_time
        self.ammo = self.magazine_size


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
    def reload(self):
        self.magazines -= 1
        self.reload_sound.play()
        self.cooldown = self.reload_time
        self.ammo = self.magazine_size

class Punch(Weapon):
    def __init__(self):
        self.cooldown = 0
    def shoot(self, shooter):
        if self.cooldown <= 0:
            punch_sound.play()
            self.cooldown = 0.5
            # just one pixel check
            dx, dy = circularize(shooter.rotation, 40)
            end_x, end_y = shooter.x + dx, shooter.y + dy
            lines.append({
                "x": shooter.x, "y": shooter.y,
                "end_x": end_x,
                "end_y": end_y,
                "time_left": 0.5
            })
            for e in entities[int(shooter.x//50)][int(shooter.y//50)]:
                if circle_point_collision(e.x, e.y, e.size, end_x, end_y):
                    e.hp -= 10

class RPG(Weapon):
    def __init__(self, magazines=5):
        self.damage = 1000 # інста кілл при прямому попаданні
        self.rate_of_fire = 3
        self.recoil = 2
        self.cooldown = 0
        self.shoot_sound = rpg_shoot_sound
        self.reload_sound = rpg_reload_sound
        self.magazine_size = 1
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 3
    def reload(self):
        self.magazines -= 1
        self.reload_sound.play()
        self.cooldown = self.reload_time
        self.ammo = self.magazine_size
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo < 0:
            self.cooldown = 0.3
            empty_ammo_sound.play()
            return
        else:
            rpg_shoot_sound.play()
            Rocket(shooter.x, shooter.y, shooter.rotation)
            self.cooldown = self.rate_of_fire
            shooter.recoil += 20
            self.ammo -= 1

rockets = set()

class Rocket:
    def __init__(self, x, y, angle, target=None):
        self.speed = 20
        self.x = x
        self.y = y
        
        self.target = target
        self.dx, self.dy = circularize(angle, self.speed)
        # initial boost
        self.x += self.dx*2
        self.y += self.dy*2

        self.angle = angle
        self.surf = pygame.Surface((100, 20), pygame.SRCALPHA)
        pygame.draw.rect(self.surf, (74, 74, 74), (0, 0, 100, 20))
        pygame.draw.rect(self.surf, (255, 0, 0), (80, 0, 20, 20))
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        rockets.add(self)
    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.rect = self.rotated.get_rect(center=(self.x+cam[0], self.y+cam[1]))
        if self.target:
            self.angle = get_degrees(self.target.x - self.x, self.target.y - self.y)
            self.dx, self.dy = circularize(self.angle, self.speed)
            self.rotated = pygame.transform.rotate(self.surf, self.angle)
        # знову, перевіряємо головку
        int_x = int((self.x+self.dx*2)//50)
        int_y = int((self.y+self.dy*2)//50)
        try:
            if map[int_x][int_y]:
                create_Explosion(int_x, int_y, destructive=False)
                rockets.remove(self)
        except IndexError:
            # out of bounds
            rockets.remove(self)
        e = entities[int_x][int_y]
        if e:
            # перевіряємо "головку" (тобто позицію де буде центр через кілька кадрів при такому ж руху) бо так краще колізія
            if isinstance(e, list):
                for e in e:
                    if circle_point_collision(e.x, e.y, e.size, self.x-self.dx*2, self.y-self.dy*2):
                        create_Explosion(int_x, int_y, destructive=False)
                        rockets.remove(self)
                        e.hp -= 1000
                        return
            if circle_point_collision(e.x, e.y, e.size, self.x-self.dx*2, self.y-self.dy*2):
                create_Explosion(int_x, int_y, destructive=False)
                rockets.remove(self)
                e.hp -= 1000

    def draw(self):
        screen.blit(self.rotated, self.rect)
            
vehicles_set = set()

vehicles = []
for x in range(100):
    vehicles.append([])
    for y in range(100):
        vehicles[x].append(None)

DRIVE_SENSETIVITY = 2

cam = [0, 0]

class Vehicle:
    def __init__(self, x, y, angle=0, colour=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))):
        self.x, self.y = x, y
        self.x *= 50
        self.y *= 50
        self.hp = 100
        self.angle = angle
        self.acceleration = 0
        self.colour = colour
        self.speed = 0
        self.surf = pygame.Surface((100, 200), pygame.SRCALPHA)
        pygame.draw.rect(self.surf, colour, (0, 0, 100, 200))
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        
        vehicles_set.add(self)
    

        def get_overlapped_cells(self):
            """Return all grid cells this entity's circle (rect) overlaps"""
            min_cx = int((self.x - self.size) // 50)
            max_cx = int((self.x + self.size) // 50)
            min_cy = int((self.y - self.size) // 50)
            max_cy = int((self.y + self.size) // 50)
            cells = []
            for cx in range(min_cx, max_cx + 1):
                for cy in range(min_cy, max_cy + 1):
                    if 0 <= cx < 100 and 0 <= cy < 100:
                        cells.append((cx, cy))
            return cells

    def update(self):
        self.speed += self.acceleration
        self.acceleration = self.acceleration + 0.2 if self.acceleration > 0 else self.acceleration - 0.2 # шоб якщо нічого не нажимається зупинялась
        dx, dy = circularize(self.angle, self.speed)
        if self.hp <= 0:
            vehicles_set.remove(self)

    def drive(self, dx, dy):
        self.acceleration += dy * DRIVE_SENSETIVITY
        self.angle += dx * DRIVE_SENSETIVITY

        old_cells = self.current_cells[:]
        self.x = new_x
        self.y = new_y

        new_cells = self.get_overlapped_cells()

        # Remove from cells we no longer occupy
        for cx, cy in old_cells:
            if (cx, cy) not in new_cells and self in entities[cx][cy]:
                entities[cx][cy].remove(self)
    
    def draw(self):
        self.rect = self.rotated.get_rect(center=(self.x+cam[0], self.y+cam[1]))
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        screen.blit(self.rotated, self.rect)
        
Vehicle(12, 10)


class Entity:
    def __init__(self, x, y, colour=(255, 255, 255)):
        self.x = x
        self.y = y
        self.colour = colour
        self.hp = 100
        self.looking_towards = [0, 0]
        self.start_speed = 1
        self.speed = 1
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
        self.car = None

        entities_list.append(self)
        self.current_cells = self.get_overlapped_cells()
        for cx, cy in self.current_cells:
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
            # normal speed when not running (but not crouching)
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
        """Return all grid cells this entity's circle (rect) overlaps"""
        min_cx = int((self.x - self.size) // 50)
        max_cx = int((self.x + self.size) // 50)
        min_cy = int((self.y - self.size) // 50)
        max_cy = int((self.y + self.size) // 50)
        cells = []
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if 0 <= cx < 100 and 0 <= cy < 100:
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
        else: # if no self goals
            self.goal = None


    def ai_update(self):
        """NPC movement + looking (player overrides this)"""
        if self.follow_player:
            dist = math.hypot(Player.x - self.x, Player.y - self.y)
            if dist < 250: # чуть не доходя до гравця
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
        if self.aggresive:
            self.shoot()

    def update(self):
        self.ai_update()
        if self.recoil > 20:
            self.recoil = 20
        if self.recoil > 0:
            self.recoil -= 0.2
        if self.recoil < 0:
            self.recoil = 0
        if self.hp <= 0:
            # clean removal
            self.remove()
        for block in self.current_cells:
            map_block = map[block[0]][block[1]]
            if map_block and circle_rect_collision(self.x, self.y, self.size, map_block.rect):
                a = circle_rect_collision(self.x, self.y, self.size, map_block.rect)
                # ми застряли, відштовхуємось
                center_x, center_y = map_block.rect.center # important because not all blocks are squares
                dx = self.x -center_x
                dy = self.y - center_y
                self.x += dx * 0.01
                self.y += dy * 0.01

    def say(self, text):
        if text:
            self.chat.append((text, 5.0))

    def remove(self):
        for cx, cy in self.current_cells:
            if self in entities[cx][cy]:
                entities[cx][cy].remove(self)
        if self in entities_list:
            entities_list.remove(self)

    def shoot(self):
        self.weapon.shoot(self)



    def try_move(self, mx, my):
        if self.car:
            self.car.drive(mx, my)
        if mx and my:
            mx *= 0.7071
            my *= 0.7071
        if self.running:
            mx *= 2
            my *= 2
        if self.crouching:
            mx *= 0.5
            my *= 0.5
        new_x = self.x + mx
        new_y = self.y + my

        # Calculate all cells the entity would occupy at new position
        min_cx = int((new_x - self.size) // 50)
        max_cx = int((new_x + self.size) // 50)
        min_cy = int((new_y - self.size) // 50)
        max_cy = int((new_y + self.size) // 50)

        # === WALL COLLISION (any overlapped cell) ===
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if not (0 <= cx < 100 and 0 <= cy < 100):
                    return False
                cell_block = map[cx][cy]
                # allow passing through a Door that is open
                if cell_block:
                    if not circle_rect_collision(self.x, self.y, self.size, cell_block.rect):
                        pass
                    else:
                        return False

        # === ENTITY COLLISION (check every entity in overlapped cells) ===
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if not (0 <= cx < 100 and 0 <= cy < 100):
                    continue
                for entity in entities[cx][cy]:
                    if entity == self:
                        continue
                    entity_rect = pygame.Rect(entity.x - entity.size, entity.y - entity.size,
                                              entity.size * 2, entity.size * 2)
                    if circle_rect_collision(new_x, new_y, self.size, entity_rect):
                        return False

        # === MOVE IS VALID ===
        old_cells = self.current_cells[:]
        self.x = new_x
        self.y = new_y

        new_cells = self.get_overlapped_cells()

        # Remove from cells we no longer occupy
        for cx, cy in old_cells:
            if (cx, cy) not in new_cells and self in entities[cx][cy]:
                entities[cx][cy].remove(self)

        # Add to new cells we now occupy
        for cx, cy in new_cells:
            if (cx, cy) not in old_cells:
                entities[cx][cy].append(self)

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
            # FOV line (green) on overlay
            if self.looking_towards:
                degrees = get_degrees(self.looking_towards[0] - self.x, self.looking_towards[1] - self.y)
                lx, ly = circularize(degrees, self.range)
                pygame.draw.line(opacity_50, (0, 255, 0),
                                 (self.x + cam[0], self.y + cam[1]),
                                 (self.x + cam[0] + lx, self.y + cam[1] + ly), 5)
            self.rotation = degrees

            pygame.draw.circle(screen, self.colour, (int(self.x + cam[0]), int(self.y + cam[1])), self.size)

            # Chat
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

particles = set()

particles_surf = pygame.Surface((1600, 900), pygame.SRCALPHA)

class Particle:
    def __init__(self, x, y, colour=(255, 255, 255), size=10, dx=1, dy=1, sizechange=1, opacity=200, opacitychange=-1):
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
            particles.remove(self)
            return

        self.rect.x += self.dx
        self.rect.y += self.dy
        self.rect.width += self.sizechange
        self.rect.height += self.sizechange
        self.opacity += self.opacitychange

        try:
            pygame.draw.rect(
                particles_surf,
                (*self.colour, int(self.opacity)),
                (
                    self.rect.x + cam[0],
                    self.rect.y + cam[1],
                    self.rect.width,
                    self.rect.height
                )
            )
        except ValueError: # smth prolly less than 0
            particles.remove(self)
        

def create_Explosion(x, y, destructive=False, damaging=True):
    explosion_sound.play()
    if destructive:
        for neib in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            map[neib[0]+x][neib[1]+y] = None
    if damaging:
        for neib in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            for entity in entities[neib[0]+x][neib[1]+y]:
                if not entity:
                    continue
                if isinstance(entity, list):
                    for e in entity:
                        if e is Player:
                            e.hp -= 50
                        e.hp -= 100
                    continue
                entity.hp -= 100
    x, y = x * 50, y * 50
    Particle(x-15, y-15, (255, 255, 255), 20, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=50)

    Particle(x-15, y-15, (242, 245, 66), 50, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=-2)
    Particle(x-15, y-15, (242, 245, 66), 50, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=-2)
    Particle(x-15, y-15, (242, 245, 66), 50, dx=+random.randint(-2, 2), dy=+random.randint(-2, 2), sizechange=1, opacitychange=-2)

    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)
    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)
    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)
    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (212, 156, 28), 30, dx=random.randint(-3, 3), dy=random.randint(-3, 3), sizechange=0, opacitychange=-1)

    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (219, 89, 37), 20, dx=random.randint(-5, 5), dy=random.randint(-5, 5), sizechange=0, opacitychange=-1)
    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (219, 89, 37), 20, dx=random.randint(-5, 5), dy=random.randint(-5, 5), sizechange=0, opacitychange=-1)
    Particle(x-15+random.randint(-20, 20), y-15+random.randint(-20, 20), (219, 89, 37), 20, dx=random.randint(-5, 5), dy=random.randint(-5, 5), sizechange=0, opacitychange=-1)

create_Explosion(15, 7)

# === INSTANTIATE ENTITIES ===
Player = Entity(x_center, y_center)
# Player.name = "Player"
Player.ai_update = lambda: None
Player.pistol = Pistol(magazines=5)
Player.rifle = Rifle(magazines=5)
Player.punch = Punch()
Player.RPG = RPG()
Player.weapon = Player.pistol
cam = [0, 0]

# Example NPC (set .goal if you want it to walk somewhere)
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

# === HELPER FUNCTIONS ===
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


def circle_point_collision(circle_x, circle_y, radius, point_x, point_y):
    dx = circle_x - point_x
    dy = circle_y - point_y
    return dx * dx + dy * dy <= radius * radius


def _line_circle_intersection(px, py, dx, dy, cx, cy, r):
    # Ray: P + d * t, with d normalized. Solve |P + d t - C|^2 = r^2
    fx = px - cx
    fy = py - cy
    a = dx*dx + dy*dy  # should be 1 if dx,dy normalized
    b = 2 * (dx*fx + dy*fy)
    c = fx*fx + fy*fy - r*r
    disc = b*b - 4*a*c
    if disc < 0:
        return None
    disc_s = math.sqrt(disc)
    t1 = (-b - disc_s) / (2*a)
    t2 = (-b + disc_s) / (2*a)
    # we want smallest positive t
    t = None
    if t1 >= 0:
        t = t1
    elif t2 >= 0:
        t = t2
    return t


def raycast(start, angle, shooter=None, max_dist=2000):
    cell_size = 50

    # normalized direction
    dx, dy = circularize(angle, 1)

    x0, y0 = start
    gx = int(x0 // cell_size)
    gy = int(y0 // cell_size)

    # initial distances to the next grid lines
    step_x = 1 if dx > 0 else -1
    step_y = 1 if dy > 0 else -1

    if dx != 0:
        next_vert = ((gx + (1 if step_x > 0 else 0)) * cell_size - x0) / dx
        delta_dist_x = cell_size / abs(dx)
    else:
        next_vert = float("inf")
        delta_dist_x = float("inf")

    if dy != 0:
        next_hor = ((gy + (1 if step_y > 0 else 0)) * cell_size - y0) / dy
        delta_dist_y = cell_size / abs(dy)
    else:
        next_hor = float("inf")
        delta_dist_y = float("inf")

    dist = 0.0

    # normalized direction assumed
    while dist < max_dist:
        # distance to next cell boundary along ray
        next_step = min(next_vert, next_hor)

        # --- check entities in this cell for intersection with segment [dist, next_step] ---
        if 0 <= gx < 100 and 0 <= gy < 100:
            for e in entities[gx][gy][:]:
                if e is shooter:
                    continue
                # test line-circle intersection
                t = _line_circle_intersection(x0, y0, dx, dy, e.x, e.y, e.size)
                if t is not None and dist - 1e-6 <= t <= next_step + 1e-6 and t <= max_dist:
                    # apply suppression effect
                    e.recoil += 0.7
                    return e, t

            # --- check wall in this cell ---
            cell_block = map[gx][gy]
            if cell_block:
                # if door is open - treat as non-blocking
                if not (isinstance(cell_block, Door) and cell_block.open):
                    # check intersection between ray and rect
                    seg_end_x = x0 + dx * next_step
                    seg_end_y = y0 + dy * next_step
                    # pygame.Rect.clipline expects integer tuples; convert
                    try:
                        clipped = cell_block.rect.clipline((int(x0), int(y0)), (int(seg_end_x), int(seg_end_y)))
                    except Exception:
                        clipped = ()
                    if clipped:
                        # clipped is ((x1,y1),(x2,y2)) - compute distance to first intersection
                        ix, iy = clipped[0]
                        hit_dist = math.hypot(ix - x0, iy - y0)
                        return cell_block, hit_dist

        # move to next cell
        if next_vert < next_hor:
            dist = next_vert
            next_vert += delta_dist_x
            gx += step_x
        else:
            dist = next_hor
            next_hor += delta_dist_y
            gy += step_y

        if not (0 <= gx < 100 and 0 <= gy < 100):
            return None

    return None


def update_game_state():
    global dt
    update_player()

    for entity in entities_list[:]:
        entity.update()
        if entity.weapon and entity.weapon.cooldown > 0:
            entity.weapon.cooldown = max(0, entity.weapon.cooldown - dt)
    for rocket in rockets.copy():
        rocket.update()
    for vehicle in vehicles_set.copy():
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
                    chat = "" # убираємо цю т
                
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
                # accumulate text and skip movement
                chat += event.unicode
                continue
            if event.key == pygame.K_LSHIFT:
                Player.running = True
            if event.key == pygame.K_r:
                Player.weapon.reload()

            if event.key == pygame.K_e:
                # interact with the block player is looking at
                lx = int(Player.looking_towards[0] // 50)
                ly = int(Player.looking_towards[1] // 50)
                if 0 <= lx < 100 and 0 <= ly < 100:
                    block = map[lx][ly]
                    if block and block.interactable:
                        # distance to block center
                        bx = block.rect.centerx
                        by = block.rect.centery
                        if math.hypot(Player.x - bx, Player.y - by) < 120:
                            block.interact()
                            continue
                # or with closest if no match
                x = int(Player.x//50)
                y = int(Player.y//50)
                neighbors = [
                (x-1, y-1), (x, y-1), (x+1, y-1),
                (x-1, y),   (x, y),   (x+1, y),
                (x-1, y+1), (x, y+1), (x+1, y+1)
                ]
                for neib in neighbors:
                    block = map[neib[0]][neib[1]]
                    if block and block.interactable:
                        block.interact()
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
            # Block(int(mx//50+(Player.x-x_center)//50), int(my//50+(Player.y-y_center)//50))
            if event.button == 3: # right
                Player.crouching = not Player.crouching

    left, right, middle = pygame.mouse.get_pressed()
    if left and not chatOpen:
        Player.shoot()
        a.aggresive = True
        # cause fuck him


    # Movement
    keys = pygame.key.get_pressed()
    mx = my = 0
    Player.running = keys[pygame.K_LSHIFT]
    if keys[pygame.K_d]: mx = Player.speed
    if keys[pygame.K_a]: mx -= Player.speed
    if keys[pygame.K_w]: my -= Player.speed
    if keys[pygame.K_s]: my += Player.speed

    if mx or my:
        if not Player.try_move(mx, my):
            if not Player.try_move(mx, 0):
                Player.try_move(0, my)

    cam[0] = -Player.x + x_center
    cam[1] = -Player.y + y_center

    mx, my = pygame.mouse.get_pos()


    # debug: where player is looking at (use looking_towards coords)
    lx = int(Player.looking_towards[0] // 50)
    ly = int(Player.looking_towards[1] // 50)
    debug_text += f"looking at cell: {(lx, ly)}\n"
    if 0 <= lx < 100 and 0 <= ly < 100:
        block = map[lx][ly]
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


def render():
    screen.fill((20, 20, 20))

    # Blocks
    px = int(Player.x//50)
    py = int(Player.y//50)

    # Shot tracer lines on overlay
    for line in lines[:]:
        line["time_left"] -= dt
        if line["time_left"] <= 0:
            lines.remove(line)
            continue
        alpha = 255
        if line["time_left"] < 0.2:
            alpha = int(255 * (line["time_left"] / 0.2))
        pygame.draw.line(opacity_50, (200, 200, 0, alpha),
                         (line["x"] + cam[0], line["y"] + cam[1]),
                         (line["end_x"] + cam[0], line["end_y"] + cam[1]), 3)

    screen.blit(opacity_50, (0, 0))
    opacity_50.fill((0, 0, 0, 0))


    for x in range(px-30, px+30):
        for y in range(py-30, py+30):
            if map[x][y]:
                map[x][y].draw()

    for rocket in rockets:
        rocket.draw()
    for vehicle in vehicles_set:
        vehicle.draw()

    # Entities + FOV lines
    for entity in entities_list:
        entity.draw()

    for particle in particles.copy():
        particle.draw()
    screen.blit(particles_surf, (0, 0))
    particles_surf.fill((0, 0, 0, 0))


    draw_UI(px, py)
    pygame.display.flip()

map_surf = pygame.Surface((50000, 50000))

minimap_surf = pygame.Surface((2000, 2000))

minimap_surf.fill((0, 0, 0))
for x in range(100):
    for y in range(100):
        if map[x][y]:
            map[x][y].draw_for_minimap(minimap_surf)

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



# === GLOBALS & START ===
debug_text = ""
chat = ""
chatOpen = False
dt = 0.0

# Block(5, 5)  # example wall - already present above in your block list

pygame.mouse.set_visible(False)

crosshair_colour = (255, 255, 255)

while True:
    update_game_state()
    render()
    dt = Clock.tick(60) / 1000.0