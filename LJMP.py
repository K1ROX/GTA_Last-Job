"""a multiplayer client using tkinter for the GUI that launches the multiplayer.py script passing adress of chosen server and player name as arguments
the multiplayer.py script will then connect to the server and start the game
there will be 2 main panels: local and internet
the local panel will have a button to start a local game and a button to connect to the chosen local server
basically we will copy samp style multiplayer menu but in tkinter and with the option to connect to local servers as well as internet servers
"""

from tkinter import *
from tkinter import messagebox
import subprocess

window = Tk()

screen_width = window.winfo_screenwidth()
screen_height = window.winfo_screenheight()

WIDTH, HEIGHT = 1000, 720

x = (screen_width // 2) - (WIDTH // 2)
y = (screen_height // 2) - (HEIGHT // 2)

window.title("LJMP Client 0.1")
window.geometry(f'{WIDTH}x{HEIGHT}+{x}+{y}')
window.configure(bg="#d1d1d1")


username_label = Label(window, text="Username:", bg="#d1d1d1", font=("Arial", 14))
username_label.place(x=400, y=10)

username_input = Entry(window, font=("Arial", 14))
username_input.place(x=400, y=40)

username = username_input.get()

def connect():
    username = username_input.get()
    if not username:
        # pop a message box saying that the username is required
        messagebox.showerror("Error", "Username is required")
        return

    ip_adress = adress_input.get()
    if not ip_adress:
        messagebox.showerror("Error", "IP address is required")
        return
    direct_connect_window.destroy()

    # launch the client.py script passing the username and ip adress as arguments
    # pop errors in a messagebox
    result = subprocess.run(
        ["python", "client.py", ip_adress, username],
        check=False,                    # <--- Змінили на False
        capture_output=True,
        text=True,
        timeout=30
    )

    error_text = (result.stderr or result.stdout or "You finished playing").strip()
    messagebox.showerror("Error:", error_text)

connect_btn = Button(window, text="Connect", font=("Arial", 14), command=connect)
connect_btn.place(x=400, y=650)

def direct_connect():
    global direct_connect_window, adress_input
    # pop a new window to enter the server address
    direct_connect_window = Toplevel(window)
    direct_connect_window.configure(bg="#d1d1d1")

    x = (screen_width // 2) - (400 // 2)
    y = (screen_height // 2) - (200 // 2)

    direct_connect_window.geometry(f"400x200+{x}+{y}")

    adress_label = Label(direct_connect_window, text="Server Address:", bg="#d1d1d1", font=("Arial", 14))
    adress_label.place(x=10, y=10)

    adress_input = Entry(direct_connect_window, font=("Arial", 14))
    adress_input.place(x=10, y=40)

    connect_direct_btn = Button(direct_connect_window, text="Connect", font=("Arial", 14), command=connect)
    connect_direct_btn.place(x=150, y=150)

direct_connect_btn = Button(window, text="Direct Connect", font=("Arial", 14), command=direct_connect)
direct_connect_btn.place(x=500, y=650)



window.mainloop()