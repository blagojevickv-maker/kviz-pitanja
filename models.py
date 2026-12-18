"""Modeli podataka: jednostavne klase (dataclass) koje predstavljaju redove iz baze."""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Category:
    naziv: str
    id: int | None = None


@dataclass
class Question:
    tekst: str
    odgovor_a: str
    odgovor_b: str
    odgovor_c: str
    odgovor_d: str
    tacan: int            # redni broj tačnog odgovora (1-4)
    tezina: str           # 'lako' / 'srednje' / 'tesko'
    kategorija_id: int
    objasnjenje: str = ""
    id: int | None = None
    kategorija_naziv: str = ""   # popunjava se pri čitanju (JOIN)

    @property
    def odgovori(self) -> list[str]:
        """Sva četiri odgovora kao lista - zgodno za GUI."""
        return [self.odgovor_a, self.odgovor_b, self.odgovor_c, self.odgovor_d]


@dataclass
class Result:
    igrac: str
    poeni: int
    tacnih: int
    ukupno: int
    kategorija: str = "Sve"
    tezina: str = "Sve"
    trajanje_sek: int = 0
    # ISO format datuma i vremena, npr. 2026-12-15T20:57:00
    datum: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    id: int | None = None

    @property
    def procenat(self) -> float:
        """Procenat uspeha = tačni / ukupno * 100."""
        return round(self.tacnih / self.ukupno * 100, 1) if self.ukupno else 0.0