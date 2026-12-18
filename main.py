"""Ulazna tačka aplikacije: pravi glavni prozor i menja ekrane (frame switching)."""
import tkinter as tk
from tkinter import ttk, messagebox

import database
import quiz_logic
from gui.admin_screen import AdminScreen
from gui.home_screen import HomeScreen
from gui.leaderboard_screen import LeaderboardScreen
from gui.quiz_screen import QuizScreen
from gui.result_screen import ResultScreen
from utils import BOJE, FONT, centriraj_prozor


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kviz pitanja")
        self.minsize(800, 600)                 # najmanja dozvoljena veličina prozora
        centriraj_prozor(self, 900, 650)
        self.configure(bg=BOJE["pozadina"])

        self.igrac = ""                        # nadimak tekućeg igrača (pamti se između ekrana)
        self.kviz_u_toku = False               # koristi se pri zatvaranju prozora
        self.poslednji_kviz = None             # koristi se za 'Igraj ponovo'
        self._podesi_stilove()

        # Zaglavlje koje je isto na svim ekranima.
        zaglavlje = ttk.Frame(self, style="Zaglavlje.TFrame")
        zaglavlje.pack(fill="x")
        ttk.Label(zaglavlje, text="KVIZ PITANJA", style="Zaglavlje.TLabel").pack(
            side="left", padx=20, pady=12)

        # Kontejner u kome se ekrani (okviri) smenjuju. Svi su u istoj ćeliji (0, 0),
        # a tkraise() izvlači željeni ekran na vrh.
        self.kontejner = ttk.Frame(self)
        self.kontejner.pack(fill="both", expand=True)
        self.kontejner.grid_rowconfigure(0, weight=1)
        self.kontejner.grid_columnconfigure(0, weight=1)

        self.ekrani = {}
        for klasa in (HomeScreen, QuizScreen, ResultScreen, LeaderboardScreen, AdminScreen):
            ekran = klasa(self.kontejner, self)
            self.ekrani[klasa.__name__] = ekran
            ekran.grid(row=0, column=0, sticky="nsew")

        self.prikazi("HomeScreen")
        self.protocol("WM_DELETE_WINDOW", self.izlaz)   # klik na X zatvara kroz našu metodu

    # ------------------------------------------------------------ izgled
    def _podesi_stilove(self) -> None:
        """Jedna paleta i jedan font za sve ttk elemente."""
        stil = ttk.Style(self)
        stil.theme_use("clam")                 # tema koja dozvoljava menjanje boja
        stil.configure(".", font=(FONT, 11), background=BOJE["pozadina"],
                       foreground=BOJE["tekst"])
        stil.configure("TLabel", background=BOJE["pozadina"])
        stil.configure("Naslov.TLabel", font=(FONT, 28, "bold"), foreground=BOJE["primarna"])
        stil.configure("Naslov2.TLabel", font=(FONT, 14, "bold"), foreground=BOJE["primarna"])
        stil.configure("Pitanje.TLabel", font=(FONT, 16, "bold"))
        stil.configure("Sporedni.TLabel", foreground=BOJE["tekst_sporedni"])
        stil.configure("Zaglavlje.TFrame", background=BOJE["primarna"])
        stil.configure("Zaglavlje.TLabel", background=BOJE["primarna"],
                       foreground="white", font=(FONT, 14, "bold"))
        stil.configure("TButton", padding=(12, 8))
        stil.configure("Akcent.TButton", background=BOJE["akcent"], foreground="white",
                       font=(FONT, 12, "bold"), borderwidth=0)
        stil.map("Akcent.TButton",
                 background=[("disabled", "#C9D1DB"), ("active", BOJE["akcent_hover"])],
                 foreground=[("disabled", "white")])
        stil.configure("Napredak.Horizontal.TProgressbar", troughcolor="#DDE3EA",
                       background=BOJE["akcent"], bordercolor="#DDE3EA",
                       lightcolor=BOJE["akcent"], darkcolor=BOJE["akcent"], thickness=12)

        # Kartice na ekranu rezultata.
        stil.configure("Kartica.TFrame", background="white")
        stil.configure("KarticaNaslov.TLabel", background="white",
                       foreground=BOJE["tekst_sporedni"], font=(FONT, 10))
        stil.configure("KarticaVrednost.TLabel", background="white",
                       foreground=BOJE["primarna"], font=(FONT, 20, "bold"))

        # Tabele (Treeview).
        stil.configure("Treeview", font=(FONT, 11), rowheight=28,
                       background="white", fieldbackground="white")
        stil.configure("Treeview.Heading", font=(FONT, 11, "bold"), padding=6,
                       background=BOJE["primarna"], foreground="white")
        stil.map("Treeview.Heading", background=[("active", BOJE["primarna"])])
        stil.map("Treeview", background=[("selected", "#FDE8D3")],
                 foreground=[("selected", BOJE["tekst"])])
        self.option_add("*TCombobox*Listbox.font", (FONT, 11))   # font u padajućoj listi

    # ------------------------------------------------------------ navigacija
    def prikazi(self, ime: str) -> None:
        """Prebacuje na ekran sa datim imenom (imenom klase)."""
        ekran = self.ekrani[ime]
        if hasattr(ekran, "on_show"):
            ekran.on_show()                    # ekran može da osveži svoje podatke
        ekran.tkraise()

    def prikazi_rang_listu(self) -> None:
        self.ekrani["LeaderboardScreen"].rezim = "rang"
        self.prikazi("LeaderboardScreen")

    def prikazi_istoriju(self) -> None:
        self.ekrani["LeaderboardScreen"].rezim = "istorija"
        self.prikazi("LeaderboardScreen")

    def pokreni_kviz(self, kviz) -> None:
        """Poziva ga početni ekran kad je kviz napravljen."""
        self.prikazi("QuizScreen")
        self.ekrani["QuizScreen"].pokreni(kviz)

    def prekini_kviz(self) -> None:
        """Igrač je odustao: povratak na početni ekran bez čuvanja rezultata."""
        self.kviz_u_toku = False
        self.prikazi("HomeScreen")

    def zavrsi_kviz(self, kviz) -> None:
        """Kviz je gotov: rezultat se upisuje u bazu i prikazuje se ekran rezultata."""
        rez = kviz.rezultat()
        sacuvano = True
        try:
            database.upisi_rezultat(rez)
        except Exception as greska:
            sacuvano = False
            messagebox.showerror("Greška", f"Rezultat nije sačuvan u bazi.\n\n{greska}")
        self.poslednji_kviz = kviz
        self.ekrani["ResultScreen"].prikazi_rezultat(kviz, rez, sacuvano)
        self.prikazi("ResultScreen")

    def igraj_ponovo(self) -> None:
        """Nova partija sa istim podešavanjima (igrač, kategorija, težina, broj pitanja)."""
        stari = self.poslednji_kviz
        if stari is None:
            self.prikazi("HomeScreen")
            return
        try:
            kategorija = None
            if stari.kategorija != "Sve":
                kategorija = next((k for k in database.sve_kategorije()
                                   if k.naziv == stari.kategorija), None)
                if kategorija is None:
                    messagebox.showinfo("Kategorija", "Ta kategorija više ne postoji. "
                                                       "Izaberi novu na početnom ekranu.")
                    self.prikazi("HomeScreen")
                    return
            tezina = None if stari.tezina == "Sve" else stari.tezina
            novi = quiz_logic.napravi_kviz(stari.igrac, kategorija, tezina, stari.ukupno)
        except quiz_logic.NedovoljnoPitanja as e:
            messagebox.showinfo("Nema dovoljno pitanja",
                                f"Trenutno ima samo {e.dostupno} pitanja za ta podešavanja.")
            self.prikazi("HomeScreen")
            return
        except Exception as greska:
            messagebox.showerror("Greška", f"Kviz nije mogao da se napravi.\n\n{greska}")
            return
        self.pokreni_kviz(novi)

    def uskoro(self, naziv: str) -> None:
        """Privremeno za ekrane koje još nismo napravili."""
        messagebox.showinfo(naziv, "Ovaj ekran dolazi u jednoj od narednih faza.")

    def izlaz(self) -> None:
        """Zatvaranje aplikacije uz potvrdu (poruka je drugačija ako je kviz u toku)."""
        kviz_ekran = self.ekrani["QuizScreen"]
        if self.kviz_u_toku:
            kviz_ekran.pauziraj()              # dok je dijalog otvoren, tajmer miruje
            poruka = ("Kviz je u toku. Ako izađeš, rezultat neće biti sačuvan.\n"
                      "Da li zaista želiš da izađeš?")
        else:
            poruka = "Da li zaista želiš da izađeš?"
        if messagebox.askyesno("Izlaz", poruka):
            kviz_ekran.zaustavi()
            self.destroy()
        elif self.kviz_u_toku:
            kviz_ekran.nastavi()


if __name__ == "__main__":
    try:
        database.init_db()                     # kreira bazu i početna pitanja ako ne postoje
    except Exception as greska:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Greška", f"Baza nije mogla da se pripremi.\n\n{greska}")
        raise SystemExit(1)
    App().mainloop()