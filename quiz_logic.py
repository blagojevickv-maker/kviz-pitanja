"""Logika kviza: izbor pitanja, provera odgovora, bodovanje i stanje igre.
Ovaj fajl NEMA nikakav GUI kod, pa se lako testira i ponovo koristi."""
import random
import time
from dataclasses import dataclass

import database
from models import Category, Question, Result

# Poeni za tačan odgovor, po težini (netačan odgovor ili istek vremena = 0).
BODOVI_PO_TEZINI = {"lako": 10, "srednje": 20, "tesko": 30}

# Lepši prikaz težine za korisnika (u bazi su imena bez dijakritika).
TEZINA_PRIKAZ = {"lako": "Lako", "srednje": "Srednje", "tesko": "Teško"}


class NedovoljnoPitanja(Exception):
    """Baca se kad u bazi nema dovoljno pitanja za izabrane filtere."""

    def __init__(self, dostupno: int, trazeno: int):
        super().__init__(f"Dostupno je samo {dostupno} pitanja, a traženo je {trazeno}.")
        self.dostupno = dostupno
        self.trazeno = trazeno


@dataclass
class DatiOdgovor:
    """Zapis o jednom odgovoru - koristi se kasnije za pregled na ekranu rezultata."""
    pitanje: Question
    izabrano: int | None   # 1-4, ili None ako je isteklo vreme
    tacno: bool
    poeni: int


class Quiz:
    """Jedna partija kviza. Drži listu pitanja, trenutno pitanje i poene."""

    def __init__(self, pitanja: list[Question], igrac: str,
                 kategorija: str = "Sve", tezina: str = "Sve"):
        if not pitanja:
            raise ValueError("Kviz mora imati bar jedno pitanje.")
        self.pitanja = list(pitanja)
        random.shuffle(self.pitanja)          # mešanje redosleda pitanja
        self.igrac = igrac
        self.kategorija = kategorija
        self.tezina = tezina
        self.indeks = 0                       # indeks trenutnog pitanja (od 0)
        self.poeni = 0
        self.tacnih = 0
        self.dati_odgovori: list[DatiOdgovor] = []
        self._pocetak = time.monotonic()      # za merenje trajanja kviza

    # ------------------------------------------------------------ stanje
    @property
    def ukupno(self) -> int:
        return len(self.pitanja)

    @property
    def redni_broj(self) -> int:
        """Redni broj trenutnog pitanja za prikaz (od 1), npr. 'Pitanje 3 / 10'."""
        return self.indeks + 1

    @property
    def zavrsen(self) -> bool:
        """Kviz je gotov kad je odgovoreno na sva pitanja."""
        return len(self.dati_odgovori) == self.ukupno

    @property
    def poslednje_pitanje(self) -> bool:
        return self.indeks == self.ukupno - 1

    @property
    def odgovoreno_na_trenutno(self) -> bool:
        return len(self.dati_odgovori) > self.indeks

    @property
    def maks_poena(self) -> int:
        """Najviše poena koje je moguće osvojiti u ovom kvizu."""
        return sum(BODOVI_PO_TEZINI[p.tezina] for p in self.pitanja)

    def trenutno_pitanje(self) -> Question:
        return self.pitanja[self.indeks]

    # ------------------------------------------------------------ tok igre
    def daj_odgovor(self, izbor: int | None) -> DatiOdgovor:
        """Proverava odgovor na trenutno pitanje.
        izbor: 1-4 za odgovor, None ako je isteklo vreme (računa se kao netačno)."""
        if self.odgovoreno_na_trenutno:
            raise RuntimeError("Na ovo pitanje je već odgovoreno.")
        if izbor is not None and izbor not in (1, 2, 3, 4):
            raise ValueError("Odgovor mora biti broj od 1 do 4.")

        pitanje = self.trenutno_pitanje()
        tacno = izbor == pitanje.tacan
        poeni = BODOVI_PO_TEZINI[pitanje.tezina] if tacno else 0

        self.poeni += poeni
        if tacno:
            self.tacnih += 1
        zapis = DatiOdgovor(pitanje, izbor, tacno, poeni)
        self.dati_odgovori.append(zapis)
        return zapis

    def sledece(self) -> None:
        """Prelazi na sledeće pitanje (tek nakon što je na trenutno odgovoreno)."""
        if not self.odgovoreno_na_trenutno:
            raise RuntimeError("Prvo odgovori na trenutno pitanje.")
        if self.poslednje_pitanje:
            raise RuntimeError("Ovo je poslednje pitanje.")
        self.indeks += 1

    # ------------------------------------------------------------ rezultat
    def rezultat(self) -> Result:
        """Pravi objekat Result (spreman za upis u bazu). Poziva se kad je kviz završen."""
        if not self.zavrsen:
            raise RuntimeError("Kviz još nije završen.")
        return Result(
            igrac=self.igrac, poeni=self.poeni, tacnih=self.tacnih, ukupno=self.ukupno,
            kategorija=self.kategorija, tezina=self.tezina,
            trajanje_sek=int(time.monotonic() - self._pocetak))


# ---------------------------------------------------------------- pomoćne funkcije
def napravi_kviz(igrac: str, kategorija: Category | None, tezina: str | None,
                 broj_pitanja: int) -> Quiz:
    """Povlači nasumična pitanja iz baze po filterima i pravi Quiz.
    kategorija=None i tezina=None znače 'Sve'.
    Ako nema dovoljno pitanja, baca NedovoljnoPitanja (GUI prikazuje poruku)."""
    pitanja = database.nasumicna_pitanja(
        kategorija.id if kategorija else None, tezina, broj_pitanja)
    if len(pitanja) < broj_pitanja:
        raise NedovoljnoPitanja(dostupno=len(pitanja), trazeno=broj_pitanja)
    return Quiz(pitanja, igrac,
                kategorija=kategorija.naziv if kategorija else "Sve",
                tezina=tezina if tezina else "Sve")


def ocena(procenat: float) -> str:
    """Tekstualna ocena: ispod 50% - Probaj ponovo, 50-80% - Dobro, preko 80% - Odlično."""
    if procenat < 50:
        return "Probaj ponovo"
    if procenat <= 80:
        return "Dobro"
    return "Odlično"