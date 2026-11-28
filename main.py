"""Backtracking × Alunos: visualização passo a passo e modo corrida.

Execute:  python main.py
Requer apenas Python 3.9+ com Tkinter.
"""
from __future__ import annotations

import time
import tkinter as tk

from problems import load_problems
from problems.base import COLORS, THEME
from widgets import OptionList, RoundButton, Slider, Stepper, init_fonts, mono, ui

TICK_MS = 15
CPU_STEP_CAP = 3_000_000  # limite de passos ao medir o tempo sem animação
SIDEBAR_W = 300

BANNER_STYLES = {
    "neutral": ("#eef0f5", THEME["muted"]),
    "info": (THEME["accent_soft"], THEME["accent_hover"]),
    "win": ("#dcfce7", "#15803d"),
    "lose": ("#fee2e2", "#b91c1c"),
    "warn": ("#fef3c7", "#b45309"),
}


def fmt_time(t: float | None) -> str:
    return "0.0" if t is None else f"{t:.1f}"


class Card(tk.Frame):
    """Cartão com título, cronômetro, canvas, estatísticas e mensagem."""

    def __init__(self, master, title, subtitle):
        super().__init__(master, bg=THEME["card"], highlightthickness=1,
                         highlightbackground=THEME["border"], highlightcolor=THEME["border"],
                         padx=16, pady=14)
        head = tk.Frame(self, bg=THEME["card"])
        head.pack(fill="x")
        left = tk.Frame(head, bg=THEME["card"])
        left.pack(side="left")
        tk.Label(left, text=title, bg=THEME["card"], fg=THEME["text"], font=ui(15, "bold")).pack(anchor="w")
        tk.Label(left, text=subtitle, bg=THEME["card"], fg=THEME["muted"], font=ui(9)).pack(anchor="w")
        timer_box = tk.Frame(head, bg=THEME["card"])
        timer_box.pack(side="right")
        self.timer = tk.Label(timer_box, text=fmt_time(None), bg=THEME["card"], fg=THEME["text"],
                              font=mono(24, "bold"))
        self.timer.pack(side="left")
        tk.Label(timer_box, text=" s", bg=THEME["card"], fg=THEME["muted"], font=ui(12)).pack(side="left", anchor="s", pady=(0, 5))

        self.canvas = tk.Canvas(self, bg=THEME["card"], highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True, pady=(8, 8))

        self.stats = tk.Frame(self, bg=THEME["card"])
        self.stats.pack(fill="x")
        self.message = tk.Label(self, text="", bg=THEME["card"], fg=THEME["muted"], font=ui(10),
                                anchor="w", justify="left")
        self.message.pack(fill="x", pady=(6, 0))
        self.message.bind("<Configure>", lambda e: self.message.config(wraplength=max(100, e.width - 4)))

        self.problem = None
        self.view = None
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self._chips: dict[str, tk.Label] = {}

    def set_stats(self, items: list[tuple[str, str]]):
        keys = [k for k, _ in items]
        if list(self._chips) != keys:
            for w in self.stats.winfo_children():
                w.destroy()
            self._chips = {}
            for k in keys:
                chip = tk.Frame(self.stats, bg=THEME["secondary"], padx=10, pady=4)
                chip.pack(side="left", padx=(0, 6))
                tk.Label(chip, text=k, bg=THEME["secondary"], fg=THEME["muted"], font=ui(9)).pack(side="left")
                val = tk.Label(chip, text="", bg=THEME["secondary"], fg=THEME["text"], font=mono(10, "bold"))
                val.pack(side="left", padx=(6, 0))
                self._chips[k] = val
        for k, v in items:
            self._chips[k].config(text=v)

    def set_message(self, text, color=None):
        self.message.config(text=text, fg=color or THEME["muted"])

    def show(self, problem, view):
        self.problem, self.view = problem, view
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        if self.problem is None or self.view is None:
            return
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w > 20 and h > 20:
            self.problem.draw(self.canvas, self.view, w, h)


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Backtracking × Alunos")
        root.geometry("1360x820")
        root.minsize(1000, 620)
        root.configure(bg=THEME["bg"])
        init_fonts()

        self.problems = load_problems()
        self.problem = None
        self.steppers: dict[str, Stepper] = {}
        self.setup = None

        # estado do algoritmo
        self.gen = None
        self.running = False
        self.acc = 0.0
        self.last_tick = 0.0
        self.alg_steps = 0
        self.alg_backtracks = 0
        self.alg_done = False
        self.alg_run_time = 0.0

        # estado da corrida
        self.race = False
        self.race_start = 0.0
        self.alg_time = None
        self.student_time = None
        self.game = None
        self.clock_job = None
        self.tick_job = None

        self._build_ui()
        self.select_problem(0)

    # ------------------------------------------------------------------ UI
    def _section(self, parent, text):
        tk.Label(parent, text=text.upper(), bg=THEME["card"], fg=THEME["muted"],
                 font=ui(8, "bold")).pack(anchor="w", pady=(18, 6))

    def _build_ui(self):
        side = tk.Frame(self.root, bg=THEME["card"], width=SIDEBAR_W, padx=20, pady=20,
                        highlightthickness=1, highlightbackground=THEME["border"])
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="Backtracking", bg=THEME["card"], fg=THEME["text"],
                 font=ui(18, "bold")).pack(anchor="w")
        tk.Label(side, text="× Alunos", bg=THEME["card"], fg=THEME["accent"],
                 font=ui(18, "bold")).pack(anchor="w")

        self._section(side, "Problema")
        self.problem_list = OptionList(side, self.select_problem)
        self.problem_list.pack(fill="x")
        self.problem_list.set_options([p.name for p in self.problems])

        self._section(side, "Algoritmo")
        self.solver_list = OptionList(side, lambda i: self.reset())
        self.solver_list.pack(fill="x")

        self._section(side, "Tamanho")
        self.params_frame = tk.Frame(side, bg=THEME["card"])
        self.params_frame.pack(fill="x")

        self._section(side, "Velocidade do algoritmo")
        sp = tk.Frame(side, bg=THEME["card"])
        sp.pack(fill="x")
        self.speed_label = tk.Label(sp, bg=THEME["card"], fg=THEME["text"], font=mono(10, "bold"), width=12, anchor="e")
        self.speed_label.pack(side="right")
        self.speed_slider = Slider(sp, 0.35, lambda v: self._update_speed_label())
        self.speed_slider.pack(side="left", fill="x", expand=True)
        self._update_speed_label()

        tk.Frame(side, bg=THEME["card"], height=22).pack()
        RoundButton(side, "🏁  Iniciar corrida", self.start_race, variant="primary",
                    height=46, font=ui(12, "bold"), radius=12).pack(fill="x")

        grid = tk.Frame(side, bg=THEME["card"])
        grid.pack(fill="x", pady=(10, 0))
        grid.columnconfigure((0, 1), weight=1, uniform="g")
        buttons = [("▶  Animar", self.start), ("⏸  Pausar", self.pause),
                   ("⏭  Passo", self.step_once), ("⏩  Até o fim", self.finish_now)]
        for i, (text, cmd) in enumerate(buttons):
            RoundButton(grid, text, cmd).grid(row=i // 2, column=i % 2, sticky="ew",
                                              padx=(0 if i % 2 == 0 else 4, 4 if i % 2 == 0 else 0), pady=3)
        RoundButton(side, "⟲  Reiniciar", self.reset).pack(fill="x", pady=(3, 0))

        self.info = tk.Label(side, text="", bg=THEME["card"], fg=THEME["muted"], font=ui(9),
                             justify="left", wraplength=SIDEBAR_W - 44, anchor="w")
        self.info.pack(side="bottom", fill="x")

        main = tk.Frame(self.root, bg=THEME["bg"], padx=20, pady=18)
        main.pack(side="left", fill="both", expand=True)

        self.banner = tk.Label(main, text="", font=ui(13, "bold"), pady=10)
        self.banner.pack(fill="x")

        boards = tk.Frame(main, bg=THEME["bg"])
        boards.pack(fill="both", expand=True, pady=(14, 0))
        boards.columnconfigure(0, weight=1, uniform="b")
        boards.columnconfigure(1, weight=1, uniform="b")
        boards.rowconfigure(0, weight=1)
        self.student_card = Card(boards, "Você", "Resolva no seu tabuleiro")
        self.student_card.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self.alg_card = Card(boards, "Algoritmo", "Busca com retrocesso")
        self.alg_card.grid(row=0, column=1, sticky="nsew", padx=(9, 0))

        self.student_card.canvas.bind("<Button-1>", self.on_student_click)
        self.alg_card.canvas.bind("<Button-1>", self.on_alg_click)
        self.root.bind("<Key>", self.on_key)

    def _build_params(self):
        for child in self.params_frame.winfo_children():
            child.destroy()
        self.steppers = {}
        for p in self.problem.params:
            s = Stepper(self.params_frame, p.label, p.min, p.max, p.default, self.on_param_change)
            s.pack(fill="x", pady=2)
            self.steppers[p.key] = s

    # -------------------------------------------------------------- helpers
    def speed(self) -> float:
        """Passos por segundo, escala logarítmica de 1 a 1000."""
        return 10 ** (self.speed_slider.get() * 3)

    def _update_speed_label(self):
        if hasattr(self, "speed_label"):
            self.speed_label.config(text=f"{self.speed():.0f} passos/s")

    def base_params(self) -> dict:
        return {k: s.value for k, s in self.steppers.items()}

    def params(self) -> dict:
        p = self.base_params()
        p["setup"] = self.setup
        return p

    def solver(self):
        names = list(self.problem.solvers())
        return self.problem.solvers()[names[self.solver_list.selected]]

    def set_banner(self, text, style="neutral"):
        bg, fg = BANNER_STYLES[style]
        self.banner.config(text=text, bg=bg, fg=fg)

    def can_setup(self):
        return bool(self.problem.setup_hint) and self.alg_steps == 0 and not self.running and not self.race

    # ------------------------------------------------------------- control
    def select_problem(self, i):
        self.problem = self.problems[i]
        self._build_params()
        self.solver_list.set_options(list(self.problem.solvers()))
        self.setup = self.problem.new_setup(self.base_params())
        self.info.config(text=self.problem.description)
        self.reset()

    def on_param_change(self):
        self.setup = self.problem.new_setup(self.base_params())
        self.reset()

    def reset(self):
        self.pause()
        self._stop_clock()
        params = self.params()
        self.gen = self.solver()(params)
        self.alg_steps = self.alg_backtracks = 0
        self.alg_done = False
        self.alg_run_time = 0.0
        self.race = False
        self.alg_time = self.student_time = None
        self.game = self.problem.new_game(params)
        self.alg_card.show(self.problem, self.problem.initial_view(params))
        self.student_card.show(self.problem, self.game.view())
        self.alg_card.set_message(self.problem.setup_hint)
        self.student_card.set_message(self.problem.instructions)
        self.set_banner("Modo livre: anime o algoritmo ou inicie uma corrida", "neutral")
        self.update_footers()

    def start(self):
        if self.alg_done or self.running:
            return
        self.running = True
        self.acc = 0.0
        self.last_tick = time.perf_counter()
        self.tick_job = self.root.after(TICK_MS, self.tick)

    def pause(self):
        self.running = False
        if self.tick_job is not None:
            self.root.after_cancel(self.tick_job)
            self.tick_job = None

    def step_once(self):
        if self.race:
            return  # na corrida não vale avançar manualmente
        self.pause()
        self.advance(1)

    def finish_now(self):
        if self.race:
            return
        self.pause()
        self.advance(CPU_STEP_CAP)

    def start_race(self):
        self.reset()
        self.race = True
        self.race_start = time.perf_counter()
        self.set_banner(f"Corrida em andamento! O algoritmo anda a {self.speed():.0f} passos/s", "info")
        self.student_card.canvas.focus_set()
        self.start()
        self._tick_clock()

    # ------------------------------------------------------------ algorithm
    def advance(self, k: int):
        last = None
        for _ in range(k):
            try:
                step = next(self.gen)
            except StopIteration:
                self.alg_done = True
                break
            last = step
            self.alg_steps += 1
            if step.kind == "backtrack":
                self.alg_backtracks += 1
            if step.kind in ("done", "fail"):
                self.alg_done = True
                break
        if last is not None:
            self.alg_card.show(self.problem, last.view)
            self.alg_card.set_message(last.message, COLORS.get(last.kind))
        self.update_footers()
        if self.alg_done:
            self.pause()
            self.on_alg_finished()

    def tick(self):
        self.tick_job = None
        if not self.running:
            return
        now = time.perf_counter()
        dt = now - self.last_tick
        self.last_tick = now
        self.alg_run_time += dt
        self.acc += self.speed() * dt
        k = int(self.acc)
        self.acc -= k
        if k:
            self.advance(k)
        else:
            self.update_footers()
        if self.running:
            self.tick_job = self.root.after(TICK_MS, self.tick)

    def on_alg_finished(self):
        if self.race and self.alg_time is None:
            self.alg_time = time.perf_counter() - self.race_start
            self.judge()
        self.update_footers()
        self.report_cpu_time()

    def report_cpu_time(self):
        """Roda o algoritmo de novo, sem animação, para mostrar o custo real."""
        gen = self.solver()(self.params())
        t0 = time.perf_counter()
        n = 0
        for _ in gen:
            n += 1
            if n >= CPU_STEP_CAP:
                break
        dt = time.perf_counter() - t0
        msg = self.alg_card.message.cget("text")
        self.alg_card.message.config(text=f"{msg}\nSem animação: {n} passos em {dt * 1000:.1f} ms")

    def on_alg_click(self, event):
        if not self.problem.setup_hint:
            return
        if not self.can_setup():
            self.alg_card.set_message("Reinicie (⟲) para mudar a posição inicial.", COLORS["backtrack"])
            return
        c = self.alg_card.canvas
        msg = self.problem.setup_click(self.setup, event.x, event.y, c.winfo_width(), c.winfo_height(),
                                       self.base_params())
        if msg is None:
            return
        self.reset()
        self.alg_card.set_message(msg, THEME["accent"])

    # -------------------------------------------------------------- student
    def on_student_click(self, event):
        if self.game is None or (self.race and self.student_time is not None):
            return
        c = self.student_card.canvas
        msg = self.game.click(event.x, event.y, c.winfo_width(), c.winfo_height())
        self._after_student_action(msg)

    def on_key(self, event):
        if self.game is None or not event.char or (self.race and self.student_time is not None):
            return
        self._after_student_action(self.game.key(event.char))

    def _after_student_action(self, msg):
        if msg:
            self.student_card.set_message(msg, COLORS["conflict"])
        else:
            self.student_card.set_message(self.problem.instructions)
        self.student_card.show(self.problem, self.game.view())
        if self.game.solved():
            if self.race and self.student_time is None:
                self.student_time = time.perf_counter() - self.race_start
                self.judge()
            elif not self.race:
                self.set_banner(f"Resolvido em {self.game.moves} jogadas!", "win")
        self.update_footers()

    # ---------------------------------------------------------------- race
    def judge(self):
        s, a = self.student_time, self.alg_time
        if s is not None and a is None:
            self.set_banner(f"🎉  Você venceu o algoritmo em {s:.1f} s!", "win")
        elif a is not None and s is None:
            self.set_banner(f"O algoritmo terminou primeiro ({a:.1f} s). Continue, seu tempo ainda conta!", "lose")
        elif s is not None and a is not None:
            if s < a:
                self.set_banner(f"🎉  Você venceu! {s:.1f} s contra {a:.1f} s do algoritmo", "win")
            else:
                self.set_banner(f"Você terminou em {s:.1f} s; o algoritmo, em {a:.1f} s", "warn")
            self.race = False
            self._stop_clock()

    def _tick_clock(self):
        self.update_footers()
        if self.race:
            self.clock_job = self.root.after(100, self._tick_clock)

    def _stop_clock(self):
        if self.clock_job is not None:
            self.root.after_cancel(self.clock_job)
            self.clock_job = None

    def update_footers(self):
        now = time.perf_counter()
        if self.race or self.student_time is not None or self.alg_time is not None:
            st = self.student_time if self.student_time is not None else (
                now - self.race_start if self.race else None)
            at = self.alg_time if self.alg_time is not None else (
                now - self.race_start if self.race else None)
        else:
            st, at = None, (self.alg_run_time if self.alg_steps else None)
        moves = self.game.moves if self.game else 0
        self.student_card.timer.config(text=fmt_time(st))
        self.alg_card.timer.config(text=fmt_time(at))
        self.student_card.set_stats([("Jogadas", str(moves))])
        self.alg_card.set_stats([("Passos", str(self.alg_steps)), ("Retrocessos", str(self.alg_backtracks))])


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
