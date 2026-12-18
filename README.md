# Kviz pitanja

Desktop aplikacija u Pythonu (tkinter + SQLite). Igrač rešava kviz sa pitanjima
višestrukog izbora, a rezultati se trajno čuvaju. Administrator upravlja pitanjima
i kategorijama.

## Pokretanje

1. Instaliraj Python 3.10 ili noviji (python.org; na Windowsu štikliraj "Add python.exe to PATH").
2. Preuzmi projekat (zeleno dugme Code, pa Download ZIP) i raspakuj ga.
3. U terminalu, u folderu projekta:

```
python main.py
```

Ako `python` nije prepoznat, probaj `py main.py` (Windows) ili `python3 main.py` (Mac/Linux).
Nisu potrebne dodatne biblioteke. Baza `kviz.db` se sama pravi pri prvom pokretanju,
sa 36 početnih pitanja u 4 kategorije.

## Šta aplikacija radi

- **Početni ekran:** nadimak (2-20 karaktera), kategorija, težina, broj pitanja.
- **Kviz:** tajmer od 20 s po pitanju, bojenje tačnog i netačnog odgovora, objašnjenje,
  poeni po težini (10 / 20 / 30), prečice na tastaturi (1-4 biraju odgovor, Enter potvrđuje).
- **Rezultat:** poeni, procenat, ocena, pregled svih pitanja; upis u bazu.
- **Rang lista i istorija:** filteri po kategoriji i težini, sortiranje klikom na zaglavlje.
- **Upravljanje pitanjima (admin):** pretraga, dodavanje, izmena, brisanje, kategorije.
  Lozinka: `admin123`.

## Struktura projekta

| Fajl | Uloga |
|---|---|
| `main.py` | Ulazna tačka, glavni prozor i promena ekrana |
| `database.py` | Sve SQL operacije (parametrizovani upiti) |
| `models.py` | Klase Question, Category, Result |
| `quiz_logic.py` | Logika kviza, bez GUI koda |
| `utils.py` | Validacija, formatiranje, boje, provera lozinke |
| `seed_data.py` | Početna pitanja |
| `gui/` | Ekrani: početni, kviz, rezultat, rang lista, admin |
| `test_db.py`, `test_logic.py` | Konzolni testovi (`python test_db.py`) |

## Testovi

```
python test_db.py
python test_logic.py
```

Testovi koriste privremenu bazu i ne diraju `kviz.db`.