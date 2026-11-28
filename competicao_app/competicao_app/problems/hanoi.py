"""Torres de Hanói.

Dois algoritmos:
  * Recursivo: a solução clássica, ótima (2^n - 1 movimentos). É divisão e
    conquista, não há retrocesso.
  * Backtracking (DFS): busca em profundidade no espaço de estados, sem repetir
    estados já visitados. Testa movimentos numa ordem fixa e desfaz quando chega
    a um beco sem saída. Encontra uma solução, em geral bem longe da ótima.
"""
from __future__ import annotations


from .base import COLORS, FONTS, THEME, Game, Param, Problem, Step, round_rect

PEGS = "ABC"
MOVE_ORDER = [(0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1)]


def make_view(n, pegs, arrow=None, kind=None, selected=None, solved=False):
    return {
        "n": n,
        "pegs": [list(p) for p in pegs],
        "arrow": arrow,
        "kind": kind,
        "selected": selected,
        "solved": solved,
    }


def initial_pegs(n):
    return [list(range(n, 0, -1)), [], []]


def is_goal(pegs, n):
    return len(pegs[2]) == n


def recursive(params):
    n = params["n"]
    pegs = initial_pegs(n)
    count = 0

    def move(k, s, d, a):
        nonlocal count
        if k == 0:
            return
        yield from move(k - 1, s, a, d)
        disk = pegs[s].pop()
        pegs[d].append(disk)
        count += 1
        yield Step(make_view(n, pegs, (s, d), "move"),
                   f"Movimento {count}: disco {disk} de {PEGS[s]} para {PEGS[d]}", "move")
        yield from move(k - 1, a, d, s)

    yield from move(n, 0, 2, 1)
    yield Step(make_view(n, pegs, solved=True), f"Resolvido em {count} movimentos (ótimo)", "done")


def dfs_backtracking(params):
    n = params["n"]
    pegs = initial_pegs(n)
    key = lambda: tuple(tuple(p) for p in pegs)
    visited = {key()}
    path: list[tuple[int, int]] = []
    stack = [iter(MOVE_ORDER)]  # iterador de movimentos ainda não testados em cada nível

    if is_goal(pegs, n):
        yield Step(make_view(n, pegs, solved=True), "Já resolvido", "done")
        return

    while stack:
        advanced = False
        for s, d in stack[-1]:
            if path and path[-1] == (d, s):  # não desfaz imediatamente o último movimento
                continue
            if not pegs[s] or (pegs[d] and pegs[d][-1] < pegs[s][-1]):
                continue  # movimento ilegal
            pegs[d].append(pegs[s].pop())
            k = key()
            if k in visited:
                pegs[s].append(pegs[d].pop())
                yield Step(make_view(n, pegs, (s, d), "conflict"),
                           f"{PEGS[s]}→{PEGS[d]} levaria a um estado já visitado", "conflict")
                continue
            visited.add(k)
            path.append((s, d))
            disk = pegs[d][-1]
            if is_goal(pegs, n):
                yield Step(make_view(n, pegs, (s, d), "done", solved=True),
                           f"Solução com {len(path)} movimentos (ótimo seria {2 ** n - 1}); "
                           f"{len(visited)} estados visitados", "done")
                return
            yield Step(make_view(n, pegs, (s, d), "move"),
                       f"Profundidade {len(path)}: disco {disk} de {PEGS[s]} para {PEGS[d]}", "move")
            stack.append(iter(MOVE_ORDER))
            advanced = True
            break
        if not advanced:
            stack.pop()
            if path:
                s, d = path.pop()
                pegs[s].append(pegs[d].pop())
                yield Step(make_view(n, pegs, (d, s), "backtrack"),
                           f"Beco sem saída: desfaz {PEGS[s]}→{PEGS[d]}", "backtrack")
    yield Step(make_view(n, pegs), "Busca esgotada sem solução", "fail")


