"""Widgets planos e arredondados desenhados em tk.Canvas (sem dependências externas)."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

from problems.base import FONTS, THEME, round_rect


def pick_font(candidates, fallback):
    families = set(tkfont.families())
    for name in candidates:
        if name in families:
            return name
    return fallback


def init_fonts():
    FONTS["ui"] = pick_font(["Inter", "Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu",
                             "Cantarell", "Noto Sans", "DejaVu Sans"], "TkDefaultFont")
    FONTS["mono"] = pick_font(["JetBrains Mono", "Cascadia Mono", "SF Mono", "Menlo", "Consolas",
                               "Ubuntu Mono", "DejaVu Sans Mono"], "TkFixedFont")


def ui(size, weight="normal"):
    return (FONTS["ui"], size, weight)


def mono(size, weight="normal"):
    return (FONTS["mono"], size, weight)


class RoundButton(tk.Canvas):
    VARIANTS = {
        # fundo, fundo no hover, texto
        "primary": ("accent", "accent_hover", "#ffffff"),
        "success": ("#16a34a", "#15803d", "#ffffff"),
        "secondary": ("secondary", "secondary_hover", "text"),
        "option": ("card", "secondary", "text"),
        "selected": ("accent_soft", "accent_soft", "accent"),
    }

    def __init__(self, master, text, command=None, variant="secondary", height=38,
                 width=None, anchor="center", font=None, radius=10):
        super().__init__(master, height=height, highlightthickness=0, bd=0,
                         bg=master["bg"], cursor="hand2")
        if width:
            self.configure(width=width)
        self.text, self.command, self.variant = text, command, variant
        self.anchor, self.radius = anchor, radius
        self.font = font or ui(10, "bold")
        self.hover = False
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", self._click)

    def _color(self, key):
        return THEME.get(key, key)

    def _set_hover(self, v):
        self.hover = v
        self.draw()

    def _click(self, e):
        if self.command and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.command()

    def set_variant(self, variant):
        self.variant = variant
        self.draw()

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4:
            return
        bg, bg_hover, fg = self.VARIANTS[self.variant]
        round_rect(self, 1, 1, w - 1, h - 1, self.radius,
                   fill=self._color(bg_hover if self.hover else bg), outline="")
        if self.anchor == "w":
            if self.variant == "selected":
                self.create_oval(12, h / 2 - 4, 20, h / 2 + 4, fill=THEME["accent"], outline="")
            self.create_text(30, h / 2, text=self.text, anchor="w", font=self.font, fill=self._color(fg))
        else:
            self.create_text(w / 2, h / 2, text=self.text, font=self.font, fill=self._color(fg))


class OptionList(tk.Frame):
    """Lista vertical de opções exclusivas (substitui o combobox)."""

    def __init__(self, master, command):
        super().__init__(master, bg=master["bg"])
        self.command = command
        self.buttons: list[RoundButton] = []
        self.selected = 0

    def set_options(self, labels, selected=0):
        for b in self.buttons:
            b.destroy()
        self.buttons = []
        for i, label in enumerate(labels):
            b = RoundButton(self, label, lambda i=i: self.select(i), variant="option",
                            height=34, anchor="w", font=ui(10))
            b.pack(fill="x", pady=1)
            self.buttons.append(b)
        self.select(selected, notify=False)

    def select(self, i, notify=True):
        self.selected = i
        for j, b in enumerate(self.buttons):
            b.set_variant("selected" if j == i else "option")
        if notify and self.command:
            self.command(i)


class Stepper(tk.Frame):
    """Rótulo  [−] valor [+]"""

    def __init__(self, master, label, vmin, vmax, value, command):
        super().__init__(master, bg=master["bg"])
        self.vmin, self.vmax, self.value, self.command = vmin, vmax, value, command
        tk.Label(self, text=label, bg=self["bg"], fg=THEME["text"], font=ui(10)).pack(side="left")
        RoundButton(self, "+", lambda: self.change(+1), width=32, height=30, font=ui(12, "bold")).pack(side="right")
        self.label = tk.Label(self, text=str(value), width=3, bg=self["bg"], fg=THEME["text"], font=mono(12, "bold"))
        self.label.pack(side="right", padx=4)
        RoundButton(self, "−", lambda: self.change(-1), width=32, height=30, font=ui(12, "bold")).pack(side="right")

    def change(self, delta):
        v = max(self.vmin, min(self.vmax, self.value + delta))
        if v != self.value:
            self.value = v
            self.label.config(text=str(v))
            self.command()


class Slider(tk.Canvas):
    def __init__(self, master, value=0.5, command=None):
        super().__init__(master, height=26, highlightthickness=0, bd=0, bg=master["bg"], cursor="hand2")
        self.value, self.command = value, command
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)

    def get(self):
        return self.value

    def set(self, v):
        self.value = max(0.0, min(1.0, v))
        self.draw()
        if self.command:
            self.command(self.value)

    def _drag(self, e):
        w = self.winfo_width()
        self.set((e.x - 10) / max(1, w - 20))

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 30:
            return
        y = h / 2
        x = 10 + self.value * (w - 20)
        round_rect(self, 10, y - 3, w - 10, y + 3, 3, fill=THEME["secondary_hover"], outline="")
        round_rect(self, 10, y - 3, max(x, 16), y + 3, 3, fill=THEME["accent"], outline="")
        self.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#ffffff", outline=THEME["accent"], width=3)
