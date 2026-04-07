import pygame
import math
import random
import time
import os
import cProfile
import pstats
import heapq
from typing import Callable
import pickle
import pyperclip
from datetime import datetime

print(pygame.__file__)

# Запускаємо профайл і зберігаємо в змінну
profiler = cProfile.Profile()
profiler.enable()

pygame.init()
pygame.font.init()
pygame.mixer.init()

# -------------------- CONFIG --------------------
WIDTH, HEIGHT = 1920, 1080
WORLD_CELLS_X = 750
WORLD_CELLS_Y = 500
TILE_SIZE = 50

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
x_center, y_center = WIDTH // 2, HEIGHT // 2

FONT = pygame.font.SysFont("consolas", 18)
BIG_FONT = pygame.font.SysFont("impact", 30)
Clock = pygame.time.Clock()

pygame.mixer.set_num_channels(126)

# -------------------- World data --------------------
game_map = {}  # {(x, y): Block}
entities = {}  # {(x, y): [Entity, ...]}

alert_surf = pygame.Surface((1920, 1080), pygame.SRCALPHA)
alert_time = 0
alert_started_at = 0
alert_text = "" 

def alert(text, silent=False, colour=(255, 255, 255), time=5, add_to_cur_text = False):
    global alert_surf, alert_time, alert_started_at, alert_text
    if not silent:
        alert_sound.play()
    text = str(text)
    if add_to_cur_text:
        alert_text = text if not alert_text else alert_text+"\n\n"+text
    else:
        alert_text = text
    alert_time = time
    alert_started_at = time_now
    alert_surf.fill((0, 0, 0, 0))
    
    black_shadow = BIG_FONT.render(alert_text, 1, (50, 50, 50))
    main = BIG_FONT.render(alert_text, 1, colour, (0, 0, 0))
    rect = main.get_rect(topleft=(50, 50))
    pygame.draw.rect(alert_surf, (0, 0, 0), (rect.x-5, rect.y-5, rect.width+10, rect.height+10))
    for x in (-2, 0, 2):
        for y in (-2, 0, 2):
            alert_surf.blit(black_shadow, (rect.x+x, rect.y+y))
    alert_surf.blit(main, rect)


def save_image_from_surf(surf: pygame.Surface, name="screenshot1.png"):
    os.makedirs("screenshots", exist_ok=True)
    if not name.endswith(".png"):
        name += ".png"

    files_names = [file for file in os.listdir("screenshots/") if file.endswith(".png")]

    biggest = 0
    for name in files_names:
        without_png = name.split(".png")[0]
        without_screenshot = without_png.split("screenshot")[1]
        int_name = int(without_screenshot)
        if int_name > biggest:
            biggest = int_name
    
    name = f"screenshot{biggest+1}.png"

    pygame.image.save(surf, f"screenshots/{name}")

def get_block(x, y, log=False, return_dict=False):
    if (0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y):
        block = game_map.get((x, y))
        if not block:
            return None
        elif isinstance(block, Block):
            return block
        elif isinstance(block, Pickup):
            return block
        elif isinstance(block, dict):
            if return_dict == False:
                return block["block"]
            else:
                return block

def set_block(x, y, block):
    if not (0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y):
        return
    key = (x, y)
    if block is None:
        if key in game_map:
            del game_map[key]
    else:
        game_map[key] = block

def get_entities(x, y):
    if not (0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y):
        return []
    return entities.get((x, y), [])

def add_entity(x, y, entity):
    if not (0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y):
        return
    key = (x, y)
    if key not in entities:
        entities[key] = []
    if entity not in entities[key]:
        entities[key].append(entity)

def remove_entity(x, y, entity):
    if not (0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y):
        return
    key = (x, y)
    if key in entities and entity in entities[key]:
        entities[key].remove(entity)
        if not entities[key]:
            del entities[key]

# keep entities_list for easy iteration over all entities
entities_set = set()
lines = []
particles = set()
vehicles = set()

# -------------------- Assets & UI --------------------
opacity_50 = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
opacity_50.set_alpha(128)

# sounds (wrap in try/except to avoid crashes if files missing)
def load_sound(path):
    return pygame.mixer.Sound(path)

pistol_shoot_sound = load_sound("assets/sounds/shoot_pistol.mp3")
rifle_shoot_sound = load_sound("assets/sounds/shoot_rifle.wav")
rifle_reload_sound = load_sound("assets/sounds/rifle_reload.mp3")
pistol_reload_sound = load_sound("assets/sounds/pistol_reload.mp3")
empty_ammo_sound = load_sound("assets/sounds/empty_ammo.mp3")
punch_sound = load_sound("assets/sounds/punch.mp3")
rpg_shoot_sound = load_sound("assets/sounds/shoot_rpg.mp3")
rpg_reload_sound = load_sound("assets/sounds/rpg_reload.mp3")
explosion_sound = load_sound("assets/sounds/explosion.mp3")
honk_sound = load_sound("assets/sounds/honk.mp3")
siren_sound = load_sound("assets/sounds/siren.mp3")
door_close_sound = load_sound("assets/sounds/door_close.mp3")
door_open_sound = load_sound("assets/sounds/door_open.mp3")
car_door_close_sound = load_sound("assets/sounds/car_door_close.mp3")
car_door_open_sound = load_sound("assets/sounds/car_door_open.mp3")
woosh_sound = load_sound("assets/sounds/woosh.wav")
car_driving_sound = load_sound("assets/sounds/car_driving.wav")
car_engine_sound = load_sound("assets/sounds/engine.mp3")
btn_click_sound = load_sound("assets/sounds/btn_click.mp3")
mission_complete_sound = load_sound("assets/sounds/mission_complete.mp3")
pickup_sound = load_sound("assets/sounds/pickup.mp3")
c4_beep_sound = load_sound("assets/sounds/c4_beep_sound.mp3")
mp5_shoot_sound = load_sound("assets/sounds/mp5_shoot.mp3")
mp5_reload_sound = load_sound("assets/sounds/mp5_reload.mp3")
shotgun_shoot_sound = load_sound("assets/sounds/shotgun_shoot.mp3")
shotgun_reload_sound = load_sound("assets/sounds/shotgun_reload.mp3")
error_sound = load_sound("assets/sounds/error.mp3")

alert_sound = load_sound("assets/sounds/alert.mp3")

siren_ch = pygame.mixer.Channel(0)

engine_ch = pygame.mixer.Channel(1)

driving_ch = pygame.mixer.Channel(2)

pistol_img = pygame.image.load("assets/images/pistol.png").convert_alpha()
pistol_img = pygame.transform.smoothscale(pistol_img, (200, 100))
fist_img = pygame.image.load("assets/images/fist.png").convert_alpha()
fist_img = pygame.transform.smoothscale(fist_img, (200, 100))
RPG_img = pygame.image.load("assets/images/RPG.png").convert_alpha()
RPG_img = pygame.transform.smoothscale(RPG_img, (200, 100))
rifle_img = pygame.image.load("assets/images/rifle.png").convert_alpha()
rifle_img = pygame.transform.smoothscale(rifle_img, (200, 100))
mp5_img = pygame.image.load("assets/images/mp5.png").convert_alpha()
mp5_img = pygame.transform.smoothscale(mp5_img, (200, 100))
c4_placer_img = pygame.image.load("assets/images/c4_placer.png").convert_alpha()
c4_placer_img = pygame.transform.smoothscale(c4_placer_img, (200, 100))
c4_detonator_img = pygame.image.load("assets/images/c4_detonator.png").convert_alpha()
c4_detonator_img = pygame.transform.smoothscale(c4_detonator_img, (200, 100))

shotgun_img = pygame.image.load("assets/images/shotgun.png").convert_alpha()
shotgun_img = pygame.transform.smoothscale(shotgun_img, (200, 100))

money_pickup_img = pygame.image.load("assets/images/money_pickup.png").convert_alpha()
mission_pickup_img = pygame.image.load("assets/images/mission_pickup.png").convert_alpha()
blue_migalka_surf = pygame.image.load("assets/images/blue_siren.png").convert_alpha()
red_migalka_surf = pygame.image.load("assets/images/red_siren.png").convert_alpha()

#start_screen = pygame.image.load("assets/images/start_screen.png").convert

blue_migalka_surf.set_alpha(100)
red_migalka_surf.set_alpha(100)

tree_img = pygame.image.load("assets/images/tree.png").convert_alpha()

star_inactive_img = pygame.image.load("assets/images/star_inactive.png").convert_alpha()
star_inactive_img = pygame.transform.smoothscale(star_inactive_img, (50, 50))

star_active_img = pygame.image.load("assets/images/star_active.png").convert_alpha()
star_active_img = pygame.transform.smoothscale(star_active_img, (50, 50))

griz_minimap_img = pygame.image.load("assets/images/griz_minimap.png").convert_alpha()
griz_minimap_img = pygame.transform.smoothscale(griz_minimap_img, (30, 30))

text_to_mp3 = {}

BROKEN_PROMISES = "assets/soundtracks/Element_Eighty_-_Broken_Promises.mp3"

RAZORBACK_FIRST_PART = "assets/soundtracks/Razormind_first_part.mp3"

RAZORBACK_SECONDS_PART = "assets/soundtracks/Razormind_second_part.mp3"

DETROIT_HOSTAGE = "assets/soundtracks/Detroit_hostage.mp3"

WEAPON_SWITCH_MENU_SONG = "assets/soundtracks/Weapon_switch_sound.mp3"

WANTED_LVL_TO_SONG = {
    1: RAZORBACK_FIRST_PART,
    3: RAZORBACK_SECONDS_PART,
}

current_music = None

def play_music(music):
    global current_music
    current_music = music
    pygame.mixer.music.load(music)
    pygame.mixer.music.play(-1)

def stop_music():
    global current_music
    current_music = None
    pygame.mixer.music.stop()

def load(filename, save_to_text_to_mp3=False, random=""):
    text = os.path.splitext(filename)[0]

    if save_to_text_to_mp3:
        if text not in text_to_mp3:
            text_to_mp3[text] = pygame.mixer.Sound(f"assets/sounds/talking/{random}{filename}")
            return text_to_mp3[text]
    else:
        return pygame.mixer.Sound(f"assets/sounds/talking/{random}{filename}")

for file in os.listdir("assets/sounds/talking"):
    if file.endswith((".wav", ".ogg", ".mp3")):
        load(file, save_to_text_to_mp3=True)

talking_sounds_random = [
    load(file, random="random/")
    for file in os.listdir("assets/sounds/talking/random")
    if file.endswith((".wav", ".ogg", ".mp3"))
]


explosion_sound.play()
#screen.blit(start_screen_img)
pygame.display.flip()
# щоб гравцю зовсім не було скучно під час ініціалізації

todo = []

do_for_list = []

time_now = time.time()

def do(task: Callable, after: int=1, sender=None):
    todo.append({"task": task, "time": time_now + after, "sender": sender})

def after(time: int, task: Callable, sender=None):
    do(task, time, sender)

def do_for(task: Callable, _for: int=1):
    do_for_list.append((task, time_now + _for))

surfaces_to_blit = [] # surf and a tuple of pos


pickups_set = set()

tp_surf = pygame.Surface((50, 50), pygame.SRCALPHA)
points = [
    (15, 10),
    (35, 10),
    (25, 50)
]
pygame.draw.polygon(tp_surf, (227, 237, 28), points)

health_surf = pygame.Surface((50, 50), pygame.SRCALPHA)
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

temp = pygame.Surface((50, 50), pygame.SRCALPHA)
pygame.draw.circle(health_surf, (255,255,255), (25, 25), 25)

pygame.draw.polygon(health_surf, (220, 20, 60), points)

# -------------------- Game objects (Block, Pickup, Door, Entity, etc) --------------------
class Pickup:
    def __getstate__(self):
        state = self.__dict__.copy()
        # виключаємо несеріалізоване
        for k, v in state.items():
            if isinstance(v, (pygame.Surface, pygame.mixer.Sound)) or callable(v):
                state[k] = None
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.surf = pygame.Surface((50, 50), pygame.SRCALPHA)
        self.pickup_sound = pickup_sound
        if self.type == "health":
            self.surf.blit(health_surf)
        if self.type == "tp":
            self.surf.blit(tp_surf)
        if self.type == "mission":
            # створюємо градієнт поверх self.surf
            self.surf.blit(mission_pickup_img)
        if self.type == "money":
            self.surf.blit(money_pickup_img)
        if self.type == "weapon":
            self.surf.blit(pygame.transform.scale(self.weapon.surf, (50, 50)), (0, 0))


    def __init__(self, x, y, type="", to=(0, 0), play_mission=None, map_obj_surf=None, money=None, weapon=None):
        self.x = x
        self.y = y
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        self.collideable = False
        self.interactable = False
        self.surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        self.surf.fill((0, 0, 0, 0))
        self.last_picked_up = 0
        self.becomes_active_after = 0
        self.active = True
        self.type = type.lower()
        self.opacity = 255
        self.opacity_going_down = True
        self.pickup_sound = pickup_sound
        pickups_set.add(self)

        if self.type == "health":
            self.becomes_active_after = 30
            self.surf = health_surf
        if self.type == "tp":
            self.to = to
            self.surf = tp_surf
        if self.type == "mission":
            # створюємо градієнт поверх self.surf
            self.surf.blit(mission_pickup_img, (0, 0))
            self.play_mission = play_mission
            if not map_obj_surf:
                self.map_obj = Map_obj(pink_circle, self.x, self.y)
            else:
                self.map_obj = Map_obj(map_obj_surf, self.x, self.y)
        if self.type == "money":
            self.surf.blit(money_pickup_img, (0, 0))
            self.money = money if money else random.choice([100, 200, 500, 1000])
        if self.type == "weapon":
            self.surf.blit(pygame.transform.scale(weapon.surf, (50, 50)), (0, 0))
            self.weapon = weapon

        # place into the world
        block = get_block(x, y)
        if not block:
            set_block(x, y, self)
        else:
            set_block(x, y, {"block": block, "pickup": self})

    def on_pickup(self, entity):
        #if entity is not Player:
        #    return
        if not self.active:
            return
        if Player.objective:
            if isinstance(Player.objective.obj, set):
                if self in Player.objective.obj:
                    Player.objective.obj.remove(self)
        self.active = False
        if self.type == "health":
            entity.hp = entity.max_hp
            self.last_picked_up = time_now
            
        elif self.type == "tp":
            entity.x = self.to[0] * TILE_SIZE + TILE_SIZE/2
            entity.y = self.to[1] * TILE_SIZE + TILE_SIZE/2 # шоб по центру
        elif self.type == "mission":
            if entity is not Player:
                return
            if Player.onMission or Player.vehicle:
                return
            self.play_mission()
            self.remove()
            map_objs.remove(self.map_obj)
        elif self.type == "money":
            entity.money += self.money
            if entity is Player:
                update_money_surf()
            self.remove()
        elif self.type == "weapon":
            weapon_type = self.weapon.type
            adding_to = getattr(entity, weapon_type)
            if not adding_to: # якщо в гравця немає такої зброї, то просто даємо
                entity.weapon = self.weapon
            else:
                # setattr(entity, weapon_type, getattr(entity, weapon_type) += self.weapon) # якщо є, то додаємо магазини
                # єбать заплутано мало але цікаво
                # SyntaxError: invalid syntax, ладно зроблю по людськи
                current_weapon = getattr(entity, weapon_type)
                current_weapon += self.weapon
                setattr(entity, weapon_type, current_weapon)
                if entity is Player:
                    upd_weapon_switch_circle()
                    # so we can see the added bullets in switch circle straight away without turning it off
            self.remove()

        self.pickup_sound.play()

    def remove(self):
        if Player.objective:
            if isinstance(Player.objective.obj, set):
                if self in Player.objective.obj:
                    Player.objective.obj.remove(self)
        block = get_block(self.x, self.y, return_dict=True)
        if isinstance(block, Pickup):
            set_block(self.x, self.y, None) 
        elif isinstance(block, dict):
            set_block(self.x, self.y, block["block"]) # залишаємо лише блок

    def draw(self):
        if not self.active:
            return
        if self.type == "mission" and Player.onMission:
            return
        self.surf.set_alpha(self.opacity)
        screen.blit(self.surf, (self.x * TILE_SIZE + cam[0], self.y * TILE_SIZE + cam[1]))
        if self.opacity_going_down:
            self.opacity -= 4
            if self.opacity < 50:
                self.opacity_going_down = False
        else:
            self.opacity += 4
            if self.opacity > 250:
                self.opacity_going_down = True

    def draw_for_minimap(self, surf):
        return

