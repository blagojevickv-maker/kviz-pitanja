"""Ekran kviza: pitanje, 4 odgovora, tajmer, potvrda i prelazak na sledeće pitanje."""
import random
import tkinter as tk
from tkinter import ttk, messagebox

from quiz_logic import BODOVI_PO_TEZINI, TEZINA_PRIKAZ
from utils import BOJE, FONT

VREME_PO_PITANJU = 20        # sekundi po pitanju
PAUZA_NAKON_ISTEKA = 2000    # ms: koliko se prikazuje tačan odgovor pre automatskog prelaska

# Izgled dugmeta sa odgovorom u različitim stanjima.
STANJA = {
    "normalno": {"bg": "white", "fg": BOJE["tekst"], "hover": "#EEF2F7", "okvir": "#C9D1DB"},
    "izabrano": {"bg": "#FDE8D3", "fg": BOJE["tekst"], "hover": "#FDE8D3", "okvir": BOJE["akcent"]},
    "tacno": {"bg": BOJE["tacno"], "fg": "white", "hover": BOJE["tacno"], "okvir": BOJE["tacno"]},
    "netacno": {"bg": BOJE["netacno"], "fg": "white", "hover": BOJE["netacno"], "okvir": BOJE["netacno"]},
}


class QuizScreen(ttk.Frame):
    def __init__(self, roditelj, app):
        super().__init__(roditelj)
        self.app = app
        self.kviz = None                 # trenutna partija (objekat Quiz)
        self.aktivan = False             # True dok je kviz u toku
        self.izabrano = None             # pozicija (0-3) označenog odgovora, ili None
        self.zakljucano = False          # True kad je na trenutno pitanje već odgovoreno
        self.redosled = [1, 2, 3, 4]     # redosled prikaza odgovora (originalni brojevi 1-4)
        self.preostalo = VREME_PO_PITANJU
        self._tajmer_id = None           # id zakazanog after() poziva za tajmer
        self._auto_id = None             # id zakazanog automatskog prelaska (posle isteka vremena)
        self._auto_ceka = False
        self._pauziran = False

        self._napravi_interfejs()
        self.bind("<Configure>", self._prilagodi)               # prilagođavanje širini prozora
        self.app.bind("<Key>", self._tipka, add="+")             # prečice: 1-4 i Enter

    # ------------------------------------------------------------ izgled
    def _napravi_interfejs(self) -> None:
        sadrzaj = ttk.Frame(self)
        sadrzaj.pack(fill="both", expand=True, padx=40, pady=20)

        # Donji red sa dugmadima se pakuje prvi, da uvek ostane na dnu prozora.
        red = ttk.Frame(sadrzaj)
        red.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(red, text="Odustani", command=self._odustani).pack(side="left")
        self.btn_dalje = ttk.Button(red, text="Sledeće pitanje", style="Akcent.TButton",
                                    command=self._dalje_klik)
        self.btn_dalje.pack(side="right")
        self.btn_potvrdi = ttk.Button(red, text="Potvrdi odgovor", command=self._potvrdi)
        self.btn_potvrdi.pack(side="right", padx=(0, 10))

        # Zaglavlje: redni broj pitanja (levo) i poeni (desno).
        zaglavlje = ttk.Frame(sadrzaj)
        zaglavlje.pack(fill="x")
        self.lbl_redni = ttk.Label(zaglavlje, style="Naslov2.TLabel")
        self.lbl_redni.pack(side="left")
        self.lbl_poeni = ttk.Label(zaglavlje, style="Naslov2.TLabel")
        self.lbl_poeni.pack(side="right")

        self.napredak = ttk.Progressbar(sadrzaj, mode="determinate",
                                        style="Napredak.Horizontal.TProgressbar")
        self.napredak.pack(fill="x", pady=(10, 14))

        # Kategorija i težina (levo), tajmer (desno).
        meta = ttk.Frame(sadrzaj)
        meta.pack(fill="x")
        self.lbl_meta = ttk.Label(meta, style="Sporedni.TLabel")
        self.lbl_meta.pack(side="left")
        self.lbl_tajmer = ttk.Label(meta, font=(FONT, 16, "bold"))
        self.lbl_tajmer.pack(side="right")

        self.lbl_pitanje = ttk.Label(sadrzaj, style="Pitanje.TLabel", justify="left",
                                     wraplength=700)
        self.lbl_pitanje.pack(fill="x", anchor="w", pady=(14, 16))

        # Četiri velika dugmeta sa odgovorima.
        self.dugmad = []
        for i in range(4):
            dugme = tk.Button(sadrzaj, font=(FONT, 13), anchor="w", justify="left",
                              relief="flat", bd=0, highlightthickness=2,
                              padx=14, pady=10, cursor="hand2", wraplength=660,
                              command=lambda i=i: self._izaberi(i))
            dugme.pack(fill="x", pady=4)
            self.dugmad.append(dugme)

        self.lbl_povratna = ttk.Label(sadrzaj, font=(FONT, 13, "bold"))
        self.lbl_povratna.pack(anchor="w", pady=(12, 0))
        self.lbl_objasnjenje = ttk.Label(sadrzaj, style="Sporedni.TLabel", justify="left",
                                         wraplength=700)
        self.lbl_objasnjenje.pack(anchor="w", pady=(4, 0))

    def _prilagodi(self, event) -> None:
        """Pri promeni veličine prozora tekst se lomi u skladu sa novom širinom."""
        sirina = max(event.width - 120, 300)
        self.lbl_pitanje.configure(wraplength=sirina)
        self.lbl_objasnjenje.configure(wraplength=sirina)
        for dugme in self.dugmad:
            dugme.configure(wraplength=sirina - 40)

    def _oboji(self, i: int, stanje: str) -> None:
        """Postavlja boje dugmeta sa odgovorom prema stanju (normalno/izabrano/tacno/netacno)."""
        s = STANJA[stanje]
        self.dugmad[i].configure(
            bg=s["bg"], fg=s["fg"], activebackground=s["hover"], activeforeground=s["fg"],
            highlightbackground=s["okvir"], highlightcolor=s["okvir"])

    # ------------------------------------------------------------ pokretanje
    def pokreni(self, kviz) -> None:
        """Poziva ga App kad igrač klikne 'Započni kviz'."""
        self.zaustavi()
        self.kviz = kviz
        self.aktivan = True
        self._pauziran = False
        self.app.kviz_u_toku = True
        self._prikazi_pitanje()
        self.focus_set()

    def _prikazi_pitanje(self) -> None:
        """Puni ekran podacima trenutnog pitanja i pokreće tajmer."""
        q = self.kviz.trenutno_pitanje()
        self.izabrano = None
        self.zakljucano = False
        self.redosled = random.sample([1, 2, 3, 4], 4)   # odgovori se prikazuju nasumičnim redom

        self.lbl_redni.configure(text=f"Pitanje {self.kviz.redni_broj} / {self.kviz.ukupno}")
        self.lbl_poeni.configure(text=f"Poeni: {self.kviz.poeni}")
        self.napredak.configure(maximum=self.kviz.ukupno, value=len(self.kviz.dati_odgovori))
        self.lbl_meta.configure(
            text=f"{q.kategorija_naziv}  ·  {TEZINA_PRIKAZ[q.tezina]}  ·  "
                 f"{BODOVI_PO_TEZINI[q.tezina]} poena")
        self.lbl_pitanje.configure(text=q.tekst)

        for i, dugme in enumerate(self.dugmad):
            tekst = q.odgovori[self.redosled[i] - 1]
            dugme.configure(text=f"{i + 1}.  {tekst}")
            self._oboji(i, "normalno")

        self.lbl_povratna.configure(text="")
        self.lbl_objasnjenje.configure(text="")
        self.btn_potvrdi.configure(state="normal")
        self.btn_dalje.configure(
            state="disabled",
            text="Završi kviz" if self.kviz.poslednje_pitanje else "Sledeće pitanje")

        self._otkazi_auto()
        self._pokreni_tajmer()

    # ------------------------------------------------------------ tajmer (metoda after)
    def _pokreni_tajmer(self) -> None:
        self._prekini_after()
        self.preostalo = VREME_PO_PITANJU
        self._prikazi_tajmer()
        self._tajmer_id = self.after(1000, self._otkucaj)    # za 1000 ms pozovi _otkucaj

    def _otkucaj(self) -> None:
        """Poziva se svake sekunde: smanjuje vreme i zakazuje sledeći poziv."""
        self._tajmer_id = None
        self.preostalo -= 1
        self._prikazi_tajmer()
        if self.preostalo <= 0:
            self._zakljucaj(None)                             # vreme je isteklo
        else:
            self._tajmer_id = self.after(1000, self._otkucaj)

    def _prikazi_tajmer(self) -> None:
        """Boja tajmera: zeleno -> žuto -> crveno kako vreme ističe."""
        if self.preostalo > 10:
            boja = BOJE["tacno"]
        elif self.preostalo > 5:
            boja = "#D4A017"
        else:
            boja = BOJE["netacno"]
        self.lbl_tajmer.configure(text=f"Vreme: {self.preostalo} s", foreground=boja)

    def _prekini_after(self) -> None:
        """Otkazuje zakazane after() pozive (tajmer i automatski prelazak)."""
        if self._tajmer_id is not None:
            self.after_cancel(self._tajmer_id)
            self._tajmer_id = None
        if self._auto_id is not None:
            self.after_cancel(self._auto_id)
            self._auto_id = None

    def _otkazi_auto(self) -> None:
        if self._auto_id is not None:
            self.after_cancel(self._auto_id)
            self._auto_id = None
        self._auto_ceka = False

    def pauziraj(self) -> None:
        """Zaustavlja tajmer dok je otvoren dijalog (da vreme ne ističe u pozadini)."""
        if not self.aktivan or self._pauziran:
            return
        self._pauziran = True
        self._prekini_after()

    def nastavi(self) -> None:
        """Nastavlja tajmer posle zatvaranja dijaloga."""
        if not self.aktivan or not self._pauziran:
            return
        self._pauziran = False
        if not self.zakljucano:
            self._tajmer_id = self.after(1000, self._otkucaj)
        elif self._auto_ceka:
            self._auto_id = self.after(PAUZA_NAKON_ISTEKA, self._auto_prelaz)

    def zaustavi(self) -> None:
        """Potpuno zaustavlja sve tajmere (kraj kviza, odustajanje, izlaz iz aplikacije)."""
        self._prekini_after()
        self._auto_ceka = False
        self._pauziran = False
        self.aktivan = False

    # ------------------------------------------------------------ odgovaranje
    def _izaberi(self, i: int) -> None:
        """Označava odgovor (može da se menja sve do potvrde)."""
        if not self.aktivan or self.zakljucano:
            return
        self.izabrano = i
        for j in range(4):
            self._oboji(j, "izabrano" if j == i else "normalno")

    def _potvrdi(self) -> None:
        if not self.aktivan or self.zakljucano:
            return
        if self.izabrano is None:
            self.pauziraj()
            messagebox.showwarning("Izaberi odgovor", "Izaberi jedan od ponuđenih odgovora.")
            self.nastavi()
            return
        self._zakljucaj(self.redosled[self.izabrano])    # prevod pozicije u originalni broj

    def _zakljucaj(self, izbor) -> None:
        """Beleži odgovor (izbor 1-4, ili None za istek vremena) i prikazuje tačan odgovor."""
        self._prekini_after()
        self.zakljucano = True
        zapis = self.kviz.daj_odgovor(izbor)             # provera i bodovanje rade se u Quiz klasi
        q = zapis.pitanje
        tacna_pozicija = self.redosled.index(q.tacan)

        for j in range(4):
            self._oboji(j, "normalno")
        self._oboji(tacna_pozicija, "tacno")
        if izbor is not None and not zapis.tacno:
            self._oboji(self.izabrano, "netacno")

        if izbor is None:
            self.lbl_povratna.configure(text="Vreme je isteklo. Tačan odgovor je označen.",
                                        foreground=BOJE["netacno"])
        elif zapis.tacno:
            self.lbl_povratna.configure(text=f"Tačno! +{zapis.poeni} poena",
                                        foreground=BOJE["tacno"])
        else:
            self.lbl_povratna.configure(text="Netačno. Tačan odgovor je označen zeleno.",
                                        foreground=BOJE["netacno"])
        if q.objasnjenje:
            self.lbl_objasnjenje.configure(text=f"Objašnjenje: {q.objasnjenje}")

        self.lbl_poeni.configure(text=f"Poeni: {self.kviz.poeni}")
        self.napredak.configure(value=len(self.kviz.dati_odgovori))
        self.btn_potvrdi.configure(state="disabled")
        self.btn_dalje.configure(state="normal")

        if izbor is None:
            # Po planu, posle isteka vremena se automatski prelazi na sledeće pitanje.
            self._auto_ceka = True
            self._auto_id = self.after(PAUZA_NAKON_ISTEKA, self._auto_prelaz)

    # ------------------------------------------------------------ prelazak dalje
    def _auto_prelaz(self) -> None:
        self._auto_id = None
        self._auto_ceka = False
        self._sledece()

    def _dalje_klik(self) -> None:
        self._otkazi_auto()
        self._sledece()

    def _sledece(self) -> None:
        if not self.aktivan or not self.zakljucano:
            return
        if self.kviz.poslednje_pitanje:
            self._zavrsi()
        else:
            self.kviz.sledece()
            self._prikazi_pitanje()

    def _zavrsi(self) -> None:
        kviz = self.kviz
        self.zaustavi()
        self.app.kviz_u_toku = False
        self.app.zavrsi_kviz(kviz)

    def _odustani(self) -> None:
        self.pauziraj()
        if messagebox.askyesno("Odustani", "Da li zaista želiš da odustaneš od kviza?\n"
                                           "Rezultat neće biti sačuvan."):
            self.zaustavi()
            self.app.prekini_kviz()
        else:
            self.nastavi()

    # ------------------------------------------------------------ prečice na tastaturi
    def _tipka(self, event) -> None:
        """Brojevi 1-4 biraju odgovor; Enter potvrđuje (a posle potvrde ide na sledeće)."""
        if not self.aktivan or self._pauziran:
            return
        if event.char in ("1", "2", "3", "4"):
            self._izaberi(int(event.char) - 1)
        elif event.keysym in ("Return", "KP_Enter"):
            if self.zakljucano:
                self._dalje_klik()
            else:
                self._potvrdi()