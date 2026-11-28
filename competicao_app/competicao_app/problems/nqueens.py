"""Problema das N rainhas."""
from __future__ import annotations

from .base import COLORS, FONTS, THEME, Game, Param, Problem, Step, round_rect


def attacks(a, b) -> bool:
    (r1, c1), (r2, c2) = a, b
    return r1 == r2 or c1 == c2 or abs(r1 - r2) == abs(c1 - c2)


def make_view(n, queens, cursor=None, kind=None, attackers=(), bad=(), solved=False, fixed=None):
    return {
        "n": n,
        "queens": list(queens),
        "cursor": cursor,
        "kind": kind,
        "attackers": list(attackers),
        "bad": list(bad),
        "solved": solved,
        "fixed": fixed,
    }


def fixed_of(params):
    setup = params.get("setup") or {}
    return setup.get("fixed")


def pos(rc):
    return f"linha {rc[0] + 1}, coluna {rc[1] + 1}"


def backtracking(params: dict, show_conflicts: bool = True):
    """Uma rainha por linha, colunas da esquerda para a direita.
    Se houver rainha fixa, a linha dela é pulada e ela entra nos testes de ataque."""
    n = params["n"]
    fixed = fixed_of(params)
    queens: list[tuple[int, int]] = [fixed] if fixed else []
    rows = [r for r in range(n) if not fixed or r != fixed[0]]
    V = lambda **kw: make_view(n, queens, fixed=fixed, **kw)

    def solve(i):
        if i == len(rows):
            yield Step(V(solved=True), "Solução encontrada!", "done")
            return True
        r = rows[i]
        for c in range(n):
            att = [q for q in queens if attacks(q, (r, c))]
            if att:
                if show_conflicts:
                    yield Step(V(cursor=(r, c), kind="conflict", attackers=att),
                               f"{pos((r, c)).capitalize()}: atacada por {len(att)} rainha(s)", "conflict")
                continue
            queens.append((r, c))
            yield Step(V(cursor=(r, c), kind="place"), f"Coloca rainha na {pos((r, c))}", "place")
            if (yield from solve(i + 1)):
                return True
            queens.pop()
            yield Step(V(cursor=(r, c), kind="backtrack"),
                       f"Retrocede: remove a rainha da {pos((r, c))}", "backtrack")
        return False

    if not (yield from solve(0)):
        why = f" com uma rainha fixa na {pos(fixed)}" if fixed else f" para n = {n}"
        yield Step(V(), f"Não existe solução{why}", "fail")


def board_geometry(n, w, h):
    size = max(10, min(w, h) - 28)
    cell = size / n
    return (w - size) / 2, (h - size) / 2, cell


