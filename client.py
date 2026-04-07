# multiplayer.py
import sys
import socket
import threading
import json
import time
import pygame
import traceback

# Імпортуємо все з основного файлу гри
from main import *   # тут є render(), Entity, Player тощо

# ====================== МУЛЬТИПЛЕЄР ======================
SERVER_PORT = 12345
BUFFER_SIZE = 4096
running = True
sock = None
other_players = {}      # дані про інших гравців
self_name = ""

def receive_loop():
    global other_players
    while running:
        try:
            data, _ = sock.recvfrom(BUFFER_SIZE)
            msg = json.loads(data.decode('utf-8'))

            if msg["type"] == "game_state":
                other_players = msg.get("players", {})
            elif msg["type"] == "player_joined":
                print(f"Гравець {msg['player']['name']} приєднався")

        except:
            time.sleep(0.01)


def connect_to_server(server_address: str, player_name: str):
    global sock, self_name

    self_name = player_name

    # Розбір адреси
    if ':' in server_address:
        host, port = server_address.split(':')
        port = int(port)
    else:
        host = server_address
        port = SERVER_PORT

    print(f"Підключення до {host}:{port} як {player_name}...")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.1)

    # Надсилаємо CONNECT
    connect_msg = f"CONNECT:{player_name}".encode('utf-8')
    sock.sendto(connect_msg, (host, port))

    # Запускаємо потік отримання даних
    threading.Thread(target=receive_loop, daemon=True).start()
    print("✅ Підключено до мультиплеєру!")


def send_update():
    """Надсилає позицію, ротацію тощо"""
    if not sock:
        return
    try:
        update = {
            "x": Player.x,
            "y": Player.y,
            "rotation": Player.rotation if not Player.vehicle else Player.vehicle.angle,
            "hp": Player.hp,
            "color": Player.colour
        }
        msg = f"UPDATE:{json.dumps(update)}".encode('utf-8')
        sock.sendto(msg, (host, SERVER_PORT))   # host з connect_to_server
    except:
        pass


def main_multiplayer():
    global host, running

    if len(sys.argv) < 3:
        print("Використання: python multiplayer.py <server> <name>")
        print("Приклад: python multiplayer.py 127.0.0.1 Player1")
        input()
        sys.exit(1)

    server_input = sys.argv[1]
    player_name = sys.argv[2]

    if ':' in server_input:
        host, _ = server_input.split(':')
    else:
        host = server_input

    pygame.init()
    # screen, clock тощо вже є в main.py, тому просто підключаємось
    connect_to_server(server_input, player_name)

    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            # Надсилаємо оновлення кожні ~16мс (60 разів на секунду)
            if time.time() % 0.016 < 0.001:   # грубо 60 Hz
                send_update()

            # Рендеримо гру (твоя основна логіка)
            render()

            # Додаємо рендер інших гравців
            for pname, data in other_players.items():
                if pname == self_name:
                    continue
                # Малюємо інших гравців як сині кола з іменем
                px = data["x"] + cam[0]
                py = data["y"] + cam[1]
                pygame.draw.circle(screen, (0, 100, 255), (int(px), int(py)), 18)
                name_surf = FONT.render(data["name"], True, (255, 255, 255))
                screen.blit(name_surf, (px - name_surf.get_width()//2, py - 45))

            pygame.display.flip()
            Clock.tick(120)

    except Exception as e:
        print(f"Помилка в мультиплеєрі: {e}")
        traceback.print_exc()
    finally:
        running = False
        if sock:
            sock.close()
        pygame.quit()


if __name__ == "__main__":
    main_multiplayer()