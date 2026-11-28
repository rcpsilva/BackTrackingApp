"""Ciclo hamiltoniano entre capitais brasileiras.

O professor escolhe as capitais que têm pino no mapa físico (clique no mapa do
cartão antes de começar). Duas capitais estão ligadas quando a distância em
linha reta (haversine) entre elas não passa do limite escolhido no cartão. O
objetivo é achar um ciclo que use só essas ligações e passe uma única vez por
cada cidade. Qualquer ciclo serve: o comprimento não importa.

Algoritmos:
  * Backtracking com poda: tenta primeiro o vizinho com menos saídas livres e
    retrocede assim que alguma cidade ainda não visitada fica sem duas
    ligações disponíveis (uma para entrar, outra para sair).
  * Backtracking simples: tenta os vizinhos em ordem alfabética, sem poda.
"""
from __future__ import annotations

import math

from .base import COLORS, FONTS, THEME, Param, Problem, Step

CAPITALS = [  # nome, UF, latitude, longitude
    ("Rio Branco", "AC", -9.97, -67.81), ("Maceió", "AL", -9.67, -35.74),
    ("Macapá", "AP", 0.03, -51.07), ("Manaus", "AM", -3.12, -60.02),
    ("Salvador", "BA", -12.97, -38.50), ("Fortaleza", "CE", -3.73, -38.52),
    ("Brasília", "DF", -15.79, -47.88), ("Vitória", "ES", -20.32, -40.34),
    ("Goiânia", "GO", -16.68, -49.25), ("São Luís", "MA", -2.53, -44.30),
    ("Cuiabá", "MT", -15.60, -56.10), ("Campo Grande", "MS", -20.47, -54.62),
    ("Belo Horizonte", "MG", -19.92, -43.94), ("Belém", "PA", -1.46, -48.49),
    ("João Pessoa", "PB", -7.12, -34.86), ("Curitiba", "PR", -25.43, -49.27),
    ("Recife", "PE", -8.05, -34.88), ("Teresina", "PI", -5.09, -42.80),
    ("Rio de Janeiro", "RJ", -22.91, -43.17), ("Natal", "RN", -5.79, -35.21),
    ("Porto Alegre", "RS", -30.03, -51.23), ("Porto Velho", "RO", -8.76, -63.90),
    ("Boa Vista", "RR", 2.82, -60.67), ("Florianópolis", "SC", -27.60, -48.55),
    ("São Paulo", "SP", -23.55, -46.63), ("Aracaju", "SE", -10.91, -37.07),
    ("Palmas", "TO", -10.18, -48.33),
]
NAMES = [c[0] for c in CAPITALS]
# Palpite a partir da foto do mapa físico (11 pinos); ajustável no app
PHOTO_CITIES = ["Manaus", "Belém", "Fortaleza", "Palmas", "Brasília", "Recife", "Cuiabá",
                "Salvador", "Campo Grande", "Belo Horizonte", "Porto Alegre"]


def haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[2], a[3], b[2], b[3]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


DIST = [[haversine(a, b) for b in CAPITALS] for a in CAPITALS]


def selected_of(params):
    setup = params.get("setup") or {}
    return sorted(setup.get("cities", {NAMES.index(n) for n in PHOTO_CITIES}))


def edges_of(cities, params):
    """Lista de vizinhos de cada cidade: ligadas se a distância não passa do limite."""
    limit = params.get("km", 15) * 100
    return {a: [b for b in cities if b != a and DIST[a][b] <= limit] for a in cities}


def make_view(cities, edges, path=(), kind=None, cand=None, closed=False, solved=False):
    return {"cities": list(cities), "edges": edges, "path": list(path), "kind": kind,
            "cand": cand, "closed": closed, "solved": solved}


def search(params, prune=True):
    cities = selected_of(params)
    adj = edges_of(cities, params)
    n = len(cities)
    if n < 3:
        yield Step(make_view(cities, adj), "Selecione pelo menos 3 cidades no mapa", "fail")
        return
    if prune:
        lonely = [c for c in cities if len(adj[c]) < 2]
        if lonely:
            yield Step(make_view(cities, adj, kind="conflict"),
                       f"Impossível: {NAMES[lonely[0]]} tem menos de 2 ligações. Aumente a distância.", "fail")
            return
        start = min(cities, key=lambda c: (len(adj[c]), NAMES[c]))
    else:
        start = min(cities, key=NAMES.__getitem__)
    path = [start]
    visited = {start}

    def V(**kw):
        return make_view(cities, adj, path, **kw)

    def free(c):
        return [d for d in adj[c] if d not in visited]

    def stuck_after(c):
        """Depois de ir a c: alguma cidade ficou sem como fechar o ciclo?"""
        if len(visited) < n and not free(start):
            return NAMES[start]
        for u in cities:
            if u not in visited and sum(1 for d in adj[u] if d not in visited or d in (c, start)) < 2:
                return NAMES[u]
        return None

    def rec():
        here = path[-1]
        if len(path) == n:
            if start in adj[here]:
                yield Step(V(kind="best", closed=True, solved=True),
                           "Ciclo encontrado: " + " → ".join(NAMES[c] for c in path + path[:1]), "done")
                return True
            yield Step(V(kind="conflict", cand=start),
                       f"Passou por todas, mas {NAMES[here]} não liga de volta a {NAMES[start]}", "conflict")
            return False
        options = free(here)
        if prune:
            options.sort(key=lambda c: (len(free(c)), NAMES[c]))
        else:
            options.sort(key=NAMES.__getitem__)
        if not options:
            yield Step(V(kind="conflict"), f"Beco sem saída em {NAMES[here]}", "conflict")
        for c in options:
            path.append(c)
            visited.add(c)
            stuck = stuck_after(c) if prune else None
            if stuck:
                path.pop()
                visited.discard(c)
                yield Step(V(kind="conflict", cand=c), f"Poda: ir a {NAMES[c]} deixa {stuck} sem saída", "conflict")
                continue
            yield Step(V(kind="place"), f"{NAMES[here]} → {NAMES[c]} ({len(path)}/{n} cidades)", "place")
            if (yield from rec()):
                return True
            path.pop()
            visited.discard(c)
            yield Step(V(kind="backtrack", cand=c), f"Retrocede: tira {NAMES[c]} do caminho", "backtrack")
        return False

    if not (yield from rec()):
        path[:] = []
        yield Step(V(), "Não existe ciclo hamiltoniano com essas ligações. Aumente a distância.", "fail")


