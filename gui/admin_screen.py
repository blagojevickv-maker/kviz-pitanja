"""Admin ekran: upravljanje pitanjima i kategorijama (lozinka se traži na početnom ekranu)."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

import database
from gui.home_screen import SVE_KATEGORIJE, TEZINE
from models import Question
from quiz_logic import TEZINA_PRIKAZ
from utils import BOJE, FONT, centriraj_prozor, validiraj_pitanje, validiraj_naziv_kategorije

TEZINE_FORMA = ["Lako", "Srednje", "Teško"]   # u formi nema opcije 'Sve'
SLOVA = "ABCD"


class AdminScreen(ttk.Frame):
    def __init__(self, roditelj, app):
        super().__init__(roditelj)
        self.app = app
        self.kategorije = []            # Category objekti iz baze
        self.pitanja = {}               # id -> Question, za trenutno prikazane redove
        self.izabrano_id = None         # id pitanja koje se menja (None = novo pitanje)

        # Filteri tabele.
        self.pretraga = tk.StringVar()
        self.filter_kat = tk.StringVar(value=SVE_KATEGORIJE)
        self.filter_tez = tk.StringVar(value="Sve")
        # Polja forme.
        self.f_kategorija = tk.StringVar()
        self.f_tezina = tk.StringVar()
        self.f_tacan = tk.IntVar(value=0)                  # 0 = ništa nije označeno
        self.f_odgovori = [tk.StringVar() for _ in range(4)]

        sadrzaj = ttk.Frame(self)
        sadrzaj.pack(fill="both", expand=True, padx=30, pady=16)

        # Dugmad na dnu (pakuju se prva da uvek ostanu vidljiva).
        red = ttk.Frame(sadrzaj)
        red.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(red, text="Nazad",
                   command=lambda: self.app.prikazi("HomeScreen")).pack(side="left")
        ttk.Button(red, text="Kategorije", command=self.otvori_kategorije).pack(side="left", padx=8)
        ttk.Button(red, text="Sačuvaj", style="Akcent.TButton",
                   command=self.sacuvaj).pack(side="right")
        ttk.Button(red, text="Novo pitanje", command=self.novo_pitanje).pack(side="right", padx=8)
        ttk.Button(red, text="Obriši", command=self.obrisi).pack(side="right")

        ttk.Label(sadrzaj, text="Upravljanje pitanjima", style="Naslov2.TLabel").pack(
            anchor="w", pady=(0, 8))

        telo = ttk.Frame(sadrzaj)
        telo.pack(fill="both", expand=True)
        telo.grid_columnconfigure(0, weight=3)
        telo.grid_columnconfigure(1, weight=2, minsize=340)
        telo.grid_rowconfigure(0, weight=1)

        # ---------------------------------------------------------- levo: filteri i tabela
        levo = ttk.Frame(telo)
        levo.grid(row=0, column=0, sticky="nsew", padx=(0, 16))

        ttk.Label(levo, text="Pretraga po tekstu pitanja").pack(anchor="w")
        ttk.Entry(levo, textvariable=self.pretraga).pack(fill="x", pady=(2, 8))

        filteri = ttk.Frame(levo)
        filteri.pack(fill="x")
        filteri.grid_columnconfigure(0, weight=1)
        filteri.grid_columnconfigure(1, weight=1)
        self.kombo_filter_kat = ttk.Combobox(filteri, textvariable=self.filter_kat,
                                             state="readonly", width=14)
        self.kombo_filter_kat.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        kombo_filter_tez = ttk.Combobox(filteri, textvariable=self.filter_tez,
                                        values=list(TEZINE), state="readonly", width=10)
        kombo_filter_tez.grid(row=0, column=1, sticky="ew")

        self.lbl_broj = ttk.Label(levo, style="Sporedni.TLabel")
        self.lbl_broj.pack(side="bottom", anchor="w", pady=(4, 0))

        okvir = ttk.Frame(levo)
        okvir.pack(fill="both", expand=True, pady=(8, 0))
        self.tabela = ttk.Treeview(okvir, columns=("pitanje", "kategorija", "tezina"),
                                   show="headings", selectmode="browse")
        for kolona, naslov, sirina, rastegni in (("pitanje", "Pitanje", 220, True),
                                                 ("kategorija", "Kategorija", 100, False),
                                                 ("tezina", "Težina", 70, False)):
            self.tabela.heading(kolona, text=naslov)
            self.tabela.column(kolona, width=sirina, stretch=rastegni, anchor="w")
        klizac = ttk.Scrollbar(okvir, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=klizac.set)
        self.tabela.pack(side="left", fill="both", expand=True)
        klizac.pack(side="right", fill="y")
        self.tabela.bind("<<TreeviewSelect>>", self._izbor)

        # ---------------------------------------------------------- desno: forma
        desno = ttk.Frame(telo)
        desno.grid(row=0, column=1, sticky="nsew")

        self.lbl_rezim = ttk.Label(desno, style="Naslov2.TLabel")
        self.lbl_rezim.pack(anchor="w")

        ttk.Label(desno, text="Tekst pitanja").pack(anchor="w", pady=(8, 2))
        self.txt_pitanje = self._tekst_polje(desno)
        self.txt_pitanje.pack(fill="x")

        ttk.Label(desno, text="Odgovori (označi tačan)").pack(anchor="w", pady=(8, 2))
        for i in range(4):
            r = ttk.Frame(desno)
            r.pack(fill="x", pady=2)
            ttk.Radiobutton(r, text=SLOVA[i], variable=self.f_tacan, value=i + 1).pack(side="left")
            ttk.Entry(r, textvariable=self.f_odgovori[i]).pack(
                side="left", fill="x", expand=True, padx=(6, 0))

        red2 = ttk.Frame(desno)
        red2.pack(fill="x", pady=(8, 0))
        red2.grid_columnconfigure(0, weight=1, uniform="forma")
        red2.grid_columnconfigure(1, weight=1, uniform="forma")
        ttk.Label(red2, text="Kategorija").grid(row=0, column=0, sticky="w")
        ttk.Label(red2, text="Težina").grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.kombo_forma_kat = ttk.Combobox(red2, textvariable=self.f_kategorija,
                                            state="readonly", width=14)
        self.kombo_forma_kat.grid(row=1, column=0, sticky="ew")
        ttk.Combobox(red2, textvariable=self.f_tezina, values=TEZINE_FORMA,
                     state="readonly", width=10).grid(row=1, column=1, sticky="ew", padx=(8, 0))

        ttk.Label(desno, text="Objašnjenje (nije obavezno)").pack(anchor="w", pady=(8, 2))
        self.txt_objasnjenje = self._tekst_polje(desno)
        self.txt_objasnjenje.pack(fill="x")

        # Pretraga reaguje na svako otkucano slovo; filteri na izbor iz liste.
        self.pretraga.trace_add("write", lambda *args: self.osvezi())
        self.kombo_filter_kat.bind("<<ComboboxSelected>>", lambda e: self.osvezi())
        kombo_filter_tez.bind("<<ComboboxSelected>>", lambda e: self.osvezi())

    def _tekst_polje(self, roditelj) -> tk.Text:
        """Višelinijsko polje; Tab prebacuje na sledeće polje (a ne ubacuje tabulator)."""
        polje = tk.Text(roditelj, height=2, wrap="word", font=(FONT, 11), relief="solid",
                        bd=1, highlightthickness=0, padx=4, pady=3)
        polje.bind("<Tab>", lambda e: (e.widget.tk_focusNext().focus(), "break")[1])
        return polje

    # ------------------------------------------------------------ podaci
    def ucitaj_kategorije(self) -> None:
        try:
            self.kategorije = database.sve_kategorije()
        except Exception as greska:
            messagebox.showerror("Greška", f"Kategorije nisu učitane.\n\n{greska}")
            self.kategorije = []
        nazivi = [k.naziv for k in self.kategorije]
        self.kombo_filter_kat["values"] = [SVE_KATEGORIJE] + nazivi
        self.kombo_forma_kat["values"] = nazivi
        if self.filter_kat.get() not in [SVE_KATEGORIJE] + nazivi:
            self.filter_kat.set(SVE_KATEGORIJE)
        if self.f_kategorija.get() not in nazivi:
            self.f_kategorija.set("")

    def on_show(self) -> None:
        """Poziva se pri svakom otvaranju ekrana: čist početak (filteri i prazna forma)."""
        self.ucitaj_kategorije()
        self.pretraga.set("")
        self.filter_kat.set(SVE_KATEGORIJE)
        self.filter_tez.set("Sve")
        self.novo_pitanje()
        self.osvezi()

    def osvezi(self) -> None:
        """Povlači pitanja iz baze po filterima i iscrtava tabelu."""
        kategorija = next((k for k in self.kategorije if k.naziv == self.filter_kat.get()), None)
        try:
            lista = database.pitanja(kategorija_id=kategorija.id if kategorija else None,
                                     tezina=TEZINE[self.filter_tez.get()],
                                     tekst=self.pretraga.get().strip() or None)
        except Exception as greska:
            messagebox.showerror("Greška", f"Pitanja nisu učitana.\n\n{greska}")
            lista = []
        self.pitanja = {q.id: q for q in lista}
        self.tabela.delete(*self.tabela.get_children())
        for q in lista:
            self.tabela.insert("", "end", iid=str(q.id), values=(
                q.tekst, q.kategorija_naziv, TEZINA_PRIKAZ.get(q.tezina, q.tezina)))
        self.lbl_broj.configure(text=f"Prikazano pitanja: {len(lista)}")

    # ------------------------------------------------------------ forma
    def novo_pitanje(self) -> None:
        """Prazna forma za unos novog pitanja."""
        self.izabrano_id = None
        self.lbl_rezim.configure(text="Novo pitanje")
        self.txt_pitanje.delete("1.0", "end")
        self.txt_objasnjenje.delete("1.0", "end")
        for v in self.f_odgovori:
            v.set("")
        self.f_tacan.set(0)
        self.f_tezina.set("")
        self.f_kategorija.set("")
        self.tabela.selection_remove(self.tabela.selection())
        self.txt_pitanje.focus()

    def _izbor(self, event=None) -> None:
        """Klik na red u tabeli puni formu podacima tog pitanja (izmena)."""
        izabrano = self.tabela.selection()
        if not izabrano:
            return
        q = self.pitanja.get(int(izabrano[0]))
        if q is None:
            return
        self.izabrano_id = q.id
        self.lbl_rezim.configure(text=f"Izmena pitanja #{q.id}")
        self.txt_pitanje.delete("1.0", "end")
        self.txt_pitanje.insert("1.0", q.tekst)
        for i in range(4):
            self.f_odgovori[i].set(q.odgovori[i])
        self.f_tacan.set(q.tacan)
        self.f_kategorija.set(q.kategorija_naziv)
        self.f_tezina.set(TEZINA_PRIKAZ.get(q.tezina, ""))
        self.txt_objasnjenje.delete("1.0", "end")
        self.txt_objasnjenje.insert("1.0", q.objasnjenje)

    def sacuvaj(self) -> None:
        """Validira formu pa dodaje novo pitanje ili menja postojeće."""
        tekst = self.txt_pitanje.get("1.0", "end").strip()
        odgovori = [v.get().strip() for v in self.f_odgovori]
        objasnjenje = self.txt_objasnjenje.get("1.0", "end").strip()
        kategorija = next((k for k in self.kategorije if k.naziv == self.f_kategorija.get()), None)
        tezina = TEZINE.get(self.f_tezina.get())          # 'lako' / 'srednje' / 'tesko' ili None

        ispravno, poruka = validiraj_pitanje(tekst, odgovori, self.f_tacan.get(),
                                             kategorija, tezina)
        if not ispravno:
            messagebox.showwarning("Pitanje nije sačuvano", poruka)
            return

        q = Question(tekst=tekst, odgovor_a=odgovori[0], odgovor_b=odgovori[1],
                     odgovor_c=odgovori[2], odgovor_d=odgovori[3], tacan=self.f_tacan.get(),
                     tezina=tezina, kategorija_id=kategorija.id, objasnjenje=objasnjenje,
                     id=self.izabrano_id)
        try:
            if self.izabrano_id is None:
                self.izabrano_id = database.dodaj_pitanje(q)
            else:
                database.izmeni_pitanje(q)
        except Exception as greska:
            messagebox.showerror("Greška", f"Pitanje nije sačuvano.\n\n{greska}")
            return

        self.osvezi()
        self.lbl_rezim.configure(text=f"Izmena pitanja #{self.izabrano_id}")
        if self.tabela.exists(str(self.izabrano_id)):
            self.tabela.selection_set(str(self.izabrano_id))
            self.tabela.see(str(self.izabrano_id))
        messagebox.showinfo("Sačuvano", "Pitanje je sačuvano.")

    def obrisi(self) -> None:
        if self.izabrano_id is None:
            messagebox.showinfo("Brisanje", "Prvo izaberi pitanje iz tabele.")
            return
        q = self.pitanja.get(self.izabrano_id)
        prikaz = q.tekst if q else f"#{self.izabrano_id}"
        if len(prikaz) > 80:
            prikaz = prikaz[:80] + "..."
        if not messagebox.askyesno("Brisanje pitanja",
                                   f"Da li zaista želiš da obrišeš pitanje?\n\n{prikaz}"):
            return
        try:
            database.obrisi_pitanje(self.izabrano_id)
        except Exception as greska:
            messagebox.showerror("Greška", f"Pitanje nije obrisano.\n\n{greska}")
            return
        self.novo_pitanje()
        self.osvezi()

    # ------------------------------------------------------------ kategorije
    def otvori_kategorije(self) -> None:
        """Prozor za upravljanje kategorijama: dodaj, preimenuj, obriši."""
        dlg = tk.Toplevel(self)
        dlg.title("Kategorije")
        dlg.configure(bg=BOJE["pozadina"])
        dlg.resizable(False, False)
        dlg.transient(self.app)
        centriraj_prozor(dlg, 420, 420)
        dlg.grab_set()                                   # dok je otvoren, glavni prozor ne reaguje

        ttk.Label(dlg, text="Kategorije", style="Naslov2.TLabel").pack(
            anchor="w", padx=20, pady=(16, 8))
        lista = tk.Listbox(dlg, font=(FONT, 12), height=9, activestyle="none",
                           exportselection=False, selectbackground="#FDE8D3",
                           selectforeground=BOJE["tekst"], relief="solid", bd=1,
                           highlightthickness=0)
        lista.pack(fill="both", expand=True, padx=20)

        postojece = []                                   # Category objekti u istom redosledu kao lista

        def osvezi_listu() -> None:
            postojece.clear()
            lista.delete(0, "end")
            try:
                postojece.extend(database.sve_kategorije())
                for k in postojece:
                    broj = len(database.pitanja(kategorija_id=k.id))
                    lista.insert("end", f"{k.naziv}   (pitanja: {broj})")
            except Exception as greska:
                messagebox.showerror("Greška", f"Kategorije nisu učitane.\n\n{greska}", parent=dlg)

        def izabrana():
            izbor = lista.curselection()
            if not izbor:
                messagebox.showinfo("Kategorije", "Prvo izaberi kategoriju iz liste.", parent=dlg)
                return None
            return postojece[izbor[0]]

        def dodaj() -> None:
            naziv = simpledialog.askstring("Nova kategorija", "Naziv nove kategorije:", parent=dlg)
            if naziv is None:
                return
            ispravno, poruka = validiraj_naziv_kategorije(naziv, [k.naziv for k in postojece])
            if not ispravno:
                messagebox.showwarning("Kategorija", poruka, parent=dlg)
                return
            try:
                database.dodaj_kategoriju(naziv.strip())
            except sqlite3.IntegrityError:
                messagebox.showwarning("Kategorija", "Kategorija sa tim nazivom već postoji.",
                                       parent=dlg)
            except Exception as greska:
                messagebox.showerror("Greška", f"Kategorija nije dodata.\n\n{greska}", parent=dlg)
            osvezi_listu()

        def preimenuj() -> None:
            k = izabrana()
            if k is None:
                return
            naziv = simpledialog.askstring("Preimenuj kategoriju", "Novi naziv:",
                                           initialvalue=k.naziv, parent=dlg)
            if naziv is None:
                return
            drugi = [p.naziv for p in postojece if p.id != k.id]
            ispravno, poruka = validiraj_naziv_kategorije(naziv, drugi)
            if not ispravno:
                messagebox.showwarning("Kategorija", poruka, parent=dlg)
                return
            try:
                database.preimenuj_kategoriju(k.id, naziv.strip())
            except Exception as greska:
                messagebox.showerror("Greška", f"Kategorija nije preimenovana.\n\n{greska}",
                                     parent=dlg)
            osvezi_listu()

        def obrisi_kat() -> None:
            k = izabrana()
            if k is None:
                return
            if not messagebox.askyesno("Brisanje kategorije",
                                       f"Da li zaista želiš da obrišeš kategoriju „{k.naziv}“?",
                                       parent=dlg):
                return
            try:
                database.obrisi_kategoriju(k.id)
            except ValueError as poruka:                 # kategorija ima pitanja: brisanje blokirano
                messagebox.showwarning("Brisanje nije moguće", str(poruka), parent=dlg)
            except Exception as greska:
                messagebox.showerror("Greška", f"Kategorija nije obrisana.\n\n{greska}", parent=dlg)
            osvezi_listu()

        def zatvori() -> None:
            dlg.destroy()
            self.ucitaj_kategorije()                     # forma i filteri odmah vide izmene
            self.osvezi()

        red = ttk.Frame(dlg)
        red.pack(fill="x", padx=20, pady=16)
        ttk.Button(red, text="Dodaj", command=dodaj).pack(side="left")
        ttk.Button(red, text="Preimenuj", command=preimenuj).pack(side="left", padx=8)
        ttk.Button(red, text="Obriši", command=obrisi_kat).pack(side="left")
        ttk.Button(red, text="Zatvori", style="Akcent.TButton", command=zatvori).pack(side="right")

        dlg.protocol("WM_DELETE_WINDOW", zatvori)
        osvezi_listu()