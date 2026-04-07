# server.py - UDP Мультиплеєр сервер
import socket
import json
import time
import threading

HOST = "0.0.0.0"
PORT = 12345

# Стан гри для мультиплеєру
players = {}      # {player_name: {"x": float, "y": float, "rotation": float, "hp": int, "color": [r,g,b], "name": str}}
clients = {}      # {addr: player_name}

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((HOST, PORT))

print(f"🚀 UDP Мультиплеєр сервер запущено на {HOST}:{PORT}")

def broadcast(data: dict, exclude_addr=None):
    """Надсилає дані всім клієнтам крім exclude_addr"""
    try:
        msg = json.dumps(data).encode('utf-8')
        for addr in list(clients.keys()):
            if addr != exclude_addr:
                sock.sendto(msg, addr)
    except:
        pass


def server_loop():
    while True:
        try:
            data, addr = sock.recvfrom(4096)
            message = data.decode('utf-8').strip()

            if message.startswith("CONNECT:"):
                player_name = message[8:]
                clients[addr] = player_name
                players[player_name] = {
                    "x": 114 * 50 + 25,
                    "y": 116 * 50 + 25,
                    "rotation": 0,
                    "hp": 100,
                    "color": [255, 255, 100],
                    "name": player_name
                }
                print(f"[+] {player_name} підключився з {addr}")

                broadcast({
                    "type": "player_joined",
                    "player": players[player_name]
                })

            elif message.startswith("UPDATE:"):
                try:
                    update_data = json.loads(message[7:])
                    player_name = clients.get(addr)
                    if player_name and player_name in players:
                        players[player_name].update(update_data)
                        players[player_name]["last_update"] = time.time()

                        # Надсилаємо всім новий стан
                        broadcast({
                            "type": "game_state",
                            "players": players
                        }, exclude_addr=addr)

                except json.JSONDecodeError:
                    pass

        except Exception as e:
            print(f"Server error: {e}")


if __name__ == "__main__":
    try:
        server_loop()
    except KeyboardInterrupt:
        print("\nСервер зупинено.")