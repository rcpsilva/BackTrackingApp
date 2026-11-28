"""Interface comum a todos os problemas.

Para adicionar um problema novo, crie um módulo em problems/ (por exemplo,
problems/sudoku.py) que defina a variável global PROBLEM com uma instância de
uma subclasse de Problem. O app descobre o módulo automaticamente.

Um problema precisa fornecer:
  * name, description, instructions, params      (metadados e tamanhos ajustáveis)
  * solvers()       -> {nome: função(params) -> gerador de Step}
  * initial_view()  -> dict com o estado inicial para desenhar
  * new_game()      -> Game, a partida interativa do aluno
  * draw()          -> desenha um "view" (dict) num tk.Canvas

Opcionalmente, uma configuração inicial escolhida com cliques no tabuleiro do
algoritmo antes de começar (ex.: posição da primeira rainha):
  * setup_hint, new_setup(), setup_click()
O objeto de setup chega aos solvers e ao jogo em params["setup"].

O mesmo draw() é usado no tabuleiro do algoritmo e no do aluno, então os dois
lados devem produzir views com o mesmo formato.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterator


@dataclass
class Param:
    """Parâmetro inteiro ajustável na interface (tamanho do problema)."""
    key: str
    label: str
    min: int
    max: int
    default: int


@dataclass
class Step:
    """Um passo do algoritmo.

    kind controla a contagem e as cores:
      place | move     -> avanço
      conflict         -> tentativa rejeitada (não altera o estado)
      backtrack        -> desfaz uma decisão (conta como retrocesso)
      done | fail      -> fim da busca
    """
    view: dict
    message: str = ""
    kind: str = "info"


class Game:
    """Partida interativa do aluno."""
    moves: int = 0

    def view(self) -> dict:
        raise NotImplementedError

    def click(self, x: float, y: float, w: int, h: int) -> str | None:
        """Trata um clique no canvas. Retorna mensagem opcional para a interface."""
        return None

    def key(self, ch: str) -> str | None:
        """Trata uma tecla (opcional)."""
        return None

    def solved(self) -> bool:
        raise NotImplementedError


Solver = Callable[[dict], Iterator[Step]]


class Problem:
    name: str = "?"
    description: str = ""
    instructions: str = ""
    setup_hint: str = ""  # se não vazio, o problema aceita configuração inicial por clique
    params: list[Param] = []
    order: int = 100  # posição na lista de problemas
    short_name: str = ""  # nome curto para o cartão (opcional)
    default_speed: float = 0.35  # posição inicial do controle de velocidade (0 a 1, escala log de 1 a 1000 passos/s)

    def solvers(self) -> dict[str, Solver]:
        raise NotImplementedError

    def initial_view(self, params: dict) -> dict:
        raise NotImplementedError

    def new_game(self, params: dict) -> Game:
        raise NotImplementedError

    def draw(self, canvas, view: dict, w: int, h: int) -> None:
        raise NotImplementedError

    def new_setup(self, params: dict) -> Any:
        return None

    def setup_click(self, setup: Any, x: float, y: float, w: int, h: int, params: dict) -> str | None:
        return None

    def setup_actions(self) -> dict[str, Callable[[Any, dict], str | None]]:
        """Ações extras de configuração mostradas no menu do cartão: {rótulo: f(setup, params)}."""
        return {}


# ---------------------------------------------------------------- aparência
THEME = {
    "bg": "#f4f5f9",
    "card": "#ffffff",
    "border": "#e6e8ef",
    "text": "#111827",
    "muted": "#6b7280",
    "accent": "#6366f1",
    "accent_hover": "#4f46e5",
    "accent_soft": "#eef0ff",
    "secondary": "#f1f2f6",
    "secondary_hover": "#e4e6ee",
}

COLORS = {
    "place": "#16a34a",
    "move": "#6366f1",
    "conflict": "#ef4444",
    "backtrack": "#f59e0b",
    "done": "#16a34a",
    "fail": "#ef4444",
    "best": "#0d9488",
    "info": "#6366f1",
}

# Preenchido pelo app conforme as fontes instaladas
FONTS = {"ui": "TkDefaultFont", "mono": "TkFixedFont"}


def round_rect(cv, x1, y1, x2, y2, r, **kw):
    """Retângulo de cantos arredondados num Canvas."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)
