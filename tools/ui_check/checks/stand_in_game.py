"""For the sound check: a window that, told to on stdin, turns white and plays the tone it was given."""
import os
import sys
import threading
import tkinter
import winsound

window = tkinter.Tk()
window.title("Stand-in game")
window.geometry("400x300+40+40")
window.attributes("-topmost", True)
window.configure(bg="black")


def flash():
    window.configure(bg="white")
    window.update()
    winsound.PlaySound(sys.argv[1], winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    window.after(300, lambda: window.configure(bg="black"))


def listen():
    for _ in sys.stdin:
        window.after(0, flash)
    window.after(0, window.destroy)


threading.Thread(target=listen, daemon=True).start()
window.after(200, lambda: print(os.getpid(), window.winfo_rootx(), window.winfo_rooty(), flush=True))
window.mainloop()
