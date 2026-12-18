"""Rang lista i istorija: tabela (Treeview) sa filterima i sortiranjem klikom na zaglavlje."""
import tkinter as tk
from tkinter import ttk, messagebox

import database
from gui.home_screen import SVE_KATEGORIJE, TEZINE
from quiz_logic import TEZINA_PRIKAZ
from utils import formatiraj_datum

# (ključ, naslov, širina, poravnanje)
KOLONE = (("mesto", "Mesto", 70, "center"), ("igrac", "Nadimak", 150, "w"),
          ("poeni", "Poeni", 80, "center"), ("procenat", "Procenat", 90, "center"),
          ("kategorija", "Kategorija", 140, "w"), ("tezina", "Težina", 90, "center"),
          ("datum", "Datum", 150, "center"))
NUMERICKE = {"mesto", "poeni", "procenat"}
TEZINA_REDOSLED = {"Lako": 1, "Srednje": 2, "Teško": 3, "Sve": 4}


class LeaderboardScreen(ttk.Frame):
    """Isti ekran služi za rang listu (svi igrači) i istoriju (samo trenutni nadimak)."""

    def __init__(self, roditelj, app):
        super().__init__(roditelj)
        self.app = app
        self.rezim = "rang"                    # 'rang' ili 'istorija'
        self.redovi = []                       # trenutno prikazani redovi (rečnici)
        self.sort_kolona = "mesto"
        self.sort_opadajuce = False
        self.kategorija = tk.StringVar(value=SVE_KATEGORIJE)
        self.tezina = tk.StringVar(value="Sve")

        sadrzaj = ttk.Frame(self)
        sadrzaj.pack(fill="both", expand=True, padx=40, pady=20)

        # Dugmad na dnu.
        red = ttk.Frame(sadrzaj)
        red.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(red, text="Nazad", command=lambda: self.app.prikazi("HomeScreen")).pack(side="left")
        self.btn_brisi = ttk.Button(red, text="Obriši istoriju", command=self._obrisi_istoriju)
        self.btn_brisi.pack(side="right")

        self.lbl_naslov = ttk.Label(sadrzaj, style="Naslov.TLabel")
        self.lbl_naslov.pack(anchor="w")
        self.lbl_podnaslov = ttk.Label(sadrzaj, style="Sporedni.TLabel")
        self.lbl_podnaslov.pack(anchor="w", pady=(0, 10))

        # Filteri.
        filteri = ttk.Frame(sadrzaj)
        filteri.pack(fill="x", pady=(0, 10))
        ttk.Label(filteri, text="Kategorija").pack(side="left")
        self.kombo_kat = ttk.Combobox(filteri, textvariable=self.kategorija,
                                      state="readonly", width=20)
        self.kombo_kat.pack(side="left", padx=(8, 20))
        ttk.Label(filteri, text="Težina").pack(side="left")
        kombo_tez = ttk.Combobox(filteri, textvariable=self.tezina, values=list(TEZINE),
                                 state="readonly", width=12)
        kombo_tez.pack(side="left", padx=8)
        self.kombo_kat.bind("<<ComboboxSelected>>", lambda e: self.osvezi())
        kombo_tez.bind("<<ComboboxSelected>>", lambda e: self.osvezi())

        # Tabela.
        okvir = ttk.Frame(sadrzaj)
        okvir.pack(fill="both", expand=True)
        self.tabela = ttk.Treeview(okvir, columns=[k[0] for k in KOLONE],
                                   show="headings", selectmode="browse")
        for kljuc, naslov, sirina, poravnanje in KOLONE:
            self.tabela.heading(kljuc, text=naslov, command=lambda k=kljuc: self.sortiraj(k))
            self.tabela.column(kljuc, width=sirina, anchor=poravnanje,
                               stretch=kljuc in ("igrac", "kategorija"))
        klizac = ttk.Scrollbar(okvir, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=klizac.set)
        self.tabela.pack(side="left", fill="both", expand=True)
        klizac.pack(side="right", fill="y")

        self.lbl_prazno = ttk.Label(sadrzaj, style="Sporedni.TLabel")
        self.lbl_prazno.pack(anchor="w", pady=(8, 0))

    # ------------------------------------------------------------ prikazivanje
    def on_show(self) -> None:
        """Poziva se pri svakom otvaranju: resetuje filtere i učitava podatke."""
        istorija = self.rezim == "istorija"
        if istorija:
            self.lbl_naslov.configure(text="Istorija")
            self.lbl_podnaslov.configure(text=f"Sve igre igrača: {self.app.igrac}")
            self.btn_brisi.pack(side="right")
            self.sort_kolona, self.sort_opadajuce = "datum", True    # najnovije prvo
        else:
            self.lbl_naslov.configure(text="Rang lista")
            self.lbl_podnaslov.configure(text="Najbolji rezultati svih igrača. "
                                              "Klikni na zaglavlje kolone za sortiranje.")
            self.btn_brisi.pack_forget()
            self.sort_kolona, self.sort_opadajuce = "mesto", False

        try:
            nazivi = [SVE_KATEGORIJE] + [k.naziv for k in database.sve_kategorije()]
        except Exception as greska:
            messagebox.showerror("Greška", f"Kategorije nisu učitane.\n\n{greska}")
            nazivi = [SVE_KATEGORIJE]
        self.kombo_kat["values"] = nazivi
        self.kategorija.set(SVE_KATEGORIJE)
        self.tezina.set("Sve")
        self.osvezi()

    def osvezi(self) -> None:
        """Povlači rezultate iz baze po filterima i iscrtava tabelu."""
        igrac = self.app.igrac if self.rezim == "istorija" else None
        kategorija = None if self.kategorija.get() == SVE_KATEGORIJE else self.kategorija.get()
        try:
            rezultati = database.rezultati(igrac=igrac, kategorija=kategorija,
                                           tezina=TEZINE[self.tezina.get()])
        except Exception as greska:
            messagebox.showerror("Greška", f"Rezultati nisu učitani.\n\n{greska}")
            rezultati = []

        # Baza ih vraća sortirane po poenima, pa je mesto = redni broj u toj listi.
        self.redovi = [{
            "mesto": i, "igrac": r.igrac, "poeni": r.poeni, "procenat": r.procenat,
            "kategorija": r.kategorija, "tezina": TEZINA_PRIKAZ.get(r.tezina, r.tezina),
            "datum": r.datum} for i, r in enumerate(rezultati, start=1)]
        self._iscrtaj()
        self.lbl_prazno.configure(
            text="" if self.redovi else "Nema rezultata za izabrane filtere.")

    def _iscrtaj(self) -> None:
        """Sortira trenutne redove i upisuje ih u Treeview."""
        k = self.sort_kolona
        if k in NUMERICKE:
            kljuc = lambda r: r[k]
        elif k == "tezina":
            kljuc = lambda r: TEZINA_REDOSLED.get(r[k], 9)
        else:
            kljuc = lambda r: str(r[k]).lower()     # datum je ISO, pa se pravilno sortira kao tekst
        self.redovi.sort(key=kljuc, reverse=self.sort_opadajuce)

        self.tabela.delete(*self.tabela.get_children())
        for r in self.redovi:
            self.tabela.insert("", "end", values=(
                r["mesto"], r["igrac"], r["poeni"], f"{r['procenat']:g}%",
                r["kategorija"], r["tezina"], formatiraj_datum(r["datum"])))

        # Strelica u zaglavlju pokazuje po kojoj koloni je sortirano.
        for kljuc_kolone, naslov, _, _ in KOLONE:
            strelica = ""
            if kljuc_kolone == self.sort_kolona:
                strelica = " ▼" if self.sort_opadajuce else " ▲"
            self.tabela.heading(kljuc_kolone, text=naslov + strelica)

    def sortiraj(self, kolona: str) -> None:
        """Klik na zaglavlje: isti klik ponovo menja smer sortiranja."""
        if kolona == self.sort_kolona:
            self.sort_opadajuce = not self.sort_opadajuce
        else:
            self.sort_kolona = kolona
            self.sort_opadajuce = kolona in ("poeni", "procenat", "datum")
        self._iscrtaj()

    # ------------------------------------------------------------ brisanje
    def _obrisi_istoriju(self) -> None:
        if not self.app.igrac:
            return
        if not messagebox.askyesno(
                "Brisanje istorije",
                f"Da li zaista želiš da obrišeš sve rezultate igrača {self.app.igrac}?\n"
                "Ovo se ne može poništiti."):
            return
        try:
            database.obrisi_istoriju(self.app.igrac)
        except Exception as greska:
            messagebox.showerror("Greška", f"Istorija nije obrisana.\n\n{greska}")
            return
        self.osvezi()