class Block:
    def __setstate__(self, state):
        self.__dict__.update(state)

    def __init__(self, x, y, type=None, colour=(100, 100, 100), collideable=True):
        self.x = x
        self.y = y
        self.colour = colour
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        self.interactable = False
        self.collideable = collideable
        #self.big = big
        if type:
            self.type = type
            match type:
                case "water":
                    self.colour = (52, 107, 235)
                    self.on_standing = lambda entity: (setattr(entity, 'speed', 5 if not entity.vehicle else 3) or setattr(entity, 'weapon', entity.punch))
                    self.collideable = False
                case "road":
                    self.colour = (40, 40, 40) if colour == (100, 100, 100) else colour # типу щоб наше було вижче дефолтку
                    def on_standing(entity):
                        if isinstance(entity, Vehicle):
                            entity.speed_modifier = 0.7
                    self.on_standing = on_standing
                    self.collideable = False
                case "light_road":
                    self.colour = (219,219,215) # типу щоб наше було вижче дефолтку
                    def on_standing(entity):
                        if isinstance(entity, Vehicle):
                            entity.speed_modifier = 0.7
                    self.on_standing = on_standing
                    self.collideable = False
                case "sand":
                    self.colour = (245, 195, 106)
                    self.collideable = False
                case "grass":
                    self.colour = (69, 114, 42)
                    self.collideable = False

                case "door_top":
                    Door(x, y, anchor="top")
                    return
                case "door_bottom":
                    Door(x, y, anchor="bottom")
                    return
                case "door_right":
                    Door(x, y, anchor="right")
                    return
                case "door_left":
                    Door(x, y, anchor="left")
                    return
                
                case "metal_door_bottom":
                    Metal_Door(x, y, anchor="bottom")
                    return
                case "metal_door_top":
                    Metal_Door(x, y, anchor="top")
                    return
                case "metal_door_left":
                    Metal_Door(x, y, anchor="left")
                    return
                case "metal_door_right":
                    Metal_Door(x, y, anchor="right")
                    return
                
                case "safe":
                    self.rect.width -= 10
                    self.rect.height -= 10
                    self.rect.x += 5
                    self.rect.y += 5
                    self.colour = (70, 70, 70)
                    self.money = random.randint(25_000, 100_000)
                    def on_explosion():
                        set_block(self.x, self.y, None)
                        Pickup(self.x, self.y, type="money", money=self.money)
                    self.on_explosion = on_explosion
                
                case "tree":
                    def draw():
                        screen.blit(tree_img, tree_img.get_rect(center=(self.x*TILE_SIZE+TILE_SIZE*0.5+cam[0], self.y*TILE_SIZE+TILE_SIZE*0.5+cam[1])))
                    self.draw = draw
        # store reference somewhere if needed
        # place into world
        set_block(x, y, self)

    def draw(self):
        pygame.draw.rect(screen, self.colour, (self.rect.x + cam[0], self.rect.y + cam[1], self.rect.width, self.rect.height))    

    def draw_for_minimap(self, surf):
        pygame.draw.rect(surf, self.colour, (self.x*2, self.y*2, 2, 2))



c4_surf = pygame.Surface((30, 40))
c4_surf.fill((220, 10, 10))

pygame.draw.rect(c4_surf, (180, 0, 0), (10, 0, 10, 40))
pygame.draw.circle(c4_surf, (230, 230, 230), (15, 20), 10)
pygame.draw.line(c4_surf, (0, 0, 0), (15, 20), (15, 10), 2)
pygame.draw.line(c4_surf, (0, 0, 0), (15, 20), (25, 20), 2)

class C4(Block):
    def __init__(self, x, y, collideable=False):
        self.x, self.y = x, y
        self.rect = pygame.Rect((self.x*TILE_SIZE, self.y*TILE_SIZE, TILE_SIZE, TILE_SIZE))
        self.collideable = False
        self.interactable = False
        bx, by = x, y
        block = get_block(bx, by)
        self.placed_succesfully = False
        if not block:
            set_block(bx, by, self)
            self.placed_succesfully = True
        else:
            if isinstance(block, Block):
                if block.collideable:
                    return # щоб не було такого що с4 поставилась в колідеабльний блок
                new_block = {"block": block, "c4": self}
                set_block(bx, by, new_block)
                self.placed_succesfully = True

            elif isinstance(block, Pickup):
                new_block = {"block": block, "c4": self}
                set_block(bx, by, new_block)
                self.placed_succesfully = True

            elif isinstance(block, dict):
                new_block["c4"] = self
                set_block(bx, by, new_block)
                self.placed_succesfully = True
            else:
                raise Exception("what is going on? block is not block or a dict or pickup, seriously, re-check the whole code")

        self.collideable = False
        self.rect.width -= 20
        self.rect.height -= 10
        self.rect.x += 10
        self.rect.y += 5
        self.surf = c4_surf

    def draw(self):
        screen.blit(self.surf, (self.rect.x+cam[0], self.rect.y+cam[1]))

    def detonate(self):
        block = get_block(self.x, self.y, return_dict=True)
        if isinstance(block, dict):
            block["c4"] = None
            set_block(self.x, self.y, block)
        else:
            set_block(self.x, self.y, None)
        
        Explosion(self.x, self.y)

    def draw_for_minimap(self, surf):
        return False

class Door(Block):
    def __init__(self, x, y, anchor="top", colour=(145, 94, 39)):
        super().__init__(x, y, colour=colour)
        self.interactable = True
        self.open = False
        self.anchor = anchor

        self.base_x = x * TILE_SIZE
        self.base_y = y * TILE_SIZE

        if anchor == "top":
            self.rect = pygame.Rect(self.base_x, self.base_y, TILE_SIZE, 10)
        elif anchor == "bottom":
            self.rect = pygame.Rect(self.base_x, self.base_y + TILE_SIZE - 10, TILE_SIZE, 10)
        elif anchor == "left":
            self.rect = pygame.Rect(self.base_x, self.base_y, 10, TILE_SIZE)
        elif anchor == "right":
            self.rect = pygame.Rect(self.base_x + TILE_SIZE - 10, self.base_y, 10, TILE_SIZE)

    def interact(self, entity):
        if self.open:
            if self.anchor == "top":
                future_rect = pygame.Rect(self.base_x, self.base_y, TILE_SIZE, 10)
            elif self.anchor == "bottom":
                future_rect = pygame.Rect(self.base_x, self.base_y + TILE_SIZE - 10, TILE_SIZE, 10)
            elif self.anchor == "left":
                future_rect = pygame.Rect(self.base_x, self.base_y, 10, TILE_SIZE)
            elif self.anchor == "right":
                future_rect = pygame.Rect(self.base_x + TILE_SIZE - 10, self.base_y, 10, TILE_SIZE)
        else:
            if self.anchor == "top":
                future_rect = pygame.Rect(self.base_x, self.base_y, 10, TILE_SIZE)
            elif self.anchor == "bottom":
                future_rect = pygame.Rect(self.base_x + TILE_SIZE - 10, self.base_y, 10, TILE_SIZE)
            elif self.anchor == "left":
                future_rect = pygame.Rect(self.base_x, self.base_y, TILE_SIZE, 10)
            elif self.anchor == "right":
                future_rect = pygame.Rect(self.base_x, self.base_y + TILE_SIZE - 10, TILE_SIZE, 10)

        min_cx = future_rect.left // TILE_SIZE
        max_cx = (future_rect.right - 1) // TILE_SIZE
        min_cy = future_rect.top // TILE_SIZE
        max_cy = (future_rect.bottom - 1) // TILE_SIZE

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if 0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y:
                    for entity in get_entities(cx, cy):
                        if entity.check_collision_rect(future_rect):
                            return False

        self.rect = future_rect
        self.open = not self.open
        door_close_sound.play()
        return True

    def draw(self):
        pygame.draw.rect(
            screen,
            self.colour,
            (self.rect.x + cam[0], self.rect.y + cam[1], self.rect.width, self.rect.height)
        )

class Metal_Door(Door):
    def __init__(self, x, y, anchor="top", colour=(152, 162, 174)):
        super().__init__(x, y, anchor, colour)

    def interact(self, entity):
        if entity.has_key_for(self):
            super().interact(entity)
        else:
            alert("У вас нету ключа от этой двери!")
    
    def draw(self):
        super().draw()


def kill_effect():
    # cool kill effect like in gta 5
    overlay_colour((100, 100, 150, 100), 0.2)


# -------------------- Weapons, Rocket, Particle (kept mostly same) --------------------
class Weapon:
    def __getstate__(self):
        state = self.__dict__.copy()
        # виключаємо несеріалізоване
        for k, v in state.items():
            if isinstance(v, (pygame.Surface, pygame.mixer.Sound)) or callable(v):
                state[k] = None
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        if isinstance(self, Pistol):
            self.shoot_sound = pistol_shoot_sound
            self.reload_sound = pistol_reload_sound
            self.surf = pistol_img
        elif isinstance(self, (M4, Minigun)):
            self.shoot_sound = rifle_shoot_sound
            self.reload_sound = rifle_reload_sound
            self.surf = rifle_img
        elif isinstance(self, Shotgun):
            self.shoot_sound = shotgun_shoot_sound
            self.reload_sound = shotgun_reload_sound
            self.surf = shotgun_img
        elif isinstance(self, MP5):
            self.shoot_sound = mp5_shoot_sound
            self.reload_sound = mp5_reload_sound
            self.surf = mp5_img
        elif isinstance(self, Punch):
            self.shoot_sound = punch_sound
            self.surf = fist_img
        elif isinstance(self, C4_placer):
            self.shoot_sound = c4_beep_sound
            self.surf = c4_placer_img
        elif isinstance(self, C4_detonator):
            self.shoot_sound = c4_beep_sound
            self.surf = c4_detonator_img
        elif isinstance(self, RPG):
            self.shoot_sound = rpg_shoot_sound
            self.reload_sound = rpg_reload_sound
            self.surf = RPG_img

    def become_pickup(self, x, y):
        Pickup(x, y, type="weapon", weapon=self)

    def shoot(self, shooter, silent=False):
        if self.cooldown > 0:
            return
        if self.ammo <= 0:
            self.cooldown = 0.3
            if empty_ammo_sound:
                empty_ammo_sound.play()
                self.reload()
            return
        if self.shoot_sound and not silent:
            self.shoot_sound.play()
        angle = get_degrees(shooter.looking_towards[0] - shooter.x, shooter.looking_towards[1] - shooter.y)
        angle += random.uniform(-self.recoil - int(self.recoil), self.recoil + int(self.recoil))
        result = raycast((shooter.x, shooter.y), angle, shooter=shooter)
        if result:
            target, distance = result
            if isinstance(target, Entity):
                if isinstance(target, Cop):
                    shooter.criminality += 200
                shooter.criminality += 100
                target.on_get_hit_by(shooter)
                target.take_damage(self.damage)
                if target.hp <= 0:
                    target.remove()
                    shooter.criminality += 1000
                    if shooter is Player:
                        kill_effect()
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

    """def get_owner(self):
        owner = None
        for entity in entities_set:
            if entity.weapon == self:
                owner = entity
                break
        return owner"""

    def __iadd__(self, other):
        #alert(f"Adding magazines: {self.magazines} + {other.magazines}")
        self.magazines += other.magazines
        return self

class Pistol(Weapon):
    def __init__(self, magazines=2):
        self.type = "pistol"
        self.damage = 10
        self.rate_of_fire = 0.2
        self.recoil = 2
        self.cooldown = 0
        self.shoot_sound = pistol_shoot_sound
        self.reload_sound = pistol_reload_sound
        self.magazine_size = 12
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 1.3
        self.surf = pistol_img

class MP5(Weapon):
    def __init__(self, magazines=2):
        self.type = "submachine"
        self.damage = 7
        self.rate_of_fire = 0.1
        self.recoil = 2
        self.cooldown = 0
        self.shoot_sound = mp5_shoot_sound
        self.reload_sound = mp5_reload_sound
        self.magazine_size = 30
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 1.5
        self.surf = mp5_img

class Shotgun(Weapon):
    def __init__(self, magazines=2):
        self.type = "shotgun"
        self.damage = 7
        self.rate_of_fire = 0.5
        self.recoil = 2 # бо само на себе буде накладуватися дуже
        self.cooldown = 0
        self.shoot_sound = shotgun_shoot_sound
        self.reload_sound = shotgun_reload_sound
        self.magazine_size = 8
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 1.5
        self.surf = shotgun_img
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo <= 0:
            self.reload()
            return
        for i in range(6):
            # один постріл як 6
            super().shoot(shooter, silent=True)
            if i < 5:
                self.ammo += 1
                self.cooldown = 0
            else:
                self.shoot_sound.play()

class M4(Weapon):
    def __init__(self, magazines=2):
        self.type = "rifle"
        self.damage = 10
        self.rate_of_fire = 0.1
        self.recoil = 1.5
        self.cooldown = 0
        self.shoot_sound = rifle_shoot_sound
        self.reload_sound = rifle_reload_sound
        self.magazine_size = 30
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 2
        self.surf = rifle_img

class Minigun(Weapon):
    def __init__(self, magazines=20):
        self.type = "minigun"
        self.damage = 10
        self.rate_of_fire = 0
        self.recoil = 1
        self.cooldown = 0
        self.shoot_sound = rifle_shoot_sound
        self.reload_sound = rifle_reload_sound
        self.magazine_size = 200
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 2
        self.surf = rifle_img

