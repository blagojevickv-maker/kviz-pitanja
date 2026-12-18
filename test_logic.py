"""Konzolni test logike kviza. Pokretanje: python test_logic.py"""
from pathlib import Path

import database as db
import quiz_logic as ql
from models import Question

# Za testove sa bazom koristi se privremena baza (prava kviz.db se ne dira).
TEST_DB = Path(__file__).with_name("test_kviz.db")
db.DB_PATH = TEST_DB


def provera(uslov: bool, poruka: str) -> None:
    assert uslov, "GREŠKA: " + poruka
    print("OK:", poruka)


def baca(izuzetak, funkcija, *args) -> bool:
    """Vraća True ako poziv funkcije baci očekivani izuzetak."""
    try:
        funkcija(*args)
    except izuzetak:
        return True
    return False


# --- tri ručno napravljena pitanja (lako, srednje, teško); tačan odgovor je uvek 1
p1 = Question("Lako?", "a", "b", "c", "d", 1, "lako", 1)
p2 = Question("Srednje?", "a", "b", "c", "d", 1, "srednje", 1)
p3 = Question("Teško?", "a", "b", "c", "d", 1, "tesko", 1)

kviz = ql.Quiz([p1, p2, p3], "Marko")
provera(kviz.ukupno == 3 and kviz.redni_broj == 1, "kviz ima 3 pitanja, počinje od prvog")
provera(kviz.maks_poena == 60, "maksimalno 10 + 20 + 30 = 60 poena")
provera(baca(RuntimeError, kviz.sledece), "ne može dalje bez odgovora")
provera(baca(ValueError, kviz.daj_odgovor, 7), "odgovor 7 je odbijen")

# Odgovaramo prema težini pitanja koje je trenutno na redu (redosled je nasumičan).
tezine_u_redosledu = []
for i in range(3):
    q = kviz.trenutno_pitanje()
    tezine_u_redosledu.append(q.tezina)
    if i == 0:
        zapis = kviz.daj_odgovor(1)            # tačan odgovor
        provera(zapis.tacno and zapis.poeni == ql.BODOVI_PO_TEZINI[q.tezina],
                f"tačan odgovor daje poene po težini ({zapis.poeni})")
        provera(baca(RuntimeError, kviz.daj_odgovor, 1), "dupli odgovor je odbijen")
    elif i == 1:
        zapis = kviz.daj_odgovor(3)            # netačan odgovor
        provera(not zapis.tacno and zapis.poeni == 0, "netačan odgovor daje 0 poena")
    else:
        zapis = kviz.daj_odgovor(None)         # istek vremena
        provera(not zapis.tacno and zapis.izabrano is None, "istek vremena je netačno")
    if not kviz.poslednje_pitanje:
        kviz.sledece()

provera(sorted(tezine_u_redosledu) == ["lako", "srednje", "tesko"], "sva 3 pitanja su postavljena")
provera(kviz.zavrsen, "kviz je završen")
provera(baca(RuntimeError, kviz.sledece), "nema pitanja posle poslednjeg")

rez = kviz.rezultat()
provera(rez.tacnih == 1 and rez.ukupno == 3, "rezultat: 1 tačan od 3")
provera(rez.procenat == 33.3, "procenat je 33.3")
provera(rez.trajanje_sek >= 0 and rez.igrac == "Marko", "rezultat ima igrača i trajanje")
provera(baca(ValueError, ql.Quiz, [], "X"), "kviz bez pitanja je odbijen")

# --- ocene
provera(ql.ocena(49.9) == "Probaj ponovo", "ocena ispod 50%")
provera(ql.ocena(50) == "Dobro" and ql.ocena(80) == "Dobro", "ocena 50-80%")
provera(ql.ocena(80.1) == "Odlično", "ocena preko 80%")

# --- pravljenje kviza iz baze (privremena baza)
if TEST_DB.exists():
    TEST_DB.unlink()
db.init_db()
kat = db.sve_kategorije()[0]

k = ql.napravi_kviz("Ana", kat, None, 5)
provera(k.ukupno == 5 and k.kategorija == kat.naziv and k.tezina == "Sve",
        "napravi_kviz bira 5 pitanja iz kategorije")
provera(all(p.kategorija_id == kat.id for p in k.pitanja), "sva pitanja su iz izabrane kategorije")

try:
    ql.napravi_kviz("Ana", None, None, 1000)
    prosao = True
except ql.NedovoljnoPitanja as e:
    prosao = False
    dostupno = e.dostupno
provera(not prosao and dostupno >= 30, f"traženo previše pitanja, dostupno je {dostupno}")

TEST_DB.unlink()
print("\nSvi testovi prošli.")