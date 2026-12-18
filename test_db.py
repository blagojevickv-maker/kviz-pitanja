"""Konzolni test sloja baze. Pokretanje: python test_db.py"""
import sqlite3
from pathlib import Path

import database as db
from models import Question, Result

# Koristi se privremena baza da se prava (kviz.db) ne dira.
TEST_DB = Path(__file__).with_name("test_kviz.db")
db.DB_PATH = TEST_DB


def provera(uslov: bool, poruka: str) -> None:
    assert uslov, "GREŠKA: " + poruka
    print("OK:", poruka)


if TEST_DB.exists():
    TEST_DB.unlink()

# --- inicijalizacija
db.init_db()
kategorije = db.sve_kategorije()
provera(len(kategorije) >= 3, f"kreirane kategorije ({len(kategorije)})")
broj_pitanja = len(db.pitanja())
provera(broj_pitanja >= 30, f"ubačeno početnih pitanja ({broj_pitanja})")
db.init_db()
provera(len(db.pitanja()) == broj_pitanja, "ponovni init_db ne duplira pitanja")

# --- kategorije
nova_id = db.dodaj_kategoriju("Test kategorija")
try:
    db.dodaj_kategoriju("Test kategorija")
    duplikat_prosao = True
except sqlite3.IntegrityError:
    duplikat_prosao = False
provera(not duplikat_prosao, "duplikat kategorije je odbijen")

db.preimenuj_kategoriju(nova_id, "Test 2")
provera(db.kategorija_po_id(nova_id).naziv == "Test 2", "preimenovanje kategorije")
db.obrisi_kategoriju(nova_id)
provera(db.kategorija_po_id(nova_id) is None, "brisanje prazne kategorije")

try:
    db.obrisi_kategoriju(kategorije[0].id)
    blokirano = False
except ValueError:
    blokirano = True
provera(blokirano, "brisanje kategorije sa pitanjima je blokirano")

# --- pitanja (dodaj, izmeni, pretraži, obriši)
q = Question("Test pitanje?", "A", "B", "C", "D", 2, "lako", kategorije[0].id, "Objašnjenje")
q_id = db.dodaj_pitanje(q)
ucitano = db.pitanje_po_id(q_id)
provera(ucitano.tekst == "Test pitanje?" and ucitano.odgovori == ["A", "B", "C", "D"],
        "dodavanje i čitanje pitanja")

ucitano.tekst = "Izmenjeno pitanje?"
db.izmeni_pitanje(ucitano)
provera(db.pitanje_po_id(q_id).tekst == "Izmenjeno pitanje?", "izmena pitanja")
provera(len(db.pitanja(tekst="Izmenjeno")) == 1, "pretraga po tekstu")

db.obrisi_pitanje(q_id)
provera(db.pitanje_po_id(q_id) is None, "brisanje pitanja")

# --- nasumična pitanja
nas = db.nasumicna_pitanja(None, None, 10)
provera(len(nas) == 10 and len({p.id for p in nas}) == 10, "10 nasumičnih, bez ponavljanja")
lako = db.nasumicna_pitanja(None, "lako", 5)
provera(all(p.tezina == "lako" for p in lako), "filter po težini")

# --- rezultati
db.upisi_rezultat(Result("Marko", 170, 8, 10, "Geografija", "srednje", 161))
db.upisi_rezultat(Result("Ana", 280, 9, 10, "Nauka", "tesko", 140))
rang = db.rezultati()
provera(rang[0].igrac == "Ana" and rang[1].igrac == "Marko", "rang lista sortirana po poenima")
provera(rang[1].procenat == 80.0, "izračunavanje procenta")
provera(len(db.rezultati(igrac="Marko")) == 1, "istorija jednog igrača")
db.obrisi_istoriju("Marko")
provera(len(db.rezultati(igrac="Marko")) == 0, "brisanje istorije")

TEST_DB.unlink()
print("\nSvi testovi prošli.")