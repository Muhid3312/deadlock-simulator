"""Deadlock Detection & Avoidance Tool - Tkinter GUI.
Run:  python app.py

You enter:  Total resources, Allocation, Max claim (total need), Pending Request.
The tool calculates:  Available = Total - sum(Allocation),  Need = Max - Allocation.
"""
import math
import json
import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import deadlock_core as core

# Every example has a total of 10 instances of each of the 3 resource types.
EXAMPLES = {
    "Safe state (Banker's)": {
        "total": "10 10 10",
        "alloc": "0 1 0\n2 0 0\n3 0 2\n2 1 1\n0 0 2",
        "max": "7 5 3\n3 2 2\n9 0 2\n2 2 2\n4 3 3",
        "req": "0 0 0\n0 0 0\n0 0 0\n0 0 0\n0 0 0",
    },
    "Unsafe state (Banker's)": {
        "total": "10 10 10",
        "alloc": "2 1 2\n3 2 1\n2 3 3\n1 2 2\n1 1 1",
        "max": "7 5 4\n6 4 3\n5 6 6\n4 5 4\n5 4 4",
        "req": "0 0 0\n0 0 0\n0 0 0\n0 0 0\n0 0 0",
    },
    "Deadlock (detection)": {
        "total": "10 10 10",
        "alloc": "2 3 1\n3 2 2\n2 1 4\n1 2 1\n2 2 2",
        "max": "4 5 3\n8 4 4\n4 3 8\n3 8 3\n4 4 4",
        "req": "0 0 0\n5 0 0\n0 0 4\n0 6 0\n0 0 0",
    },
}


# ---------- Design: light theme palette ----------
BG = "#f4f6fb"          # window background
CARD = "#ffffff"        # card background
BORDER = "#dbe2ee"
PRIMARY = "#4f46e5"     # indigo
PRIMARY_DK = "#4338ca"
TEAL, TEAL_DK = "#0d9488", "#0f766e"
ROSE, ROSE_DK = "#e11d48", "#be123c"
TEXT = "#1f2937"
MUTED = "#6b7280"
CALC_BG = "#eef2ff"     # tint for calculated (read-only) grids
OK, BAD = "#15803d", "#dc2626"
FONT = "Segoe UI"


def resource_path(name):
    """Path to a bundled file (works with python app.py and with PyInstaller --onefile)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def text_to_rows(text):
    return [line.split() for line in text.strip().splitlines() if line.strip()]


def _rect_edge(cx, cy, hw, hh, tx, ty):
    """Point on the border of a rectangle (centre cx,cy; half-size hw,hh) facing point tx,ty."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = hw / abs(dx) if dx else float("inf")
    sy = hh / abs(dy) if dy else float("inf")
    k = min(sx, sy)
    return cx + dx * k, cy + dy * k


