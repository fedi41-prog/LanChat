# lanmsg.pyw
# LAN Messenger (Receiver + Sender)
# Usage:
#  - Receiver (doubleclick): lanmsg.pyw
#  - Sender (console): python lanmsg.pyw --send 192.168.1.42 "Hallo!"
#  - Or using pythonw: pythonw lanmsg.pyw --send 192.168.1.42 "Hallo!" (no console)

import socket
import threading
import sys
import queue
import tkinter as tk
from tkinter import scrolledtext

PORT = 5000
BUFFER = 8192
ENC = 'utf-8'

# GUI popup queue (thread-safe)
msg_queue = queue.Queue()

def server_thread(stop_event):
    """Server-Thread: akzeptiert Verbindungen und legt Nachrichten in msg_queue."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('0.0.0.0', PORT))
    srv.listen(5)
    srv.settimeout(1.0)
    while not stop_event.is_set():
        try:
            client, addr = srv.accept()
        except socket.timeout:
            continue
        except Exception:
            break
        with client:
            try:
                data = b''
                while True:
                    chunk = client.recv(BUFFER)
                    if not chunk:
                        break
                    data += chunk
                try:
                    text = data.decode(ENC, errors='replace').strip()
                except Exception:
                    text = "<nicht-dekodierbare-nachricht>"
                msg_queue.put((addr[0], text))
            except Exception:
                pass
    try:
        srv.close()
    except Exception:
        pass

# ---------- GUI ----------
class App(tk.Tk):
    def __init__(self, stop_event):
        super().__init__()
        self.stop_event = stop_event
        self.title("LAN Messenger (Receiver)")
        self.geometry("420x300")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Text area für Logs / empfangene Nachrichten
        self.log = scrolledtext.ScrolledText(self, state='disabled', wrap='word')
        self.log.pack(fill='both', expand=True, padx=6, pady=6)

        # Row für manuellen Senden (optional)
        frm = tk.Frame(self)
        frm.pack(fill='x', padx=6, pady=(0,6))
        tk.Label(frm, text="Send to IP:").pack(side='left')
        self.ip_ent = tk.Entry(frm, width=15)
        self.ip_ent.pack(side='left', padx=(4,6))
        self.msg_ent = tk.Entry(frm)
        self.msg_ent.pack(side='left', fill='x', expand=True, padx=(0,6))
        tk.Button(frm, text="Send", command=self.send_from_gui).pack(side='left')

        # Polling für neue Nachrichten
        self.after(200, self.check_queue)

    def on_close(self):
        self.stop_event.set()
        self.destroy()

    def log_message(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def show_popup(self, title, text):
        # Non-blocking popup: Toplevel mit OK-Button
        top = tk.Toplevel(self)
        top.title(title)
        top.attributes('-topmost', True)
        top.geometry("360x180")
        txt = scrolledtext.ScrolledText(top, wrap='word', height=8)
        txt.pack(fill='both', expand=True, padx=6, pady=6)
        txt.insert('1.0', text)
        txt.configure(state='disabled')
        btn = tk.Button(top, text="OK", command=top.destroy)
        btn.pack(pady=(0,6))

    def check_queue(self):
        while not msg_queue.empty():
            ip, text = msg_queue.get()
            summary = f"From {ip}: {text}"
            self.log_message(summary)
            self.show_popup(f"Nachricht von {ip}", text)
        if not self.stop_event.is_set():
            self.after(200, self.check_queue)

    def send_from_gui(self):
        ip = self.ip_ent.get().strip()
        text = self.msg_ent.get().strip()
        if not ip or not text:
            return
        threading.Thread(target=send_message, args=(ip, text), daemon=True).start()
        self.log_message(f"Sent to {ip}: {text}")
        self.msg_ent.delete(0, 'end')

# ---------- Sender ----------
def send_message(ip, text, port=PORT, timeout=4.0):
    try:
        with socket.create_connection((ip, port), timeout=timeout) as s:
            s.sendall(text.encode(ENC))
        return True, None
    except Exception as e:
        return False, str(e)

# ---------- CLI handling ----------
def cli_send_and_exit(args):
    if len(args) < 3:
        print("Usage: --send <IP> \"Nachricht\"")
        return 1
    ip = args[1]
    text = ' '.join(args[2:]).strip('"').strip("'")
    ok, err = send_message(ip, text)
    if ok:
        print("Nachricht gesendet.")
        return 0
    else:
        print("Fehler beim Senden:", err)
        return 2

# ---------- Main ----------
if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == '--send':
        # CLI send mode (prints to console) - if you run with pythonw.exe this will be silent
        sys.exit(cli_send_and_exit(sys.argv[1:]))
    else:
        # Receiver GUI mode
        stop_event = threading.Event()
        t = threading.Thread(target=server_thread, args=(stop_event,), daemon=True)
        t.start()
        app = App(stop_event)
        app.log_message(f"Listener on port {PORT}. Waiting for messages...")
        try:
            app.mainloop()
        finally:
            stop_event.set()
