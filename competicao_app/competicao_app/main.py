"""Competição: alunos (com material físico) × algoritmos de backtracking.

Todos os jogos numa só tela. Cada cartão tem seu cronômetro, sua velocidade e
seu botão "Aluno terminou"; dá para iniciar todos juntos ou um de cada vez.

Execute:  python main.py      (Python 3.9+ com Tkinter, sem outras dependências)

Atalhos: Espaço inicia/pausa todos; teclas 1 a 9 marcam "aluno terminou" no jogo de mesmo número.
"""
from __future__ import annotations

import time
import tkinter as tk

from problems import load_problems
from problems.base import COLORS, THEME
from widgets import RoundButton, Slider, Stepper, init_fonts, mono, ui

TICK_MS = 15
CPU_TIME_LIMIT = 1.5  # s, para medir o algoritmo sem animação

STATUS = {
    "ready": ("Pronto", "#eef0f5", THEME["muted"]),
    "running": ("Valendo", THEME["accent_soft"], THEME["accent_hover"]),
    "paused": ("Pausado", "#fef3c7", "#b45309"),
    "alg_ahead": ("Algoritmo terminou", "#fee2e2", "#b91c1c"),
    "student_ahead": ("Aluno terminou", "#dcfce7", "#15803d"),
    "student_won": ("Aluno venceu", "#16a34a", "#ffffff"),
    "alg_won": ("Algoritmo venceu", "#ef4444", "#ffffff"),
    "timed": ("Concluído", "#16a34a", "#ffffff"),
}


def fmt_clock(t: float | None) -> str:
    if t is None:
        return "00:00.0"
    m, s = divmod(t, 60)
    return f"{int(m):02d}:{s:04.1f}"


