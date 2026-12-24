"""Small desktop launcher for the fixed Folder to Film renderer."""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import threading
from pathlib import Path
from queue import SimpleQueue
from runtime import ROOT, ENV, PYTHON

BG = "#121821"
PANEL = "#1d2836"
EDIT = "#0d141e"
WHITE = "#fff5e3"
MINT = "#8de1cd"
SOFT = "#afbdce"
GOLD = "#ffd693"


def font(size, bold=False):
    return ("Segoe UI", -size, "bold" if bold else "normal")


def bootstrap():
    if Path(sys.prefix).resolve() == ENV.resolve():
        return
    if not PYTHON.exists() or not (ENV / "ready").exists():
        root = tk.Tk()
        root.title("Folder to Film")
        root.configure(bg=BG)
        root.geometry("650x260")
        tk.Label(
            root, text="Folder to Film", bg=BG, fg=WHITE, font=font(39, True)
        ).pack(pady=(34, 15))
        tk.Label(
            root,
            text="Installing Requests and Pillow in .venv",
            bg=BG,
            fg=MINT,
            font=font(24),
        ).pack()
        bar = ttk.Progressbar(root, length=420, mode="indeterminate")
        bar.pack(pady=25)
        bar.start()
        log = ENV.parent / "install.log"
        with log.open("w", encoding="utf8") as f:
            p = subprocess.Popen(
                [sys.executable, str(ROOT / "install.py")],
                cwd=ROOT,
                stdout=f,
                stderr=f,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )

            def poll():
                if p.poll() is None:
                    root.after(200, poll)
                else:
                    root.destroy()

            root.protocol("WM_DELETE_WINDOW", lambda: None)
            poll()
            root.mainloop()
        if p.returncode:
            messagebox.showerror(
                "Setup failed",
                "Check Python, network access and install.log in this folder.",
            )
            sys.exit(1)
        (ENV / "ready").touch()
    exe = PYTHON.with_name("pythonw.exe") if os.name == "nt" else PYTHON
    sys.exit(subprocess.call([str(exe), str(Path(__file__).resolve()), *sys.argv[1:]]))


if __name__ == "__main__":
    bootstrap()
import film
from provider import endpoint
from connect import discover
from PIL import Image, ImageTk


