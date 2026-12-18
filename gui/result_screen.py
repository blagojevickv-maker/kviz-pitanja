"""Ekran rezultata: poeni, procenat, ocena i pregled svih pitanja sa odgovorima."""
import tkinter as tk
from tkinter import ttk

from quiz_logic import TEZINA_PRIKAZ, ocena
from utils import BOJE, formatiraj_vreme


class ResultScreen(ttk.Frame):
    def __init__(self, roditelj, app):
        super().__init__(roditelj)
        self.app = app

        sadrzaj = ttk.Frame(self)
        sadrzaj.pack(fill="both", expand=True, padx=40, pady=20)

        # Dugmad na dnu (pakuju se prvo da uvek ostanu vidljiva).
        red = ttk.Frame(sadrzaj)
        red.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(red, text="Igraj ponovo", style="Akcent.TButton",
                   command=self.app.igraj_ponovo).pack(side="left")
        ttk.Button(red, text="Rang lista",
                   command=self.app.prikazi_rang_listu).pack(side="left", padx=10)
        ttk.Button(red, text="Početni ekran",
                   command=lambda: self.app.prikazi("HomeScreen")).pack(side="left")

        ttk.Label(sadrzaj, text="Rezultat kviza", style="Naslov.TLabel").pack(anchor="w")
        self.lbl_igrac = ttk.Label(sadrzaj, style="Sporedni.TLabel")
        self.lbl_igrac.pack(anchor="w", pady=(0, 12))

        # Četiri kartice: poeni, tačnih, uspeh, vreme.
        kartice = ttk.Frame(sadrzaj)
        kartice.pack(fill="x")
        self.vrednosti = {}
        for i, (kljuc, naslov) in enumerate([("poeni", "Poeni"), ("tacnih", "Tačnih odgovora"),
                                             ("uspeh", "Uspeh"), ("vreme", "Utrošeno vreme")]):
            kartice.grid_columnconfigure(i, weight=1, uniform="kartica")
            kartica = ttk.Frame(kartice, style="Kartica.TFrame", padding=12)
            kartica.grid(row=0, column=i, sticky="ew", padx=4)
            ttk.Label(kartica, text=naslov, style="KarticaNaslov.TLabel").pack(anchor="w")
            lbl = ttk.Label(kartica, style="KarticaVrednost.TLabel")
            lbl.pack(anchor="w")
            self.vrednosti[kljuc] = lbl

        self.lbl_ocena = ttk.Label(sadrzaj, font=("Segoe UI", 18, "bold"))
        self.lbl_ocena.pack(anchor="w", pady=(14, 0))
        self.lbl_sacuvano = ttk.Label(sadrzaj, style="Sporedni.TLabel")
        self.lbl_sacuvano.pack(anchor="w", pady=(0, 10))

        # Pregled svih pitanja (Treeview sa klizačem).
        okvir = ttk.Frame(sadrzaj)
        okvir.pack(fill="both", expand=True)
        kolone = ("br", "pitanje", "tvoj", "tacan", "poeni")
        self.tabela = ttk.Treeview(okvir, columns=kolone, show="headings", selectmode="browse")
        for kolona, naslov, sirina, rastegni in [
                ("br", "#", 40, False), ("pitanje", "Pitanje", 300, True),
                ("tvoj", "Tvoj odgovor", 170, True), ("tacan", "Tačan odgovor", 170, True),
                ("poeni", "Poeni", 60, False)]:
            self.tabela.heading(kolona, text=naslov)
            self.tabela.column(kolona, width=sirina, stretch=rastegni,
                               anchor="center" if kolona in ("br", "poeni") else "w")
        klizac = ttk.Scrollbar(okvir, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=klizac.set)
        self.tabela.pack(side="left", fill="both", expand=True)
        klizac.pack(side="right", fill="y")
        # Boja teksta reda: zeleno za tačne, crveno za netačne odgovore.
        self.tabela.tag_configure("tacno", foreground=BOJE["tacno"])
        self.tabela.tag_configure("netacno", foreground=BOJE["netacno"])

    def prikazi_rezultat(self, kviz, rez, sacuvano: bool) -> None:
        """Popunjava ekran podacima završenog kviza (poziva ga App)."""
        self.lbl_igrac.configure(
            text=f"Igrač: {rez.igrac}  ·  {rez.kategorija}  ·  "
                 f"{TEZINA_PRIKAZ.get(rez.tezina, rez.tezina)}")
        self.vrednosti["poeni"].configure(text=f"{rez.poeni} / {kviz.maks_poena}")
        self.vrednosti["tacnih"].configure(text=f"{rez.tacnih} / {rez.ukupno}")
        self.vrednosti["uspeh"].configure(text=f"{rez.procenat:g}%")
        self.vrednosti["vreme"].configure(text=formatiraj_vreme(rez.trajanje_sek))

        tekst = ocena(rez.procenat)
        boja = BOJE["netacno"] if rez.procenat < 50 else (
            "#D4A017" if rez.procenat <= 80 else BOJE["tacno"])
        self.lbl_ocena.configure(text=tekst, foreground=boja)
        self.lbl_sacuvano.configure(
            text="Rezultat je sačuvan u bazi." if sacuvano else "Rezultat nije sačuvan u bazi.",
            foreground=BOJE["tekst_sporedni"] if sacuvano else BOJE["netacno"])

        self.tabela.delete(*self.tabela.get_children())
        for i, zapis in enumerate(kviz.dati_odgovori, start=1):
            q = zapis.pitanje
            tvoj = "(isteklo vreme)" if zapis.izabrano is None else q.odgovori[zapis.izabrano - 1]
            self.tabela.insert("", "end", values=(i, q.tekst, tvoj, q.odgovori[q.tacan - 1],
                                                  zapis.poeni),
                               tags=("tacno" if zapis.tacno else "netacno",))