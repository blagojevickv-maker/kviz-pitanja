"""Sve SQL operacije u aplikaciji. Nijedan SQL ne sme da postoji van ovog fajla.
Svi upiti su parametrizovani (znak ?), što štiti od SQL injekcije."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from models import Category, Question, Result

# Baza je jedan fajl pored ovog skripta.
DB_PATH = Path(__file__).with_name("kviz.db")


@contextmanager
def _connect():
    """Otvara konekciju; na kraju radi commit (ili rollback pri grešci) i zatvara je."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row            # kolonama se pristupa po imenu
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite je podrazumevano ne proverava
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------- inicijalizacija
def init_db() -> None:
    """Kreira tabele ako ne postoje i ubacuje početna pitanja ako je baza prazna."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kategorije (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                naziv TEXT NOT NULL UNIQUE
            )""")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pitanja (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                tekst         TEXT NOT NULL,
                odgovor_a     TEXT NOT NULL,
                odgovor_b     TEXT NOT NULL,
                odgovor_c     TEXT NOT NULL,
                odgovor_d     TEXT NOT NULL,
                tacan         INTEGER NOT NULL CHECK (tacan BETWEEN 1 AND 4),
                tezina        TEXT NOT NULL CHECK (tezina IN ('lako', 'srednje', 'tesko')),
                kategorija_id INTEGER NOT NULL REFERENCES kategorije(id),
                objasnjenje   TEXT
            )""")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rezultati (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                igrac        TEXT NOT NULL,
                poeni        INTEGER NOT NULL,
                tacnih       INTEGER NOT NULL,
                ukupno       INTEGER NOT NULL,
                kategorija   TEXT,
                tezina       TEXT,
                trajanje_sek INTEGER,
                datum        TEXT NOT NULL
            )""")
        _ubaci_pocetne_podatke(conn)


def _ubaci_pocetne_podatke(conn: sqlite3.Connection) -> None:
    """Puni bazu početnim pitanjima, ali samo ako u njoj još nema pitanja."""
    if conn.execute("SELECT COUNT(*) FROM pitanja").fetchone()[0] > 0:
        return
    from seed_data import POCETNA_PITANJA
    for naziv, pitanja in POCETNA_PITANJA.items():
        conn.execute("INSERT OR IGNORE INTO kategorije (naziv) VALUES (?)", (naziv,))
        kat_id = conn.execute(
            "SELECT id FROM kategorije WHERE naziv = ?", (naziv,)).fetchone()["id"]
        for (tekst, a, b, c, d, tacan, tezina, objasnjenje) in pitanja:
            conn.execute(
                """INSERT INTO pitanja (tekst, odgovor_a, odgovor_b, odgovor_c, odgovor_d,
                                        tacan, tezina, kategorija_id, objasnjenje)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (tekst, a, b, c, d, tacan, tezina, kat_id, objasnjenje))


# ---------------------------------------------------------------- kategorije
def sve_kategorije() -> list[Category]:
    with _connect() as conn:
        redovi = conn.execute("SELECT id, naziv FROM kategorije ORDER BY naziv").fetchall()
    return [Category(id=r["id"], naziv=r["naziv"]) for r in redovi]


def kategorija_po_id(kat_id: int) -> Category | None:
    with _connect() as conn:
        r = conn.execute("SELECT id, naziv FROM kategorije WHERE id = ?", (kat_id,)).fetchone()
    return Category(id=r["id"], naziv=r["naziv"]) if r else None


def dodaj_kategoriju(naziv: str) -> int:
    """Vraća id nove kategorije. Baca sqlite3.IntegrityError ako naziv već postoji."""
    with _connect() as conn:
        return conn.execute("INSERT INTO kategorije (naziv) VALUES (?)", (naziv,)).lastrowid


def preimenuj_kategoriju(kat_id: int, novi_naziv: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE kategorije SET naziv = ? WHERE id = ?", (novi_naziv, kat_id))


def obrisi_kategoriju(kat_id: int) -> None:
    """Brisanje je dozvoljeno samo ako kategorija nema pitanja (inače ValueError)."""
    with _connect() as conn:
        broj = conn.execute(
            "SELECT COUNT(*) FROM pitanja WHERE kategorija_id = ?", (kat_id,)).fetchone()[0]
        if broj > 0:
            raise ValueError(f"Kategorija ima {broj} pitanja i ne može se obrisati.")
        conn.execute("DELETE FROM kategorije WHERE id = ?", (kat_id,))


# ---------------------------------------------------------------- pitanja
_SELECT_PITANJA = """
    SELECT p.*, k.naziv AS kategorija_naziv
    FROM pitanja p JOIN kategorije k ON k.id = p.kategorija_id
"""


def _red_u_pitanje(r: sqlite3.Row) -> Question:
    return Question(
        id=r["id"], tekst=r["tekst"],
        odgovor_a=r["odgovor_a"], odgovor_b=r["odgovor_b"],
        odgovor_c=r["odgovor_c"], odgovor_d=r["odgovor_d"],
        tacan=r["tacan"], tezina=r["tezina"],
        kategorija_id=r["kategorija_id"],
        objasnjenje=r["objasnjenje"] or "",
        kategorija_naziv=r["kategorija_naziv"])


def dodaj_pitanje(q: Question) -> int:
    with _connect() as conn:
        return conn.execute(
            """INSERT INTO pitanja (tekst, odgovor_a, odgovor_b, odgovor_c, odgovor_d,
                                    tacan, tezina, kategorija_id, objasnjenje)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (q.tekst, q.odgovor_a, q.odgovor_b, q.odgovor_c, q.odgovor_d,
             q.tacan, q.tezina, q.kategorija_id, q.objasnjenje)).lastrowid


