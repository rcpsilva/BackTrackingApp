"""Descoberta automática de problemas: todo módulo deste pacote que defina
PROBLEM (instância de Problem) aparece na interface."""
import importlib
import pkgutil

from .base import Problem


def load_problems() -> list[Problem]:
    found = []
    for mod_info in pkgutil.iter_modules(__path__):
        if mod_info.name.startswith("_") or mod_info.name == "base":
            continue
        module = importlib.import_module(f"{__name__}.{mod_info.name}")
        problem = getattr(module, "PROBLEM", None)
        if isinstance(problem, Problem):
            found.append(problem)
    found.sort(key=lambda p: (p.order, p.name))
    return found