def cell_at(n, x, y, w, h):
    x0, y0, cell = board_geometry(n, w, h)
    c, r = int((x - x0) // cell), int((y - y0) // cell)
    if 0 <= r < n and 0 <= c < n and x >= x0 and y >= y0:
        return r, c
    return None


class QueensGame(Game):
    def __init__(self, n, fixed=None):
        self.n = n
        self.fixed = fixed
        self.queens: set[tuple[int, int]] = {fixed} if fixed else set()
        self.moves = 0

    def bad(self):
        qs = list(self.queens)
        out = set()
        for i in range(len(qs)):
            for j in range(i + 1, len(qs)):
                if attacks(qs[i], qs[j]):
                    out.add(qs[i])
                    out.add(qs[j])
        return out

    def view(self):
        return make_view(self.n, sorted(self.queens), bad=self.bad(), solved=self.solved(), fixed=self.fixed)

    def click(self, x, y, w, h):
        rc = cell_at(self.n, x, y, w, h)
        if rc is None:
            return None
        if rc == self.fixed:
            return "Essa rainha é a posição inicial fixa."
        if rc in self.queens:
            self.queens.remove(rc)
        else:
            if len(self.queens) >= self.n:
                return f"Já há {self.n} rainhas no tabuleiro: remova uma antes."
            self.queens.add(rc)
        self.moves += 1
        return None

    def solved(self):
        return len(self.queens) == self.n and not self.bad()


class NQueens(Problem):
    name = "N rainhas"
    order = 10
    description = ("Posicionar N rainhas num tabuleiro N×N sem que duas se ataquem "
                   "(mesma linha, coluna ou diagonal).")
    instructions = "Clique numa casa para colocar ou remover uma rainha. Rainhas em conflito ficam vermelhas."
    setup_hint = ("Antes de começar, clique numa casa do tabuleiro do algoritmo para fixar a primeira rainha "
                  "(clique de novo para soltar).")
    params = [Param("n", "Tamanho N", 4, 14, 8)]
    default_speed = 0.4

    def solvers(self):
        return {
            "Backtracking (mostra conflitos)": lambda p: backtracking(p, True),
            "Backtracking (só colocações)": lambda p: backtracking(p, False),
        }

    def new_setup(self, params):
        return {"fixed": None}

    def setup_click(self, setup, x, y, w, h, params):
        rc = cell_at(params["n"], x, y, w, h)
        if rc is None:
            return None
        if setup["fixed"] == rc:
            setup["fixed"] = None
            return "Primeira rainha liberada: o algoritmo começa do zero."
        setup["fixed"] = rc
        return f"Primeira rainha fixa na {pos(rc)}."

    def initial_view(self, params):
        f = fixed_of(params)
        return make_view(params["n"], [f] if f else [], fixed=f)

    def new_game(self, params):
        return QueensGame(params["n"], fixed_of(params))

    def draw(self, cv, v, w, h):
        n = v["n"]
        x0, y0, cell = board_geometry(n, w, h)
        light, dark = ("#dcfce7", "#86efac") if v["solved"] else ("#eef1f7", "#c7cfe0")
        gap = max(1.0, cell * 0.05)
        rad = cell * 0.18
        for r in range(n):
            for c in range(n):
                round_rect(cv, x0 + c * cell + gap, y0 + r * cell + gap,
                           x0 + (c + 1) * cell - gap, y0 + (r + 1) * cell - gap, rad,
                           fill=light if (r + c) % 2 == 0 else dark, outline="")

        def center(rc):
            r, c = rc
            return x0 + (c + 0.5) * cell, y0 + (r + 0.5) * cell

        font = (FONTS["ui"], -max(8, int(cell * 0.62)))
        cursor, kind = v["cursor"], v["kind"]
        fixed = tuple(v["fixed"]) if v.get("fixed") else None

        if fixed:
            fx, fy = center(fixed)
            rr = cell * 0.44
            cv.create_oval(fx - rr, fy - rr, fx + rr, fy + rr, fill=THEME["accent_soft"],
                           outline=THEME["accent"], width=2)

        if cursor is not None:
            cx, cy = center(cursor)
            for a in v["attackers"]:
                ax, ay = center(a)
                cv.create_line(ax, ay, cx, cy, fill=COLORS["conflict"], width=2, dash=(4, 3))
            r, c = cursor
            round_rect(cv, x0 + c * cell + gap, y0 + r * cell + gap,
                       x0 + (c + 1) * cell - gap, y0 + (r + 1) * cell - gap, rad,
                       fill="", outline=COLORS.get(kind, "#333"), width=3)
            if kind in ("conflict", "backtrack"):
                cv.create_text(cx, cy, text="♛", font=font, fill="#9ca3af")

        bad = set(map(tuple, v["bad"]))
        attackers = set(map(tuple, v["attackers"]))
        for q in v["queens"]:
            q = tuple(q)
            qx, qy = center(q)
            if q in bad or q in attackers:
                color = COLORS["conflict"]
            elif q == fixed:
                color = THEME["accent"]
            else:
                color = "#1f2937"
            cv.create_text(qx, qy, text="♛", font=font, fill=color)


PROBLEM = NQueens()
