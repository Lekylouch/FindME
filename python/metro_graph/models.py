from __future__ import annotations

from dataclasses import dataclass

RIDE = "ride"          # arête entre deux stations consécutives d'une même ligne
TRANSFER = "transfer"  # arête de correspondance (même station, lignes différentes)


@dataclass(frozen=True)
class Vertex:
    """Un sommet = une station *sur une ligne donnée* (Châtelet L1 ≠ Châtelet L4)."""
    id: int
    name: str
    line: str
    is_terminus: bool = False
    branch: int = 0
    x: float | None = None  # position en pixels sur le plan
    y: float | None = None


@dataclass(frozen=True)
class Edge:
    a: int
    b: int
    weight: int  # secondes
    kind: str = RIDE

    def other(self, v: int) -> int:
        return self.b if v == self.a else self.a