class UI:
    def __init__(self, root):
        self.root = root
        root.title("Folder to Film")
        root.configure(bg=BG)
        self.scale = min(
            1.0,
            (root.winfo_screenwidth() - 50) / 1136,
            (root.winfo_screenheight() - 94) / 660,
        )
        root.geometry(f"{self.n(1136)}x{self.n(660)}")
        root.resizable(False, False)
        self.path = ROOT / "settings.local.json"
        self.cfg = film.load(self.path) if self.path.exists() else {}
        self.busy = False
        self.frames = []
        self.folder = None
        self.offset = 0
        self.models = []
        self.jobs = SimpleQueue()
        self.base = tk.StringVar(
            value=self.cfg.get("base_url", "http://127.0.0.1:1234/v1")
        )
        self.server = tk.StringVar(
            value=self.cfg.get("comfy_url", "http://127.0.0.1:8188")
        )
        self.unload = tk.BooleanVar(value=False)
        self.model = tk.StringVar(value=self.cfg.get("model", ""))
        self.key = os.getenv("FTF_KEY_ENV", self.cfg.get("key_env", ""))
        self.note = tk.StringVar()
        self.connection = None
        self.result = None
        self.connect_view()
        self.tick()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def n(self, x):
        return round(x * self.scale)

    def close(self):
        if not self.busy or messagebox.askyesno(
            "Exit?", "An active ComfyUI job may continue after closing. Exit?"
        ):
            self.root.destroy()

    def tick(self):
        while not self.jobs.empty():
            self.jobs.get()()
        self.root.after(60, self.tick)

    def async_task(self, func, done):
        if self.busy:
            return
        self.busy = True

        def worker():
            try:
                result = func()
                self.jobs.put(lambda: finish(lambda: done(result)))
            except Exception as exc:
                text = str(exc)
                self.jobs.put(lambda: finish(lambda: self.fail(text)))

        def finish(cb):
            self.busy = False
            cb()

        threading.Thread(target=worker, daemon=True).start()

    def fail(self, msg):
        self.note.set("Check settings and try again.")
        messagebox.showerror("Folder to Film", msg[:950])

    def put(self, w, x, y, width, height):
        w.place(x=self.n(x), y=self.n(y), width=self.n(width), height=self.n(height))
        return w

    def label(
        self, text, x, y, w, height, size=24, col=WHITE, bg=BG, bold=False, **opts
    ):
        return self.put(
            tk.Label(
                self.root,
                text=text,
                font=font(self.n(size), bold),
                fg=col,
                bg=bg,
                anchor="w",
                **opts,
            ),
            x,
            y,
            w,
            height,
        )

    def btn(self, text, x, y, w, command, accent=False):
        def click():
            if self.busy:
                return
            try:
                command()
            except Exception as exc:
                self.fail(str(exc))

        return self.put(
            tk.Button(
                self.root,
                text=text,
                font=font(self.n(21), True),
                bg=MINT if accent else PANEL,
                fg=BG if accent else WHITE,
                activebackground=GOLD,
                activeforeground=BG,
                cursor="hand2",
                relief="flat",
                bd=0,
                command=click,
            ),
            x,
            y,
            w,
            52,
        )

    def entry(self, var, x, y, w):
        return self.put(
            tk.Entry(
                self.root,
                textvariable=var,
                bg=EDIT,
                fg=WHITE,
                insertbackground=MINT,
                bd=0,
                highlightthickness=1,
                highlightbackground="#41566c",
                highlightcolor=MINT,
                font=font(self.n(24)),
            ),
            x,
            y,
            w,
            56,
        )

    def header(self, caption):
        for child in self.root.winfo_children():
            child.destroy()
        self.frames = []
        self.label("Folder to Film", 42, 19, 460, 58, 38, WHITE, bold=True)
        self.label(caption, 42, 81, 1060, 42, 24, MINT, bold=True)
        self.label(
            "Pika H3 Flex    /    Ref2VA    /    6 steps",
            631,
            28,
            490,
            44,
            22,
            GOLD,
            bold=True,
        )
        self.note.set("")
        self.label(
            "",
            42,
            554,
            1066,
            92,
            20,
            SOFT,
            textvariable=self.note,
            wraplength=self.n(1038),
            justify="left",
        )

    def connect_view(self):
        self.header("Connections")
        self.label("API base URL", 45, 165, 274, 50, 28, WHITE, bold=True)
        self.api_entry = self.entry(self.base, 314, 162, 548)
        self.btn("Find models", 880, 164, 211, self.find, True)
        self.label("Vision model", 45, 254, 265, 50, 28, WHITE, bold=True)
        self.box = self.put(
            ttk.Combobox(
                self.root,
                state="readonly",
                textvariable=self.model,
                values=self.models,
                font=font(self.n(24)),
            ),
            314,
            251,
            777,
            56,
        )
        self.label("ComfyUI", 45, 342, 270, 50, 28, WHITE, bold=True)
        self.comfy_entry = self.entry(self.server, 314, 340, 777)
        self.toggle = self.put(
            tk.Checkbutton(
                self.root,
                text="Unload LM before H3   /   local LM Studio only",
                variable=self.unload,
                font=font(self.n(22), True),
                anchor="w",
                bg=BG,
                fg=MINT,
                activebackground=BG,
                activeforeground=WHITE,
                selectcolor=EDIT,
                cursor="hand2",
                bd=0,
            ),
            314,
            409,
            774,
            47,
        )
        self.btn("Check connection", 314, 471, 313, self.check, True)
        self.btn("Choose folder", 647, 471, 255, self.choose)
        self.note.set(
            "Start your OpenAI-compatible server with a vision model that supports structured output."
        )

    def find(self):
        base = endpoint(self.base.get().strip()).removesuffix("/chat/completions")
        if not base.endswith("/v1") and base.count("/") == 2:
            base += "/v1"
        self.base.set(base)
        self.note.set("Looking for models ...")

        def show(ids):
            self.models = ids
            self.box.configure(values=ids)
            self.model.set(ids[0] if ids else "")
            self.note.set(
                "Select a model and check the connection."
                if ids
                else "Load a vision model on your server first."
            )

        self.async_task(lambda: discover(base, self.key), show)

    def cfg_now(self):
        return dict(
            base_url=endpoint(self.base.get().strip()),
            model=self.model.get(),
            mode="schema",
            key_env=self.key,
            comfy_url=endpoint(self.server.get().strip()),
        )

    def check(self):
        if any(
            k in os.environ for k in ("OPENAI_MODEL", "OPENAI_BASE_URL", "COMFY_URL")
        ):
            raise ValueError(
                "Clear model and server environment overrides before desktop setup."
            )
        cfg = self.cfg_now()
        self.note.set("Checking model, FFmpeg and H3 files ...")

        def action():
            if cfg["model"] not in discover(cfg["base_url"], self.key):
                raise ValueError("Find models and choose an available model.")
            film.preflight(cfg["comfy_url"], film.pika_graph())
            return cfg

        def save(c):
            if (
                self.cfg
                and self.cfg != c
                and not messagebox.askyesno(
                    "Save connection?", "Replace these local connection settings?"
                )
            ):
                return
            film.save(self.path, c)
            self.cfg = self.connection = c
            self.note.set(
                "Connected    /    "
                + c["model"]
                + "    /    H3 nodes and model files ready"
            )

        self.async_task(action, save)

    def choose(self):
        p = filedialog.askdirectory(
            title="Choose a keyframe folder",
            initialdir=str(self.folder or ROOT),
            mustexist=True,
        )
        if p:
            self.open_folder(p)

    def open_folder(self, p):
        folder = Path(p).resolve()
        pairs = film.scan(folder)
        people = film.cast(folder)
        self.folder, self.pairs, self.people = folder, pairs, people
        self.offset = 0
        self.result = None
        self.gallery()

    def gallery(self):
        self.header(
            self.folder.name
            + "    /    "
            + str(sum(len(p.paths) for p in self.pairs))
            + " images"
        )
        self.btn("Connections", 894, 80, 196, self.connect_view)
        step = 6 if len(self.pairs[0].paths) == 1 else 3
        for j, pair in enumerate(self.pairs[self.offset : self.offset + step]):
            for i, path in enumerate(pair.paths):
                x = 43 + (j % 3) * 353
                y = 144 + (j // 3 if step == 6 else i) * 183
                with Image.open(path) as im:
                    im.thumbnail((self.n(329), self.n(175)))
                    ph = ImageTk.PhotoImage(im)
                self.frames.append(ph)
                card = self.put(
                    tk.Label(self.root, image=ph, bg=PANEL, cursor="hand2"),
                    x,
                    y,
                    330,
                    175,
                )
                card.bind("<Button-1>", lambda e, s=pair: self.detail(s))
                name = pair.number if step == 6 else pair.number + "_" + "AB"[i]
                tag = self.label(name, x + 7, y + 7, 78, 34, 21, GOLD, EDIT, True)
                tag.bind("<Button-1>", lambda e, s=pair: self.detail(s))
        self.btn("Change folder", 43, 520, 198, self.choose)
        if len(self.pairs) > step:
            self.btn("Previous", 255, 520, 136, lambda: self.page(-step))
            self.btn("Next", 406, 520, 105, lambda: self.page(step))
        self.btn("Plan only", 651, 520, 177, lambda: self.run(True))
        self.btn("Make film", 845, 520, 244, lambda: self.run(False), True)
        self.note.set(
            "Click an image to see its filename. The agent plans the cuts and timing."
        )

    def detail(self, s):
        self.header("Frame " + s.number + "    /    " + self.folder.name)
        for i, path in enumerate(s.paths):
            with Image.open(path) as im:
                im.thumbnail((self.n(508), self.n(277)))
                ph = ImageTk.PhotoImage(im)
            self.frames.append(ph)
            self.put(
                tk.Label(self.root, image=ph, bg=PANEL),
                (312 if len(s.paths) == 1 else 42 + i * 540),
                144,
                510,
                277,
            )
            self.label(
                s.number if len(s.paths) == 1 else s.number + "_" + "AB"[i],
                (322 if len(s.paths) == 1 else 52 + i * 540),
                155,
                86,
                43,
                24,
                GOLD,
                EDIT,
                True,
            )
        self.label(
            s.paths[0].name,
            42,
            434,
            1058,
            94,
            28,
            WHITE,
            wraplength=self.n(1048),
            justify="left",
        )
        self.btn("All images", 42, 536, 187, self.gallery, True)
        self.label(
            "Agent timing" if not s.frames else f"{s.frames / 24:.2f} seconds",
            268,
            537,
            297,
            48,
            22,
            MINT,
        )

    def page(self, n):
        self.offset = max(
            0, min(self.offset + n, abs(n) * ((len(self.pairs) - 1) // abs(n)))
        )
        self.gallery()

    def run(self, plan):
        if self.connection != self.cfg_now():
            self.connect_view()
            self.note.set("Check the connection, then choose the folder again.")
            return
        swap = self.unload.get() and not plan
        if not messagebox.askokcancel(
            "Plan shots" if plan else "Make film",
            f"Send keyframes, names and matching reference images to {self.base.get()}?"
            + (f" Unload {self.model.get()} before H3?" if swap else "")
            + (
                ""
                if plan
                else f" Render with images and any voice references on {self.server.get()}?"
            ),
        ):
            return

        def action():
            if film.load(self.path) != self.connection:
                raise ValueError("Check connection again.")
            old = film.show

            def report(k, msg):
                self.jobs.put(lambda: self.note.set(k + "    " + msg))

            film.show = report
            try:
                return film.make_film(self.folder, plan_only=plan, unload_lm=swap)
            finally:
                film.show = old

        def done(path):
            if plan:
                self.note.set(f"{path.parent.parent.name}/{path.parent.name}    /    Open a shot folder and read prompt.json")
            else:
                self.note.set("Saved    /    " + str(path.name))
            if os.name == "nt":
                os.startfile(str(path.parent if plan else path))

        self.async_task(action, done)


if __name__ == "__main__":
    win = tk.Tk()
    app = UI(win)
    if len(sys.argv) > 1:
        app.open_folder(sys.argv[1])
    win.mainloop()