class HanoiGame(Game):
    def __init__(self, n):
        self.n = n
        self.pegs = initial_pegs(n)
        self.selected = None
        self.moves = 0

    def view(self):
        return make_view(self.n, self.pegs, selected=self.selected, solved=self.solved())

    def _choose(self, peg):
        if self.selected is None:
            if not self.pegs[peg]:
                return f"A haste {PEGS[peg]} está vazia."
            self.selected = peg
            return None
        s, self.selected = self.selected, None
        if s == peg:
            return None
        if self.pegs[peg] and self.pegs[peg][-1] < self.pegs[s][-1]:
            return "Movimento ilegal: disco maior sobre menor."
        self.pegs[peg].append(self.pegs[s].pop())
        self.moves += 1
        return None

    def click(self, x, y, w, h):
        return self._choose(min(2, max(0, int(x // (w / 3)))))

    def key(self, ch):
        mapping = {"1": 0, "2": 1, "3": 2, "a": 0, "b": 1, "c": 2}
        if ch.lower() in mapping:
            return self._choose(mapping[ch.lower()])
        return None

    def solved(self):
        return is_goal(self.pegs, self.n)


DISK_COLORS = ["#f87171", "#fb923c", "#facc15", "#4ade80", "#2dd4bf", "#60a5fa", "#818cf8", "#c084fc"]


def disk_color(disk, n):
    return DISK_COLORS[(disk - 1) % len(DISK_COLORS)]


class Hanoi(Problem):
    name = "Torres de Hanói"
    order = 20
    description = ("Levar todos os discos da haste A para a haste C, movendo um disco por vez "
                   "e nunca colocando disco maior sobre menor.")
    instructions = "Clique na haste de origem e depois na de destino (ou use as teclas 1, 2, 3)."
    params = [Param("n", "Discos", 1, 8, 8)]
    default_speed = 0.4

    def solvers(self):
        return {
            "Backtracking (DFS em estados)": dfs_backtracking,
            "Recursivo (ótimo)": recursive,
        }

    def initial_view(self, params):
        return make_view(params["n"], initial_pegs(params["n"]))

    def new_game(self, params):
        return HanoiGame(params["n"])

    def draw(self, cv, v, w, h):
        n = v["n"]
        col_w = w / 3
        base_y = h - 34
        disk_h = min(30, (base_y - 30) / (n + 2))
        rod_top = base_y - disk_h * (n + 1.2)
        max_w = col_w * 0.88
        min_w = max_w * 0.22
        if v["solved"]:
            round_rect(cv, 6, 6, w - 6, h - 6, 16, fill="#f0fdf4", outline="")
        round_rect(cv, col_w * 0.05, base_y, w - col_w * 0.05, base_y + 10, 5, fill="#cbd2e0", outline="")

        tops = {}
        for i, peg in enumerate(v["pegs"]):
            cx = (i + 0.5) * col_w
            round_rect(cv, cx - 4, rod_top, cx + 4, base_y + 2, 4, fill="#cbd2e0", outline="")
            selected = v["selected"] == i
            cv.create_text(cx, base_y + 28, text=PEGS[i], font=(FONTS["ui"], 14, "bold"),
                           fill=THEME["accent"] if selected else THEME["muted"])
            for j, disk in enumerate(peg):
                dw = min_w + (max_w - min_w) * (disk - 1) / max(1, n - 1)
                y = base_y - (j + 1) * disk_h
                if j == len(peg) - 1 and selected:
                    y = rod_top - disk_h - 10
                round_rect(cv, cx - dw / 2, y + 1.5, cx + dw / 2, y + disk_h - 1.5, disk_h / 2,
                           fill=disk_color(disk, n), outline="")
                if disk_h >= 14:
                    cv.create_text(cx, y + disk_h / 2, text=str(disk),
                                   font=(FONTS["ui"], -int(disk_h * 0.5), "bold"), fill="#1f2937")
            tops[i] = base_y - len(peg) * disk_h

        if v["arrow"] is not None:
            s, d = v["arrow"]
            x1, x2 = (s + 0.5) * col_w, (d + 0.5) * col_w
            y_arc = rod_top - disk_h - 20
            cv.create_line(x1, tops[s] - 4, (x1 + x2) / 2, y_arc, x2, tops[d] - 4,
                           smooth=True, arrow="last", width=3, arrowshape=(14, 16, 6),
                           fill=COLORS.get(v["kind"], "#333"),
                           dash=(6, 4) if v["kind"] == "conflict" else None)


PROBLEM = Hanoi()
