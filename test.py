import socket
import threading
import tkinter as tk
import sys

HOST = "127.0.0.1"
PORT = 50500

def bring_to_front():
    root.deiconify()
    root.lift()
    root.focus_force()

def handle_messages():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen(1)
        while True:
            conn, _ = s.accept()
            conn.close()
            bring_to_front()

# Test ob Instanz schon läuft
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    sock.connect((HOST, PORT))
    # Es läuft schon → Nachricht schicken, Fenster öffnen
    sock.close()
    sys.exit(0)
except ConnectionRefusedError:
    # Noch keine Instanz → starte Server
    threading.Thread(target=handle_messages, daemon=True).start()

# GUI
root = tk.Tk()
root.title("ChatApp")
root.geometry("300x200")

tk.Label(root, text="Ich bin offen!").pack(expand=True)

root.mainloop()

while True:
    pass