def projection(w, h):
    lats = [c[2] for c in CAPITALS]
    lons = [c[3] for c in CAPITALS]
    k = math.cos(math.radians(-14))
    lon0, lon1 = min(lons) - 1.5, max(lons) + 1.5
    lat0, lat1 = min(lats) - 1.5, max(lats) + 1.5
    span_x, span_y = (lon1 - lon0) * k, lat1 - lat0
    scale = min((w - 20) / span_x, (h - 20) / span_y)
    ox = (w - span_x * scale) / 2
    oy = (h - span_y * scale) / 2

    def P(i):
        _, _, la, lo = CAPITALS[i]
        return ox + (lo - lon0) * k * scale, oy + (lat1 - la) * scale
    return P


class Hamiltoniano(Problem):
    name = "Ciclo hamiltoniano"
    order = 40
    default_speed = 0.5
    description = "Fechar um ciclo que passa uma única vez por cada capital com pino, só pelas ligações do mapa."
    setup_hint = "Antes de começar: clique nas capitais para incluir ou tirar (devem ser as mesmas dos pinos)."
    params = [Param("km", "Ligação até (×100 km)", 5, 30, 15)]

    def solvers(self):
        return {
            "Backtracking com poda (menos saídas primeiro)": lambda p: search(p, True),
            "Backtracking simples (ordem alfabética)": lambda p: search(p, False),
        }

    def new_setup(self, params):
        return {"cities": {NAMES.index(n) for n in PHOTO_CITIES}}

    def setup_click(self, setup, x, y, w, h, params):
        P = projection(w, h)
        best, dmin = None, 18 ** 2
        for i in range(len(CAPITALS)):
            px, py = P(i)
            d = (px - x) ** 2 + (py - y) ** 2
            if d < dmin:
                best, dmin = i, d
        if best is None:
            return None
        s = setup["cities"]
        s.symmetric_difference_update({best})
        verb = "incluída" if best in s else "removida"
        return f"{NAMES[best]} {verb}. {len(s)} cidades selecionadas."

    def setup_actions(self):
        def photo(setup, params):
            setup["cities"] = {NAMES.index(n) for n in PHOTO_CITIES}
            return f"Seleção da foto: {len(PHOTO_CITIES)} cidades."

        def everything(setup, params):
            setup["cities"] = set(range(len(CAPITALS)))
            return "Todas as 27 capitais."

        def clear(setup, params):
            setup["cities"] = set()
            return "Nenhuma cidade selecionada."

        return {"Cidades da foto": photo, "Todas as capitais": everything, "Limpar seleção": clear}

    def initial_view(self, params):
        cities = selected_of(params)
        return make_view(cities, edges_of(cities, params))

    def draw(self, cv, v, w, h):
        P = projection(w, h)
        sel = set(v["cities"])
        path = v["path"]
        if v["solved"]:
            cv.create_rectangle(0, 0, w, h, fill="#f0fdf4", outline="")

        for a, nbrs in v["edges"].items():  # ligações disponíveis
            for b in nbrs:
                if a < b:
                    cv.create_line(*P(a), *P(b), fill="#d1d5db", width=1)

        if len(path) >= 2:
            pts = [c for i in path for c in P(i)]
            if v["closed"]:
                pts += list(P(path[0]))
            color = COLORS["best"] if v["solved"] else THEME["accent"]
            cv.create_line(*pts, fill=color, width=5 if v["solved"] else 3, capstyle="round", joinstyle="round")
        if v["cand"] is not None and path:
            x1, y1 = P(path[-1])
            x2, y2 = P(v["cand"])
            cv.create_line(x1, y1, x2, y2, fill=COLORS.get(v["kind"], "#999"), width=2, dash=(5, 4))

        font = (FONTS["ui"], 8)
        short = h < 360  # mapa pequeno: rótulo pela UF para não sobrepor
        for i, (name, uf, _, _) in enumerate(CAPITALS):
            x, y = P(i)
            if i in sel:
                r = 6
                if path and i == path[-1] and not v["solved"]:
                    color = THEME["accent"]
                elif i in path:
                    color = COLORS["best"] if v["solved"] else "#4338ca"
                else:
                    color = "#1f2937"
                cv.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="#ffffff", width=2)
                cv.create_text(x + 9, y, text=uf if short else name, anchor="w", font=font, fill="#374151")
            else:
                cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#d1d5db", outline="")


PROBLEM = Hamiltoniano()
