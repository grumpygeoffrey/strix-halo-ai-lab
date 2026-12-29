import tkinter as tk
from tkinter import ttk, messagebox
import sys
import ctypes
import datetime as dt
import threading
import math
import msvcrt
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meter as m
from meter import D, load, atomic

import themes
import re

BG = "#111b23"
FG = "#f2f5ee"
DIM = "#a9bdc8"
PANEL = "#21313d"
ACC = "#79e5bf"
SUN = "#ffca81"
INK = "#082b25"
FONT = "Segoe UI"
TITLE = "Local AI Token Meter"


def text(p, s="", size=10, c=None, b=False, **kw):
    return tk.Label(
        p, text=s, bg=BG, fg=c or FG, font=(FONT, size, "bold" if b else "normal"), **kw
    )


def btn(p, s, fn):
    return tk.Button(
        p,
        text=s,
        command=fn,
        bg=PANEL,
        fg=FG,
        activebackground=ACC,
        activeforeground=INK,
        relief="flat",
        bd=0,
        padx=10,
        pady=5,
        cursor="hand2",
        font=(FONT, 10),
    )


def line(p):
    f = tk.Frame(p, bg=BG)
    f.pack(fill="x", pady=3)
    return f


def tot(rows, i):
    return sum(r[i] for r in rows)


def n(v):
    return f"{v:,}"


def local(r):
    return r[1] in m.ENGINES