def izmeni_pitanje(q: Question) -> None:
    with _connect() as conn:
        conn.execute(
            """UPDATE pitanja
               SET tekst = ?, odgovor_a = ?, odgovor_b = ?, odgovor_c = ?, odgovor_d = ?,
                   tacan = ?, tezina = ?, kategorija_id = ?, objasnjenje = ?
               WHERE id = ?""",
            (q.tekst, q.odgovor_a, q.odgovor_b, q.odgovor_c, q.odgovor_d,
             q.tacan, q.tezina, q.kategorija_id, q.objasnjenje, q.id))


def obrisi_pitanje(pitanje_id: int) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM pitanja WHERE id = ?", (pitanje_id,))


def pitanje_po_id(pitanje_id: int) -> Question | None:
    with _connect() as conn:
        r = conn.execute(_SELECT_PITANJA + " WHERE p.id = ?", (pitanje_id,)).fetchone()
    return _red_u_pitanje(r) if r else None


def pitanja(kategorija_id: int | None = None, tezina: str | None = None,
            tekst: str | None = None) -> list[Question]:
    """Sva pitanja, uz opcione filtere (za admin tabelu i pretragu)."""
    uslovi, parametri = [], []
    if kategorija_id is not None:
        uslovi.append("p.kategorija_id = ?")
        parametri.append(kategorija_id)
    if tezina:
        uslovi.append("p.tezina = ?")
        parametri.append(tezina)
    if tekst:
        uslovi.append("p.tekst LIKE ?")
        parametri.append(f"%{tekst}%")
    upit = _SELECT_PITANJA
    if uslovi:
        upit += " WHERE " + " AND ".join(uslovi)   # spajaju se samo fiksni delovi upita
    with _connect() as conn:
        redovi = conn.execute(upit + " ORDER BY p.id", parametri).fetchall()
    return [_red_u_pitanje(r) for r in redovi]


def nasumicna_pitanja(kategorija_id: int | None, tezina: str | None, broj: int) -> list[Question]:
    """Do 'broj' nasumičnih pitanja po filterima (ako ih ima manje, vraća koliko ih ima)."""
    uslovi, parametri = [], []
    if kategorija_id is not None:
        uslovi.append("p.kategorija_id = ?")
        parametri.append(kategorija_id)
    if tezina:
        uslovi.append("p.tezina = ?")
        parametri.append(tezina)
    upit = _SELECT_PITANJA
    if uslovi:
        upit += " WHERE " + " AND ".join(uslovi)
    upit += " ORDER BY RANDOM() LIMIT ?"
    parametri.append(broj)
    with _connect() as conn:
        redovi = conn.execute(upit, parametri).fetchall()
    return [_red_u_pitanje(r) for r in redovi]


# ---------------------------------------------------------------- rezultati
def upisi_rezultat(r: Result) -> int:
    with _connect() as conn:
        return conn.execute(
            """INSERT INTO rezultati (igrac, poeni, tacnih, ukupno, kategorija, tezina,
                                      trajanje_sek, datum)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (r.igrac, r.poeni, r.tacnih, r.ukupno, r.kategorija, r.tezina,
             r.trajanje_sek, r.datum)).lastrowid


def rezultati(igrac: str | None = None, kategorija: str | None = None,
              tezina: str | None = None) -> list[Result]:
    """Rezultati sortirani po poenima (rang lista). Sa 'igrac' dobija se istorija igrača."""
    uslovi, parametri = [], []
    if igrac:
        uslovi.append("igrac = ?")
        parametri.append(igrac)
    if kategorija:
        uslovi.append("kategorija = ?")
        parametri.append(kategorija)
    if tezina:
        uslovi.append("tezina = ?")
        parametri.append(tezina)
    upit = "SELECT * FROM rezultati"
    if uslovi:
        upit += " WHERE " + " AND ".join(uslovi)
    upit += " ORDER BY poeni DESC, datum ASC"
    with _connect() as conn:
        redovi = conn.execute(upit, parametri).fetchall()
    return [Result(id=r["id"], igrac=r["igrac"], poeni=r["poeni"], tacnih=r["tacnih"],
                   ukupno=r["ukupno"], kategorija=r["kategorija"], tezina=r["tezina"],
                   trajanje_sek=r["trajanje_sek"], datum=r["datum"]) for r in redovi]


def obrisi_istoriju(igrac: str) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM rezultati WHERE igrac = ?", (igrac,))