class GameCard(tk.Frame):
    def __init__(self, master, app, problem, number):
        super().__init__(master, bg=THEME["card"], highlightthickness=1,
                         highlightbackground=THEME["border"], highlightcolor=THEME["border"], padx=12, pady=8)
        self.app, self.problem, self.number = app, problem, number
        self.solver_names = list(problem.solvers())
        self.has_solver = bool(self.solver_names)
        self.solver_var = tk.IntVar(value=0)
        self.steppers: dict[str, Stepper] = {}
        self.setup = None
        self.view = None
        self._last_status = None
        self._build()
        self.setup = problem.new_setup(self.base_params())
        self.reset()

    # ------------------------------------------------------------ layout
    def _build(self):
        bg = THEME["card"]
        head = tk.Frame(self, bg=bg)
        head.pack(fill="x")
        badge = tk.Canvas(head, width=28, height=28, bg=bg, highlightthickness=0)
        badge.pack(side="left")
        badge.create_oval(1, 1, 27, 27, fill=THEME["text"], outline="")
        badge.create_text(14, 14, text=str(self.number), fill="#fff", font=ui(11, "bold"))
        tk.Label(head, text=self.problem.short_name or self.problem.name, bg=bg, fg=THEME["text"],
                 font=ui(13, "bold")).pack(side="left", padx=(8, 6))
        self.status = tk.Label(head, text="", font=ui(9, "bold"), padx=10, pady=3)
        self.status.pack(side="right")
        self.solver_label = tk.Label(head, text="", bg=bg, fg=THEME["muted"], font=ui(9), anchor="w")
        self.solver_label.pack(side="left", fill="x", expand=True)

        opts = tk.Frame(self, bg=bg)
        opts.pack(fill="x", pady=(6, 0))
        if self.has_solver or self.problem.setup_actions():
            self.menu_btn = RoundButton(opts, "⚙ Opções", self._open_menu, height=28, width=92, font=ui(9, "bold"))
            self.menu_btn.pack(side="left")
        for p in self.problem.params:
            s = Stepper(opts, p.label, p.min, p.max, p.default, self.on_param_change)
            s.pack(side="left", padx=(12, 0))
            self.steppers[p.key] = s
        if self.has_solver:
            self.speed_label = tk.Label(opts, bg=bg, fg=THEME["text"], font=mono(9, "bold"), width=9, anchor="e")
            self.speed_label.pack(side="right")
            self.speed = Slider(opts, self.problem.default_speed, lambda v: self._speed_changed())
            self.speed.configure(width=110)
            self.speed.pack(side="right")
            self._speed_changed()

        foot = tk.Frame(self, bg=bg)
        foot.pack(side="bottom", fill="x", pady=(4, 0))
        self.student_clock = self._timer(foot, "ALUNO")
        if self.has_solver:
            self.alg_clock = self._timer(foot, "ALGORITMO", padx=(12, 0))
        btns = tk.Frame(foot, bg=bg)
        btns.pack(side="right")
        self.play_btn = RoundButton(btns, "▶", self.toggle, variant="primary", width=40, height=36, font=ui(12, "bold"))
        self.play_btn.pack(side="left", padx=2)
        RoundButton(btns, "⟲", self.reset, width=40, height=36, font=ui(12, "bold")).pack(side="left", padx=2)
        RoundButton(btns, "✋ Terminou", self.student_finished, variant="success",
                    width=98, height=36, font=ui(10, "bold")).pack(side="left", padx=(2, 0))

        self.message = tk.Label(self, text="", bg=bg, fg=THEME["muted"], font=ui(9), anchor="w", justify="left")
        self.message.pack(side="bottom", fill="x")
        self.message.bind("<Configure>", lambda e: self.message.config(wraplength=max(100, e.width - 4)))

        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, height=60)
        self.canvas.pack(fill="both", expand=True, pady=4)
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.canvas.bind("<Button-1>", self.on_canvas_click)


    def _timer(self, parent, label, padx=(0, 0)):
        box = tk.Frame(parent, bg=THEME["card"])
        box.pack(side="left", padx=padx)
        tk.Label(box, text=label, bg=THEME["card"], fg=THEME["muted"], font=ui(8, "bold")).pack(anchor="w")
        value = tk.Label(box, text=fmt_clock(None), bg=THEME["card"], fg=THEME["text"], font=mono(16, "bold"))
        value.pack(anchor="w")
        return value

    def _open_menu(self):
        m = tk.Menu(self, tearoff=0, font=ui(10))
        if self.has_solver:
            for i, name in enumerate(self.solver_names):
                m.add_radiobutton(label=name, variable=self.solver_var, value=i, command=self.reset)
        actions = self.problem.setup_actions()
        if actions:
            if self.has_solver:
                m.add_separator()
            for label, fn in actions.items():
                m.add_command(label=label, command=lambda fn=fn: self._run_action(fn))
        b = self.menu_btn
        m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def _run_action(self, fn):
        if self.started:
            self.set_message("Reinicie (⟲) para mudar a configuração.", COLORS["backtrack"])
            return
        msg = fn(self.setup, self.base_params())
        self.reset()
        if msg:
            self.set_message(msg, THEME["accent"])

    # ----------------------------------------------------------- helpers
    def base_params(self):
        return {k: s.value for k, s in self.steppers.items()}

    def params(self):
        p = self.base_params()
        p["setup"] = self.setup
        return p

    def steps_per_second(self):
        return 10 ** (self.speed.get() * 3)

    def _speed_changed(self):
        self.speed_label.config(text=f"{self.steps_per_second():.0f} p/s")

    def set_message(self, text, color=None):
        self.message.config(text=text, fg=color or THEME["muted"])

    def show(self, view):
        self.view = view
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.view is not None and w > 20 and h > 20:
            self.problem.draw(self.canvas, self.view, w, h)

    # ----------------------------------------------------------- control
    def on_param_change(self):
        self.setup = self.problem.new_setup(self.base_params())
        self.reset()

    def reset(self):
        self.running = False
        self.started = False
        self.clock = 0.0
        self.acc = 0.0
        self.steps = self.backtracks = 0
        self.alg_time = self.student_time = None
        self.cpu_report = ""
        params = self.params()
        if self.has_solver:
            name = self.solver_names[self.solver_var.get()]
            self.gen = self.problem.solvers()[name](params)
            self.alg_done = False
            self.solver_label.config(text=name)
        else:
            self.gen = None
            self.alg_done = True
            self.solver_label.config(text="só cronômetro")
        self.show(self.problem.initial_view(params))
        self.set_message(self.problem.setup_hint or self.problem.description)
        self.update_display()

    def start(self):
        if self.finished():
            return
        self.running = True
        self.started = True
        self.last = time.perf_counter()

    def pause(self):
        self.running = False

    def toggle(self):
        self.pause() if self.running else self.start()
        self.update_display()

    def finished(self):
        return self.student_time is not None and self.alg_done

    def student_finished(self):
        if not self.started or self.student_time is not None:
            return
        if self.running:
            self.clock += time.perf_counter() - self.last
            self.last = time.perf_counter()
        self.student_time = self.clock
        if self.finished():
            self.running = False
        self.update_display()

    def on_canvas_click(self, event):
        if not self.problem.setup_hint:
            return
        if self.started:
            self.set_message("Reinicie (⟲) para mudar a configuração inicial.", COLORS["backtrack"])
            return
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        msg = self.problem.setup_click(self.setup, event.x, event.y, w, h, self.base_params())
        if msg is None:
            return
        self.reset()
        self.set_message(msg, THEME["accent"])

    def tick(self, now):
        if not self.running:
            return
        dt = now - self.last
        self.last = now
        self.clock += dt
        if not self.alg_done:
            self.acc += self.steps_per_second() * dt
            k = int(self.acc)
            self.acc -= k
            if k:
                self.advance(k)
        if self.finished():
            self.running = False

    def advance(self, k):
        last = None
        for _ in range(k):
            try:
                step = next(self.gen)
            except StopIteration:
                self.alg_done = True
                break
            last = step
            self.steps += 1
            if step.kind == "backtrack":
                self.backtracks += 1
            if step.kind in ("done", "fail"):
                self.alg_done = True
                break
        if last is not None:
            self.show(last.view)
            self.set_message(last.message, COLORS.get(last.kind))
        if self.alg_done:
            self.alg_time = self.clock
            self.cpu_report = self.measure_cpu()
            self.set_message(f"{self.message.cget('text')}\n{self.cpu_report}", self.message.cget("fg"))

    def measure_cpu(self):
        gen = self.problem.solvers()[self.solver_names[self.solver_var.get()]](self.params())
        t0 = time.perf_counter()
        n = 0
        for n, _ in enumerate(gen, 1):
            if n % 1000 == 0 and time.perf_counter() - t0 > CPU_TIME_LIMIT:
                return f"Sem animação: não terminou em {CPU_TIME_LIMIT} s ({n} passos)"
        return f"Sem animação: {n} passos em {(time.perf_counter() - t0) * 1000:.1f} ms"

    # ----------------------------------------------------------- display
    def result(self):
        """Chave de STATUS para a situação atual."""
        s, a = self.student_time, self.alg_time
        if not self.has_solver:
            if s is not None:
                return "timed"
        elif s is not None and a is not None:
            return "student_won" if s < a else "alg_won"
        elif s is not None:
            return "student_ahead"
        elif a is not None:
            return "alg_ahead"
        if self.running:
            return "running"
        return "paused" if self.started else "ready"

    def update_display(self):
        live = self.clock + (time.perf_counter() - self.last if self.running else 0)
        def show_clock(label, final):
            if final is not None:
                label.config(text=fmt_clock(final), fg=THEME["text"])
            elif self.started:
                label.config(text=fmt_clock(live), fg=THEME["accent"] if self.running else THEME["muted"])
            else:
                label.config(text=fmt_clock(None), fg="#c4c8d4")
        show_clock(self.student_clock, self.student_time)
        if self.has_solver:
            show_clock(self.alg_clock, self.alg_time)
        key = self.result()
        if key != self._last_status:
            text, bg, fg = STATUS[key]
            self.status.config(text=text, bg=bg, fg=fg)
            self._last_status = key
        self.play_btn.text = "❚❚" if self.running else "▶"
        self.play_btn.draw()