class Punch(Weapon):
    def __init__(self):
        self.type = "punch"
        self.cooldown = 0
        self.ammo = 1
        self.magazine_size = 1
        self.magazines = 0
        self.shoot_sound = punch_sound
        self.surf = fist_img
    def shoot(self, shooter):
        if self.cooldown <= 0:
            if self.shoot_sound:
                self.shoot_sound.play()
            self.cooldown = 0.5
            dx, dy = circularize(shooter.rotation, 40)
            end_x, end_y = shooter.x + dx, shooter.y + dy
            lines.append({
                "x": shooter.x, "y": shooter.y,
                "end_x": end_x,
                "end_y": end_y,
                "time_left": 0.5
            })
            for e in get_entities(int(shooter.x // TILE_SIZE), int(shooter.y // TILE_SIZE))[:]:
                if e.check_collision_point(end_x, end_y):
                    e.take_damage(10)
                    e.on_get_hit_by(shooter)
    def reload(self):
        return None

class RPG(Weapon):
    def __init__(self, magazines=5):
        self.type = "RPG"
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
        self.surf = RPG_img
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo <= 0:
            self.cooldown = 0.3
            if empty_ammo_sound:
                empty_ammo_sound.play()
            return
        else:
            self.shoot_sound.play()
            print(f"{shooter.x, shooter.y}")
            Rocket(shooter.x, shooter.y, shooter.rotation, shooter=shooter)
            self.cooldown = self.rate_of_fire
            shooter.recoil += 20
            self.ammo -= 1

class C4_placer(Weapon):
    def __init__(self, magazines=10):
        self.type = "c4_placer"
        self.damage = 0
        self.rate_of_fire = 3
        self.recoil = 0
        self.cooldown = 0
        self.shoot_sound = c4_beep_sound
        self.magazine_size = 1
        self.magazines = magazines
        self.ammo = self.magazine_size
        self.reload_time = 1
        self.placer = True
        self.reload_sound = rpg_reload_sound
        self.surf = c4_placer_img
    def shoot(self, shooter):
        if self.cooldown > 0:
            return
        if self.ammo <= 0:
            self.cooldown = 0.3
            if empty_ammo_sound:
                empty_ammo_sound.play()
            return
        bx = int(shooter.x//TILE_SIZE)
        by = int(shooter.y//TILE_SIZE)
        c4 = C4(bx, by)
        if c4.placed_succesfully:
            if not hasattr(shooter, "c4_placed") or not shooter.c4_placed:
                shooter.c4_placed = [c4]
            else:
                shooter.c4_placed.append(c4)
            self.shoot_sound.play()
            self.magazines -= 1
            self.cooldown = self.rate_of_fire
        

class C4_detonator(Weapon):
    def __init__(self):
        self.type = "c4_detonator"
        self.damage = 0
        self.rate_of_fire = 3
        self.recoil = 0
        self.cooldown = 0
        #self.shoot_sound = c4_detonator_shoot_sound
        self.magazine_size = 1
        self.magazines = 0
        self.ammo = self.magazine_size
        self.reload_time = 2
        self.reload_sound = rpg_reload_sound
        self.surf = c4_detonator_img
    def shoot(self, shooter):
        #self.shoot_sound.play()
        if not hasattr(shooter, "c4_placed") or not shooter.c4_placed:
            return
        for c4_placed in shooter.c4_placed:
            c4_placed.detonate()
        shooter.c4_placed.clear()

class Rocket:
    def __init__(self, x, y, angle, target=None, shooter=None):
        print(f"{cam[0], cam[1]}")
        self.speed = 600 # pix/second
        self.x = x
        self.y = y
        self.target = target
        self.dx, self.dy = circularize(angle, self.speed)
        self.angle = angle
        self.x += self.dx * dt
        self.y += self.dy * dt
        self.shooter = shooter
        self.shooter.criminality += 500
        self.surf = pygame.Surface((100, 20), pygame.SRCALPHA)
        pygame.draw.polygon(self.surf, (74, 74, 74), [(0, 0), (20, 5), (70, 5), (70, 15), (20, 15), (0, 20)])
        pygame.draw.polygon(self.surf, (255, 0, 0), [(70, 5), (100, 10), (70, 15)])
        self.surf = pygame.transform.scale(self.surf, (75, 15))
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        entities_set.add(self)
    def update(self):
        pygame.draw.circle(screen, (255, 0, 0), (self.x+cam[0], self.y+cam[1]), 10)
        Particle(self.x, self.y, colour=random.choice(((223, 230, 30), (219, 180, 24), (212, 56, 13))),
                 size=10, dx=random.randint(-1, 1), dy=random.randint(-1, 1), sizechange=1, opacity=200, opacitychange=-10)
        self.x += self.dx * dt
        self.y += self.dy * dt
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        if self.target:
            self.angle = get_degrees(self.target.x - self.x, self.target.y - self.y)
            self.dx, self.dy = circularize(self.angle, self.speed)
            self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        head_x = self.x + self.dx * 2 * dt
        head_y = self.y + self.dy * 2 * dt
        int_x = int(head_x // TILE_SIZE)
        int_y = int(head_y // TILE_SIZE)
        if not (0 <= int_x < WORLD_CELLS_X and 0 <= int_y < WORLD_CELLS_Y):
            entities_set.remove(self)
            return
        cell_block = get_block(int_x, int_y)
        pygame.draw.circle(screen, (255, 0, 0), (int_x*TILE_SIZE, int_y*TILE_SIZE), 5)

        if cell_block and cell_block.collideable:
            result = cell_block.rect.collidepoint(head_x, head_y)
            if result:
                self.shooter.criminality += 500
                Explosion(self.x, self.y, precise=True)
                entities_set.remove(self)
                return
            
        for e in get_entities(int_x, int_y)[:]:
            if e.check_collision_point(head_x, head_y):
                Explosion(self.x, self.y, precise=True)
                entities_set.remove(self)
                e.take_damage(1000)
                self.shooter.criminality += 1000
                if e.hp <= 0:
                    kill_effect()
                    self.shooter.criminality += 1000
                return
    def draw(self):
        screen.blit(self.rotated, (self.rect.x+cam[0], self.rect.y+cam[1]))


wanted = set()

# -------------------- Entities --------------------
class Entity:
    def __getstate__(self):
        state = self.__dict__.copy()
        # виключаємо несеріалізоване
        for k, v in state.items():
            if isinstance(v, (pygame.Surface, pygame.mixer.Sound)) or callable(v):
                state[k] = None
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        
        if isinstance(self, Vehicle):
            self.surf = create_new_veh_surf(type=self.type, colour=self.colour)
            self.rotated = pygame.transform.rotate(self.surf, -self.angle)
            self.rect = self.rotated.get_rect(center=(self.x, self.y))
            self.current_cells = self.get_overlapped_cells()
            for cx, cy in self.current_cells:
                add_entity(cx, cy, self)


    def __init__(self, x, y, colour=(255, 255, 255), name=None):
        self.id = id(self)
        self.x = x*TILE_SIZE+TILE_SIZE/2
        self.y = y*TILE_SIZE+TILE_SIZE/2
        self.colour = colour
        self.hp = 100
        self.max_hp = 100
        self.looking_towards = [0, 0]
        self.speed = 9
        self.start_speed = self.speed
        self.size = 15
        self.range = 30
        self.name = name
        self.chat = []
        self.goal = None
        self.map_obj = None
        self.goals = []
        self.cur_goal_index = 0
        self.goals_loop = False
        self.current_cells = []
        self.recoil = 0
        self._running = False
        self._crouching = False
        self.armour = 0
        self.follow_player = False
        self.aggresive_to = None
        self.aggresive_to_set = set()
        self.rotation = 0
        self.vehicle = None
        self.money = 0
        self.collideable = True
        self.punch = Punch()
        self.weapon = self.punch
        self.door_keys = set()
        self.wanted_lvl = 0
        self._criminality = 0
        self.following = None
        self.unwantable = False

        #self.fatigue = 0

        self.pistol = None
        self.shotgun = None
        self.submachine = None
        self.RPG = None
        self.c4_placer = None
        self.c4_detonator = None
        self.rifle = None


        entities_set.add(self)
        self.current_cells = self.get_overlapped_cells()
        for cx, cy in self.current_cells:
            add_entity(cx, cy, self)

    def drop_weapon(self):
        if self.weapon and self.weapon is not self.punch:
            self.weapon.become_pickup(int(self.x//TILE_SIZE), int(self.y//TILE_SIZE))
            self.weapon = None

    def on_get_hit_by(self, other):
        if isinstance(self, Cop) and isinstance(other, Cop):
            return # копи пробачають якщо інші копи случайно в них попадуть (разброс)
        self.aggresive_to = other
        if not other in self.aggresive_to_set:
            self.aggresive_to_set.add(other)
        self.following = other

    def set_wanted_lvl(self, lvl):
        if lvl < 1: # 0
            self.criminality = 0
        elif lvl < 2: # 1
            self.criminality = 2000
        elif lvl < 3: # 2
            self.criminality = 7000
        elif lvl < 4: # 3
            self.criminality = 10000
        elif lvl < 5: # 4
            self.criminality = 20000
        else: # 5:
            self.criminality = 40000

    def update_wanted_lvl(self):
        prev = self.wanted_lvl
        if self._criminality > 40000:
            self.wanted_lvl = 5
        elif self._criminality > 20000:
            self.wanted_lvl = 4
        elif self._criminality > 10000:
            self.wanted_lvl = 3
        elif self._criminality > 5000:
            self.wanted_lvl = 2
        elif self._criminality > 1000:
            self.wanted_lvl = 1
        else:
            self.wanted_lvl = 0
        if self.wanted_lvl > 0:
            if self not in wanted:
                wanted.add(self)
        if self.wanted_lvl != prev:
            if self is Player:
                update_star_surf()
        if self.wanted_lvl == 0 and prev > 0: # we lost cops
            if self in wanted:
                wanted.remove(self)
            for cop in cops:
                if cop.aggresive_to is self:
                    cop.stop_following(self)

    @property
    def criminality(self):
        return self._criminality

    @criminality.setter
    def criminality(self, value):
        if self.unwantable:
            return # cops/unwantables cant be wanted
        self._criminality = value
        self.update_wanted_lvl()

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

    def enter(self, vehicle):
        vehicle.enter(self)
    
    def enter_nearest_vehicle(self):
        intx, inty = tile(self.x, self.y)
        for x in range(intx-3, intx+4):
            for y in range(inty-3, inty+4):
                for entity in get_entities(x, y):
                    if isinstance(entity, Vehicle):
                        self.enter(entity)
                        return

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
            if self.goals_loop:
                self.cur_goal_index += 1
                if self.cur_goal_index >= len(self.goals):
                    self.goal = self.goals[0]
                    self.cur_goal_index = 0
                else:
                    try:
                        self.goal = self.goals[self.cur_goal_index]
                    except IndexError:
                        self.cur_goal_index = 0
            else:
                if len(self.goals) > 1:
                    self.goals = self.goals[1:]
                    self.goal = self.goals[0]
                else:
                    self.goals = []
                    self.goal = None
        else:
            self.goal = None
    
    def goto(self, x, y=0):
        self.goals = []
        if isinstance(x, Entity):
            x, y = int(x.x//TILE_SIZE), int(x.y//TILE_SIZE)
        self.goals = pathfind(self, x, y)
        self.goal = self.goals[0] # important
        self.cur_goal_index = 0


    def ai_move(self):
        follow_distance = 250  # when following is not needed

        if self.following and self.following.hp <= 0:
            self.following = None
        if self.aggresive_to and self.aggresive_to.hp <= 0:
            if self.aggresive_to in self.aggresive_to_set:
                self.aggresive_to_set.remove(self.aggresive_to)
            self.aggresive_to = None

        if self.aggresive_to and isinstance(self.weapon, Punch):
            follow_distance = 20

        # ----------------- Set goal if missing -----------------
        if not self.goal and self.goals:
            if self.cur_goal_index > len(self.goals):
                self.cur_goal_index = 0
            self.goal = self.goals[self.cur_goal_index]

        if not self.goals and self.following:
            self.goto(self.following)

        # ----------------- Following -----------------
        if self.following:
            dist_to_target = math.hypot(self.following.x - self.x, self.following.y - self.y)

            if dist_to_target < follow_distance:
                self.goal = None  # too close — stop moving
            else:
                # set goal if missing
                if not self.goal or not self.goals: # якщо цілі з патхфінда застаріли
                    target_tile_x = int(self.following.x // TILE_SIZE)
                    target_tile_y = int(self.following.y // TILE_SIZE)
                    self.goals = [(target_tile_x, target_tile_y)]
                    self.goal = (target_tile_x, target_tile_y)
                    #path = pathfind(self, target_tile_x, target_tile_y)
                    #if path:
                    #    self.goals = path
                    #    self.cur_goal_index = 0
                    #    self.goal = self.goals[0]

            self.looking_towards = (self.following.x, self.following.y)

        # ----------------- Move towards goal -----------------
        if self.goal:
            goal_x, goal_y = self.goal
            goal_px = goal_x * TILE_SIZE + TILE_SIZE / 2
            goal_py = goal_y * TILE_SIZE + TILE_SIZE / 2

            # update looking direction
            if not self.following:
                self.looking_towards = (goal_px, goal_py)

            dx = goal_px - self.x
            dy = goal_py - self.y
            dist = math.hypot(dx, dy)

            dist_to_complete_goal = 30
            if self.vehicle:
                dist_to_complete_goal = 60

            if dist > dist_to_complete_goal:
                dx /= dist
                dy /= dist
                move_x = dx * self.speed
                move_y = dy * self.speed

                if not self.try_move(move_x, move_y):
                    if not self.try_move(move_x, 0):
                        self.try_move(0, move_y)
            else:
                self.complete_goal()

    def ai_shoot(self):
        dx = self.aggresive_to.x - self.x
        dy = self.aggresive_to.y - self.y
        if abs(dx) > 22 * TILE_SIZE or abs(dy) > 12 * TILE_SIZE:
            return
        if isinstance(self.weapon, Punch):
            if abs(dx) > 2 * TILE_SIZE or abs(dy) > 2 * TILE_SIZE:
                return
        raycast1 = raycast((self.x, self.y), self.rotation, self)
        if raycast1 and raycast1[0] is self.aggresive_to:
            self.shoot()

    def ai_update(self):
        self.ai_move()
        if self.aggresive_to:
            if random.random() < 0.125: # every 8 frames so that they dont anialite the player + a lil for performance
                self.ai_shoot()


    def take_damage(self, amount):
        if self.hp <= 0:
            return
        if self is Player:
            amount *= 0.25
        remaining_armour = self.armour - amount
        if remaining_armour > 0:
            self.armour = remaining_armour
        else:
            self.armour = 0
            # some magic going down there but its logical once you understand it
            self.hp += remaining_armour
        if self.hp <= 0:
            self.remove()

    def update(self):
        if self.ai_update:
            self.ai_update()
        #if self.fatigue > 0:
        #    self.fatigue -= 1
        block = get_block(int(self.x//TILE_SIZE), int(self.y//TILE_SIZE))
        if block and block.collideable:  
            if self.check_collision_rect(block.rect):
                unstuck(self)
        if block and hasattr(block, "on_standing"):
            block.on_standing(self)
        #global debug_text
        #debug_text += f"{block.__dict__ if block else None}"
        if hasattr(block, "on_standing"):
            block.on_standing(self)
        if self.recoil > 20:
            self.recoil = 20
        if self.recoil > 0:
            self.recoil -= 0.2
        if self.recoil < 0:
            self.recoil = 0
        if self.hp <= 0:
            self.remove()
            if self is Player and Player.mission:
                Player.mission.fail()
        if self.goal:
            dx = self.goal[0] - self.x
            dy = self.goal[1] - self.y
            dist = math.hypot(dx, dy)
        for block_coords in self.current_cells:
            bx, by = block_coords
            map_block = get_block(bx, by)
            if map_block and map_block.collideable and circle_rect_collision(self.x, self.y, self.size, map_block.rect):
                center_x, center_y = map_block.rect.center
                dx = self.x - center_x
                dy = self.y - center_y
                self.x += dx * 0.01
                self.y += dy * 0.01
        a = get_block(int(self.x // TILE_SIZE), int(self.y // TILE_SIZE), return_dict=True)
        if isinstance(a, Pickup):
            a.on_pickup(self)
        elif isinstance(a, dict):
            a = a.get("pickup")
            if a:
                a.on_pickup(self)
        if hasattr(self, "weapon") and self.weapon and self.weapon.cooldown > 0:
            self.weapon.cooldown = max(0, self.weapon.cooldown - dt)
    def set_aggresive(self, target):
        self.goto(target)
        self.following = target
        self.aggresive_to = target

    def be_pissed(self):
        self.say(random.choice(["Ану иди-ка сюда!", "Чё делаешь!", "Щас ты получишь!", "Пизда те, мудак",]))


    def say(self, text):
        if not text:
            return
        if self is not Player:
            sound = text_to_mp3.get(text)
            if sound:
                sound.play()
            else:
                random.choice(talking_sounds_random).play()
        if self is Player and text:
            text = str(text)
            if text[0] == "/":
                match text:
                    case "/hesoyam":
                        Player.hp = 100
                        Player.armour = 100
                        Player.money += 250000
                        return
                    case "/iliketorun":
                        Player.start_speed *= 10
                        Player.speed *= 10
                        return
                    case "/test":
                        mission_complete_sound.play()
                        overlay_colour((227, 237, 28, 100))
                        return
                    case "/mp": #get MousePosition
                        bx = int((mx - cam[0]) // TILE_SIZE)
                        by = int((my - cam[1]) // TILE_SIZE)
                        return
                    case "/gb":
                        alert(get_block(px, py, return_dict=True))
                        return
                    case "/dfp": # driver follow Player
                        driver.follow(Player)
                        return
                    case _:
                        try:
                            exec(text[1:])
                        except Exception as e:
                            alert(e, silent=True)
                            error_sound.play()
                        return
            else:
                self.chat.append((text, 5.0))
                if (abs(self.x - Player.x) < 1200 and
                abs(self.y - Player.y) < 1000):
                    chat_messages.append((self.name, text))
        else:
            self.chat.append((text, 5.0))
            if (abs(self.x - Player.x) < 1200 and
            abs(self.y - Player.y) < 1000):
                chat_messages.append((self.name, text))

    def save(self):
        save_dict = {}
        for k, v in self.__dict__.items():
            if isinstance(v, pygame) or isinstance(v, callable):
                continue
            if isinstance(v, Weapon) or isinstance(v, Entity):
                save_dict[k] = f"SPECIAL:{v.__class__.__name__}.id={v.id}"

    def get_hit_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)
    def check_collision_point(self, px, py):
        if not self.collideable:
            return False
        dx = self.x - px
        dy = self.y - py
        return dx*dx + dy*dy <= self.size * self.size
    def check_collision_circle(self, cx, cy, radius):
        if not self.collideable:
            return False
        dx = self.x - cx
        dy = self.y - cy
        return dx*dx + dy*dy <= (self.size + radius) * (self.size + radius)
    def check_collision_rect(self, rect):
        if not self.collideable:
            return False
        return circle_rect_collision(self.x, self.y, self.size, rect)

    def remove(self, calling_from_self=False):
        self.drop_weapon()
        if calling_from_self:
            return
        if self.map_obj:
            self.map_obj.remove()
        if Player.objective and Player.objective.type == "kill" and isinstance(Player.objective.obj, set) and self in Player.objective.obj:
            Player.objective.obj.remove(self)
        for cx, cy in self.current_cells:
            remove_entity(cx, cy, self)
        if self in entities_set:
            entities_set.remove(self)

    def shoot(self):
        if self.weapon:
            if isinstance(self.weapon, Punch):
                self.criminality += 50
            else:
                self.criminality += 30
            self.weapon.shoot(self)
    def set_pos(self, x, y):
        self.x = x * TILE_SIZE + TILE_SIZE*0.5
        self.y = y * TILE_SIZE + TILE_SIZE*0.5


    def try_move(self, mx, my, push=True):
        standing_on = get_block(int(self.x//TILE_SIZE), int(self.y//TILE_SIZE))
        if standing_on and hasattr(standing_on, "on_standing"):
            standing_on.on_standing(self)

        mx *= self.speed
        my *= self.speed

        if self.vehicle:
            self.vehicle.drive(mx, -my, calling_from_try_move=True)
            return True

        # normalize diagonal
        if mx != 0 and my != 0:
            mx *= 0.7071
            my *= 0.7071

        # proposed new positions
        new_x = self.x + mx * dt
        new_y = self.y + my * dt

        # --- move on X first ---
        move_x = True
        min_cx = int((new_x - self.size) // TILE_SIZE)
        max_cx = int((new_x + self.size) // TILE_SIZE)
        min_cy = int((self.y - self.size) // TILE_SIZE)
        max_cy = int((self.y + self.size) // TILE_SIZE)

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if not (0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y):
                    move_x = False
                    break
                block = get_block(cx, cy)
                if block and block.collideable:
                    if circle_rect_collision(new_x, self.y, self.size, block.rect):
                        move_x = False
                        if isinstance(block, Door):
                            if not block.open:
                                block.interact(self)
                        break
            if not move_x:
                break

        # --- move on Y ---
        move_y = True
        min_cx = int((self.x - self.size) // TILE_SIZE)
        max_cx = int((self.x + self.size) // TILE_SIZE)
        min_cy = int((new_y - self.size) // TILE_SIZE)
        max_cy = int((new_y + self.size) // TILE_SIZE)

        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                if not (0 <= cx < WORLD_CELLS_X and 0 <= cy < WORLD_CELLS_Y):
                    move_y = False
                    break
                block = get_block(cx, cy)
                if block and block.collideable:
                    if circle_rect_collision(self.x, new_y, self.size, block.rect):
                        if isinstance(block, Door):
                            if not block.open:
                                block.interact(self)
                        move_y = False
                        break
            if not move_y:
                break

        # --- check entity collisions ---
        # X axis
        if move_x:
            min_cx = int((new_x - self.size) // TILE_SIZE)
            max_cx = int((new_x + self.size) // TILE_SIZE)
            min_cy = int((self.y - self.size) // TILE_SIZE)
            max_cy = int((self.y + self.size) // TILE_SIZE)
            for cx in range(min_cx, max_cx + 1):
                for cy in range(min_cy, max_cy + 1):
                    for entity in get_entities(cx, cy):
                        if entity is self:
                            continue
                        if entity.check_collision_circle(new_x, self.y, self.size):
                            move_x = False
                            if push:
                                if not isinstance(entity, Vehicle):
                                    to_push.append((entity, mx*0.125, my*0.125))
                            # штовхання
                            break
                    if not move_x:
                        break
                if not move_x:
                    break

        # Y axis
        if move_y:
            min_cx = int((self.x - self.size) // TILE_SIZE)
            max_cx = int((self.x + self.size) // TILE_SIZE)
            min_cy = int((new_y - self.size) // TILE_SIZE)
            max_cy = int((new_y + self.size) // TILE_SIZE)
            for cx in range(min_cx, max_cx + 1):
                for cy in range(min_cy, max_cy + 1):
                    for entity in get_entities(cx, cy):
                        if entity == self:
                            continue
                        if entity.check_collision_circle(self.x, new_y, self.size):
                            if push:
                                if not isinstance(entity, Vehicle):
                                    to_push.append((entity, mx*0.125, my*0.125))
                            move_y = False
                            break
                    if not move_y:
                        break
                if not move_y:
                    break

        # --- apply movement ---
        old_cells = self.current_cells[:]
        if move_x:
            self.x = new_x
        if move_y:
            self.y = new_y

        new_cells = self.get_overlapped_cells()
        for cx, cy in old_cells:
            if (cx, cy) not in new_cells:
                remove_entity(cx, cy, self)
        for cx, cy in new_cells:
            if (cx, cy) not in old_cells:
                add_entity(cx, cy, self)
        self.current_cells = new_cells

        # --- recoil logic ---
        if self.crouching:
            self.recoil += 0.1
        elif self.running:
            self.recoil += 0.3
        else:
            self.recoil += 0.2

        return move_x or move_y
        
    def draw(self, forced=False):
        if self.vehicle is not None and not forced:
            return
        if self.looking_towards:
            degrees = get_degrees(self.looking_towards[0] - self.x, self.looking_towards[1] - self.y)
            lx, ly = circularize(degrees, self.range)
            pygame.draw.line(opacity_50, (0, 255, 0),
                                (self.x + cam[0], self.y + cam[1]),
                                (self.x + cam[0] + lx, self.y + cam[1] + ly), 5)
        self.rotation = degrees
        if not isinstance(self, Vehicle) and not self.vehicle: # so if in vehicle dont draw the circle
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
        
        if not SETTINGS["show_hp_and_armour"] or self is Player:
            return

        pygame.draw.rect(screen, (0,0,0), (self.x+cam[0]-25, self.y+cam[1]-20, 44, 7))
        pygame.draw.rect(screen, (255,0,0), (self.x+cam[0]-25+2, self.y+cam[1]-20+2, self.hp/2.5, 7-4))

        if self.armour:
            pygame.draw.rect(screen, (0,0,0), (self.x+cam[0]-25, self.y+cam[1]-27, 44, 7))
            pygame.draw.rect(screen, (255,255,255), (self.x+cam[0]-25+2, self.y+cam[1]-27+2, self.armour/2.5, 7-4))

        if self.goals:
            pygame.draw.lines(screen, (0,255,0), False, [camerize(self.x, self.y)] + [camerize(*world(pos[0], pos[1])) for pos in self.goals], 2)
            # ^^^ never felt better as a programmer

            for pos in [camerize(*world(pos[0], pos[1])) for pos in self.goals]:
                pygame.draw.circle(screen, (0,255,0), pos, 5) 
            
        if self.goal:
            pygame.draw.line(screen, (255,0,0), camerize(self.x, self.y), camerize(*world(*self.goal)), 3)
            pygame.draw.circle(screen, (255,0,0), camerize(*world(*self.goal)), 7)

            

    def follow(self, entity):
        self.following = entity

    def __getitem__(self, index):
        if index == 0:
            return self.x
        elif index == 1:
            return self.y
        else:
            raise IndexError

    def has_key_for(self, door):
        return door in self.door_keys

def tile(x: int | float | Entity, y: int | float | None = None) -> tuple[int, int]:
    if isinstance(x, Entity):
        x, y = int(x.x//50), int(x.y//50)
    return (int(x // TILE_SIZE), int(y // TILE_SIZE))

def get_x_flipped(points):
    flipped = []
    for point in points:
        x, y = point
        x = 100-x
        flipped.append((x, y))
    return flipped

polygons = [(50, 0), (38, 5), (19, 4), (11, 12), (0, 75), (0, 174), (15, 199), (50, 200)]
polygons.extend(get_x_flipped(polygons))

def unstuck(entity):
    return
    for x in range(0, 20, 2):
        for y in range(0, 20, 2):
            if entity.try_move(x, y):
                return

def screenshot():
    save_image_from_surf(screen)
    alert_sound.play()


glas_colour = (81, 166, 232)

def create_new_veh_surf(type="", colour=(0, 0, 0)):
    surf = pygame.Surface((100, 200), pygame.SRCALPHA)
    if type == "Honda Civic":
        type = None

    if type == None:
        pygame.draw.polygon(surf, colour, polygons)
        pygame.draw.polygon(surf, colour, [(83, 5), (50, 0), (18, 5)])
        
        pygame.draw.polygon(surf, glas_colour, [(50, 70), (10, 70), (20, 53), (50, 48), (100-20, 53), (100-10, 70)])
        pygame.draw.polygon(surf, glas_colour, [(15, 160), (10, 150), (90, 150), (85, 160)])
        return surf
    if type == "police":
        pygame.draw.polygon(surf, (0, 0, 0), polygons)
        pygame.draw.polygon(surf, (0, 0, 0), [(83, 5), (50, 0), (18, 5)])
        pygame.draw.rect(surf, (220, 220, 220), (2, 65, 100-4, 90))
        pygame.draw.rect(surf, (0, 0, 255), (60, 90+10, 35, 10))
        pygame.draw.rect(surf, (255, 255, 255), (5+35, 90+10, 20, 10))
        pygame.draw.rect(surf, (255, 0, 0), (5, 90+10, 35, 10))
        pygame.draw.polygon(surf, glas_colour, [(50, 70), (10, 70), (20, 53), (50, 48), (100-20, 53), (100-10, 70)])
        pygame.draw.polygon(surf, glas_colour, [(15, 160), (10, 150), (90, 150), (85, 160)])
        shadow = BIG_FONT.render("POLICE", True, (0, 0, 0))
        shadow_rect = shadow.get_rect(center=(50, 125))
        surf.blit(shadow, shadow_rect)
        return surf



# -------------------- Vehicle --------------------
DRIVE_SENSETIVITY = 0.2
class Vehicle(Entity):
    def __init__(self, grid_x, grid_y, angle=90, colour=None, type=None, speed=0.5, max_velocity=8, friction=0.98):
        world_x = grid_x
        world_y = grid_y
        super().__init__(world_x, world_y, colour)
        self.hp = 1000
        self.max_hp = 1000
        vehicles.add(self)
        self.angle = angle
        self.acceleration = 0
        self.speed = speed
        self.velocity = 0
        self.start_speed_modifier = 0
        self.max_velocity = max_velocity
        self.friction = friction
        self.colour = colour if colour else (random.randint(10, 200), random.randint(10, 200), random.randint(10, 200))
        self.size = 50
        self.driver = None
        self.type = type if type else "Honda Civic"
        self.surf = create_new_veh_surf(self.type, self.colour)
        if type == "police":
            self.siren_on = False
            self.until_migalka_switch = 25
            self.migalka_is_blue = True
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        self.current_cells = self.get_overlapped_cells()
        for cx, cy in self.current_cells:
            add_entity(cx, cy, self)

    def drive_to(self, x, y=0):
        if isinstance(x, Entity):
            x, y = tile(x)
        self.goal = (x, y)
        self.goals = vehicle_pathfind(self, x, y)

    def enter(self, entity, kick_out_if_driver=False):
        if self.driver is entity:
            return
        if self.driver is None:
            car_door_open_sound.play()
            self.driver = entity
            entity.vehicle = self
            entity.x = self.x
            entity.y = self.y
            return
        if kick_out_if_driver: # kicking out
            entity.criminality += 1001
            self.driver.be_pissed()
            self.driver.set_aggresive(entity)
            self.exit()
            self.enter(entity)
    def honk(self):
        if self.type == "police":
            if self.siren_on:
                siren_ch.stop()
            else:
                if not siren_ch.get_busy():
                    siren_ch.play(siren_sound, loops=-1)
            self.siren_on = not self.siren_on
            return
        honk_sound.play()


    def exit(self):
        if self.driver:
            car_door_close_sound.play()
            self.driver.x -= 50
            self.driver.y -= 50
            self.driver.vehicle = None
            self.driver = None

    def drive(self, dx, dy, calling_from_try_move=True):
        if self.driver is not Player and calling_from_try_move:
            turn_speed = 81*3
            drive_speed = 81
            # interpret dx, dy properly

            target_angle = -int(get_degrees(dx, dy)) # cause we dont want it too precise
            cur_angle = self.angle-90

            target_angle = target_angle % 360
            cur_angle = cur_angle % 360

            diff_between_angles = int(target_angle - cur_angle)

            if diff_between_angles < 0:
                diff_between_angles += 360


            text = f"{diff_between_angles=}, {target_angle=}, {cur_angle=}"
            


            """if diff_between_angles % 90 == 0: # при прямих кутах
                print('+')
                if not diff_between_angles == 0 or not diff_between_angles == 180: # виключаючи приямий ход прямо та назад
                    ...
                    #self.driver.complete_goal()
                    self.angle -= diff_between_angles*0.1"""
            if 265 < diff_between_angles < 275: # sharp right
                self.angle += 1
            if 85 < diff_between_angles < 95:
                self.angle -= 1
            #to_move = circularize(self.angle+90, 10) # not +180 cause its already offseted by 90
            #pygame.draw.line(screen, (255, 255, 255), (self.x+cam[0], self.y+cam[1]), (self.x+cam[0]+to_move[0], self.y+cam[1]+to_move[1]), 5)
            #pygame.display.flip()
            #pygame.time.wait(100)


            if diff_between_angles >= 270:
                text += "turn left, straight"
                dy = drive_speed
                dx = -turn_speed
            elif diff_between_angles > 180:
                text += "turn left, backwadrs"
                dy = -drive_speed
                dx = -turn_speed
            elif diff_between_angles >= 90:
                text += "turn left, backwadrs"
                dy = -drive_speed
                dx = turn_speed
            elif diff_between_angles >= 0:
                text += "turn right, straight"
                dy = drive_speed
                dx = turn_speed

            #alert(text)

            self.acceleration += -dy * DRIVE_SENSETIVITY * dt
            self.angle -= dx * DRIVE_SENSETIVITY * dt * min(abs(self.velocity), 3) * (1 if self.velocity >= 0 else -1)

            pos_target_angle = circularize(target_angle, 70)

            pos_current_angle = circularize(cur_angle, 70)

            #pygame.draw.line(screen, (0,0,255), camerize(self.x, self.y), camerize(self.x+pos_target_angle[0], self.y+pos_target_angle[1]), 5)

            #pygame.draw.line(screen, (0,255,255), camerize(self.x, self.y), camerize(self.x+pos_current_angle[0], self.y+pos_current_angle[1]), 5)

            #pygame.display.flip()
            #pygame.time.wait(100)




    def try_move(self, dx, dy, push=True):
        standing_on = get_block(int(self.x//TILE_SIZE), int(self.y//TILE_SIZE))
        if standing_on and hasattr(standing_on, "on_standing"):
            standing_on.on_standing(self)
        new_x = self.x + dx * self.speed
        new_y = self.y + dy * self.speed
        int_x = int(new_x // TILE_SIZE)
        int_y = int(new_y // TILE_SIZE)
        for x in range(-2, 2):
            for y in range(-2, 2):
                block = get_block(int_x+x, int_y+y)
                if block and block.collideable and circle_rect_collision(self.x, self.y, self.size, block.rect):
                    return False
        old_cells = self.current_cells[:]
        self.x = new_x
        self.y = new_y
        new_cells = self.get_overlapped_cells()

        for cx, cy in old_cells:
            if (cx, cy) not in new_cells:
                remove_entity(cx, cy, self)
        for cx, cy in new_cells:
            if (cx, cy) not in old_cells:
                add_entity(cx, cy, self)
        self.current_cells = new_cells

        for entity in get_entities(int(new_x // TILE_SIZE), int(new_y // TILE_SIZE)):
            if entity in (self, self.driver):
                continue
            if entity.check_collision_circle(new_x, new_y, self.size):
                entity.take_damage(abs(self.velocity)) # бо якшо без абсолют при задьому ході буде прибавлятися хп
                dx, dy = (entity.x-self.x)*0.2, (entity.y-self.y)*0.2
                entity.try_move(dx, dy)
                self.try_move(-dx*0.5, -dy*0.5)
                self.velocity = 0
                self.acceleration = 0
                return False

        self.x = new_x
        self.y = new_y
        if self.driver:
            self.driver.x = self.x
            self.driver.y = self.y
        return True

    def update(self):
        if self.driver is Player:
            if self.velocity == 0:
                if driving_ch.get_busy():
                    driving_ch.stop()
                    engine_ch.play(car_engine_sound)
                    return
                if not driving_ch.get_busy():
                    if not engine_ch.get_busy():
                        engine_ch.play(car_engine_sound)

            else:
                if not driving_ch.get_busy():
                    driving_ch.play(car_driving_sound)
                if engine_ch.get_busy():
                    engine_ch.stop()

        
        if self.type == "police":
            if self.siren_on:
                self.until_migalka_switch -= 1
                if self.until_migalka_switch <= 0:
                    self.until_migalka_switch = 25
                    self.migalka_is_blue = not self.migalka_is_blue

        self.velocity += self.acceleration
        self.velocity = max(-self.max_velocity, min(self.velocity, self.max_velocity))
        self.velocity *= self.friction
        if abs(self.velocity) < 0.05:
            self.velocity = 0
        if self.velocity != 0:
            move_dx, move_dy = circularize(self.angle + 90, self.velocity)
            self.try_move(move_dx, move_dy)
        self.rotated = pygame.transform.rotate(self.surf, -self.angle)
        self.rect = self.rotated.get_rect(center=(self.x, self.y))
        if self.hp < 200:
            if random.randint(0, 5) == 1:
                Particle(self.x+random.randint(-5, 5), self.y+random.randint(-5, 5), (30, 30, 30), random.randint(10, 40), opacity=200)
        if self.hp <= 0:
            self.remove()
            Explosion(self.x, self.y, precise=True)
        self.acceleration = 0
        for block_coords in self.current_cells:
            bx, by = block_coords
            map_block = get_block(bx, by)
            if map_block and map_block.collideable and circle_rect_collision(self.x, self.y, self.size, map_block.rect):
                center_x, center_y = map_block.rect.center
                dx = self.x - center_x
                dy = self.y - center_y
                self.x += dx * 0.01
                self.y += dy * 0.01
    def remove(self):
        Explosion(self.x, self.y, precise=True)
        self.exit()
        if self.type == "police":
            siren_ch.stop()
        for cx, cy in self.current_cells:
            remove_entity(cx, cy, self)
        if self in vehicles:
            vehicles.remove(self)
        if self in entities_set:
            entities_set.remove(self)
        try:
            del self
        except Exception:
            pass
    def draw(self):
        screen_x = self.x + cam[0]
        screen_y = self.y + cam[1]
        # шоб ми поворачували з якорем ззаду машини а не посередині
        self.rect = self.rotated.get_rect(center=(screen_x, screen_y))
        screen.blit(self.rotated, self.rect)
        if self.type == "police" and self.siren_on:
            ang = self.angle if self.migalka_is_blue else self.angle+180
            dx, dy = circularize(ang, 20)
            global additional_surf, additional_surf2
            if self.migalka_is_blue:
                surfaces_to_blit.append((blue_migalka_surf, (self.x+cam[0]+dx-300, self.y+cam[1]+dy-300)))
            else:
                surfaces_to_blit.append((red_migalka_surf, (self.x+cam[0]+dx-300, self.y+cam[1]+dy-300)))
        if self.driver:
            self.driver.draw(forced=True)

        #if self.driver and self.driver.goal:
        #    pygame.draw.line(screen, (255, 0, 0), camerize(self.x, self.y), camerize(*world(self.driver.goal[0], self.driver.goal[1])), 10)

def world(x, y):
    return x * TILE_SIZE + TILE_SIZE/2, y*TILE_SIZE + TILE_SIZE/2 # щоб красиво по центру тайла

def camerize(x, y):
    return x+cam[0], y+cam[1]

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
        block = get_block(int(self.rect.x//TILE_SIZE), int(self.rect.y//TILE_SIZE))
        if block and block.collideable: # сool type stuff
            dx = block.rect.x-self.rect.x
            dy = block.rect.y-self.rect.y
            self.rect.x -= dx
            self.rect.y -= dy
    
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
        block = get_block(int(self.rect.x//TILE_SIZE), int(self.rect.y//TILE_SIZE))
        if block and block.collideable:
            dx = block.rect.x+25-self.rect.x
            dy = block.rect.y+25-self.rect.y
            absdx = abs(dx)
            absdy = abs(dy)

            if absdx > absdy: # side collision
                self.dx = -self.dx
            else:
                # otherwise height
                self.dy = -self.dy

        try:
            if self.rect.x + cam[0] < -300 or self.rect.x + cam[0] > 2200:
                return
            if self.rect.y + cam[1] < -300 or self.rect.y + cam[1] > 1500:
                return
            pygame.draw.rect(particles_surf, (*self.colour, int(self.opacity)), (self.rect.x + cam[0], self.rect.y + cam[1], self.rect.width, self.rect.height))
        except ValueError:
            if self in particles:
                particles.remove(self)


def Explosion(x, y, destructive=True, force_destructive=False, damaging=True, precise=False):
    explosion_sound.play()
    if precise:
        grid_x = int(x // TILE_SIZE)
        grid_y = int(y // TILE_SIZE)
    else:
        grid_x, grid_y = x, y
    if destructive:
        for neib in ((0, 0), (0, 1), (1, 0), (-1, 0), (0, -1)):
            nx = grid_x + neib[0]
            ny = grid_y + neib[1]
            if 0 <= nx < WORLD_CELLS_X and 0 <= ny < WORLD_CELLS_Y:
                block = get_block(nx, ny)
                if hasattr(block, "on_explosion"):
                    block.on_explosion()
    if damaging:
        for dx in range(-1, 2):      # -1, 0, +1
            for dy in range(-1, 2):  # -1, 0, +1
                nx = grid_x + dx
                ny = grid_y + dy
                
                if not (0 <= nx < WORLD_CELLS_X and 0 <= ny < WORLD_CELLS_Y):
                    continue
                    
                for entity in get_entities(nx, ny):
                    if entity is None or not hasattr(entity, 'hp'):
                        continue
                    else:
                        entity.take_damage(100)
    if not precise:
        x, y = grid_x * TILE_SIZE, grid_y * TILE_SIZE
    for i in [0, 1]: # шоб бипо побільше партіклів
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
            for e in get_entities(gx, gy)[:]:
                if e is shooter:
                    continue
                t = _line_circle_intersection(x0, y0, dx, dy, e.x, e.y, e.size)
                if t is not None and dist - 1e-6 <= t <= next_step + 1e-6 and t <= max_dist:
                    # e.recoil += 0.7 # типу подавлення: коли у тебе стріляють мінус точність, але я хз мб лишнє
                    return e, t
            cell_block = get_block(gx, gy)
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


def heuristic(a, b):
    # Манхеттенська відстань
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

class PathfindError(Exception):
    pass

def pathfind(entity, target_x, target_y):
    """
    entity: об'єкт з координатами entity.x, entity.y
    target_x, target_y: координати цілі в тайлах
    повертає список кортежів (x, y) як шлях до цілі, або порожній список, якщо шляху немає
    """
    start = (int(entity.x // TILE_SIZE), int(entity.y // TILE_SIZE))
    goal = (target_x, target_y)

    # Перевірка на заблоковану ціль
    if not isinstance(goal, tuple) or not isinstance(target_x, int) or not isinstance(target_y, int):
        return
    block = get_block(*goal)
    if block and getattr(block, "collideable", True):
        if not isinstance(block, Door):
            raise PathfindError(f"No path found for {entity} to go to {target_x, target_y}: (target x, y returned collideable block) ")  # ціль недоступна


    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path

        x, y = current
        for dx, dy in ((0,1),(1,0),(0,-1),(-1,0)):
            neighbor = (x + dx, y + dy)
            nx, ny = neighbor

            block = get_block(nx, ny)
            if block and getattr(block, "collideable", True):
                if not isinstance(block, Door):
                    continue  # тайл блокує рух

            tentative_g = g_score[current] + 1
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                g_score[neighbor] = tentative_g
                f = tentative_g + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f, neighbor))
                came_from[neighbor] = current

    #raise PathfindError(f"No path found for {entity} to go to {target_x, target_y}")  # якщо шлях не знайдено
    return [(int(entity.x//50), int(entity.y//50))]


def pathfind(entity, target_x, target_y):
    """
    entity: об'єкт з координатами entity.x, entity.y
    target_x, target_y: координати цілі в тайлах
    повертає список кортежів (x, y) як шлях до цілі, або порожній список, якщо шляху немає
    """
    start = (int(entity.x // TILE_SIZE), int(entity.y // TILE_SIZE))
    goal = (target_x, target_y)

    # Перевірка на заблоковану ціль
    if not isinstance(goal, tuple) or not isinstance(target_x, int) or not isinstance(target_y, int):
        return
    block = get_block(*goal)
    if block and getattr(block, "collideable", True):
        if not isinstance(block, Door):
            raise PathfindError(f"No path found for {entity} to go to {target_x, target_y}: (target x, y is collideable block) ")  # ціль недоступна


    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path

        x, y = current
        for dx, dy in ((0,1),(1,0),(0,-1),(-1,0)):
            neighbor = (x + dx, y + dy)
            nx, ny = neighbor

            block = get_block(nx, ny)
            if block and getattr(block, "collideable", True):
                continue

            tentative_g = g_score[current] + 1
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                g_score[neighbor] = tentative_g
                f = tentative_g + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f, neighbor))
                came_from[neighbor] = current

    #raise PathfindError(f"No path found for {entity} to go to {target_x, target_y}")  # якщо шлях не знайдено
    return [(int(entity.x//50), int(entity.y//50))]


def vehicle_pathfind(entity, target_x, target_y):
    print(1)
    """
    патхфінд тільки по роудах
    зрізає кути 90 градусів
    """
    start = (int(entity.x // TILE_SIZE), int(entity.y // TILE_SIZE))
    goal = (target_x, target_y)

    # Перевірка на заблоковану ціль
    if not isinstance(goal, tuple) or not isinstance(target_x, int) or not isinstance(target_y, int):
        return
    block = get_block(*goal)
    if block and getattr(block, "collideable", True):
        raise PathfindError(f"No path found for {entity} to go to {target_x, target_y}: (target x, y is collideable block) ")  # ціль недоступна
    if block and getattr(block, "type", "123") in ("road", "light_road"):
        raise PathfindError(f"No vehicle path found for {entity} to go to {target_x, target_y}: (target x, y is NOT road) ")  # ціль недоступна

    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            simplified_path = path[::3] # кожну третю щоб машинка не єбала собі мозок попасти по кожній цілі
            if simplified_path[-1] != goal:
                simplified_path.append(goal)
            a = world(*simplified_path[0])
            cur_x_direction = a[0] - entity.x
            cur_y_direction = a[1] - entity.y
            prev = cur_x_direction, cur_y_direction
            i = 0
            while i <= len(simplified_path):
                x, y = simplified_path[i]
                cur_x_direction = x - cur_x_direction
                cur_y_direction = y - cur_y_direction
                if prev[0] != cur_x_direction or prev[1] != cur_y_direction: # 90 degree turn
                    simplified_path.pop(i)
                else:
                    i += 1
            
            return simplified_path 

        x, y = current
        for dx, dy in ((0,1),(1,0),(0,-1),(-1,0)):
            neighbor = (x + dx, y + dy)
            nx, ny = neighbor

            block = get_block(nx, ny)
            if block and not (getattr(block, "type", "123") in ("road, light_road")):
                continue

            tentative_g = g_score[current] + 1
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                g_score[neighbor] = tentative_g
                f = tentative_g + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f, neighbor))
                came_from[neighbor] = current

    #raise PathfindError(f"No path found for {entity} to go to {target_x, target_y}")  # якщо шлях не знайдено
    return [(int(entity.x//50), int(entity.y//50))]

Paused = False

last_game_frame = pygame.Surface((1920, 1080))
green_overlay = pygame.Surface((1920, 1080), pygame.SRCALPHA)
green_overlay.fill((20, 133, 50))
green_overlay.set_alpha(100)



scale = 1

buttons = []

def toggle_pause():
    return

class Button:
    def __init__(self, pos, text, colour=(0, 0, 0), on_press=lambda: None, scale=1, active=True):
        self.label = text
        self.text = BIG_FONT.render(text, 1, (255, 255, 255), colour)
        self.rect = self.text.get_rect(topleft=pos)
        self.user_on_press = on_press
        self.rect.width += 20
        self.rect.height += 10
        self.rect.x -= 5
        self.rect.y -= 5
        offset = 0
        if isinstance(self, ToggleButton):
            self.rect.width += 60
            offset = 60
        self.surf = pygame.Surface((self.rect.width, self.rect.height))
        self.surf.fill(colour)
        self.surf.blit(self.text, (5+offset, 5))
        self.active = active
        if scale != 1:
            w = int(self.surf.get_width() * scale)
            h = int(self.surf.get_height() * scale)
            self.surf = pygame.transform.scale(self.surf, (w, h))
            self.rect.width = w
            self.rect.height = h
        buttons.append(self)
    
    def on_press(self):
        self.user_on_press()

    def draw(self):
        screen.blit(self.surf, self.rect)

cur_menu = "map"

checked_surf = pygame.Surface((40, 40), pygame.SRCALPHA)

pygame.draw.lines(checked_surf, (255, 255, 255), False, ((5, 25), (20, 40), (40, 0)), 10)

class ToggleButton(Button):
    def __init__(self, pos, text, colour=(0, 0, 0), on_press=lambda : None, scale=1, active=True, checked=False):
        super().__init__(pos, text, colour, on_press, scale, active)
        self.checked = checked
    def on_press(self):
        super().on_press()
        self.checked = not self.checked
    def draw(self):
        super().draw()
        pygame.draw.rect(screen, (255, 255, 255), (self.rect.x+5, self.rect.y+5, 40, 40), 3)
        if self.checked:
            screen.blit(checked_surf, self.rect)

def save_game(index):
    global game
    print("got save with", index)
    """if Player.wanted_lvl:
        error_sound.play()
        alert("Нельзя сохранять игру с уровнем розыска")
        return"""


    game = {}
    game["entities"] = entities_set
    game["Player"] = Player
    game["pickups"] = pickups_set

    now = datetime.now()
    now.strftime("%Y-%m-%d %H:%M:%S")

    file = f"{index}" + "{" + f"{now.strftime('%Y-%m-%d_%H-%M-%S')} - {last_completed_mission}.pkl"
    print("saving to", file)

    with open(f"saves/{file}", "wb") as f:
        pickle.dump(game, f)


    alert_sound.play()
    toggle_pause()
    

def load_game(i=0, filepath=None):
    global game, entities_set, Player, pickups_set, entities

    if not save_files.get(i):
        error_sound.play()
        return

    entities.clear()
    entities_set.clear()
    pickups_set.clear()
    Player = None
    game = {}
    file = f"saves/{save_files[i]}" if not filepath else filepath
    with open(file, "rb") as f:
        print("loading", f)
        game = pickle.load(f)
    entities_set = game["entities"]
    Player = game["Player"] 
    pickups_set = game["pickups"]

    alert_sound.play()
    toggle_pause()


def start_new_game():
    load_game(filepath="game/new_game.pkl")


new_btns = None

def switch_dynamic_crosshair():
    SETTINGS["dynamic_crosshair"] = not SETTINGS["dynamic_crosshair"]

def switch_show_hp_and_armour():
    SETTINGS["show_hp_and_armour"] = not SETTINGS["show_hp_and_armour"]

def NoneFunc():
    return None

def rescale(w, h, fullscreen=True):
    global WIDTH, HEIGHT, x_center, y_center
    WIDTH, HEIGHT = w, h
    x_center, y_center = WIDTH//2, HEIGHT//2
    upd_weapon_circle()
    update_money_surf()
    upd_minimap_coords()


def switch_fullscreen():
    SETTINGS["fullscreen"] = not SETTINGS["fullscreen"] # the actual toggle
    fullscreen = SETTINGS["fullscreen"] 
    
    fullscreen_btn.checked = fullscreen


    if not fullscreen:
        rescale(1280, 720, fullscreen=False)
        pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    else:
        info = pygame.display.Info()
        w, h = info.current_w, info.current_h
        rescale(w, h)
        pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
    


fullscreen_btn = ToggleButton((80, 390), "Полный экран", on_press=switch_fullscreen, active=False, checked=True)

btns_from_menu = {
    "game":
    [Button((80, 250), "Сохранить игру", on_press=NoneFunc, active=False),
    Button((80, 320), "Загрузить игру", on_press=NoneFunc, active=False),
    Button((80, 390), "Начать новую игру", on_press=start_new_game, active=False),
    ],
    
    "settings":
    [ToggleButton((80, 250), "Показывать уровень здоровья и брони", on_press=switch_show_hp_and_armour, active=False, checked=True),
    ToggleButton((80, 320), "Динамичный прицел", on_press=switch_dynamic_crosshair, active=False, checked=True),
    fullscreen_btn],
}



save_game_btns = []
load_game_btns = []

save_files: dict[int, str] = {}

last_completed_mission = "В начале..."

def upd_saves_btns():
    global save_files
    files = [file for file in os.listdir("saves/") if file.endswith(".pkl")]


    for file in files:
        save_files[int(file.split("{")[0])] = file

    total_slots = 7
    save_game_btns.clear()
    load_game_btns.clear()

    for i in range(total_slots):
        file = save_files.get(i)
        if file:
            filename = file.split("{")[1].split(".pkl")[0]
        else:
            filename = "Пустой слот"
        load_btn = Button((480, 250 + i * 70), filename, on_press=lambda i=i: load_game(i), active=False)
        save_btn = Button((480, 250 + i * 70), filename, on_press=lambda i=i: save_game(i), active=False)

        load_game_btns.append(load_btn)
        save_game_btns.append(save_btn)
    

upd_saves_btns()


def switch_cur_menu(new_menu):
    global cur_menu, new_btns
    if new_menu == "game":
        upd_saves_btns()
    if new_menu != "game":
        for btn in save_game_btns:
            btn.active = False
        for btn in load_game_btns:
            btn.active = False
    if cur_menu != new_menu:
        old_btns = btns_from_menu.get(cur_menu)
        if old_btns:
            for btn in old_btns:
                btn.active = False
    cur_menu = new_menu
    new_btns = btns_from_menu.get(cur_menu)
    if new_btns:
        for btn in new_btns:
            btn.active = True

map_btn = None

SETTINGS = {
    "dynamic_crosshair": True,
    "show_hp_and_armour": True,
    "fullscreen": True
}

Button((80, 130), "Вернуться", on_press=lambda: toggle_pause())
game_btn = Button((255, 130), "Игра", on_press=lambda: switch_cur_menu("game"))
map_btn = Button((340, 130), "Карта", on_press=lambda: switch_cur_menu("map"))
Button((450, 130), "Настройки", on_press=lambda: switch_cur_menu("settings"))
Button((620, 130), "Сводка", on_press=lambda: switch_cur_menu("briefing"))

Button((1700, 130), "Выйти", on_press=lambda: pygame.quit() or exit())

pause_map_obj_surf = pygame.Surface((2000, 2000), pygame.SRCALPHA)

def toggle_pause(menu="map", force=False):
    global Paused
    switch_cur_menu(menu)
    if not Paused:


        siren_ch.stop()
        engine_ch.stop()
        driving_ch.stop()
        scale = 0.9
        x_offset, y_offset = (-200, 0)
        Paused = True
        dx, dy = (0, 0)
        last_game_frame.blit(screen)
        pygame.mouse.set_visible(True)
        w, h = minimap_surf.get_size()
        scaled = pygame.transform.scale(minimap_surf, (w*scale, h*scale))
        scaled_map_obj = pygame.transform.scale(pause_map_obj_surf, (w*scale, h*scale))
        mx, my = (0, 0)
        last_frame_scale = 1

        cur_btn = map_btn
        if menu == "game":
            cur_btn = game_btn

        pause_map_obj_surf.fill((0, 0, 0, 0))
        for obj in map_objs:
            obj.draw_for_pause_map(pause_map_obj_surf, scale)
        woosh_sound.play()
        map_rect = pygame.Rect(50, 200, WIDTH-100, HEIGHT-250)
        while Paused:
            screen.blit(last_game_frame)
            screen.blit(green_overlay)

            pygame.draw.rect(screen, (255, 255, 255), (cur_btn.rect.x-5, cur_btn.rect.y-5, cur_btn.rect.width+10, cur_btn.rect.height+10))
            if cur_menu == "map":
                # ----------------- Масштабування -----------------
                if scale != last_frame_scale:
                    

                                    
                    # відносна позиція курсора відносно карти
                    rel_x = (mx - map_rect.x + x_offset) / last_frame_scale
                    rel_y = (my - map_rect.y + y_offset) / last_frame_scale

                    # масштабування
                    scaled = pygame.transform.scale(minimap_surf, (w * scale, h * scale))
                    scaled_map_obj = pygame.transform.scale(scaled_map_obj, (w * scale, h * scale))

                    # нові offset, щоб точка під курсором залишалась на місці
                    x_offset = rel_x * scale - (mx - map_rect.x)
                    y_offset = rel_y * scale - (my - map_rect.y)

                    # оновлюємо попередній масштаб
                    last_frame_scale = scale


                    scaled = pygame.transform.scale(minimap_surf, (w*scale, h*scale))
                    scaled_map_obj = pygame.transform.scale(scaled_map_obj, (w*scale, h*scale))
                    ds = scale - last_frame_scale
                    last_frame_scale = scale
                    pause_map_obj_surf.fill((0, 0, 0, 0))

                    for obj in map_objs:
                        obj.draw_for_pause_map(pause_map_obj_surf, scale)

                # ----------------- Відображення мапи -----------------
                screen.blit(scaled, (map_rect.x, map_rect.y), (x_offset, y_offset, map_rect.width, map_rect.height))
                screen.blit(scaled_map_obj, (map_rect.x, map_rect.y), (x_offset, y_offset, map_rect.width, map_rect.height))
                pygame.draw.rect(screen, (0, 0, 0), map_rect, 5)

                # іконки на мапі
                screen.blit(pause_map_obj_surf, (-x_offset, -y_offset))

                # ----------------- Обчислення кута гравця -----------------
                angle = Player.rotation if not Player.vehicle else Player.vehicle.angle - 90
                # circularize повертає координати відносно (0,0)
                a = circularize(angle, 10)
                b = circularize(angle-120, 5)
                c = circularize(angle+120, 5)

                # ----------------- Позиція на мапі -----------------
                # позиція гравця на скейлі мінімапи
                px = 50 + (Player.x * 0.04 * scale) - x_offset
                py = 200 + (Player.y * 0.04 * scale) - y_offset

                point_a = (a[0] + px, a[1] + py)
                point_b = (b[0] + px, b[1] + py)
                point_c = (c[0] + px, c[1] + py)

                # ----------------- Малюємо трикутник гравця -----------------
                pygame.draw.polygon(screen, (100, 200, 100), (point_a, point_b, point_c))

            elif cur_menu == "briefing":
                if not Player.onMission:
                    text = "Вы не на задании"
                else:
                    text = f"{Player.objective}"
                screen.blit(BIG_FONT.render(text, 1, (255, 255, 255)), (150, 200))

            elif cur_menu == "game":
                if cur_btn:
                        
                    if cur_btn.label == "Загрузить игру":
                        for btn in load_game_btns:
                            btn.active = True
                        for btn in save_game_btns:
                            btn.active = False
                    elif cur_btn.label == "Сохранить игру":
                        for btn in load_game_btns:
                            btn.active = False
                        for btn in save_game_btns:
                            btn.active = True

            for btn in buttons:
                if not btn.active:
                    continue
                btn.draw()


            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    on_quit()
                    pygame.quit()
                    exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        toggle_pause()
                if event.type == pygame.MOUSEWHEEL:
                    scale += (event.y)*scale*0.2
                    scale = max(0.6, min(scale, 5))
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        for button in buttons:
                            if not button.active:
                                continue
                            if button.rect.collidepoint(mx, my):
                                cur_btn = button
                                button.on_press()
                                if button is buttons[0]: # тобто не повертаємось назад, тоді звук буде зайвим
                                    while pygame.mouse.get_pressed()[0]:
                                        pygame.event.pump() # чуть чуть чекаємо щоб авто не стріляти зразу
                                        # це геніально, дякую чату
                                else:
                                    btn_click_sound.play()
                                    
                                
            keys = pygame.key.get_pressed()
            if keys[pygame.K_UP]:
                y_offset -= 2
            if keys[pygame.K_DOWN]:
                y_offset += 2
            if keys[pygame.K_LEFT]:
                x_offset -= 2
            if keys[pygame.K_RIGHT]:
                x_offset += 2
            left, middle, right = pygame.mouse.get_pressed()
            mx, my = pygame.mouse.get_pos()
            dx, dy = pygame.mouse.get_rel()
            
            if left:
                x_offset -= dx
                y_offset -= dy
                view_w = WIDTH - 100
                view_h = HEIGHT - 250

                scaled_w = int(w * scale)
                scaled_h = int(h * scale)

                margin = 1000

                x_offset = max(-margin, min(x_offset, scaled_w - view_w + margin))
                y_offset = max(-margin*0.5, min(y_offset, scaled_h - view_h + margin*0.5))
            
            
            pygame.display.flip()
    if Paused:
        if not force:
            if not initialized:
                return
        # щоб не було странних артефактів треба зробити наступне:
        Clock.tick()
        pause_map_obj_surf.fill((0, 0, 0, 0))
        woosh_sound.play()
        Paused = False
        if new_btns:
            for btn in new_btns:
                btn.active = False
        # update_minimap() # cause why not
        while pygame.mouse.get_pressed()[0]:
            pygame.event.pump()
        pygame.mouse.set_visible(False)


cam_follow_player = True
cam_y_velocity = 0
cam_x_velocity = 0


def set_cam(x, y):
    cam[0], cam[1] = x, y

def move_cam(x, y, time=2, stop_after=5, fix_cam=True):
    """relatively moves camera in tiles"""
    x *= 50
    y *= 50
    global cam_follow_player, cam_x_velocity, cam_y_velocity
    cam_follow_player = False
    cam_x_velocity = (x/time)
    cam_y_velocity = (y/time) # краще не придумав
    local_cam_x, local_cam_y = cam[0], cam[1]
    do(lambda: set_cam(local_cam_x+x, local_cam_y+y) or stop_cam(), time)
    if fix_cam:
        do(fix_cam, stop_after)
    
def stop_cam():
    global cam_x_velocity, cam_y_velocity
    cam_x_velocity = 0
    cam_y_velocity = 0

def fix_cam():
    global cam_follow_player
    cam_follow_player = True


# -------------------- Game state update & input --------------------
to_push = []
def update_game_state():
    global dt
    update_player()
    for entity in entities_set.copy():
        entity.update()


    for entity, x, y in to_push:
        entity.try_move(x, y, push=False)
    to_push.clear()

    for vehicle in list(vehicles):
        vehicle.update()
    for obj in todo.copy():
        task = obj["task"]
        time = obj["time"]
        if time <= time_now:
            task()
            todo.remove(obj)
    
    for obj in do_for_list.copy():
        task, stop_exec_time = obj
        if time_now < stop_exec_time:
            task()
        else:
            do_for_list.remove(obj)


Weapon_switch_menu_open = False

pos_when_started_selecting_weapons = (0, 0)

text_cursor_pos = 0
selected = {"start": 0, "end": 0}
selected_chat = None

def update_player():
    global chat, chatOpen, mx, my, crosshair_colour, debug_text, brush_size, block_type, Weapon_switch_menu_open, pos_when_started_selecting_weapons, text_cursor_pos, WIDTH, HEIGHT

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            on_quit()
            pygame.quit()
            exit()

        if event.type == pygame.KEYDOWN:

            # ----------------- Chat -----------------
            if event.key == pygame.K_t:
                if not chatOpen:
                    chatOpen = True
                    pygame.mouse.set_visible(chatOpen)
                    continue
            elif event.key == pygame.K_SLASH:
                if not chatOpen:
                    if not chat:
                        chat = "/"
                        text_cursor_pos = 1
                    chatOpen = True
                    pygame.mouse.set_visible(chatOpen)
                    continue
            if event.key == pygame.K_v and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                to_paste = pyperclip.paste()
                first_part = chat[0:text_cursor_pos]
                second_part = chat[text_cursor_pos:]
                chat = first_part + to_paste + second_part
                text_cursor_pos += len(to_paste)
                continue
            elif event.key == pygame.K_F6:
                chatOpen = not chatOpen
                pygame.mouse.set_visible(chatOpen)
                continue

            elif event.key == pygame.K_LEFT:
                if pygame.key.get_mods() & pygame.KMOD_CTRL & pygame.KMOD_SHIFT:
                    selected["start"] = text_cursor_pos
                    text_cursor_pos = 0
                    selected["end"] = text_cursor_pos
                if pygame.key.get_mods() & pygame.KMOD_CTRL:
                    text_cursor_pos = 0
                    continue
                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    if selected['start'] is None:
                        selected["start"] = text_cursor_pos
                    text_cursor_pos = max(0, text_cursor_pos - 1)
                    selected["end"] = text_cursor_pos
                    continue
                text_cursor_pos = max(0, text_cursor_pos - 1)
                continue

            elif event.key == pygame.K_RIGHT:
                if pygame.key.get_mods() & pygame.KMOD_CTRL & pygame.KMOD_SHIFT:
                    selected["start"] = text_cursor_pos
                    text_cursor_pos = len(chat)
                    selected["end"] = text_cursor_pos
                if pygame.key.get_mods() & pygame.KMOD_CTRL:
                    text_cursor_pos = len(chat)
                    continue
                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    if selected['start'] is None:
                        selected["start"] = text_cursor_pos
                    text_cursor_pos = max(0, text_cursor_pos + 1)
                    selected["end"] = text_cursor_pos
                    continue
                text_cursor_pos = min(len(chat), text_cursor_pos + 1)
                continue


            elif event.key == pygame.K_ESCAPE:
                if chatOpen:
                    chatOpen = False
                    pygame.mouse.set_visible(False)
                else:
                    woosh_sound.play()
                    toggle_pause()
            elif event.key == pygame.K_BACKSPACE and chatOpen:
                if text_cursor_pos == len(chat):
                    text_cursor_pos -= 1
                    chat = chat[:-1]
                    continue
                else:
                    first_part = chat[0:text_cursor_pos-1]
                    second_part = chat[text_cursor_pos:]
                    chat = first_part + second_part
                    text_cursor_pos -= 1
                    continue
            elif event.key == pygame.K_RETURN and chatOpen:
                Player.say(chat)
                chat = ""
                chatOpen = False
                text_cursor_pos = 0
                pygame.mouse.set_visible(chatOpen)
            elif chatOpen and len(chat) < 50:
                typed = event.unicode
                if typed:
                    first_part = chat[0:text_cursor_pos]
                    second_part = chat[text_cursor_pos:]
                    first_part += typed
                    chat = first_part + second_part
                    text_cursor_pos += 1
                    continue

            # ----------------- Movement -----------------
            elif event.key == pygame.K_LSHIFT:
                Player.running = True
            elif event.key == pygame.K_r:
                Player.weapon.reload()
            elif event.key == pygame.K_TAB:
                play_music(WEAPON_SWITCH_MENU_SONG)
                pos_when_started_selecting_weapons = mx, my
                upd_weapon_switch_circle() # in case player got a new weapon or lost an old one
                Weapon_switch_menu_open = True
                pygame.mouse.set_pos(x_center, y_center)

            # ----------------- Interaction -----------------
            elif event.key == pygame.K_e:
                lx = int(Player.looking_towards[0] // TILE_SIZE)
                ly = int(Player.looking_towards[1] // TILE_SIZE)
                if 0 <= lx < WORLD_CELLS_X and 0 <= ly < WORLD_CELLS_Y:
                    block = get_block(lx, ly)
                    if block and block.interactable:
                        bx = block.rect.centerx
                        by = block.rect.centery
                        if math.hypot(Player.x - bx, Player.y - by) < 120:
                            block.interact(Player)
                            continue
                x = int(Player.x // TILE_SIZE)
                y = int(Player.y // TILE_SIZE)
                neighbors = [
                    (x-1, y-1), (x, y-1), (x+1, y-1),
                    (x-1, y),   (x, y),   (x+1, y),
                    (x-1, y+1), (x, y+1), (x+1, y+1)
                ]
                for nx, ny in neighbors:
                    if 0 <= nx < WORLD_CELLS_X and 0 <= ny < WORLD_CELLS_Y:
                        block = get_block(nx, ny)
                        if block and block.interactable:
                            block.interact(Player)
                            break

            # ----------------- Vehicle -----------------
            elif event.key == pygame.K_f:
                if Player.vehicle:
                    Player.vehicle.exit()
                else:
                    int_x = int(Player.x // TILE_SIZE)
                    int_y = int(Player.y // TILE_SIZE)
                    for x in (-1, 0, 1):
                        for y in (-1, 0, 1):
                            for e in get_entities(int_x, int_y):
                                if isinstance(e, Vehicle):
                                    e.enter(Player, kick_out_if_driver=True)

            # ----------------- Weapon -----------------
            elif event.key == pygame.K_1:
                Player.weapon = Player.rifle if Player.rifle else Player.weapon
            elif event.key == pygame.K_2:
                Player.weapon = Player.pistol if Player.pistol else Player.weapon
            elif event.key == pygame.K_3:
                Player.weapon = Player.punch
            elif event.key == pygame.K_4:
                Player.weapon = Player.RPG if Player.RPG else Player.weapon
            elif event.key == pygame.K_5:
                Player.weapon = Player.c4_placer if Player.c4_placer else Player.weapon
            elif event.key == pygame.K_6:
                Player.weapon = Player.c4_detonator if Player.c4_detonator else Player.weapon
            elif event.key == pygame.K_7:
                Player.weapon = Player.submachine if Player.submachine else Player.weapon
            elif event.key == pygame.K_h:
                try:
                    Player.vehicle.honk()
                except:
                    pass
            elif event.key == pygame.K_F12:
                screenshot()
            elif event.key == pygame.K_F11:
                switch_fullscreen()
            elif event.key == pygame.K_RETURN and pygame.key.get_mods() & pygame.KMOD_LALT:
                switch_fullscreen()

        elif event.type == pygame.KEYUP:
            if event.key == pygame.K_LSHIFT:
                Player.running = False
            if event.key == pygame.K_TAB:
                #screen_overlay()
                stop_overlay()
                stop_music()
                weapon_index = get_index_of_selected_weapon()
                #alert(weapon_index)
                match weapon_index:
                    case 1:
                        Player.weapon = Player.c4_placer if Player.c4_placer else Player.weapon
                    case 2:
                        Player.weapon = Player.pistol if Player.pistol else Player.weapon
                    case 3:
                        Player.weapon = Player.submachine if Player.submachine else Player.weapon
                    case 4:
                        Player.weapon = Player.rifle if Player.rifle else Player.weapon
                    case 5:
                        Player.weapon = Player.c4_detonator if Player.c4_detonator else Player.weapon
                    case 6:
                        Player.weapon = Player.punch if Player.punch else Player.weapon
                    case 7:
                        Player.weapon = Player.shotgun if Player.shotgun else Player.weapon
                    case 0:
                        Player.weapon = Player.RPG if Player.RPG else Player.weapon
                Weapon_switch_menu_open = False    
                #mx = pos_when_started_selecting_weapons[0] - (x_center-mx) # so like the mouse "actually" moved while we were selecting
                #my = pos_when_started_selecting_weapons[1] - (y_center-my)
                # actually we dont need it
                pygame.mouse.set_pos(pos_when_started_selecting_weapons)
                update_star_surf() # so if wanted lvl wanted lvl music resumes

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1: # лкм скіп катсцени
                if Player.cutscene:
                    Player.cutscene.skip() 
            if event.button == 3:  # ПКМ crouch
                Player.crouching = not Player.crouching
            if event.button == 2:  # скм пздц
                cop = next(iter(cops))
                cop.criminality = 9999999
                cop.wanted_lvl = 5
                wanted.add(cop)
                #cop.set_wanted_lvl(5)



        elif event.type == EVERY_10_SECONDS:
            update_goal_for_following_entities()
            spawn_cops_near_wanted()
            lower_wanted_lvl_for_all()

        if event.type == pygame.VIDEORESIZE:
            rescale(event.w, event.h)
            

            


    # ----------------- Shooting -----------------
    left, middle, right = pygame.mouse.get_pressed()
    if left and not chatOpen:
        if Player.cutscene:
            if not Player.cutscene.restrict_movement:
                Player.shoot()
        else:
            Player.shoot()

    # ----------------- Player Movement -----------------
    if not chatOpen:
        keys = pygame.key.get_pressed()
        mx = my = 0
        Player.running = keys[pygame.K_LSHIFT]
        if keys[pygame.K_d]: mx = Player.speed
        if keys[pygame.K_a]: mx -= Player.speed
        if keys[pygame.K_w]: my -= Player.speed
        if keys[pygame.K_s]: my += Player.speed

        if mx or my:
            if not Player.cutscene or not Player.cutscene.restrict_movement:
                if not Player.try_move(mx, my):
                    if not Player.try_move(mx, 0):
                        Player.try_move(0, my)

        if cam_follow_player:
            cam[0] = -Player.x + x_center
            cam[1] = -Player.y + y_center
        else:
            cam[0] += cam_x_velocity * dt
            cam[1] += cam_y_velocity * dt
        mx, my = pygame.mouse.get_pos()

        lx = int(Player.looking_towards[0] // TILE_SIZE)
        ly = int(Player.looking_towards[1] // TILE_SIZE)
        if 0 <= lx < WORLD_CELLS_X and 0 <= ly < WORLD_CELLS_Y:
            block = get_block(lx, ly)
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

        if Player.mission:
            Player.mission.update()

additional_surf = pygame.Surface((1920, 1080), pygame.SRCALPHA)
additional_surf.set_alpha(120)
additional_surf2 = pygame.Surface((1920, 1080), pygame.SRCALPHA)
additional_surf2.set_alpha(30)

screen_overlay = pygame.Surface((1920, 1080), pygame.SRCALPHA)

overlay_fading_away = False
fading_away_speed = 5

def stop_fading_away():
    global overlay_fading_away
    overlay_fading_away = True

def overlay_colour(colour, start_fading_away_after=2, speed=5):
    global overlay_fading_away, fading_away_speed
    fading_away_speed = speed
    overlay_fading_away = False
    screen_overlay.fill(colour)
    screen_overlay.set_alpha(255)
    do(stop_fading_away, start_fading_away_after)

def const_overlay(colour):
    screen_overlay.fill(colour)
    screen_overlay.set_alpha(255)

def stop_overlay():
    screen_overlay.fill((0, 0, 0, 0))

def render_blocks_nearby():
    for x in range(int(-cam[0]//50), int(-cam[0]//50) + 21+20):
        for y in range(int(-cam[1]//50), int(-cam[1]//50) + 12+11):
            if 0 <= x < WORLD_CELLS_X and 0 <= y < WORLD_CELLS_Y:
                block = get_block(x, y, return_dict=True)
                if not block:
                    continue
                elif isinstance(block, Block):
                    block.draw()
                    continue
                elif isinstance(block, Pickup):
                    if not block.active:
                        if time_now - block.last_picked_up > block.becomes_active_after:
                            block.active = True
                    else:
                        block.draw()
                    continue
                elif isinstance(block, dict):
                    block, pickup, c4 = block.get("block"), block.get("pickup"), block.get("c4")
                    if block:
                        block.draw()
                    if pickup:
                        if not pickup.active:
                            if time_now - pickup.last_picked_up > pickup.becomes_active_after:
                                pickup.active = True
                        else:
                            pickup.draw()
                    if c4:
                        c4.draw()

def render_lines():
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


def render_entities():
    for entity in entities_set:
        entity.draw()

def render_particles():
    if particles:
        for particle in particles.copy():
            particle.draw()
    screen.blit(particles_surf)
    particles_surf.fill((0, 0, 0, 0))


# -------------------- Rendering --------------------
def render():
    screen.fill((20, 20, 20))
    
    render_blocks_nearby()
    render_lines()
    render_entities()
    render_particles()
    
    if not screen_overlay.get_alpha() < 10:
        screen.blit(screen_overlay, (0, 0))
        if overlay_fading_away:
            screen_overlay.set_alpha(screen_overlay.get_alpha() - fading_away_speed)

    for surf, pos in surfaces_to_blit:
        screen.blit(surf, pos)
    surfaces_to_blit.clear()
    render_UI()
    pygame.display.flip()

# -------------------- Minimap & UI --------------------
minimap_surf = pygame.Surface((1500, 1000), pygame.SRCALPHA)
minimap_surf.fill((0, 0, 0))

chat_surf = pygame.Surface((600, 380), pygame.SRCALPHA)
chat_surf.fill((0, 0, 0, 0))

chat_messages = []

# draw only first 1000x1000 cells like before to avoid heavy work
def update_minimap():
    minimap_surf.fill((0, 0, 0))
    for x in range(min(1000, WORLD_CELLS_X)):
        for y in range(min(1000, WORLD_CELLS_Y)):
            b = get_block(x, y)
            if b:
                b.draw_for_minimap(minimap_surf)


def veh():
    alert(f"{px}, {py}")
    return Vehicle(px+random.choice([-2, 2]), py+random.choice([-2, 2]))

def render_minimap():
    screen.blit(minimap_surf, (10, HEIGHT-320), (-cam[0]*0.04+35+5-150, -cam[1]*0.04+20-10-150, 300, 300))

star_surf = pygame.Surface((250, 50), pygame.SRCALPHA)


def update_star_surf():
    lvl = Player.wanted_lvl
    if lvl == 0:
        stop_music()
    music = WANTED_LVL_TO_SONG.get(lvl)
    if music:
        play_music(music)
    for i in range(5):
        if i < lvl:  # stars up to lvl are active
            star_surf.blit(star_active_img, (200-i*50, 0))
        else:
            star_surf.blit(star_inactive_img, (200-i*50, 0))

for i in range(5):
    star_surf.blit(star_inactive_img, (200-i*50, 0))

red_opacable_surf = pygame.Surface((300, 300), pygame.SRCALPHA)
red_opacable_surf.fill((255, 0, 0))
red_opacable_surf.set_alpha(80)

blue_opacable_surf = pygame.Surface((300, 300), pygame.SRCALPHA)
blue_opacable_surf.fill((0, 0, 255))
blue_opacable_surf.set_alpha(80)

radar_blitting_blue = True

left_to_blit_cur_colour = 30

text_cursor_time = 0

def update_money_surf():
    global money_surf, money_surf_location
    if globals().get("Player", False):
        amount = f"{Player.money}$"
    else:
        amount = "0$"

    x, y = BIG_FONT.size(amount)
    money_surf = pygame.Surface((x+2, y+2), pygame.SRCALPHA)
    shadow = BIG_FONT.render(amount, 1, (27, 150, 40))
    money = BIG_FONT.render(amount, 1, (38, 212, 56))
    money_surf_location = money_surf.get_rect(topright=(WIDTH-20, 10))
    for x in (-2, 0, 2):
        for y in (-2, 0, 2):
            money_surf.blit(shadow, (x, y))
    money_surf.blit(money)

update_money_surf()

def upd_minimap_coords():
    global map_y_center, map_x_center
    map_y_center = 300//2+HEIGHT-310
    map_x_center = 300//2+10

upd_minimap_coords()

selected_surf = pygame.Surface((600, 35), pygame.SRCALPHA)
selected_surf.set_alpha(50)
def render_UI():
    global debug_text, chat_messages, text_cursor_time

    # Chat input
    pygame.draw.rect(screen, (50, 50, 50), (5, HEIGHT-320-5, 310, 330))

    pygame.draw.rect(screen, (0, 125, 73), (10-2, HEIGHT-16, 150, 7))
    pygame.draw.rect(screen, (16, 199, 123), (10-2, HEIGHT-16, Player.hp*1.5, 7))

    pygame.draw.rect(screen, (17, 77, 117), (10+150+2, HEIGHT-16, 150, 7))
    if Player.armour:
        pygame.draw.rect(screen, (20, 125, 188), (10+150+2, HEIGHT-16, Player.armour*1.5, 7))


    render_minimap()


    for obj in map_objs:
        obj.draw_for_minimap()

    #pygame.draw.circle(screen, (255, 0, 0), (map_x_center, map_y_center), 5)
    if not Player.vehicle:
        angle = Player.rotation
    else:
        angle = Player.vehicle.angle - 90
    a = circularize(angle, 10)
    b = circularize(angle-120, 5)
    c = circularize(angle+120, 5)

    point_a = map_x_center+a[0], map_y_center+a[1]
    point_b = map_x_center+b[0], map_y_center+b[1]
    point_c = map_x_center+c[0], map_y_center+c[1]


    pygame.draw.polygon(screen, (100, 200, 100), (point_a, point_b, point_c), 0)

    screen.blit(money_surf, money_surf_location)

    last_i = 0
    for i in range(Player.weapon.magazines):
        pygame.draw.rect(screen, (255, 255, 255), (WIDTH-i*30-60, HEIGHT-80, 20, 50))
        last_i = i
    
    pygame.draw.rect(screen, (255, 255, 255), (WIDTH-(last_i+1)*30-60, HEIGHT-80, 20, 50), 2)
    size = Player.weapon.ammo / Player.weapon.magazine_size
    size = size * 50
    pygame.draw.rect(screen, (255, 255, 255), (WIDTH-(last_i+1)*30-60, HEIGHT-size-30, 20, size))


    if Player.wanted_lvl > 0:
        global radar_blitting_blue, left_to_blit_cur_colour
        left_to_blit_cur_colour -= 1
        if left_to_blit_cur_colour <= 0:
            left_to_blit_cur_colour = (1/Player.wanted_lvl)*50 # the more wanted the faster, so more intense
            radar_blitting_blue = not radar_blitting_blue
        if radar_blitting_blue:
            screen.blit(blue_opacable_surf, (10, HEIGHT-320))
        else:
            screen.blit(red_opacable_surf, (10, HEIGHT-320))


    if chatOpen:

        pygame.draw.rect(screen, (255, 255, 255), (8, 398, 604, 39))
        pygame.draw.rect(screen, (0, 0, 0), (10, 400, 600, 35))
        text = FONT.render(chat, True, (255, 255, 255))
        screen.blit(text, (15, 405))
    
        if text_cursor_time >= 0 and text_cursor_time < 40:
            offset = FONT.size(chat[:text_cursor_pos])[0] if text_cursor_pos > 0 else 0
            pygame.draw.line(screen, (255, 255, 255), (15 + offset, 405), (15 + offset, 425), 2)
            text_cursor_time += 1
        if text_cursor_time >= 40:
            text_cursor_time += 1
        if text_cursor_time >= 80:
            text_cursor_time = 0
        if selected['start'] is not None:
            offset = FONT.size(chat[:text_cursor_pos])[0]
            selected_size = FONT.size(chat[selected['start']:selected['end']])
            selected_surf.fill((0,0,0,0))
            pygame.draw.rect(selected_surf, (255, 255, 255), (offset, 0, *selected_size))

    else: # drawing cursor only when not chatOpen
        if not Weapon_switch_menu_open and not Player.cutscene:
            mx, my = pygame.mouse.get_pos()
            if SETTINGS["dynamic_crosshair"]:
                size = int(Player.recoil+5)
            else:
                size = 5
            pygame.draw.circle(screen, (0, 0, 0), (mx, my), size+3)
            pygame.draw.circle(screen, (crosshair_colour), (mx, my), size)
    

    #for key, value in Player.__dict__.items():
    #    debug_text += f"{key}: {value}\n"

    #debug_text_surf = FONT.render(debug_text, 1, (255, 255, 255, 125))
    #screen.blit(debug_text_surf, (1500, 200))

    #debug_text = ""

    # limiting messages
    if len(chat_messages) > 20:
        chat_messages[:] = chat_messages[-20:]
        # Тоді об'єкт списку не змінюється, лише його вміст.
    for i, obj in enumerate(chat_messages[::-1]):
        name, text = obj
        surf = FONT.render(f"{name or "?"}: {text}", 1, (255, 255, 255))
        chat_surf.blit(surf, (7, 360-i*20))

    icon_pos = (WIDTH-250, 50)
    if isinstance(Player.weapon, Punch):
        screen.blit(fist_img, icon_pos)
    if isinstance(Player.weapon, Pistol):
        screen.blit(pistol_img, icon_pos)
    if isinstance(Player.weapon, M4):
        screen.blit(rifle_img, icon_pos)
    if isinstance(Player.weapon, RPG):
        screen.blit(RPG_img, icon_pos)
    if isinstance(Player.weapon, C4_detonator):
        screen.blit(c4_detonator_img, icon_pos)
    if isinstance(Player.weapon, C4_placer):
        screen.blit(c4_placer_img, icon_pos)
    if isinstance(Player.weapon, MP5):
        screen.blit(mp5_img, icon_pos)
    if isinstance(Player.weapon, Shotgun):
        screen.blit(shotgun_img, icon_pos)


    screen.blit(chat_surf, (7, 0))
    chat_surf.fill((0, 0, 0, 0))

    screen.blit(star_surf, (WIDTH-300, 150))

    if Player.cutscene:
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, WIDTH, 200))
        pygame.draw.rect(screen, (0, 0, 0), (0, HEIGHT-200, WIDTH, 200))


    global alert_time, alert_started_at, alert_text
    if alert_time:
        if time_now - alert_started_at > alert_time:
            alert_time = 0
            alert_text = ""
        else:
            screen.blit(alert_surf, (0, 0))
    global fps
    fps = int(Clock.get_fps())

    # Відображаємо текст FPS
    fps_text = FONT.render(f"FPS: {fps}", True, (255, 255, 0))
    screen.blit(fps_text, (10, 10))

    if bool_hint:
        screen.blit(hint_surf)

    #if chatOpen:
    #    chat_surf.set_alpha(255)
    #else:
    #    chat_surf.set_alpha(128)

    if Weapon_switch_menu_open:
        screen.blit(weapons_surf_circle)
        highlight_selected_weapon()
        screen.blit(weapon_switch_surf)
        const_overlay((50, 100, 50, 100))
        

weapon_switch_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

offsetx = -fist_img.get_rect().width//2
offsety = -fist_img.get_rect().height//2


weapons_surf_circle = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

circle_offset = 300


def upd_weapon_circle():
    weapons_surf_circle.fill((0,0,0,0))
    pygame.draw.circle(weapons_surf_circle, (0, 0, 0), (x_center, y_center), 360, 150)
    pygame.draw.circle(weapons_surf_circle, (50, 50, 50), (x_center, y_center), 350, 130)
    weapons_surf_circle.set_alpha(120)
    
upd_weapon_circle()


def upd_weapon_switch_circle():
    upd_weapon_circle() # updating that inside of here cause x_center, y_center might change cause of fullscreen switch
    weapon_switch_surf.fill((0,0,0,0))
 
    if Player.punch:
        weapon_switch_surf.blit(fist_img, (x_center+offsetx-50, y_center+offsety+circle_offset-20))
    if Player.pistol:
        weapon_switch_surf.blit(pistol_img, (x_center+offsetx-50, y_center+offsety-circle_offset))
        ammo = FONT.render(f"{(Player.pistol.magazines-1)*Player.pistol.magazine_size+Player.pistol.ammo}", 1, (255 ,255, 255))
        weapon_switch_surf.blit(ammo, ammo.get_rect(center=((x_center+offsetx-50+150, y_center+offsety-circle_offset+100))))
    if Player.rifle:
        weapon_switch_surf.blit(rifle_img, (x_center+offsetx+circle_offset, y_center+offsety))
        ammo = FONT.render(f"{(Player.rifle.magazines-1)*Player.rifle.magazine_size+Player.rifle.ammo}", 1, (255 ,255, 255))
        weapon_switch_surf.blit(ammo, ammo.get_rect(center=((x_center+offsetx+circle_offset+100, y_center+offsety+100))))
    if Player.RPG:
        weapon_switch_surf.blit(RPG_img, (x_center+offsetx-circle_offset, y_center+offsety))
        ammo = FONT.render(f"{(Player.RPG.magazines-1)*Player.RPG.magazine_size+Player.RPG.ammo}", 1, (255 ,255, 255))
        weapon_switch_surf.blit(ammo, ammo.get_rect(center=((x_center+offsetx-circle_offset+140, y_center+offsety+100))))
    if Player.submachine:
        weapon_switch_surf.blit(mp5_img, (x_center+offsetx+circle_offset*0.7-20, y_center+offsety-circle_offset*0.7))
        ammo = FONT.render(f"{(Player.submachine.magazines-1)*Player.submachine.magazine_size+Player.submachine.ammo}", 1, (255 ,255, 255))
        weapon_switch_surf.blit(ammo, ammo.get_rect(center=((x_center+offsetx+circle_offset*0.7-20+150, y_center+offsety-circle_offset*0.7+100))))
    if Player.shotgun:
        weapon_switch_surf.blit(shotgun_img, (x_center+offsetx-circle_offset*0.7, y_center+offsety+circle_offset*0.7))
        ammo = FONT.render(f"{(Player.shotgun.magazines-1)*Player.shotgun.magazine_size+Player.shotgun.ammo}", 1, (255 ,255, 255))
        weapon_switch_surf.blit(ammo, ammo.get_rect(center=((x_center+offsetx-circle_offset*0.7+150, y_center+offsety+circle_offset*0.7+100))))
    if Player.c4_placer:
        weapon_switch_surf.blit(c4_placer_img, (x_center+offsetx-circle_offset*0.7-30, y_center+offsety-circle_offset*0.7+10))
        ammo = FONT.render(f"{(Player.c4_placer.magazines-1)*Player.c4_placer.magazine_size+Player.c4_placer.ammo}", 1, (255 ,255, 255))
        weapon_switch_surf.blit(ammo, ammo.get_rect(center=((x_center+offsetx-circle_offset*0.7-30+150, y_center+offsety-circle_offset*0.7+10+100))))
    if Player.c4_detonator:
        weapon_switch_surf.blit(c4_detonator_img, (x_center+offsetx+circle_offset*0.7-60, y_center+offsety+circle_offset*0.7))

#weapon_switch_surf.blit(shotgun_img, (x_center+offsetx+circle_offset*0.7-60, y_center+offsety+circle_offset*0.7))

while_opacent_circle = pygame.Surface((100, 100), pygame.SRCALPHA)

pygame.draw.circle(while_opacent_circle, (255, 255, 255), (50, 50), 50)

while_opacent_circle.set_alpha(120)
weapons_surf_circle.set_alpha(120)

def get_index_of_selected_weapon() -> int:
    dx = mx-x_center
    dy = my-y_center
    degrees_from_center = get_degrees(dx, dy)
    step = 360 / 8
    degrees_from_center += 180
    selected = int(degrees_from_center/step+(360/8)/2)
    selected += 2
    #while selected > 8:
    #    selected -= 8
    selected = selected % 8
    return selected

def highlight_selected_weapon():
    selected = get_index_of_selected_weapon()
    selected *= 360/8
    dx, dy = circularize(selected, 285)
    dx = -dx
    dy = -dy
    screen.blit(while_opacent_circle, (x_center+dx-50, y_center+dy-50))
    


# -------------------- Initialization & sample objects --------------------
red_circle = pygame.Surface((15, 15), pygame.SRCALPHA)
pygame.draw.circle(red_circle, (220, 20, 20), (7, 7), 7)

green_circle = pygame.Surface((15, 15), pygame.SRCALPHA)
pygame.draw.circle(green_circle, (20, 220, 20), (7, 7), 7)

yellow_circle = pygame.Surface((15, 15), pygame.SRCALPHA)
pygame.draw.circle(yellow_circle, (227, 237, 28), (7, 7), 7)

pink_circle = pygame.Surface((15, 15), pygame.SRCALPHA)
pygame.draw.circle(pink_circle, (207, 44, 50), (7, 7), 7)

blue_circle = pygame.Surface((15, 15), pygame.SRCALPHA)
pygame.draw.circle(blue_circle, (66, 135, 245), (7, 7), 7)

dark_blue_circle = pygame.Surface((15, 15), pygame.SRCALPHA)
pygame.draw.circle(dark_blue_circle, (50, 50, 240), (7, 7), 7)

debug_text = ""
chat = ""
chatOpen = False
rt = 0

dt = 0.0
pygame.mouse.set_visible(False)
crosshair_colour = (255, 255, 255)
cam = [0, 0]

placed = []

placed_doors = []


def remove_entities(mission):
    for e in mission.entities:
        e.remove()



name_to_col = {
"yellow": (227, 237, 28),
"red": (220, 20, 20),
"green": (20, 220, 20),
"blue": (66, 135, 245),
}



bool_hint = False
hint_surf = pygame.Surface((1920, 1080), pygame.SRCALPHA)
def hint(text):
    global bool_hint

    hint_surf.fill((0,0,0,0))
    bool_hint = True
    colourfull_text = None

    if not isinstance(text, str):
        if hasattr(text, "get_colourfull_text"):
            colourfull_text = text.get_colourfull_text()
        elif hasattr(text, "__str__"):
            text = text.__str__()
        elif hasattr(text, "__repr__"):
            text = text.__repr__()
        else:
            text = f"Failed to parse text from {text}"
    
    next_text_pos_x = 0
    if colourfull_text:
        text = ""
        for l_text in colourfull_text.keys():
            text += l_text
        
        main_text_surf = FONT.render(text, 1, (0, 0, 0))
        temp = main_text_surf.copy()

        # чорна обводка
        for x in (-1, 0, 1):
            for y in (-1, 0, 1):
                main_text_surf.blit(temp, (x, y))

        for text, col in colourfull_text.items():
            if not col:
                col = (255, 255, 255)
            elif isinstance(col, str):
                col = name_to_col[col]
            surf = FONT.render(text, 1, col)
            rect = surf.get_rect()
            main_text_surf.blit(surf, (next_text_pos_x, 0))

            next_text_pos_x += rect.width
            
        
        rect = main_text_surf.get_rect(center=(WIDTH//2, HEIGHT-50))
        hint_surf.blit(main_text_surf, rect)
        return

    main_surf = FONT.render(text, 1, (255, 255, 255))
    rect = main_surf.get_rect(center=(WIDTH//2, HEIGHT-50))
    hint_surf.blit(main_surf, rect)


class Mission:
    def __init__(self, name, objectives, on_start=None, on_end=None):
        self.objectives = objectives
        self.name = name
        self.on_start = on_start
        self.on_end = on_end
        self.entities = set()
    def start(self):
        if self.on_start:
            self.on_start()
        Player.onMission = True
        Player.mission = self
        alert(self.name, True)
        if not isinstance(self.objectives, list):
            self.objectives = [self.objectives]
        Player.objective = self.objectives[0]
        self.objective = self.objectives[0]
        if self.objective.on_start:
            self.objective.on_start()
        self.current_objective_number = 0
    def update(self):
        if not self.objective.update:
            raise MissionError("No objective.update() in:", self.objective.__dict__)
        elif self.objective.update():
            self.objective.on_finish()
            self.current_objective_number += 1
            if self.current_objective_number >= len(self.objectives):
                self.complete()
            else:
                self.objective = self.objectives[self.current_objective_number]
                self.objective.on_start()
        if self.objective.check_for_fail():
            self.fail()
    def fail(self):
        Player.onMission = False
        Player.mission = None
        alert(f"Миссия провалена")
        do(lambda: remove_entities(self), 2)

    def complete(self):
        do(lambda: remove_entities(self), 2)
        Player.onMission = False
        Player.mission = None
        mission_complete_sound.play()
        overlay_colour((227, 237, 28, 100))
        alert(f"Миссия выполнена", True)


px, py = (0, 0)

def always_False():
    return False

class MissionError(Exception):
    pass

class Objective:
    def __init__(self, obj, type=None, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None, *args, **kwargs):
        self.type = type
        self.repr = repr
        self.obj = obj
        if not hasattr(self, "check_for_completion") or not self.check_for_completion: # бо може ми його вже встановили як щось, а зараз на ноне перезапишемо
            self.check_for_completion = check_for_completion
        self.check_for_fail = check_for_fail
        if on_start:
            self.on_start_user_func = on_start
        if on_finish:
            self.on_finish_user_func = on_finish
        self.map_objs = set()
        if update:
            self.update = update
        # далі: апішки для заготовлених тайпів
        
        if not self.type and not self.check_for_completion:
            raise MissionError("check_for_completion() не уточнен для пользовательского типа цели")
        

        # тобто вже знаємо (нам пояснили) як перевіряти він і фейл задачі, далі вказувати не треба
            
    def on_start(self):
        alert(self)
        hint(self)
        if hasattr(self, "on_start_user_func"):
            self.on_start_user_func()

    def on_finish(self):
        global bool_hint
        bool_hint = False

        for obj in self.map_objs:
            obj.delete()
        self.map_objs.clear()
        if hasattr(self, "on_finish_user_func"):
            self.on_finish_user_func()

    def update(self):
        """Updates the objective,
        returns True if detected completion"""
        return self.check_for_completion()

    def __str__(self):
        return "Unspecified __str__"

class Go_To(Objective):
    def __init__(self, obj, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None):
        super().__init__(obj, "goto", repr, check_for_completion, check_for_fail, on_start, on_finish, update)
        if isinstance(self.obj, tuple):
            self.obj = self.obj[0] * TILE_SIZE, self.obj[1] * TILE_SIZE # переводимо в пікселі
            def check_for_completion():
                if abs(px - obj[0]) <= 1 and abs(py - obj[1]) <= 50:# so if in a close enough radius
                    Player.goal = None
                    return True
        elif isinstance(self.obj, Entity):
            def check_for_completion():
                x, y = int(obj.x//TILE_SIZE), int(obj.y//TILE_SIZE)
                Player.goal = (x, y)
                if abs(px - x) <= 1 and abs(py - y) <= 1:# so if in a close enough radius
                    Player.goal = None
                    return True
        else:
            raise MissionError("Go_To obj is not a tuple or entity")
        self.check_for_completion = check_for_completion
    

    def on_start(self):
        super().on_start()
        if isinstance(self.obj, tuple):
            self.map_objs.add(Map_obj(yellow_circle, self.obj[0], self.obj[1], precise=True))
        if isinstance(self.obj, Entity):
            self.map_objs.add(Map_obj(yellow_circle, entity=self.obj, precise=True))
    
    def __str__(self):
        if self.repr:
            return self.repr
        return f"Идите к {self.obj if isinstance(self.obj, tuple) else self.obj.name or "Незнакомец"}"

    def get_colourfull_text(self):
        return {'Идите к ': (),
                f'{self.obj if isinstance(self.obj, tuple) else self.obj.name or "Незнакомец"}': 'yellow'}


class Kill(Objective):
    def __init__(self, obj, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None):
        super().__init__(obj, "kill", repr, check_for_completion, check_for_fail, on_start, on_finish, update)
        if isinstance(self.obj, Entity):
            self.obj = {self.obj}

    def check_for_completion(self):
        if not self.obj:
            return True
        else:
            return False

    def on_start(self):
        super().on_start()
        if isinstance(self.obj, set):
            for obj in self.obj:
                self.map_objs.add(Map_obj(red_circle, entity=obj, precise=True))
    

    def __str__(self):
        if self.repr:
            return self.repr
        if isinstance(self.obj, set):
            text = ""
            for obj in self.obj:
                text += f"Убейте {obj.name or "Незнакомец"}\n"
            return text
        else:
            return f"Убейте {self.obj.name or "Незнакомец"}"
    
    def get_colourfull_text(self):
        return {'Убейте ': None,
                f"{next(iter(self.obj)).name or "Незнакомец"}": "red"}

class Pick_up(Objective):
    def __init__(self, obj, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None):
        super().__init__(obj, "pickup", repr, check_for_completion, check_for_fail, on_start, on_finish, update)
        if isinstance(self.obj, Pickup):
            self.obj = {self.obj}

    def check_for_completion(self):
        if not self.obj:
            return True
        else:
            return False

    def on_start(self):
        super().on_start()
        if isinstance(self.obj, set):
            for obj in self.obj:
                self.map_objs.add(Map_obj(green_circle, obj.x, obj.y))

    def __str__(self):
        if self.repr:
            return self.repr
        if isinstance(self.obj, set):
            text = ""
            for obj in self.obj:
                text += f"Подберите {obj.type}"
            return text
        else:
            return f"Подберите {self.obj.type}"
    
    def get_colourfull_text(self):
        return {"Подберите ": None,
                f"{next(iter(self.obj)).type}": "green"}

class Destroy(Objective):
    def __init__(self, obj, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None):
        super().__init__(obj, "destroy", repr, check_for_completion, check_for_fail, on_start, on_finish, update)
        if isinstance(self.obj, Block):
            self.obj = {self.obj}

    def check_for_completion(self):
        if not self.obj:
            return True
        else:
            return False

    def on_start(self):
        super().on_start()
        if isinstance(self.obj, set):
            for obj in self.obj:
                self.map_objs.add(Map_obj(red_circle, obj.x, obj.y))

    def __str__(self):
        if self.repr:
            return self.repr
        if isinstance(self.obj, set):
            text = ""
            for obj in self.obj:
                text += f"Уничтожьте {obj.type or "блок"}"
            return text
    
    def get_colourfull_text(self):
        return {"Уничтожьте ": None,
                f'{next(iter(self.obj)).type or "Блок"}': "red"}


class Interact_With(Objective):
    def __init__(self,  obj, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None):
        super().__init__(obj, "interact", repr, check_for_completion, check_for_fail, on_start, on_finish, update)
        if not self.obj.interactable:
            raise MissionError("self.obj is not interactable")
        if isinstance(self.obj, Block):
            self.obj = {self.obj}

    def check_for_completion(self):
        if not self.obj:
            return True
        else:
            return False

    def on_start(self):
        super().on_start()
        if isinstance(self.obj, set):
            for obj in self.obj:
                self.map_objs.add(Map_obj(green_circle, obj.x, obj.y))

    def __str__(self):
        if self.repr:
            return self.repr
        if isinstance(self.obj, set):
            text = ""
            for obj in self.obj:
                text += f"Взаимодействуйте с {obj.type or "блок"}"
            return text
        
    def get_colourfull_text(self):
        return {"Взаимодействуйте с ": None,
                f'{next(iter(self.obj)).type}': "green"}

class Get_Into(Objective):
    def __init__(self,  obj: Vehicle | None, repr=None, check_for_completion=None, check_for_fail=always_False, on_start=None, on_finish=None, update=None):
        super().__init__(obj, "get_into", repr, check_for_completion, check_for_fail, on_start, on_finish, update)
        if not self.obj:
            self.obj = "Any"
        elif not isinstance(self.obj, Vehicle):
            raise MissionError("obj argument is not Vehicle or None!")

    def check_for_completion(self):
        if self.obj == "Any":
            if Player.vehicle is not None:
                return True
        else:
            if Player.vehicle is self.obj:
                return True
        return False

    def on_start(self):
        super().on_start()
        if isinstance(self.obj, Vehicle):
            self.map_objs.add(Map_obj(blue_circle, self.obj.x, self.obj.y))

    def __str__(self):
        if self.repr:
            return self.repr
        if self.obj == "Any":
            return "Садитесь в любую машину"
        text += f"Садитесь в {self.obj.type or "машину"} на {int(self.obj.x//TILE_SIZE), int(self.obj.y//TILE_SIZE)}"
        return text
    
    def get_colourfull_text(self):
        if self.obj == "Any":
            return {'Садитесь в ': None,
                    'любую': "blue",
                    'машину': None,}
        else:
            return {'Садитесь в ': None,
                    f'{self.obj.type}': "blue"}


map_objs = set()

class Map_obj:
    def __init__(self, surf: pygame.Surface, x=0, y=0, entity=None, colour=(227, 237, 28), precise=False):
        self.colour = colour
        self.entity = entity
        self.surf = surf if surf else yellow_circle
        self.rect = self.surf.get_rect()
        if precise:
            self.x = x
            self.y = y
        else:
            self.x = (x * TILE_SIZE)
            self.y = (y * TILE_SIZE)
        map_objs.add(self)
    def draw_for_minimap(self, center=(160, HEIGHT - 310 + 150)):
        # координати відносно гравця в тайлах
        if self.entity:
            dx = (self.entity.x - Player.x) / TILE_SIZE
            dy = (self.entity.y - Player.y) / TILE_SIZE
        else:
            dx = (self.x - Player.x) / TILE_SIZE
            dy = (self.y - Player.y) / TILE_SIZE

        # масштабування
        dx *= 2
        dy *= 2

        # обмеження по краям міні-карти
        dx = max(-150, min(dx, 150))
        dy = max(-150, min(dy, 150))
        

        # центр міні-карти на екрані
        map_cx = center[0]
        map_cy = center[1]

        screen.blit(self.surf, (map_cx + dx -self.rect.width*0.5, map_cy + dy -self.rect.height*0.5)) # +10 cause it is offsetted for some unknown reason
    def draw_for_pause_map(self, surf, scale):

        if self.entity:
            dx, dy = self.entity.x, self.entity.y
        else:
            dx, dy = self.x, self.y
        surf.blit(self.surf, (dx*0.04*scale+50-self.rect.width*0.5, dy*0.04*scale+200-self.rect.height*0.5))
        # лютейший піздец але інакше я хз як зробити, офсети ненормальні
    def remove(self):
        if self in map_objs:
            map_objs.remove(self)
    
    def delete(self):
        self.remove()


cops = set()

class Cop(Entity):
    def __init__(self, x, y, going_after=None, lvl=1):
        super().__init__(x, y)
        cops.add(self)
        if going_after is Player:
            self.map_obj = Map_obj(dark_blue_circle, entity=self)
        self.following = going_after
        self.aggresive = True
        self.aggresive_to = going_after
        self.aggresive_to_set = set()
        self.lvl = lvl
        self.unwantable = True 
        match self.lvl:
            case 1:
                self.colour = (64, 104, 201)
                self.weapon = Pistol(magazines=10)
            case 2:
                self.colour = (64, 104, 201)
                self.weapon = Pistol(magazines=10)
            case 3:
                self.colour = (64, 104, 201)
                self.weapon = Pistol(magazines=10)
            case 4:
                # 4 and above - SWAT with dark gear and rifles
                self.colour = (10, 10, 240)
                self.weapon = M4(magazines=10)
            case 5:
                self.colour = (10, 10, 240)
                self.weapon = M4(magazines=10)
    def stop_following(self, entity):
        self.goal = None
        self.goals.clear()
        if entity in self.aggresive_to_set:
            self.aggresive_to_set.remove(entity)
        self.aggresive_to = None
        self.following = None
        if len(self.aggresive_to_set) > 0:
            _next = next(iter(self.aggresive_to_set), None) # none if no more wanted
            self.aggresive_to = _next
            self.following = _next
            return
        if len(wanted) > 0:
            _next = next(iter(wanted), None)
            self.aggresive_to = _next
            self.following = _next
            return
                



class Cutscene:
    def __init__(self, scenario: Callable, on_end: Callable=lambda: True, restrict_movement=True): # do()...
        self.scenario = scenario
        self.restrict_movement = restrict_movement
        self.on_end = on_end
    def play(self):
        if self.restrict_movement:
            turn_on_player_ai()
        Player.cutscene = self
        self.scenario()
    def end(self):
        Player.cutscene = None
        turn_off_player_ai()
        if self.on_end:
            self.on_end()
    def skip(self):
        todo[:] = [obj for obj in todo if obj['sender'] != 'cutscene'] # щоб прибрались всі відкладені задачі від катсцени
        self.end()
        return
        # for index, obj in enumerate(todo.copy()):
        #    sender = obj['sender']
        #     if sender is self:
        #         todo.pop(index)
        # self.end()



def stop_cutscene():
    if Player.cutscene:
        Player.cutscene.end()

def skip_cutscene():
    if Player.cutscene:
        Player.cutscene.skip()


"""def temp():
    move_cam(10, 10, 2)
    do(lambda: person.say("yo"), 2)

start_cutscene = Cutscene(temp)"""


#def start_new_game():

#entities_set.clear()
#entities = {}

#start_cutscene.play()

initialized = True # TODO ADD A NEW GAME OPTION AND SET THIS TO FALSE



# Place blocks and doors from your init lists

map_surf = pygame.image.load("assets/map/map.png").convert()

pixel_colour_to_block_type = {
    (52, 107, 235): "water",
    (40, 40, 40): "road",
    (220, 220, 220): "light_road",
    (255, 255, 255): "light_road",
    (100, 100, 100): "",
    (145, 94, 39): "door_bottom",
    (110, 71, 29): "door_top",
    (156, 113, 67): "door_left",
    (110, 80, 48): "door_right",
    (70, 70, 70): "safe",
    (245, 195, 106): "sand",
    (69, 114, 42): "grass",
    (152, 162, 174): "metal_door_bottom",
    (155, 177, 185): "metal_door_top",
    (155, 200, 216): "metal_door_left",
    (109, 164, 184): "metal_door_right",
    (46, 74, 28): "tree",
}

def load_map():
    for x in range(WORLD_CELLS_X):
        for y in range(WORLD_CELLS_Y):

            pixel = map_surf.get_at((x, y))
            rgb = pixel.r, pixel.g, pixel.b

            if rgb == (0, 0, 0):
                continue

            block_type = pixel_colour_to_block_type.get(rgb, None)


            if block_type == "":
                Block(x, y)
                continue
            
            if block_type:
                Block(x, y, type=block_type)
                continue

            else: # if block_type == "custom" | None:
                Block(x, y, type=block_type, collideable=False, colour=rgb)

load_map()

update_minimap()

def on_quit():
    profiler.disable()

    # Створюємо об’єкт Stats
    stats = pstats.Stats(profiler)

    # Сортуємо по "cumtime" (сукупний час у функції + дочірні виклики)
    stats.sort_stats("cumtime")

    # Друкуємо топ-20 функцій
    stats.print_stats(20)

    stats.dump_stats("profile.prof")

# -------------------- Main loop --------------------

EVERY_10_SECONDS = pygame.USEREVENT + 1
pygame.time.set_timer(EVERY_10_SECONDS, 10000)



def update_goal_for_following_entities():
    for entity in entities_set:
        if not isinstance(getattr(entity, "following", None), Entity):
            continue
        entity.goto(entity.following)



def get_coord_near(near_to: "Entity", how_near: int = 20):
    """
    near_to: Entity — до кого шукати координати
    how_near: int — максимально близько в тайлах
    Повертає (x, y) у тайлах, що не колідеабельні
    """
    for _ in range(100):  # максимум 100 спроб, щоб уникнути зависання
        # Рандомний кут
        angle = random.uniform(0, 2 * math.pi)
        # Рандомна відстань від 1 до how_near
        radius = random.uniform(how_near-2, how_near+2)
        # Нові координати в тайлах
        new_x = int((near_to.x // TILE_SIZE) + math.cos(angle) * radius)
        new_y = int((near_to.y // TILE_SIZE) + math.sin(angle) * radius)
        
        # Перевірка на колізію
        b = get_block(new_x, new_y)
        if not b or not b.collideable:
            return new_x, new_y

    # fallback: повернути саму позицію, якщо не знайшли підходящу
    return int(near_to.x // TILE_SIZE), int(near_to.y // TILE_SIZE)

wanted_entities = set()

def spawn_cops_near_wanted():
    global wanted_entities
    wanted_entities = {entity for entity in entities_set if getattr(entity, "wanted_lvl", 0) > 0}
    for entity in wanted_entities:
        for attempt in range(entity.wanted_lvl): # спавнимо приблизно половину копів з кількості зірок
            if random.random() < 0.5:
                x, y = get_coord_near(entity, 20)
                cop = Cop(x, y, going_after=entity, lvl=entity.wanted_lvl)
                if random.random() < 0.2:
                    veh = Vehicle(x, y, type="police")
                    cop.enter(veh)
                    veh.honk()

def lower_wanted_lvl_for_all():
    for wanted in wanted_entities:
        if wanted.wanted_lvl > 2: # тільки 2 і менше зірки можуть спасти самі
            return
        else:
            wanted.criminality -= 500


px, py, mx, my = 0, 0, 0, 0


# Instantiate player and some NPCs
Player = Entity(114, 116)

Player.rifle = M4()
Player.submachine = MP5()
Player.pistol = Pistol()
Player.RPG = RPG()
Player.c4_placer = C4_placer()
Player.c4_detonator = C4_detonator()
Player.shotgun = Shotgun()

def turn_off_player_ai():
    Player.ai_update = lambda: None

def turn_on_player_ai():
    Player.ai_update = Entity.ai_update.__get__(Player, Entity)

turn_off_player_ai()

Player.onMission = False
Player.mission = None
Player.objective = None
Player.cutscene = None

Griz = Entity(123, 112, name='Рома "Гриз"')

veh = Vehicle(110, 110)

driver = Entity(110, 110, name="driver")

driver.enter_nearest_vehicle()

#driver.goto(143, 100)

overlay_colour((0, 0, 0), speed=2, start_fading_away_after=0)

def on_end():
    Player.goal = None
    Player.set_pos(117, 112)
    Player.goals = None
    Griz.set_pos(119, 112)
    Griz.goal = None
    Player.goals = None

def initial_cutscene_temp():
    #do_for(lambda: move_player(y=-1))
    after(4, lambda:Griz.goto(119, 112))
    Player.goto(117, 112)

    after(10, lambda:stop_cutscene())


initial_cutscene = Cutscene(initial_cutscene_temp, on_end)


initial_cutscene.play()




def main():

    while True:
        global px, py, time_now, dt, mx, my
        px, py = int(Player.x//TILE_SIZE), int(Player.y//TILE_SIZE)
        mx, my = pygame.mouse.get_pos()
        time_now = time.time() # щоб в фор лупі не обходити
        update_game_state()
        render()
        dt = Clock.tick(120) / 1000.0
        if Weapon_switch_menu_open:
            dt *= 0.2

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        on_quit()