class App:
    def __init__(self, w):
        self.demo = "--demo" in sys.argv
        self.w = w
        w.title(TITLE + (" · Demo" if self.demo else ""))
        w.resizable(False, False)
        self.cfg = {} if self.demo else load(D / "settings.json", {})
        self.back = 0
        self.kind = "Month"
        self.busy = False
        self.win = None
        self.pinned = self.cfg.get("pin", False)
        self.rates = self.cfg.get("rates", [1, 4, 100, 0.30])
        self.items = {}
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<F5>", lambda e: self.refresh())
        self.data = (
            m.demo()
            if self.demo
            else load(m.view, {"rows": [], "time": 0, "profiles": 0})
        )
        palette = themes.DEFAULT
        if not self.demo:
            try:
                with (D / "theme.json").open("rb") as stream:
                    palette = themes.decode(stream.read(8193))
            except (OSError, ValueError):
                pass
        self.build(palette)
        self.tick()

    def build(self, palette):
        global BG, FG, DIM, PANEL, ACC, SUN, INK, FONT
        w = self.w
        self.palette = themes.validate(palette)
        BG, FG, DIM, PANEL, ACC, SUN, INK, FONT = (
            self.palette[k] for k in themes.DEFAULT
        )
        w.configure(bg=BG)
        style = ttk.Style(w)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=BG,
            fieldbackground=BG,
            foreground=FG,
            rowheight=29,
            borderwidth=0,
            font=(FONT, 10),
        )
        style.configure(
            "Treeview.Heading",
            background=PANEL,
            foreground=ACC,
            font=(FONT, 10, "bold"),
            padding=6,
        )
        style.map("Treeview", background=[("selected", PANEL)])
        style.map("Treeview", foreground=[("selected", FG)])
        self.bridge = self.palette.get("layout") == "bridge"
        self.frame = f = tk.Frame(
            w, bg=BG, padx=0 if self.bridge else 16, pady=0 if self.bridge else 12
        )
        f.pack(fill="both")
        if self.bridge:
            self.bridge_build()
        else:
            h = line(f)
            text(
                h,
                "TOKEN METER     /     DEMO"
                if self.demo
                else "LOCAL AI   /   TOKEN METER",
                10,
                ACC,
                True,
            ).pack(side="left")
            self.pin = btn(h, "", self.toggle)
            self.pin.pack(side="right")
            self.pinstate()
            btn(h, "Theme", self.editor).pack(side="right", padx=5)
            h = line(f)
            for k in ("Day", "Week", "Month"):
                x = btn(h, k, lambda k=k: self.select(k))
                x.pack(side="left", padx=(0, 4))
                self.items[k] = x
            self.next = btn(h, "›", lambda: self.move(-1))
            self.next.pack(side="right")
            btn(h, "‹", lambda: self.move(1)).pack(side="right", padx=3)
            self.when = text(f, "", 10, DIM)
            self.when.pack(anchor="w", pady=(5, 0))
            self.chart = tk.Canvas(f, width=349, height=58, bg=BG, highlightthickness=0)
            self.chart.pack(fill="x", pady=4)
            self.cells = []
            for title, color in [
                ("Local output", ACC),
                ("Cloud output", SUN),
                ("Local input · known", FG),
                ("Cloud input", FG),
            ]:
                h = line(f)
                text(h, title, 10, color).pack(side="left")
                v = text(h, "", 14 if "output" in title else 11, color, True)
                v.pack(side="right")
                self.cells.append(v)
            self.note = text(f, "", 9, DIM)
            self.note.pack(anchor="w")
            h = line(f)
            btn(h, "Expand", self.details).pack(side="left")
            btn(h, "Rates", self.settings).pack(side="left", padx=5)
            btn(h, "Sources", self.sources).pack(side="left")
            btn(h, "Refresh", self.refresh).pack(side="right")
            self.status = text(f, "", 9, DIM)
            self.status.pack(anchor="w")
            self.paint()
        w.update_idletasks()
        sw = w.winfo_screenwidth()
        sh = w.winfo_screenheight()
        x, y = self.cfg.get("pos", [sw - w.winfo_width() - 32, 80])
        w.geometry(
            f"+{max(0, min(x, sw - w.winfo_width() - 12))}+{max(30, min(y, sh - w.winfo_height() - 65))}"
        )

    def bridge_build(self):
        c = self.chart = tk.Canvas(
            self.frame, width=470, height=448, bg=BG, highlightthickness=0
        )
        c.pack()
        self.w.attributes("-topmost", self.pinned)
        self.controls = {}

        def control(name, x, y, width, fn, color):
            b = tk.Button(
                c,
                text=name.upper(),
                bg=color,
                fg=INK,
                activebackground=FG,
                activeforeground=INK,
                bd=0,
                highlightthickness=0,
                relief="flat",
                cursor="hand2",
                command=fn,
                font=(FONT, -16, "bold"),
                padx=0,
                pady=0,
            )
            b.place(x=x, y=y, width=width, height=28)
            self.controls[name] = b

        for i, k in enumerate(("Day", "Week", "Month")):
            control(k, 94 + 74 * i, 56, 70, lambda k=k: self.select(k), SUN)
        control("‹", 318, 56, 36, lambda: self.move(1), DIM)
        control("›", 358, 56, 36, lambda: self.move(-1), DIM)
        control("Pin", 398, 56, 59, self.toggle, SUN)
        for i, (k, fn, col) in enumerate(
            [
                ("Expand", self.details, ACC),
                ("Rates", self.settings, SUN),
                ("Sources", self.sources, DIM),
                ("Refresh", self.refresh, ACC),
                ("Theme", self.editor, SUN),
            ]
        ):
            control(k, 94 + 73 * i, 387, 69, fn, col)
        self.status = text(c, "", 9, DIM)
        self.status.place(x=90, y=419, width=370, height=23)
        self.paint()

    def bridge_draw(self, pairs, days):
        c = self.chart
        c.delete("all")
        hot = "#f1845a"
        rose = "#de849e"

        def rect(x, y, r, b, col):
            c.create_rectangle(x, y, r, b, outline="", fill=col)

        def label(x, y, s, color, size=15, anchor="w"):
            item = c.create_text(
                x, y, text=s, font=(FONT, -size, "bold"), fill=color, anchor=anchor
            )
            return item

        def pill(x, y, w, h, col):
            for i in [x, x + w - h]:
                c.create_oval(i, y, i + h, y + h, fill=col, outline="")
            rect(x + h / 2, y, x + w - h / 2, y + h, col)

        def elbow(y, flip, col):
            # rounded outer and inner rail corners
            sign = -1 if flip else 1

            def bar(x, a, w, b, fill):
                rect(x, y + sign * a, w, y + sign * b, fill)

            def disk(x, a, d, fill):
                c.create_oval(
                    x, y + sign * a, x + d, y + sign * (a + d), outline="", fill=fill
                )

            disk(10, 0, 56, col)
            bar(38, 0, 165, 11, col)
            bar(10, 28, 83, 60, col)
            bar(38, 0, 101, 28, col)
            disk(83, 11, 36, BG)
            bar(101, 11, 166, 35, BG)

        elbow(11, False, ACC)
        elbow(179, True, SUN)
        elbow(186, False, hot)
        elbow(438, True, ACC)
        rect(88, 427, 165, 438, BG)
        rect(10, 75, 83, 115, rose)
        rect(10, 250, 83, 298, ACC)
        rect(10, 302, 83, 374, SUN)
        for y, title in [
            (49, "01  /  LOG"),
            (96, "02  /  IN"),
            (141, "03  /  OUT"),
            (223, "04  /  NET"),
            (275, "05  /  CPU"),
            (344, "06  /  I/O"),
            (399, "07  /  SYS"),
        ]:
            label(77, y, title, INK, 14, "e")
        rect(168, 11, 202, 22, rose)
        rect(206, 11, 227, 22, DIM)
        pill(425, 11, 33, 12, ACC)
        label(415, 19, "TOKEN TELEMETRY", ACC, 24, "e")
        label(94, 39, "BRIDGE    /    " + ("DEMO" if self.demo else "LIVE"), DIM, 15)
        label(457, 39, self.range, FG, 15, "e")
        for k in ("Day", "Week", "Month"):
            self.controls[k].config(bg=ACC if k == self.kind else SUN)
        self.controls["›"].config(
            state="normal" if self.back else "disabled", disabledforeground=PANEL
        )
        self.controls["Pin"].config(text="UNPIN" if self.pinned else "PIN")
        for x, w, col in [
            (169, 54, DIM),
            (227, 154, ACC),
            (385, 17, rose),
            (406, 52, SUN),
        ]:
            rect(x, 168, x + w, 179, col)
            rect(x, 186, x + w, 197, hot if col == ACC else col)
        for y in [96, 119, 142]:
            rect(94, y, 457, y + 1, PANEL)
        high = max(1, max(map(sum, pairs)))
        dx = 362 / len(pairs)
        for i, (lo, cl) in enumerate(pairs):
            base = 143
            for v, col in [(lo, ACC), (cl, SUN)]:
                if v:
                    h = v * 47 / high
                    rect(95 + i * dx, base - h, 95 + (i + 1) * dx - 2, base, col)
                    base -= h
        label(94, 155, days[0][5:], DIM, 13)
        label(
            275,
            155,
            "14-DAY OUTPUT" if self.kind == "Day" else "DAILY OUTPUT",
            FG,
            13,
            "center",
        )
        label(457, 155, days[-1][5:], DIM, 13, "e")
        left = tot(self.x, 5)
        right = tot(self.y, 5)
        allout = left + right
        share = left / allout if allout else 0
        for i in range(32):
            col = (ACC if i < round(32 * share) else SUN) if allout else PANEL
            c.create_arc(
                103,
                218,
                237,
                352,
                start=90 - i * 11.25,
                extent=-9.5,
                width=13,
                style="arc",
                outline=col,
            )
        c.create_oval(117, 232, 223, 338, outline=DIM, width=2)
        label(170, 276, f"{share:.0%}" if allout else "—", FG, 31, "center")
        label(170, 306, "LOCAL SHARE", ACC, 14, "center")
        for i, (key, v, col) in enumerate(
            [
                ("LOCAL OUTPUT", left, ACC),
                ("CLOUD OUTPUT", right, SUN),
                ("LOCAL INPUT", tot(self.x, 4), ACC),
                ("CLOUD INPUT", tot(self.y, 4), SUN),
            ]
        ):
            y = 213 + i * 38
            pill(257, y, 90, 25, col)
            label(302, y + 13, key, INK, 13, "center")
            label(456, y + 13, n(v), col, 21 if v < 100000000 else 16, "e")
        label(96, 372, f"{n(tot(self.x, 7))} LOCAL CALLS", DIM, 15)
        label(456, 372, f"{n(tot(self.x, 8))} INPUT COUNTS UNKNOWN", FG, 14, "e")
        if self.win and self.win.winfo_exists():
            self.fill()

    def apply_theme(self, palette):
        palette = themes.validate(palette)
        if not self.demo:
            atomic(D / "theme.json", palette)
        expanded = self.win is not None and self.win.winfo_exists()
        if expanded:
            old_model, old_filter = self.model.get(), self.filter.get()
            self.win.destroy()
        self.cfg["pos"] = [self.w.winfo_x(), self.w.winfo_y()]
        self.frame.destroy()
        self.win = None
        self.build(palette)
        if expanded:
            self.details()
            self.model.set(old_model)
            self.filter.set(old_filter)
            self.fill()

    def editor(self):
        from tkinter import colorchooser, filedialog

        t = self.dialog = tk.Toplevel(self.w, bg=BG, padx=16, pady=14)
        t.title("Theme studio")
        t.transient(self.w)
        t.grab_set()
        h = line(t)
        text(h, "THEME STUDIO", 11, ACC, True).pack(side="left")
        values = {k: tk.StringVar(t, value=self.palette[k]) for k in themes.DEFAULT}
        layout = tk.StringVar(t, value=self.palette.get("layout", "classic"))
        swatches = {}

        def current():
            return {k: v.get().strip() for k, v in values.items()} | (
                {"layout": "bridge"} if layout.get() == "bridge" else {}
            )

        def choose(k):
            c = colorchooser.askcolor(
                initialcolor=swatches[k].cget("bg"),
                parent=t,
                title=k.replace("_", " ").title(),
            )[1]
            if c:
                values[k].set(c)

        def use(p):
            layout.set(p.get("layout", "classic"))
            for k in themes.DEFAULT:
                values[k].set(p[k])

        for name, p in themes.PRESETS.items():
            btn(h, name, lambda p=p: use(p)).pack(side="left", padx=3)
        row = line(t)
        text(row, "Layout", 9, DIM).pack(side="left")
        ttk.Combobox(
            row,
            textvariable=layout,
            state="readonly",
            values=["classic", "bridge"],
            width=12,
        ).pack(side="left", padx=6)
        sample = tk.Canvas(t, width=395, height=90, highlightthickness=0)
        sample.pack(fill="x", pady=8)
        grid = line(t)
        for i, k in enumerate(values):
            cell = tk.Frame(grid, bg=BG, padx=5, pady=3)
            cell.grid(row=i // 2, column=i % 2, sticky="w")
            text(cell, k.replace("_", " ").title(), 9, DIM, width=12, anchor="w").pack(
                side="left"
            )
            if k == "font":
                ttk.Combobox(
                    cell,
                    textvariable=values[k],
                    values=themes.FONTS,
                    state="readonly",
                    width=11,
                ).pack(side="left")
            else:
                swatches[k] = tk.Button(
                    cell,
                    width=3,
                    relief="raised",
                    bd=1,
                    command=lambda k=k: choose(k),
                    cursor="hand2",
                )
                swatches[k].pack(side="left", padx=3)
                tk.Entry(
                    cell, width=9, textvariable=values[k], font=("Consolas", 10)
                ).pack(side="left")
        note = text(t, "", 9, DIM, wraplength=435, justify="left")
        note.pack(anchor="w", pady=6)

        def update(*_):
            p = current()
            for k, x in swatches.items():
                if re.fullmatch("#[0-9a-fA-F]{6}", p[k]):
                    x.configure(bg=p[k], activebackground=p[k])
            try:
                themes.validate(p)
            except ValueError as exc:
                note.config(text=str(exc), fg=SUN)
                apply.config(state="disabled")
                export.config(state="disabled")
                return
            note.config(
                text="Click a swatch or type a hex colour. "
                + (
                    "Demo changes are temporary."
                    if self.demo
                    else "Apply saves this theme."
                ),
                fg=DIM,
            )
            apply.config(state="normal")
            export.config(state="normal")
            sample.delete("all")
            sample.configure(bg=p["background"])

            def label(x, y, s, key, size=10):
                sample.create_text(
                    x,
                    y,
                    text=s,
                    fill=p[key],
                    anchor="w",
                    font=(p["font"], size, "bold"),
                )

            label(15, 18, "OUTPUT", "muted")
            label(15, 47, "Local   12,480", "local", 12)
            label(15, 72, "Cloud   4,120", "cloud", 11)
            sample.create_rectangle(234, 20, 308, 54, fill=p["panel"], outline="")
            label(245, 37, "Week", "text")
            sample.create_rectangle(315, 20, 398, 54, fill=p["local"], outline="")
            label(327, 37, "Month", "selected_text")

        def exchange(write):
            dialog = (
                filedialog.asksaveasfilename if write else filedialog.askopenfilename
            )
            path = dialog(
                parent=t, defaultextension=".json", filetypes=[("JSON theme", "*.json")]
            )
            if not path:
                return
            try:
                file = Path(path)
                if write:
                    if file.suffix.lower() != ".json" or file.resolve().is_relative_to(
                        D.resolve()
                    ):
                        raise ValueError(
                            "Save a .json file outside the private data directory."
                        )
                    file.write_text(themes.encode(current()), encoding="utf8")
                else:
                    with file.open("rb") as f:
                        use(themes.decode(f.read(8193)))
            except (OSError, ValueError) as e:
                messagebox.showerror("Theme file", str(e), parent=t)

        def commit():
            try:
                self.apply_theme(current())
            except (ValueError, OSError) as exc:
                messagebox.showerror("Theme", str(exc), parent=t)
                return
            t.destroy()

        h = line(t)
        btn(h, "Import", lambda: exchange(False)).pack(side="left")
        export = btn(h, "Export", lambda: exchange(True))
        export.pack(side="left", padx=5)
        apply = btn(h, "Apply", commit)
        apply.pack(side="right")
        btn(h, "Cancel", t.destroy).pack(side="right", padx=5)
        for v in values.values():
            v.trace_add("write", update)
        update()

    def pinstate(self):
        self.w.attributes("-topmost", self.pinned)
        if self.bridge:
            self.controls["Pin"].config(text="UNPIN" if self.pinned else "PIN")
            return
        self.pin.config(
            text="Unpin" if self.pinned else "Pin", fg=ACC if self.pinned else FG
        )

    def toggle(self):
        self.pinned = not self.pinned
        self.pinstate()
        self.save()

    def save(self):
        if not self.demo:
            atomic(
                D / "settings.json",
                dict(
                    pin=self.pinned,
                    rates=self.rates,
                    pos=[self.w.winfo_x(), self.w.winfo_y()],
                ),
            )

    def close(self):
        self.save()
        self.w.destroy()

    def select(self, k):
        self.kind = k
        self.back = 0
        self.paint()

    def move(self, i):
        self.back = min(1200, max(0, self.back + i))
        self.paint()

    def tick(self):
        if time.time() - self.data["time"] > 175:
            self.refresh()
        else:
            self.paint()
        self.w.after(60000, self.tick)

    def refresh(self):
        if self.busy:
            return
        if self.demo:
            self.paint()
            return
        self.busy = True
        self.status.config(text="Updating local counters…")
        self.err = None

        def work():
            try:
                m.collect()
            except Exception as e:
                self.err = type(e).__name__

        t = threading.Thread(target=work, daemon=True)
        t.start()

        def finish():
            if t.is_alive():
                self.w.after(150, finish)
                return
            self.busy = False
            self.paint()
            if self.err:
                self.status.config(text="Update failed · " + self.err, fg=SUN)

        self.w.after(150, finish)

    def paint(self):
        self.data = m.demo() if self.demo else load(m.view, self.data)
        a, b = m.period(dt.date.today(), self.kind, self.back)
        self.range = a if a == b else a + "   –   " + b
        if not self.bridge:
            self.when.config(text=self.range)
            self.next.config(state="normal" if self.back else "disabled")
            for k, v in self.items.items():
                v.config(
                    bg=ACC if k == self.kind else PANEL,
                    fg=INK if k == self.kind else FG,
                )
        self.rows = [r for r in self.data["rows"] if a <= r[0] <= b]
        x = [r for r in self.rows if local(r)]
        y = [r for r in self.rows if not local(r) and r[1] != "Unclassified"]
        self.x = x
        self.y = y
        if not self.bridge:
            for v, z in zip(self.cells, [tot(x, 5), tot(y, 5), tot(x, 4), tot(y, 4)]):
                v.config(text=n(z))
            self.note.config(
                text=f"{n(tot(x, 7))} local calls  ·  {n(tot(x, 8))} missing input counts"
            )
        self.status.config(
            text=time.strftime(
                "Updated %H:%M  ·  %d %b", time.localtime(self.data["time"])
            )
            + "  ·  "
            + str(self.data["profiles"])
            + " profiles",
            fg=SUN if time.time() - self.data["time"] > 1200 else DIM,
        )
        if self.demo:
            self.status.config(text="Synthetic data  ·  no log files read", fg=SUN)
        elif self.data.get("warnings"):
            self.status.config(
                text="Check sources: " + ", ".join(map(str, self.data["warnings"])),
                fg=SUN,
            )
        elif not self.data["rows"]:
            self.status.config(text="Choose Sources to add a log file.", fg=SUN)
        c = self.chart
        c.delete("all")
        end = min(b, dt.date.today().isoformat())
        last = dt.date.fromisoformat(end)
        days = [
            (last - dt.timedelta(days=i)).isoformat()
            for i in reversed(
                range(
                    14
                    if self.kind == "Day"
                    else (last - dt.date.fromisoformat(a)).days + 1
                )
            )
        ]
        pairs = [
            (
                sum(r[5] for r in self.data["rows"] if r[0] == d and local(r)),
                sum(
                    r[5]
                    for r in self.data["rows"]
                    if r[0] == d and not local(r) and r[1] != "Unclassified"
                ),
            )
            for d in days
        ]
        if self.bridge:
            return self.bridge_draw(pairs, days)
        scale = 39 / max(1, max(map(sum, pairs)))
        dx = 349 / len(days)
        for i, (local_output, h) in enumerate(pairs):
            base = 42
            left = i * dx
            right = left + dx - 3
            for val, col in [(local_output, ACC), (h, SUN)]:
                if val:
                    c.create_rectangle(
                        left, base - val * scale, right, base, fill=col, outline=""
                    )
                    base -= val * scale
            if not local_output + h:
                c.create_line(left, 42, right, 42, fill=PANEL, width=2)
        c.create_text(0, 51, text=days[0][5:], fill=DIM, anchor="w")
        c.create_text(
            174,
            51,
            text="14 days ending here" if self.kind == "Day" else "Daily output",
            fill=DIM,
        )
        c.create_text(348, 51, text=days[-1][5:], fill=DIM, anchor="e")
        if self.win and self.win.winfo_exists():
            self.fill()

    def details(self):
        if self.win and self.win.winfo_exists():
            self.win.lift()
            return
        t = self.win = tk.Toplevel(self.w, bg=BG, padx=18, pady=14)
        t.title(TITLE + " · Breakdown")
        t.transient(self.w)
        self.head = text(t, "", 12, ACC, True)
        self.head.pack(anchor="w")
        h = line(t)
        self.filter = tk.StringVar(value="All workloads")
        for name in ["All workloads", "Lab", "Everyday", "Mixed"]:
            tk.Radiobutton(
                h,
                variable=self.filter,
                text=name,
                value=name,
                command=self.fill,
                bg=BG,
                fg=FG,
                selectcolor=PANEL,
                activebackground=BG,
                activeforeground=ACC,
                font=(FONT, 10),
            ).pack(side="left")
        self.model = tk.StringVar(value="All models")
        self.picker = ttk.Combobox(
            h, textvariable=self.model, state="readonly", width=22
        )
        self.picker.pack(side="right")
        self.picker.bind("<<ComboboxSelected>>", lambda e: self.fill())
        h = line(t)
        self.table = ttk.Treeview(
            h,
            columns=("source", "model", "in", "out", "calls"),
            show="headings",
            height=6,
        )
        bar = ttk.Scrollbar(h, command=self.table.yview)
        self.table.config(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        for k, title, width in zip(
            self.table["columns"],
            ["Engine / provider", "Model", "Known input", "Output", "Calls"],
            [132, 315, 120, 110, 80],
        ):
            self.table.heading(k, text=title)
            self.table.column(
                k, width=width, anchor="w" if k in ["source", "model"] else "e"
            )
        self.sum = text(t, "", 10, FG, False, justify="left")
        self.sum.pack(anchor="w", pady=6)
        self.info = text(t, "", 10, DIM, False, justify="left", wraplength=745)
        self.info.pack(anchor="w")
        btn(t, "Edit scenario rates", self.settings).pack(anchor="e")
        self.fill()

    def fill(self):
        self.head.config(
            text=("DEMO    /    " if self.demo else "")
            + "Output by model    /    "
            + self.range
        )
        s = self.filter.get()
        self.picker["values"] = ["All models"] + sorted(
            set(z[2] for z in self.data["rows"])
        )
        r = m.select(self.rows, self.model.get(), s)
        x = [z for z in r if local(z)]
        g = m.defaultdict(list)
        for z in r:
            g[z[1], z[2]].append(z)
        self.table.delete(*self.table.get_children())
        for (e, k), v in sorted(g.items(), key=lambda item: -tot(item[1], 5)):
            self.table.insert(
                "", "end", values=(e, k, *[n(tot(v, i)) for i in (4, 5, 7)])
            )
        api, power = m.cost(tot(x, 4), tot(x, 5), tot(x, 6), self.rates)
        a, b, w, price = self.rates
        self.sum.config(
            text="Local output    "
            + "    /    ".join(
                k + "  " + n(sum(z[5] for z in x if z[1] == k))
                for k in m.ENGINES
                if any(z[1] == k for z in x)
            )
            + f"    ·    {n(tot(x, 5))} total\nAPI equivalent €{api:,.2f} at €{a:g} / €{b:g} per million in/out    ·    Power €{power:,.2f} at {w:g} W × {tot(x, 6) / 3600:.2f} request-hours × €{price:g}/kWh"
        )
        self.info.config(
            text=f"Scenario only, not a bill or savings. Missing input: {n(tot(x, 8))} local requests. Missing durations count as zero. Concurrent calls may overlap.\nWorkloads are source labels. Hermes cloud activity is grouped as everyday. Unclassified providers are excluded from cloud totals.\nDates: {n(tot(x, 9))} local requests use file dates or first observation. Cloud uses Hermes counter changes; history uses last activity. Cross-month historical output excluded: {n(sum(z[5] for z in self.data['rows'] if z[0] == 'unallocated'))}. No prompt text stored."
        )

    def sources(self):
        if self.demo:
            messagebox.showinfo(
                "Demo", "Launch without --demo to configure real data.", parent=self.w
            )
            return
        from tkinter import filedialog

        p = D / "config.json"
        try:
            cfg = load(p, {})
            files = cfg.setdefault("sources", [])
            dbs = cfg.setdefault("hermes", [])
        except (ValueError, AttributeError):
            messagebox.showerror(
                "Configuration", "Check config.json in the data directory."
            )
            return
        t = tk.Toplevel(self.w, bg=BG, padx=15, pady=14)
        t.title("Local files only")
        t.transient(self.w)
        t.grab_set()
        text(t, "Sources   /   choose a single log per stream", 11, ACC, True).pack(
            anchor="w"
        )
        lst = tk.Listbox(
            t,
            width=70,
            height=7,
            bg=PANEL,
            fg=FG,
            selectbackground=ACC,
            selectforeground=INK,
        )
        lst.pack(pady=8)

        def redraw():
            lst.delete(0, "end")
            for i, z in enumerate(files, 1):
                lst.insert(
                    "end",
                    f"{i}   {z['engine']}   {z.get('workload', 'Mixed')}   {Path(z['path']).name}",
                )
            for i, z in enumerate(dbs, 1):
                lst.insert("end", f"DB {i}   Hermes   {Path(z).name}")

        redraw()
        h = line(t)
        engine = tk.StringVar(value="llama.cpp")
        role = tk.StringVar(value="Mixed")
        name = tk.StringVar()
        for v, opts in [(engine, (*m.ENGINES, "Hermes")), (role, m.WORK)]:
            ttk.Combobox(
                h, textvariable=v, values=opts, state="readonly", width=14
            ).pack(side="left", padx=3)
        text(h, " Model label").pack(side="left")
        tk.Entry(h, textvariable=name, width=16).pack(side="left")

        def add():
            path = filedialog.askopenfilename(
                parent=t, title="Choose local log, response JSONL or Hermes state.db"
            )
            if not path:
                return
            if Path(path).drive.startswith(chr(92)) or Path(path) in [
                Path(z) for z in dbs + [x["path"] for x in files]
            ]:
                messagebox.showwarning(
                    "Source", "Choose a different local file.", parent=t
                )
                return
            if engine.get() == "Hermes":
                dbs.append(path)
            else:
                files.append(
                    dict(
                        path=path,
                        engine=engine.get(),
                        workload=role.get(),
                        model=name.get() or "Unknown",
                    )
                )
            redraw()

        def remove():
            if not lst.curselection():
                return
            i = lst.curselection()[0]
            if i < len(files):
                files.pop(i)
            else:
                dbs.pop(i - len(files))
            redraw()

        def save():
            atomic(p, cfg)
            t.destroy()
            self.refresh()

        h = line(t)
        btn(h, "Add file", add).pack(side="left")
        btn(h, "Stop tracking", remove).pack(side="left", padx=5)
        btn(h, "Save", save).pack(side="right")
        text(
            t,
            "Stopping a source retains history. Do not select real logs for demos.",
            9,
            DIM,
        ).pack(anchor="w")

    def settings(self):
        t = tk.Toplevel(self.w, bg=BG, padx=18, pady=16)
        t.title("Estimate assumptions")
        t.transient(self.w)
        text(t, "Scenario rates · not measured", 11, ACC, True).pack(anchor="w")
        entries = []
        for k, v in zip(
            [
                "Input € / million",
                "Output € / million",
                "Active wall power W",
                "Electricity € / kWh",
            ],
            self.rates,
        ):
            h = line(t)
            text(h, k).pack(side="left")
            e = tk.Entry(h, width=11)
            e.insert(0, str(v))
            e.pack(side="right", padx=12)
            entries.append(e)

        def apply():
            try:
                a = [float(e.get().replace(",", ".")) for e in entries]
                if not all(math.isfinite(z) and 0 <= z <= 100000 for z in a):
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid rate", "Use non-negative numbers up to 100000.", parent=t
                )
                return
            self.rates = a
            self.save()
            self.paint()
            t.destroy()

        btn(t, "Save rates", apply).pack(anchor="e", pady=6)
        t.grab_set()


if __name__ == "__main__":
    D.mkdir(parents=True, exist_ok=True)
    lock = (D / ("demo.lock" if "--demo" in sys.argv else "widget.lock")).open("a+b")
    lock.seek(0)
    try:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        u = ctypes.windll.user32
        h = u.FindWindowW(None, TITLE + (" · Demo" if "--demo" in sys.argv else ""))
        if h:
            u.ShowWindow(h, 9)
            u.SetForegroundWindow(h)
        sys.exit()
    root = tk.Tk()
    app = App(root)
    root.mainloop()