class Scoreboard(tk.Frame):
    def __init__(self, master, cards):
        super().__init__(master, bg=THEME["card"], highlightthickness=1,
                         highlightbackground=THEME["border"], padx=16, pady=12)
        self.cards = cards
        tk.Label(self, text="Placar", bg=THEME["card"], fg=THEME["text"], font=ui(13, "bold")).pack(anchor="w")
        self.total = tk.Label(self, text="", bg=THEME["card"], fg=THEME["accent"], font=ui(22, "bold"))
        self.total.pack(anchor="w", pady=(2, 10))
        grid = tk.Frame(self, bg=THEME["card"])
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        for j, h in enumerate(["", "Jogo", "Aluno", "Algoritmo", ""]):
            tk.Label(grid, text=h.upper(), bg=THEME["card"], fg=THEME["muted"], font=ui(8, "bold")).grid(
                row=0, column=j, sticky="w", padx=4)
        self.rows = []
        for i, c in enumerate(cards, 1):
            labels = []
            for j, (txt, f) in enumerate([(str(c.number), ui(10, "bold")),
                                          (c.problem.short_name or c.problem.name, ui(10)),
                                          ("", mono(10)), ("", mono(10)), ("", ui(9, "bold"))]):
                lab = tk.Label(grid, text=txt, bg=THEME["card"], fg=THEME["text"], font=f)
                lab.grid(row=i, column=j, sticky="w", padx=4, pady=3)
                labels.append(lab)
            self.rows.append(labels)

    def refresh(self):
        st = al = 0
        for c, labels in zip(self.cards, self.rows):
            labels[2].config(text=fmt_clock(c.student_time) if c.student_time is not None else "--")
            labels[3].config(text=(fmt_clock(c.alg_time) if c.alg_time is not None else "--") if c.has_solver else "—")
            key = c.result()
            if key == "student_won":
                st += 1
                labels[4].config(text="Aluno", fg="#15803d")
            elif key == "alg_won":
                al += 1
                labels[4].config(text="Algoritmo", fg="#b91c1c")
            elif key == "timed":
                labels[4].config(text="Concluído", fg=THEME["muted"])
            else:
                labels[4].config(text="")
        self.total.config(text=f"Alunos {st}  ×  {al} Algoritmos")


