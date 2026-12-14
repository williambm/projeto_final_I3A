"""Estruturas de dados compartilhadas."""

from dataclasses import dataclass
from datetime import date, datetime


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


@dataclass(frozen=True)
class Orcamento:
    """Orçamento da chave no LiteLLM, em dólar. Sem limite, `limite` é None."""

    gasto: float
    limite: float | None = None
    duracao: str | None = None
    renova_em: datetime | None = None


@dataclass(frozen=True)
class Uso:
    """Tokens de uma resposta do modelo. `cache` e `cache_escrita` fazem parte de `entrada`."""

    dia: date
    modelo: str
    projeto: str
    sessao: str
    entrada: int
    cache: int
    cache_escrita: int
    saida: int
    raciocinio: int  # parte da saída

    @property
    def tokens(self) -> int:
        return self.entrada + self.saida


@dataclass(frozen=True)
class Preco:
    """Dólares por token."""

    entrada: float
    saida: float
    cache: float
    cache_escrita: float
