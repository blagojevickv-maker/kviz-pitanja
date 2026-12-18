"""Pomoćne funkcije i zajednički izgled (boje, font) za celu aplikaciju."""

# Paleta boja iz plana: tamnoplava, bela, narandžasti akcent, zeleno/crveno za tačno/netačno.
BOJE = {
    "primarna": "#1F3A5F",     # tamnoplava (zaglavlja)
    "akcent": "#E8741A",       # narandžasta (glavna dugmad)
    "akcent_hover": "#CF6513",
    "pozadina": "#F4F6F9",     # svetla pozadina prozora
    "tekst": "#1E2A38",
    "tekst_sporedni": "#5B6776",
    "tacno": "#2E9E5B",        # zeleno
    "netacno": "#D64545",      # crveno
}

FONT = "Segoe UI"   # jedan font u celoj aplikaciji (dolazi uz Windows)


def validiraj_nadimak(tekst: str) -> tuple[bool, str]:
    """Nadimak mora imati 2-20 karaktera (razmaci na krajevima se ne računaju).
    Vraća (ispravno, poruka_o_grešci)."""
    tekst = tekst.strip()
    if not tekst:
        return False, "Unesi nadimak."
    if len(tekst) < 2:
        return False, "Nadimak mora imati najmanje 2 karaktera."
    if len(tekst) > 20:
        return False, "Nadimak može imati najviše 20 karaktera."
    return True, ""


def formatiraj_vreme(sekunde: int) -> str:
    """Pretvara sekunde u oblik M:SS, npr. 161 -> '2:41'."""
    minuti, sek = divmod(int(sekunde), 60)
    return f"{minuti}:{sek:02d}"


def centriraj_prozor(prozor, sirina: int, visina: int) -> None:
    """Postavlja veličinu prozora i centrira ga na ekranu."""
    x = (prozor.winfo_screenwidth() - sirina) // 2
    y = (prozor.winfo_screenheight() - visina) // 2
    prozor.geometry(f"{sirina}x{visina}+{x}+{y}")
    

def formatiraj_datum(iso: str) -> str:
    """Pretvara ISO datum (2026-12-15T21:21:00) u oblik 15.12.2026 21:21."""
    from datetime import datetime
    try:
        return datetime.fromisoformat(iso).strftime("%d.%m.%Y %H:%M")
    except (ValueError, TypeError):
        return iso or ""
    

# Heš lozinke administratora (SHA-256). Podrazumevana lozinka je: admin123
# Nova lozinka: u terminalu pokreni
#   python -c "import hashlib; print(hashlib.sha256('NOVA_LOZINKA'.encode('utf-8')).hexdigest())"
# pa dobijeni tekst upiši ovde umesto starog.
ADMIN_LOZINKA_HASH = "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9"


def proveri_lozinku(lozinka: str) -> bool:
    """Poredi heš unete lozinke sa sačuvanim hešom (sama lozinka se nigde ne čuva)."""
    import hashlib
    import hmac
    heš = hashlib.sha256(lozinka.encode("utf-8")).hexdigest()
    return hmac.compare_digest(heš, ADMIN_LOZINKA_HASH)


def validiraj_pitanje(tekst: str, odgovori: list[str], tacan: int,
                      kategorija, tezina) -> tuple[bool, str]:
    """Provera forme za pitanje: sva polja popunjena, odgovori različiti, označen tačan."""
    if not tekst.strip():
        return False, "Unesi tekst pitanja."
    for i, odgovor in enumerate(odgovori):
        if not odgovor.strip():
            return False, f"Unesi odgovor {'ABCD'[i]}."
    normalizovani = [o.strip().lower() for o in odgovori]
    if len(set(normalizovani)) != len(normalizovani):
        return False, "Svi odgovori moraju biti međusobno različiti."
    if tacan not in (1, 2, 3, 4):
        return False, "Označi koji od odgovora je tačan."
    if not kategorija:
        return False, "Izaberi kategoriju."
    if not tezina:
        return False, "Izaberi težinu."
    return True, ""


def validiraj_naziv_kategorije(naziv: str, postojeci: list[str]) -> tuple[bool, str]:
    """Naziv kategorije: 2-30 karaktera i ne sme da postoji (bez obzira na velika/mala slova)."""
    naziv = naziv.strip()
    if len(naziv) < 2:
        return False, "Naziv mora imati najmanje 2 karaktera."
    if len(naziv) > 30:
        return False, "Naziv može imati najviše 30 karaktera."
    if naziv.lower() in [p.lower() for p in postojeci]:
        return False, "Kategorija sa tim nazivom već postoji."
    return True, ""