"""Quebra-cabeça deslizante 3×3 (8-puzzle).

Objetivo: 1 2 3 / 4 5 6 / 7 8 _ .
Dois algoritmos de busca em profundidade com retrocesso:
  * IDA*: aprofundamento iterativo com poda pela distância de Manhattan.
  * Aprofundamento iterativo sem heurística (IDDFS): só limita a profundidade.
A configuração inicial é editável clicando em duas peças para trocá-las.
"""
from __future__ import annotations

import random

from .base import COLORS, FONTS, THEME, Param, Problem, Step, round_rect

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)
PHOTO_START = (2, 0, 5, 3, 4, 1, 6, 7, 8)
NEIGHBORS = {i: [j for j in (i - 3, i + 3, i - 1, i + 1)
                 if 0 <= j < 9 and (abs(j - i) == 3 or j // 3 == i // 3)] for i in range(9)}


def solvable(b) -> bool:
    tiles = [t for t in b if t]
    inv = sum(1 for i in range(8) for j in range(i + 1, 8) if tiles[i] > tiles[j])
    return inv % 2 == 0


def manhattan(b) -> int:
    d = 0
    for i, t in enumerate(b):
        if t:
            g = t - 1
            d += abs(i // 3 - g // 3) + abs(i % 3 - g % 3)
    return d


def fmt(b):
    return " / ".join(" ".join(str(t) if t else "_" for t in b[r * 3:r * 3 + 3]) for r in range(3))


def make_view(board, moved=None, kind=None, selected=None, solved=False, ghost=None):
    return {"board": tuple(board), "moved": moved, "kind": kind, "selected": selected,
            "solved": solved, "ghost": ghost}


def start_of(params):
    setup = params.get("setup") or {}
    return tuple(setup.get("board", PHOTO_START))


def ida_search(params, use_heuristic=True):
    start = start_of(params)
    if not solvable(start):
        yield Step(make_view(start), "Configuração sem solução (paridade ímpar): troque duas peças", "fail")
        return
    h = manhattan if use_heuristic else (lambda b: 0)
    board = list(start)
    path = {tuple(board)}
    moves = 0

    def search(g, bound, prev_blank):
        nonlocal moves
        b = tuple(board)
        f = g + h(b)
        if f > bound:
            return f, False
        if b == GOAL:
            return f, True
        blank = board.index(0)
        minimum = float("inf")
        for j in NEIGHBORS[blank]:
            if j == prev_blank:
                continue
            tile = board[j]
            board[blank], board[j] = tile, 0
            nb = tuple(board)
            if nb in path:
                board[blank], board[j] = 0, tile
                continue
            if g + 1 + h(nb) > bound:
                board[blank], board[j] = 0, tile
                yield Step(make_view(board, moved=j, kind="conflict", ghost=blank),
                           f"Poda: mover {tile} ultrapassa o limite {bound}", "conflict")
                minimum = min(minimum, g + 1 + h(nb))
                continue
            path.add(nb)
            moves += 1
            yield Step(make_view(board, moved=blank, kind="move"),
                       f"Limite {bound}, profundidade {g + 1}: move {tile}", "move")
            t, found = yield from search(g + 1, bound, blank)
            if found:
                return t, True
            minimum = min(minimum, t)
            path.discard(nb)
            board[blank], board[j] = 0, tile
            yield Step(make_view(board, moved=j, kind="backtrack"),
                       f"Retrocede: desfaz o movimento do {tile}", "backtrack")
        return minimum, False

    bound = h(start)
    while True:
        yield Step(make_view(board), f"Nova iteração com limite {bound}", "info")
        t, found = yield from search(0, bound, None)
        if found:
            yield Step(make_view(board, solved=True), f"Resolvido! Solução com {bound} movimentos", "done")
            return
        if t == float("inf"):
            yield Step(make_view(board), "Sem solução", "fail")
            return
        bound = t


def geometry(w, h):
    size = max(30, min(w, h) - 24)
    cell = size / 3
    return (w - size) / 2, (h - size) / 2, cell


def cell_at(x, y, w, h):
    x0, y0, cell = geometry(w, h)
    c, r = int((x - x0) // cell), int((y - y0) // cell)
    if x >= x0 and y >= y0 and 0 <= r < 3 and 0 <= c < 3:
        return r * 3 + c
    return None


class EightPuzzle(Problem):
    name = "Quebra-cabeça 3×3"
    order = 30
    default_speed = 0.25
    description = "Deslizar as peças até ficar 1 2 3 / 4 5 6 / 7 8 _ ."
    setup_hint = "Antes de começar: clique em duas casas para trocá-las e montar a configuração do quebra-cabeça físico."
    params: list[Param] = []

    def solvers(self):
        return {
            "IDA* (DFS com poda heurística)": lambda p: ida_search(p, True),
            "Aprofundamento iterativo (sem heurística)": lambda p: ida_search(p, False),
        }

    def new_setup(self, params):
        return {"board": PHOTO_START, "selected": None}

    def setup_click(self, setup, x, y, w, h, params):
        i = cell_at(x, y, w, h)
        if i is None:
            return None
        if setup["selected"] is None:
            setup["selected"] = i
            return "Agora clique na casa com que ela vai trocar."
        j, setup["selected"] = setup["selected"], None
        if i != j:
            b = list(setup["board"])
            b[i], b[j] = b[j], b[i]
            setup["board"] = tuple(b)
        ok = "" if solvable(setup["board"]) else "  ATENÇÃO: configuração sem solução."
        return f"Inicial: {fmt(setup['board'])}.{ok}"

    def setup_actions(self):
        def shuffle(setup, params):
            b = list(GOAL)
            blank = 8
            for _ in range(200):  # passeio aleatório a partir do objetivo: sempre solúvel
                j = random.choice(NEIGHBORS[blank])
                b[blank], b[j] = b[j], 0
                blank = j
            setup["board"], setup["selected"] = tuple(b), None
            return f"Sorteada: {fmt(setup['board'])}"

        def photo(setup, params):
            setup["board"], setup["selected"] = PHOTO_START, None
            return f"Configuração da foto: {fmt(PHOTO_START)}"

        return {"Sortear configuração solúvel": shuffle, "Voltar à configuração da foto": photo}

    def initial_view(self, params):
        setup = params.get("setup") or {}
        return make_view(start_of(params), selected=setup.get("selected"))

    def draw(self, cv, v, w, h):
        x0, y0, cell = geometry(w, h)
        round_rect(cv, x0 - 6, y0 - 6, x0 + 3 * cell + 6, y0 + 3 * cell + 6, 14,
                   fill="#dcfce7" if v["solved"] else "#e4e8f1", outline="")
        gap = max(2, cell * 0.04)
        font = (FONTS["ui"], -int(cell * 0.45), "bold")
        for i, t in enumerate(v["board"]):
            r, c = divmod(i, 3)
            x1, y1 = x0 + c * cell + gap, y0 + r * cell + gap
            x2, y2 = x0 + (c + 1) * cell - gap, y0 + (r + 1) * cell - gap
            if t == 0:
                if v.get("ghost") is not None and v["ghost"] == i:
                    pass
                continue
            outline, width = "", 0
            fill = "#db2777"
            if v["moved"] == i and v["kind"]:
                outline, width = COLORS.get(v["kind"], ""), 4
            if v["kind"] == "conflict" and v["moved"] == i:
                fill = "#f9a8d4"
            if v["selected"] == i:
                outline, width = THEME["accent"], 4
            round_rect(cv, x1, y1, x2, y2, cell * 0.14, fill=fill, outline=outline, width=width)
            cv.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=str(t), font=font, fill="#ffffff")
        if v["selected"] is not None and v["board"][v["selected"]] == 0:
            r, c = divmod(v["selected"], 3)
            round_rect(cv, x0 + c * cell + gap, y0 + r * cell + gap, x0 + (c + 1) * cell - gap,
                       y0 + (r + 1) * cell - gap, cell * 0.14, fill="", outline=THEME["accent"], width=4)


PROBLEM = EightPuzzle()
