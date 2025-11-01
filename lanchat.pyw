# lanchat.pyw
# Peer-to-Peer LAN Chat
# Verwendung: Doppelklick zum Starten (keine Konsole)

import socket
import threading
import time
import tkinter as tk
from tkinter import simpledialog, scrolledtext
import queue
import sys
import os

# ----------------- Einstellungen -----------------
UDP_PORT = 5001
BUFFER = 4096
ENC = 'utf-8'

HOST = "127.0.0.1"
PORT = 50500

# ----------------- Benutzername -----------------
#root = tk.Tk()
#root.withdraw()  # verstecke Hauptfenster für Dialog
#username = simpledialog.askstring("Benutzername", "Wie möchtest du heißen?", parent=root)
#if not username:
#    username = "User"
#
#root.destroy()

username =  os.getlogin()

# ----------------- GUI -----------------
msg_queue = queue.Queue()
new_message = False

class ChatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        global new_message
        new_message = False
        self.running = False
        self.title(f"LAN Chat - {username}")
        self.geometry("500x500")
        self.configure(bg="#f0f0f0")

        # Chat-Log
        self.chat_log = scrolledtext.ScrolledText(self, state='disabled', wrap='word', bg="white")
        self.chat_log.pack(fill='both', expand=True, padx=6, pady=6)

        # Eingabe & Senden
        frm = tk.Frame(self, bg="#f0f0f0")
        frm.pack(fill='x', padx=6, pady=(0,6))
        self.msg_entry = tk.Entry(frm)
        self.msg_entry.pack(side='left', fill='x', expand=True, padx=(0,6))
        self.msg_entry.bind("<Return>", self.send_message)
        self.send_btn = tk.Button(frm, text="Senden", command=self.send_message)
        self.send_btn.pack(side='left')

        # Polling für eingehende Nachrichten
        self.after(100, self.check_queue)

    def append_message(self, msg):
        self.chat_log.configure(state='normal')
        self.chat_log.insert('end', msg + "\n")
        self.chat_log.see('end')
        self.chat_log.configure(state='disabled')

    def check_queue(self):
        while not msg_queue.empty():
            # Nachrichten schon in Serverthread gepackt -> nur GUI aktualisieren
            self.append_message(msg_queue.get_nowait())
        self.after(100, self.check_queue)

    def send_message(self, event=None):
        text = self.msg_entry.get().strip()
        if not text:
            return
        full_msg = f"{username}: {text}"
        broadcast_message(full_msg)
        #self.append_message(full_msg)
        self.msg_entry.delete(0, 'end')

    def mainloop(self, *args, **kwargs):
        global new_message
        self.running = True
        try:
            return super().mainloop(*args, **kwargs)
        finally:
            self.running = False
            new_message = False
# ----------------- Netzwerk -----------------
def broadcast_message(message):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        sock.sendto(message.encode(ENC), ('<broadcast>', UDP_PORT))
    except Exception as e:
        print("Fehler beim Senden:", e)
    finally:
        sock.close()



def listen_thread():
    global new_message
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', UDP_PORT))
    while True:
        try:
            data, addr = sock.recvfrom(BUFFER)
            msg = data.decode(ENC, errors='replace')
            print(msg)
            # Eigene Nachrichten ignorieren
            #if not msg.startswith(username + ":"):
            msg_queue.put(msg)
            if not app.running:
                new_message = True
        except Exception:
            continue

# ----------------- Main -----------------
def handle_messages():
    global new_message
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen(1)
        while True:
            conn, _ = s.accept()
            conn.close()
            new_message = True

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




listener = threading.Thread(target=listen_thread, daemon=True)
listener.start()

while True:

    app = ChatApp()
    app.mainloop()

    time.sleep(1.5)

    while not new_message: pass

    app.mainloop()

