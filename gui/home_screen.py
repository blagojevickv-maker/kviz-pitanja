"""Početni ekran: nadimak, izbor kategorije, težine i broja pitanja."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

import database
import quiz_logic
from utils import validiraj_nadimak, proveri_lozinku

SVE_KATEGORIJE = "Sve kategorije"

# Prikaz težine korisniku -> vrednost u bazi (None znači 'Sve').
TEZINE = {"Sve": None, "Lako": "lako", "Srednje": "srednje", "Teško": "tesko"}
BROJEVI_PITANJA = ["5", "10", "15", "20"]


class HomeScreen(ttk.Frame):
    def __init__(self, roditelj, app):
        super().__init__(roditelj)
        self.app = app
        self.kategorije = []                       # lista Category objekata iz baze

        self.nadimak = tk.StringVar()
        self.kategorija = tk.StringVar(value=SVE_KATEGORIJE)
        self.tezina = tk.StringVar(value="Sve")
        self.broj = tk.StringVar(value="10")

        # Jedna ćelija koja se širi; forma u njoj ostaje centrirana pri promeni veličine.
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        forma = ttk.Frame(self)
        forma.grid(row=0, column=0)

        ttk.Label(forma, text="Kviz pitanja", style="Naslov.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 6))
        ttk.Label(forma, text="Unesi nadimak, izaberi kategoriju i težinu, pa kreni.",
                  style="Sporedni.TLabel").grid(row=1, column=0, columnspan=2, pady=(0, 24))

        ttk.Label(forma, text="Nadimak").grid(row=2, column=0, sticky="w", pady=8, padx=(0, 16))
        self.unos = ttk.Entry(forma, textvariable=self.nadimak, width=26)
        self.unos.grid(row=2, column=1, sticky="ew", pady=8)

        ttk.Label(forma, text="Kategorija").grid(row=3, column=0, sticky="w", pady=8, padx=(0, 16))
        self.kombo_kategorija = ttk.Combobox(forma, textvariable=self.kategorija,
                                             state="readonly", width=24)
        self.kombo_kategorija.grid(row=3, column=1, sticky="ew", pady=8)

        ttk.Label(forma, text="Težina").grid(row=4, column=0, sticky="w", pady=8, padx=(0, 16))
        ttk.Combobox(forma, textvariable=self.tezina, values=list(TEZINE),
                     state="readonly", width=24).grid(row=4, column=1, sticky="ew", pady=8)

        ttk.Label(forma, text="Broj pitanja").grid(row=5, column=0, sticky="w", pady=8, padx=(0, 16))
        ttk.Combobox(forma, textvariable=self.broj, values=BROJEVI_PITANJA,
                     state="readonly", width=24).grid(row=5, column=1, sticky="ew", pady=8)

        ttk.Button(forma, text="Započni kviz", style="Akcent.TButton",
                   command=self.pokreni_kviz).grid(
            row=6, column=0, columnspan=2, sticky="ew", pady=(24, 12), ipady=6)

        # Sporedna dugmad u jednom redu (isti razmak, ista širina).
        red = ttk.Frame(forma)
        red.grid(row=7, column=0, columnspan=2, sticky="ew")
        dugmad = [("Rang lista", self.app.prikazi_rang_listu),
                  ("Istorija", self.otvori_istoriju),
                  ("Upravljanje pitanjima", self.otvori_admin),
                  ("Izlaz", self.app.izlaz)]
        for i, (tekst, komanda) in enumerate(dugmad):
            red.grid_columnconfigure(i, weight=1, uniform="dugme")
            ttk.Button(red, text=tekst, command=komanda).grid(
                row=0, column=i, sticky="ew", padx=3)

        self.unos.bind("<Return>", lambda event: self.pokreni_kviz())   # Enter pokreće kviz
        self.ucitaj_kategorije()

    # ------------------------------------------------------------ podaci
    def ucitaj_kategorije(self) -> None:
        """Povlači kategorije iz baze i puni padajuću listu (prva opcija je 'Sve kategorije')."""
        try:
            self.kategorije = database.sve_kategorije()
        except Exception as greska:
            messagebox.showerror("Greška", f"Kategorije nisu učitane.\n\n{greska}")
            self.kategorije = []
        nazivi = [SVE_KATEGORIJE] + [k.naziv for k in self.kategorije]
        self.kombo_kategorija["values"] = nazivi
        if self.kategorija.get() not in nazivi:     # npr. kategorija je u međuvremenu obrisana
            self.kategorija.set(SVE_KATEGORIJE)

    def on_show(self) -> None:
        """Poziva se svaki put kad se ekran prikaže: osvežava kategorije i nadimak."""
        self.ucitaj_kategorije()
        if self.app.igrac and not self.nadimak.get():
            self.nadimak.set(self.app.igrac)
        self.unos.focus()

    # ------------------------------------------------------------ akcije
    def otvori_istoriju(self) -> None:
        """Istorija prikazuje samo igre igrača sa upisanim nadimkom."""
        ispravno, poruka = validiraj_nadimak(self.nadimak.get())
        if not ispravno:
            messagebox.showwarning("Istorija", "Za istoriju prvo upiši nadimak.\n\n" + poruka)
            self.unos.focus()
            return
        self.app.igrac = self.nadimak.get().strip()
        self.app.prikazi_istoriju()
    def otvori_admin(self) -> None:
        """Administratorski deo je zaštićen lozinkom (u kodu se čuva samo heš)."""
        lozinka = simpledialog.askstring("Administrator", "Unesi lozinku:",
                                         show="*", parent=self.app)
        if lozinka is None:                       # klik na Cancel
            return
        if not proveri_lozinku(lozinka):
            messagebox.showerror("Pogrešna lozinka", "Lozinka nije tačna.")
            return
        self.app.prikazi("AdminScreen")

    def pokreni_kviz(self) -> None:
        ispravno, poruka = validiraj_nadimak(self.nadimak.get())
        if not ispravno:
            messagebox.showwarning("Nadimak", poruka)
            self.unos.focus()
            return
        nadimak = self.nadimak.get().strip()

        # Izabrana kategorija -> objekat Category (ili None za 'Sve kategorije').
        izabrana = next((k for k in self.kategorije if k.naziv == self.kategorija.get()), None)
        tezina = TEZINE[self.tezina.get()]
        broj = int(self.broj.get())

        try:
            kviz = quiz_logic.napravi_kviz(nadimak, izabrana, tezina, broj)
        except quiz_logic.NedovoljnoPitanja as e:
            if e.dostupno == 0:
                messagebox.showinfo(
                    "Nema pitanja",
                    "Za izabranu kategoriju i težinu nema nijednog pitanja.\n"
                    "Promeni izbor ili dodaj pitanja u delu za upravljanje.")
            else:
                messagebox.showinfo(
                    "Nema dovoljno pitanja",
                    f"Za izabrane filtere ima samo {e.dostupno} pitanja, a traženo je {e.trazeno}.\n"
                    f"Izaberi manji broj pitanja (najviše {e.dostupno}).")
            return
        except Exception as greska:
            messagebox.showerror("Greška", f"Kviz nije mogao da se napravi.\n\n{greska}")
            return

        self.app.igrac = nadimak
        self.app.pokreni_kviz(kviz)