class MatrixGrid(ttk.LabelFrame):
    """Grid with P0, P1... row labels and R0, R1... column labels.
    readonly=True makes a display-only grid (used for calculated values)."""

    def __init__(self, parent, title, single_row=False, row_name="P", readonly=False,
                 on_change=None):
        self.sty = "Calc" if readonly else "Card"
        super().__init__(parent, text=title, padding=8, style=f"{self.sty}.TLabelframe")
        self.single_row = single_row
        self.row_name = row_name
        self.readonly = readonly
        self.on_change = on_change
        self.cells = []

    def _put(self, e, value):
        e.configure(state="normal")
        e.delete(0, "end")
        e.insert(0, value)
        if self.readonly:
            e.configure(state="readonly")

    def resize(self, n, m):
        old = [[e.get() for e in row] for row in self.cells]  # keep existing values
        for w in self.winfo_children():
            w.destroy()
        rows = 1 if self.single_row else n
        self.cells = []
        bold = (FONT, 9, "bold")
        for j in range(m):
            ttk.Label(self, text=f"R{j}", font=bold, anchor="center",
                      style=f"{self.sty}Head.TLabel").grid(row=0, column=j + 1)
        for i in range(rows):
            name = self.row_name if self.single_row else f"P{i}"
            ttk.Label(self, text=name, font=bold, width=6, anchor="e",
                      style=f"{self.sty}.TLabel").grid(
                row=i + 1, column=0, padx=(0, 4))
            row = []
            for j in range(m):
                e = ttk.Entry(self, width=5, justify="center",
                              style="Calc.TEntry" if self.readonly else "TEntry")
                e.grid(row=i + 1, column=j + 1, padx=1, pady=1)
                self._put(e, old[i][j] if i < len(old) and j < len(old[i]) else "0")
                if self.on_change and not self.readonly:
                    e.bind("<KeyRelease>", lambda ev: self.on_change())
                row.append(e)
            self.cells.append(row)

    def set_rows(self, rows):
        for i, row in enumerate(self.cells):
            for j, e in enumerate(row):
                self._put(e, rows[i][j] if i < len(rows) and j < len(rows[i]) else "0")

    def to_text(self):
        return "\n".join(" ".join(e.get() for e in row) for row in self.cells)

    def get_matrix(self, name):
        try:
            mat = [[int(e.get()) for e in row] for row in self.cells]
        except ValueError:
            raise ValueError(f"{name}: every cell must contain a whole number.")
        if any(x < 0 for r in mat for x in r):
            raise ValueError(f"{name}: negative values are not allowed.")
        return mat


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Deadlock Detection & Avoidance Tool")
        self.geometry("1280x880")
        self.minsize(1100, 760)
        self._setup_style()
        try:
            self.iconbitmap(resource_path("myicon.ico"))
        except tk.TclError:
            pass  # no icon file next to the app: use the default one
        self._build_ui()
        self.load_example("Safe state (Banker's)")

    # ---------- UI ----------
    def _setup_style(self):
        self.configure(bg=BG)
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10), background=BG, foreground=TEXT)
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=CARD)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Card.TLabel", background=CARD)
        s.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
        s.configure("CardHead.TLabel", background=CARD, foreground=PRIMARY, font=(FONT, 9, "bold"))
        s.configure("Calc.TLabel", background=CALC_BG)
        s.configure("CalcHead.TLabel", background=CALC_BG, foreground=PRIMARY, font=(FONT, 9, "bold"))
        for name, bg in (("Card", CARD), ("Calc", CALC_BG)):
            s.configure(f"{name}.TLabelframe", background=bg, bordercolor=BORDER,
                        lightcolor=bg, darkcolor=bg, borderwidth=1, relief="solid")
            s.configure(f"{name}.TLabelframe.Label", background=bg, foreground=TEXT,
                        font=(FONT, 10, "bold"))
        # input boxes
        s.configure("TEntry", fieldbackground="white", bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, padding=3)
        s.map("TEntry", bordercolor=[("focus", PRIMARY)], lightcolor=[("focus", PRIMARY)],
              darkcolor=[("focus", PRIMARY)])
        s.configure("Calc.TEntry", fieldbackground=CALC_BG, foreground=PRIMARY_DK,
                    bordercolor="#c7d2fe", lightcolor="#c7d2fe", darkcolor="#c7d2fe", padding=3)
        s.map("Calc.TEntry", fieldbackground=[("readonly", CALC_BG)],
              foreground=[("readonly", PRIMARY_DK)])
        s.configure("TCombobox", fieldbackground="white", padding=3, bordercolor=BORDER)
        s.map("TCombobox", fieldbackground=[("readonly", "white")])
        s.configure("TSpinbox", fieldbackground="white", padding=3, bordercolor=BORDER)
        s.configure("Card.TRadiobutton", background=CARD)
        s.map("Card.TRadiobutton", background=[("active", CARD)])
        # buttons
        def button(name, bg, hover, fg="white"):
            s.configure(name, background=bg, foreground=fg, borderwidth=0, focusthickness=0,
                        padding=(12, 8), font=(FONT, 10, "bold"))
            s.map(name, background=[("pressed", hover), ("active", hover)])
        button("Primary.TButton", PRIMARY, PRIMARY_DK)
        button("Rose.TButton", ROSE, ROSE_DK)
        button("Teal.TButton", TEAL, TEAL_DK)
        button("Ghost.TButton", CARD, CALC_BG, fg=PRIMARY)
        button("TealSm.TButton", TEAL, TEAL_DK)
        s.configure("TealSm.TButton", padding=(14, 4))
        s.configure("Ghost.TButton", borderwidth=1, bordercolor=BORDER, lightcolor=BORDER,
                    darkcolor=BORDER, padding=(12, 5), font=(FONT, 10))

    def _layout_grids(self, m):
        """Two columns of cards for up to 5 resources; one column when there are more
        (10 resource columns would be too wide to sit side by side)."""
        order = ("total", "avail", "alloc", "max", "need", "req")
        for k, name in enumerate(order):
            r, c = (k, 0) if m > 5 else (k // 2, k % 2)
            self.grids[name].grid(row=r, column=c, padx=5, pady=5, sticky="nsew")

    def set_badge(self, text, kind="info"):
        """Coloured result pill above the output box. kind: ok / bad / info."""
        bg, fg = {"ok": ("#dcfce7", OK), "bad": ("#fee2e2", BAD)}.get(kind, ("#e5e7eb", MUTED))
        self.badge.configure(text=text, bg=bg, fg=fg)

    def _build_ui(self):
        # ----- header banner -----
        head = tk.Frame(self, bg=PRIMARY)
        head.pack(fill="x")
        tk.Label(head, text="Deadlock Detection & Avoidance Tool", bg=PRIMARY, fg="white",
                 font=(FONT, 16, "bold")).pack(side="left", padx=(18, 12), pady=12)
        tk.Label(head, text="Banker's algorithm  \u2022  Deadlock detection  \u2022  Resource graphs",
                 bg=PRIMARY, fg="#c7d2fe", font=(FONT, 10)).pack(side="left", pady=12)

        # ----- toolbar -----
        top = ttk.Frame(self, padding=(14, 10, 14, 2))
        top.pack(fill="x")
        ttk.Label(top, text="Example:").pack(side="left")
        self.example_var = tk.StringVar(value="Safe state (Banker's)")
        cb = ttk.Combobox(top, textvariable=self.example_var, values=list(EXAMPLES),
                          state="readonly", width=26)
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: self.load_example(self.example_var.get()))
        ttk.Button(top, text="Save...", style="Ghost.TButton", command=self.save).pack(side="right")
        ttk.Button(top, text="Open...", style="Ghost.TButton", command=self.open_file).pack(side="right", padx=6)

        ttk.Label(top, text="   Processes:").pack(side="left")
        self.n_var = tk.StringVar(value="5")
        sp_n = ttk.Spinbox(top, from_=1, to=10, width=3, textvariable=self.n_var,
                           command=self.apply_size)
        sp_n.pack(side="left", padx=4)
        ttk.Label(top, text="  Resources:").pack(side="left")
        self.m_var = tk.StringVar(value="3")
        sp_m = ttk.Spinbox(top, from_=1, to=10, width=3, textvariable=self.m_var,
                           command=self.apply_size)
        sp_m.pack(side="left", padx=4)
        for sp in (sp_n, sp_m):  # also apply when the number is typed
            sp.bind("<Return>", lambda e: self.apply_size())
            sp.bind("<FocusOut>", lambda e: self.apply_size())

        main = ttk.Frame(self, padding=(14, 6, 14, 14))
        main.pack(fill="both", expand=True)

        # ----- left: input cards + actions -----
        left = ttk.Frame(main)
        left.pack(side="left", fill="y")
        # Actions are packed first (bottom) so they are always visible; the grids scroll above.
        act = ttk.LabelFrame(left, text="Actions", style="Card.TLabelframe", padding=10)
        act.pack(side="bottom", fill="x", padx=5, pady=(5, 0))
        body = ttk.Frame(left)
        body.pack(side="top", fill="both", expand=True)
        sc = tk.Canvas(body, bg=BG, highlightthickness=0)
        vsb = ttk.Scrollbar(body, orient="vertical", command=sc.yview)
        sc.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        sc.pack(side="left", fill="both", expand=True)
        mats = ttk.Frame(sc)
        sc.create_window((0, 0), window=mats, anchor="nw")

        def _fit(_e=None):
            sc.configure(scrollregion=sc.bbox("all"), width=mats.winfo_reqwidth())
        mats.bind("<Configure>", _fit)

        def _wheel(e):
            sc.yview_scroll(int(-e.delta / 120), "units")
        sc.bind("<Enter>", lambda e: sc.bind_all("<MouseWheel>", _wheel))
        sc.bind("<Leave>", lambda e: sc.unbind_all("<MouseWheel>"))
        ch = self.refresh_computed
        self.grids = {
            "total": MatrixGrid(mats, "Total resources (input)", single_row=True,
                                row_name="Total", on_change=ch),
            "avail": MatrixGrid(mats, "Available = Total - Allocation (auto)",
                                single_row=True, row_name="Avail", readonly=True),
            "alloc": MatrixGrid(mats, "Allocation (currently held)", on_change=ch),
            "max": MatrixGrid(mats, "Max claim (total need)", on_change=ch),
            "need": MatrixGrid(mats, "Need = Max - Allocation (auto)", readonly=True),
            "req": MatrixGrid(mats, "Pending Request (for detection)"),
        }
        g = self.grids
        self._layout_grids(3)

        ttk.Button(act, text="Banker's safety check", style="Primary.TButton",
                   command=self.run_safety).pack(fill="x", pady=2)
        ttk.Button(act, text="Detect deadlock", style="Rose.TButton",
                   command=self.run_detection).pack(fill="x", pady=2)
        rq = ttk.Frame(act, style="Card.TFrame")
        rq.pack(fill="x", pady=(8, 2))
        ttk.Label(rq, text="Request: P", style="Card.TLabel").pack(side="left")
        self.pid_entry = ttk.Entry(rq, width=3)
        self.pid_entry.insert(0, "1")
        self.pid_entry.pack(side="left")
        ttk.Label(rq, text="  vector", style="Card.TLabel").pack(side="left")
        self.req_entry = ttk.Entry(rq, width=20)
        self.req_entry.insert(0, "1 0 2")
        self.req_entry.pack(side="left", padx=4)
        self.req_entry.bind("<Return>", lambda e: self.run_request())
        ttk.Button(rq, text="Check", style="TealSm.TButton",
                   command=self.run_request).pack(side="left", padx=(4, 0))

        # ----- right: graph card + output card -----
        right = ttk.Frame(main)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        gcard = ttk.LabelFrame(right, text="Graph", style="Card.TLabelframe", padding=8)
        gcard.pack(fill="both", expand=True, pady=5)
        gbar = ttk.Frame(gcard, style="Card.TFrame")
        gbar.pack(fill="x", pady=(0, 6))
        ttk.Label(gbar, text="View:", style="Card.TLabel").pack(side="left")
        self.graph_mode = tk.StringVar(value="rag")
        for text, val in (("Resource allocation graph", "rag"), ("Wait-for graph", "wfg")):
            ttk.Radiobutton(gbar, text=text, value=val, variable=self.graph_mode,
                            style="Card.TRadiobutton",
                            command=self.redraw_graph).pack(side="left", padx=8)
        ttk.Label(gbar, text="Red circle = deadlocked process",
                  style="CardMuted.TLabel").pack(side="right")
        self.canvas = tk.Canvas(gcard, bg="#fbfcff", height=300, highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack(fill="both", expand=True)

        ocard = ttk.LabelFrame(right, text="Step-by-step output", style="Card.TLabelframe", padding=8)
        ocard.pack(fill="both", expand=True, pady=5)
        brow = ttk.Frame(ocard, style="Card.TFrame")
        brow.pack(fill="x", pady=(0, 6))
        ttk.Label(brow, text="Result:", style="Card.TLabel").pack(side="left")
        self.badge = tk.Label(brow, text="Ready", bg="#e5e7eb", fg=MUTED,
                              font=(FONT, 10, "bold"), padx=14, pady=3)
        self.badge.pack(side="left", padx=8)
        txt = ttk.Frame(ocard, style="Card.TFrame")
        txt.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(txt, orient="vertical")
        self.out = tk.Text(txt, height=12, font=("Consolas", 10), wrap="word", bg="#fbfcff",
                           fg=TEXT, relief="flat", highlightthickness=1,
                           highlightbackground=BORDER, padx=8, pady=6, yscrollcommand=sb.set)
        sb.config(command=self.out.yview)
        sb.pack(side="right", fill="y")
        self.out.pack(side="left", fill="both", expand=True)
        self.out.tag_config("ok", foreground=OK, font=("Consolas", 10, "bold"))
        self.out.tag_config("bad", foreground=BAD, font=("Consolas", 10, "bold"))

    # ---------- data handling ----------
    def apply_size(self):
        try:
            n, m = int(self.n_var.get()), int(self.m_var.get())
        except ValueError:
            return
        if 1 <= n <= 10 and 1 <= m <= 10:
            changed = (n, m) != getattr(self, "_size", None)
            self._size = (n, m)
            for g in self.grids.values():
                g.resize(n, m)
            self._layout_grids(m)
            self.refresh_computed()
            if changed:  # old graph/output no longer match the new size
                self.canvas.delete("all")
                self.out.delete("1.0", "end")
                self.set_badge("Ready")

    def refresh_computed(self):
        """Recalculate Available and Need live whenever an input cell changes."""
        try:
            total = [int(e.get()) for e in self.grids["total"].cells[0]]
            alloc = [[int(e.get()) for e in row] for row in self.grids["alloc"].cells]
            mx = [[int(e.get()) for e in row] for row in self.grids["max"].cells]
        except ValueError:
            return  # a cell is empty or not a number yet
        m = len(total)
        avail = [total[j] - sum(r[j] for r in alloc) for j in range(m)]
        need = core.compute_need(mx, alloc)
        self.grids["avail"].set_rows([[str(x) for x in avail]])
        self.grids["need"].set_rows([[str(x) for x in r] for r in need])

    def load_data(self, data):
        """data: dict of key -> multi-line text (same format as EXAMPLES and saved files)."""
        rows = {k: text_to_rows(v) for k, v in data.items() if k in ("total", "alloc", "max", "req", "avail")}
        if "total" not in rows:  # older save files stored Available instead of Total
            m = len(rows["alloc"][0])
            rows["total"] = [[str(int(rows["avail"][0][j]) + sum(int(r[j]) for r in rows["alloc"]))
                              for j in range(m)]]
        self.n_var.set(str(len(rows["alloc"])))
        self.m_var.set(str(len(rows["alloc"][0])))
        self.apply_size()
        for k in ("total", "alloc", "max", "req"):
            self.grids[k].set_rows(rows[k])
        self.refresh_computed()
        self.canvas.delete("all")
        self.out.delete("1.0", "end")
        self.set_badge("Ready")

    def load_example(self, name):
        self.load_data(EXAMPLES[name])

    def get_data(self):
        total = self.grids["total"].get_matrix("Total")[0]
        alloc = self.grids["alloc"].get_matrix("Allocation")
        mx = self.grids["max"].get_matrix("Max")
        req = self.grids["req"].get_matrix("Request")
        n, m = len(alloc), len(alloc[0])
        avail = [total[j] - sum(alloc[i][j] for i in range(n)) for j in range(m)]
        if any(a < 0 for a in avail):
            raise ValueError("Allocation uses more than the Total for some resource "
                             "(Available would be negative).")
        if any(mx[i][j] < alloc[i][j] for i in range(n) for j in range(m)):
            raise ValueError("Max must be >= Allocation for every entry.")
        if any(mx[i][j] > total[j] for i in range(n) for j in range(m)):
            raise ValueError("A Max claim cannot be larger than the Total of that resource.")
        return alloc, mx, avail, req

    def write(self, text, tag=None):
        self.out.insert("end", text + "\n", tag)
        self.out.see("end")

    def guard(fn):
        def wrapper(self, *a):
            try:
                fn(self, *a)
            except ValueError as e:
                messagebox.showerror("Input error", str(e))
        return wrapper

    # ---------- actions ----------
    @guard
    def run_safety(self):
        alloc, mx, avail, _ = self.get_data()
        need = core.compute_need(mx, alloc)
        self.out.delete("1.0", "end")
        self.write(f"Available = Total - sum(Allocation) = {avail}")
        self.write("Need = Max - Allocation:")
        for i, r in enumerate(need):
            self.write(f"  P{i}: {r}")
        safe, seq, steps = core.is_safe(avail, alloc, need)
        for s in steps:
            self.write(s)
        if safe:
            self.write("SAFE. Safe sequence: " + " -> ".join(f"P{i}" for i in seq), "ok")
            self.set_badge("SAFE STATE", "ok")
        else:
            self.write("UNSAFE: no safe sequence exists.", "bad")
            self.set_badge("UNSAFE STATE", "bad")

    @guard
    def run_request(self):
        alloc, mx, avail, _ = self.get_data()
        try:
            pid = int(self.pid_entry.get())
            vec = [int(x) for x in self.req_entry.get().split()]
        except ValueError:
            raise ValueError("Request must be a process number and a vector of integers.")
        if not 0 <= pid < len(alloc) or len(vec) != len(avail) or any(v < 0 for v in vec):
            raise ValueError("Invalid process number or request vector length.")
        self.out.delete("1.0", "end")
        self.write(f"Available = {avail}")
        self.write(f"P{pid} requests {vec}")
        granted, msg, steps = core.request_resources(pid, vec, avail, alloc, mx)
        for s in steps:
            self.write(s)
        self.write(msg, "ok" if granted else "bad")
        self.set_badge("REQUEST GRANTED" if granted else "REQUEST DENIED",
                       "ok" if granted else "bad")

    @guard
    def run_detection(self):
        alloc, _, avail, req = self.get_data()
        self.out.delete("1.0", "end")
        self.write(f"Available = Total - sum(Allocation) = {avail}")
        dead, steps = core.detect_deadlock(avail, alloc, req)
        for s in steps:
            self.write(s)
        edges = core.wait_for_graph(alloc, req)
        cycle = core.find_cycle(len(alloc), edges)
        if dead:
            self.write("DEADLOCK detected: " + ", ".join(f"P{i}" for i in dead), "bad")
            self.set_badge("DEADLOCK", "bad")
            if cycle:
                self.write("Cycle in wait-for graph: " + " -> ".join(f"P{i}" for i in cycle), "bad")
            victims = core.recovery_suggestion(avail, alloc, req)
            self.write("Recovery suggestion: terminate " + ", ".join(f"P{v}" for v in victims)
                       + " (greedy: most resources held first).")
        else:
            self.write("No deadlock.", "ok")
            self.set_badge("NO DEADLOCK", "ok")
        self.redraw_graph()

    def draw_graph(self, n, edges, dead, cycle):
        c = self.canvas
        c.delete("all")
        c.update_idletasks()
        w, h = c.winfo_width(), c.winfo_height()
        cx, cy, rad = w / 2, h / 2, min(w, h) / 2 - 45
        pos = {i: (cx + rad * math.cos(2 * math.pi * i / n - math.pi / 2),
                   cy + rad * math.sin(2 * math.pi * i / n - math.pi / 2)) for i in range(n)}
        cyc_edges = set(zip(cycle, cycle[1:])) if cycle else set()
        r = 20
        for a, b in edges:
            (x1, y1), (x2, y2) = pos[a], pos[b]
            d = math.hypot(x2 - x1, y2 - y1) or 1
            ux, uy = (x2 - x1) / d, (y2 - y1) / d
            col = BAD if (a, b) in cyc_edges else "#94a3b8"
            c.create_line(x1 + ux * r, y1 + uy * r, x2 - ux * r, y2 - uy * r,
                          arrow="last", fill=col, width=2.5 if (a, b) in cyc_edges else 1.5)
        for i, (x, y) in pos.items():
            fill = "#fee2e2" if i in dead else "#e0e7ff"
            c.create_oval(x - r, y - r, x + r, y + r, fill=fill,
                          outline=BAD if i in dead else PRIMARY, width=2)
            c.create_text(x, y, text=f"P{i}", font=(FONT, 11, "bold"))

    @guard
    def redraw_graph(self):
        alloc, _, avail, req = self.get_data()
        total = self.grids["total"].get_matrix("Total")[0]
        dead, _ = core.detect_deadlock(avail, alloc, req)
        if self.graph_mode.get() == "rag":
            self.draw_rag(alloc, req, total, set(dead))
        else:
            edges = core.wait_for_graph(alloc, req)
            cycle = core.find_cycle(len(alloc), edges)
            self.draw_graph(len(alloc), edges, set(dead), cycle)

    def draw_rag(self, alloc, req, total, dead):
        """Resource allocation graph: circles = processes, rectangles = resources
        (one dot per instance: filled = allocated, hollow = free).
        Red arrow R -> P = assignment edge, yellow dashed arrow P -> R = request edge;
        the number beside each arrow is the number of units."""
        c = self.canvas
        c.delete("all")
        c.update_idletasks()
        w, h = max(c.winfo_width(), 400), max(c.winfo_height(), 250)
        n, m = len(alloc), len(total)
        pr, dot, gap = 20, 9, 4
        per_row = 5 if m <= 6 else 3  # narrower boxes when many resources
        red = BAD                      # deadlocked process outline
        assign_col, request_col = "#d62828", "#f4b400"   # red = assigned, yellow = requesting
        ppos = {i: (w * (i + 1) / (n + 1), 45) for i in range(n)}
        held = [sum(alloc[i][j] for i in range(n)) for j in range(m)]
        boxes = {}
        for j in range(m):
            cols = max(1, min(total[j], per_row))
            rws = max(1, -(-total[j] // per_row))
            bw, bh = cols * (dot + gap) + gap, rws * (dot + gap) + gap + 16
            boxes[j] = (w * (j + 1) / (m + 1), h - 75, bw / 2, bh / 2)

        # edges first, so nodes are drawn on top of them
        for i in range(n):
            px, py = ppos[i]
            for j in range(m):
                rx, ry, hw, hh = boxes[j]
                dx, dy = rx - px, ry - py
                length = math.hypot(dx, dy) or 1
                ux, uy = dx / length, dy / length
                nx, ny = -uy, ux  # perpendicular, to separate the two edge kinds
                for kind, amount, off in (("assign", alloc[i][j], 5), ("request", req[i][j], -5)):
                    if amount <= 0:
                        continue
                    ax, ay = px + nx * off, py + ny * off
                    p_pt = (ax + ux * pr, ay + uy * pr)
                    r_pt = _rect_edge(rx + nx * off, ry + ny * off, hw, hh, ax, ay)
                    start, end = (r_pt, p_pt) if kind == "assign" else (p_pt, r_pt)
                    col = assign_col if kind == "assign" else request_col
                    opts = {"dash": (5, 3)} if kind == "request" else {}
                    c.create_line(start[0], start[1], end[0], end[1], arrow="last",
                                  fill=col, width=3 if i in dead else 2.5, **opts)
                    # number of units, written beside the arrow on a small white tag
                    lx = (start[0] + end[0]) / 2 + nx * off * 1.8
                    ly = (start[1] + end[1]) / 2 + ny * off * 1.8
                    c.create_rectangle(lx - 8, ly - 8, lx + 8, ly + 8, fill="white", outline=col)
                    c.create_text(lx, ly, text=str(amount), fill="#222", font=(FONT, 9, "bold"))

        for i, (x, y) in ppos.items():
            c.create_oval(x - pr, y - pr, x + pr, y + pr,
                          fill="#fee2e2" if i in dead else "#e0e7ff",
                          outline=red if i in dead else PRIMARY, width=2)
            c.create_text(x, y, text=f"P{i}", font=(FONT, 11, "bold"))

        for j, (rx, ry, hw, hh) in boxes.items():
            c.create_rectangle(rx - hw, ry - hh, rx + hw, ry + hh, fill="#fffbeb", outline="#b7791f", width=2)
            c.create_text(rx, ry - hh + 9, text=f"R{j}", font=(FONT, 10, "bold"))
            for k in range(total[j]):
                col_i, row_i = k % per_row, k // per_row
                x0 = rx - hw + gap + col_i * (dot + gap)
                y0 = ry - hh + 18 + row_i * (dot + gap)
                c.create_oval(x0, y0, x0 + dot, y0 + dot, outline="#b7791f", width=1.5,
                              fill="#b7791f" if k < held[j] else "white")

        c.create_text(8, h - 20, anchor="sw", fill="#444", font=(FONT, 8),
                      text="Red solid arrow R->P: assigned (number = units held).   "
                           "Yellow dashed arrow P->R: requesting (number = units wanted).")
        c.create_text(8, h - 6, anchor="sw", fill="#444", font=(FONT, 8),
                      text="Filled dot: allocated instance.   Hollow dot: free instance.   "
                           "Red process circle: deadlocked.")

    # ---------- save / load ----------
    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            keys = ("total", "alloc", "max", "req")
            with open(path, "w") as f:
                json.dump({k: self.grids[k].to_text() for k in keys}, f, indent=2)

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if path:
            try:
                with open(path) as f:
                    data = json.load(f)
                self.load_data(data)
            except (OSError, KeyError, IndexError, ValueError, AttributeError):
                messagebox.showerror("Error", "Could not read that scenario file.")


if __name__ == "__main__":
    App().mainloop()
