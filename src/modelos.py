"""Estruturas de dados compartilhadas."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Item:
    """Issue/task (marca "#") ou merge request (marca "!")."""

    projeto: str
    marca: str
    iid: str
    titulo: str = ""
    url: str = ""

    @property
    def chave(self) -> tuple:
        return (self.projeto, self.marca, self.iid)


@dataclass(frozen=True)
class Lancamento:
    dia: date
    segundos: int
    projeto: str
    item: Item | None = None
    descricao: str = ""


@dataclass(frozen=True)
class Atividade:
    dia: date
    item: Item