class App:
    def __init__(self, root):
        self.root = root
        root.title("Competição: Alunos × Backtracking")
        root.geometry("1500x920")
        try:  # abre maximizada (Windows/macOS: state; Linux: -zoomed)
            root.state("zoomed")
        except tk.TclError:
            try:
                root.attributes("-zoomed", True)
            except tk.TclError:
                pass
        root.minsize(1000, 640)
        root.configure(bg=THEME["bg"])
        init_fonts()

        top = tk.Frame(root, bg=THEME["card"], padx=20, pady=12, highlightthickness=1,
                       highlightbackground=THEME["border"])
        top.pack(fill="x")
        tk.Label(top, text="Alunos", bg=THEME["card"], fg=THEME["text"], font=ui(18, "bold")).pack(side="left")
        tk.Label(top, text=" × Backtracking", bg=THEME["card"], fg=THEME["accent"], font=ui(18, "bold")).pack(side="left")
        for text, cmd, var, w in [("⟲  Reiniciar todos", self.reset_all, "secondary", 160),
                                  ("❚❚  Pausar todos", self.pause_all, "secondary", 150),
                                  ("▶  Iniciar todos", self.start_all, "primary", 160)]:
            RoundButton(top, text, cmd, variant=var, width=w, height=40, font=ui(11, "bold")).pack(side="right", padx=4)
        tk.Label(top, text="Espaço: iniciar/pausar todos  ·  1 a 5: aluno terminou  ·  F11: tela cheia",
                 bg=THEME["card"], fg=THEME["muted"], font=ui(9)).pack(side="right", padx=16)

        grid = tk.Frame(root, bg=THEME["bg"], padx=10, pady=10)
        grid.pack(fill="both", expand=True)
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="c")
        problems = load_problems()
        rows = max(1, (len(problems) + 1) // 2)  # jogos nas colunas 0 e 1, placar na coluna 2
        for r in range(rows):
            grid.rowconfigure(r, weight=1, uniform="r")

        self.cards = []
        for i, p in enumerate(problems):
            card = GameCard(grid, self, p, i + 1)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=5, pady=5)
            self.cards.append(card)
        self.scoreboard = Scoreboard(grid, self.cards)
        self.scoreboard.grid(row=0, column=2, rowspan=rows, sticky="nsew", padx=5, pady=5)

        root.bind("<Key>", self.on_key)
        root.bind("<F11>", lambda e: root.attributes("-fullscreen", not root.attributes("-fullscreen")))
        root.bind("<Escape>", lambda e: root.attributes("-fullscreen", False))
        root.after(TICK_MS, self.tick)

    def start_all(self):
        now = time.perf_counter()
        for c in self.cards:
            if not c.finished():
                c.running = c.started = True
                c.last = now  # mesmo instante para todos

    def pause_all(self):
        for c in self.cards:
            c.pause()

    def reset_all(self):
        for c in self.cards:
            c.reset()

    def on_key(self, event):
        if event.keysym == "space":
            self.pause_all() if any(c.running for c in self.cards) else self.start_all()
        elif event.char.isdigit() and 1 <= int(event.char) <= len(self.cards):
            self.cards[int(event.char) - 1].student_finished()

    def tick(self):
        now = time.perf_counter()
        for c in self.cards:
            c.tick(now)
            c.update_display()
        self.scoreboard.refresh()
        self.root.after(TICK_MS, self.tick)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
