"""Live demo. Double-click START_DEMO.cmd, choose the noise level, press Run."""
import threading
import tkinter as tk
from tkinter import filedialog, ttk
import numpy as np
from PIL import Image, ImageTk
from codes import Hamming74, LDPC, Uncoded
from uep import (HAMMING_MENU, P_GRID, ROOT, allocate, hamming_ber, ldpc_ber,
                 ldpc_menu, psnr, ssim, to_planes, transmit)

BG, CARD, INK, MUTED, BLUE, ORANGE = "#ffffff", "#f4f4f2", "#191919", "#666666", "#257de0", "#c8500f"
TILE = 200


class Demo:
    def __init__(self, root):
        self.root, self.menu, self.done = root, None, []
        root.title("ERROR 404 - Unequal Error Protection for images")
        root.configure(bg=BG)
        self.image = np.array(Image.open(ROOT / "images" / "mars.png"))
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=16, pady=(12, 4))
        self.choice = ttk.Combobox(bar, values=["mars", "flood", "cameraman", "moon", "coins", "Open a file..."],
                                   state="readonly", width=14, font=("Segoe UI", 12))
        self.choice.set("mars")
        self.choice.bind("<<ComboboxSelected>>", self.pick)
        self.choice.pack(side="left")
        tk.Label(bar, text="   Channel error p =", bg=BG, fg=INK, font=("Segoe UI", 13)).pack(side="left")
        self.index = tk.IntVar(value=P_GRID.index(0.05))
        self.p_label = tk.Label(bar, bg=BG, fg=INK, font=("Segoe UI", 15, "bold"), width=6)
        self.p_label.pack(side="left")
        tk.Scale(bar, from_=0, to=len(P_GRID) - 1, variable=self.index, orient="horizontal", showvalue=False,
                 length=300, bg=BG, highlightthickness=0, command=self.moved).pack(side="left", padx=8)
        self.button = tk.Button(bar, text="Run", command=self.run, bg=BLUE, fg="white", relief="flat",
                                font=("Segoe UI", 13, "bold"), padx=24)
        self.button.pack(side="left", padx=8)
        self.status = tk.Label(bar, bg=BG, fg=MUTED, font=("Segoe UI", 11))
        self.status.pack(side="left", padx=8)
        grid = tk.Frame(root, bg=BG)
        grid.pack(padx=10, pady=4)
        self.tiles = []
        names = [("Original", INK), ("Hamming (7,4) - equal", ORANGE), ("Hamming - UEP", ORANGE),
                 ("No coding", INK), ("LDPC (896,512) - equal", BLUE), ("LDPC - UEP", BLUE)]
        for i, (name, color) in enumerate(names):
            f = tk.Frame(grid, bg=CARD, padx=8, pady=6)
            f.grid(row=i // 3, column=i % 3, padx=6, pady=5)
            tk.Label(f, text=name, bg=CARD, fg=color, font=("Segoe UI", 12, "bold")).pack()
            pic = tk.Label(f, bg=CARD)
            pic.pack()
            text = tk.Label(f, bg=CARD, fg=INK, font=("Segoe UI", 11), width=38)
            text.pack()
            self.tiles.append((pic, text))
        self.profile = tk.Label(root, bg=BG, fg=INK, font=("Consolas", 11), justify="left")
        self.profile.pack(padx=16, pady=(2, 10))
        root.bind("<Return>", lambda _: self.run())
        self.moved()
        self.clear()

    def moved(self, _=None):
        self.p_label["text"] = f"{P_GRID[self.index.get()]:g}"

    def pick(self, _):
        name = self.choice.get()
        path = ROOT / "images" / f"{name}.png"
        if name == "Open a file...":
            path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp")])
            if not path:
                return
        im = Image.open(path).convert("L")
        s = min(im.size)
        a, b = (im.width - s) // 2, (im.height - s) // 2
        self.image = np.array(im.crop((a, b, a + s, b + s)).resize((256, 256), Image.LANCZOS))
        self.clear()

    def show(self, i, image, text):
        photo = ImageTk.PhotoImage(Image.fromarray(image).resize((TILE, TILE), Image.NEAREST))
        self.tiles[i][0].configure(image=photo)
        self.tiles[i][0].photo = photo
        self.tiles[i][1]["text"] = text

    def clear(self):
        for i in range(1, 6):
            self.show(i, np.full((256, 256), 235, np.uint8), "")
        self.show(0, self.image, "256 x 256, 8 bits per pixel")
        self.profile["text"] = "\n\n"
        self.status["text"] = "Press Run"

    def run(self):
        if self.button["state"] == "disabled":
            return
        self.button["state"] = self.choice["state"] = "disabled"
        self.clear()
        self.status["text"] = "Transmitting..."
        self.done = []
        threading.Thread(target=self.work, args=(self.image, P_GRID[self.index.get()]), daemon=True).start()
        self.poll()

    def work(self, image, p):             # background thread: no tkinter calls here
        try:
            if self.menu is None:
                self.menu = ldpc_menu()
            uh = allocate(HAMMING_MENU, hamming_ber(p))
            ul = allocate(self.menu, ldpc_ber(p))
            names = lambda o: "".join(f"{c.name.replace('LDPC', ''):^12}" for c in o)
            self.done.append(("profile", "bit-plane    " + "".join(f"{s:^12}" for s in
                              ("7 (MSB)", 6, 5, 4, 3, 2, 1, "0 (LSB)"))
                              + f"\nHamming UEP  {names(uh)}\nLDPC UEP     {names(ul)}"))
            rng = np.random.default_rng()
            for i, o in ((3, [Uncoded()] * 8), (1, [Hamming74()] * 8), (2, uh),
                         (4, [LDPC(896, 512)] * 8), (5, ul)):
                out, planes, sent = transmit(image, o, p, rng)
                ber = (planes != to_planes(image)).mean()
                self.done.append((i, out, f"PSNR {psnr(image, out):.1f} dB   SSIM {ssim(image, out):.3f}\n"
                                          f"BER {ber:.1e}   {sent:,} bits sent"))
            self.done.append(("end", "Done"))
        except Exception as error:
            self.done.append(("end", f"Error: {error}"))

    def poll(self):
        while self.done:
            item = self.done.pop(0)
            if item[0] == "profile":
                self.profile["text"] = item[1]
            elif item[0] == "end":
                self.status["text"] = item[1]
                self.button["state"] = "normal"
                self.choice["state"] = "readonly"
                return
            else:
                self.show(*item)
        self.root.after(100, self.poll)


if __name__ == "__main__":
    window = tk.Tk()
    Demo(window)
    window.mainloop()
