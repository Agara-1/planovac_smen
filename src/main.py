"""Okno aplikace. Hlavni proces jen kresli okno a reaguje na tlacitka, pocitaji jine procesy."""
import ctypes                 # volani funkci Windows, jen kvuli ostremu pismu
import glob                   # hledani souboru podle vzoru
import multiprocessing as mp
import os
import tkinter as tk          # okna, soucast Pythonu
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

import vzhled
from formulare import NAZVY, Formular
from kalendar import nejblizsi_datum, uloz_kalendare
from uloha import DNY, Uloha
from vypocet import Vypocet

# Slozka projektu: main.py je v src, proto o dve urovne vys. Program pak funguje odkudkoli.
KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VYSTUPY = os.path.join(KOREN, "vystupy")
CONFIG = os.path.join(KOREN, "config")


class Okno(tk.Tk):
    """Nase okno umi vse, co bezne okno tkinteru (tk.Tk), a neco navic."""

    def __init__(self):
        super().__init__()  # nejdriv se vytvori bezne okno
        self.title("Plánovač směn")
        # 88 % obrazovky, aby se okno veslo na kazdy monitor
        self.geometry(f"{int(self.winfo_screenwidth() * 0.88)}x{int(self.winfo_screenheight() * 0.85)}+40+20")
        vzhled.nastav(self)
        self.zadani = []          # radky zadani, tabulka vlevo je jen ukazuje
        self.vypocet = None       # aktualni nebo posledni vypocet
        self.zobrazeno = None     # vypocet, jehoz vysledky uz se po skonceni nacetly
        self.rozpisy = []         # nejlepsi rozpisy a poradi toho, ktery je videt
        self.index = 0
        self.tlacitka = {}        # napis -> tlacitko

        self._postav_hlavicku()
        telo = ttk.Frame(self, style="Pozadi.TFrame", padding=8)
        telo.pack(fill="both", expand=True)
        # mrizka: vlevo zadani pres oba radky, vpravo nahore vypocet a dole rozpisy
        telo.columnconfigure((0, 1), weight=1, uniform="sloupce")  # uniform = oba sloupce stejne siroke
        telo.rowconfigure(1, weight=1)
        self._postav_zadani(telo).grid(row=0, column=0, rowspan=2, sticky="nsew", padx=8, pady=8)
        self._postav_vypocet(telo).grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        self._postav_rozpisy(telo).grid(row=1, column=1, sticky="nsew", padx=8, pady=8)

        self.protocol("WM_DELETE_WINDOW", self.konec)  # krizek dela totez co tlacitko Konec
        self._zkontroluj_minuly_beh()
        self.nove()
        self.obnov()  # spusti pravidelne prekreslovani



    # vzhled: kazda metoda postavi jednu cast okna, pack() prvek umisti

    def _postav_hlavicku(self):
        """Zeleny pruh s nazvem aplikace a tlacitky pro soubory a pomoc."""
        hlavicka = ttk.Frame(self, style="Hlavicka.TFrame", padding=(18, 12))
        hlavicka.pack(fill="x")
        ttk.Label(hlavicka, text="Plánovač směn", style="Nadpis.TLabel").pack(side="left")
        # side="right" sklada odprava, proto je Konec prvni
        for text, akce in [("Konec", self.konec), ("Pomoc", self.pomoc), ("Uložit", self.uloz),
                           ("Načíst", self.nacti), ("Nové", self.nove)]:
            ttk.Button(hlavicka, text=text, command=akce, style="Hlavni.TButton").pack(side="right", padx=4)

    def _karta(self, rodic, nadpis, tlacitka):
        """Bila karta s nadpisem a radou tlacitek. Vrati kartu a ram s tlacitky."""
        karta = ttk.Frame(rodic, padding=16)
        ttk.Label(karta, text=nadpis, style="Karta.TLabel").pack(anchor="w")
        rada = ttk.Frame(karta)
        rada.pack(fill="x", pady=8)
        for text, akce in tlacitka:
            self.tlacitka[text] = ttk.Button(rada, text=text, command=akce)
            self.tlacitka[text].pack(side="left", padx=(0, 6))
        return karta, rada

    def _tabulka(self, karta, radku, sloupce):
        """Vytvori tabulku s posuvnikem. sloupce = dvojice (nazev, sirka)."""
        ram = ttk.Frame(karta)
        ram.pack(fill="both", expand=True)
        tabulka = ttk.Treeview(ram, columns=[nazev for nazev, _ in sloupce], show="headings", height=radku)
        for nazev, sirka in sloupce:
            tabulka.heading(nazev, text=nazev, anchor="w")
            tabulka.column(nazev, width=sirka)
        # posuvnik hybe tabulkou a tabulka hybe posuvnikem
        posuvnik = ttk.Scrollbar(ram, command=tabulka.yview)
        tabulka.configure(yscrollcommand=posuvnik.set)
        posuvnik.pack(side="right", fill="y")
        tabulka.pack(side="left", fill="both", expand=True)
        return tabulka

    def _postav_zadani(self, rodic):
        """Leva karta: tabulka zadani a nabidka, ktera otevre formular."""
        karta, rada = self._karta(rodic, "1. Zadání", [("Upravit", self.uprav), ("Smazat", self.smaz)])
        nabidka = ttk.Menubutton(rada, text="+ Přidat", style="Hlavni.TMenubutton")
        nabidka.pack(side="left")
        menu = tk.Menu(nabidka, tearoff=False, font=(vzhled.PISMO, 11))
        nabidka.configure(menu=menu)
        for typ, (nazev, _) in NAZVY.items():
            # typ=typ si zapamatuje hodnotu z tohoto pruchodu, jinak by vsechny polozky otevrely posledni typ
            menu.add_command(label=nazev, command=lambda typ=typ: Formular(self, typ))
        self.kontrola = ttk.Label(karta, style="Popis.TLabel", wraplength=480)  # co v zadani jeste chybi
        self.kontrola.pack(side="bottom", anchor="w", pady=(8, 0))
        self.tabulka_zadani = self._tabulka(karta, 10, [("č.", 30), ("co", 150), ("podrobnosti", 300)])
        self.tabulka_zadani.bind("<Double-1>", lambda udalost: self.uprav())  # dvojklik
        return karta

    def _postav_vypocet(self, rodic):
        """Prava horni karta: ovladani vypoctu, stav a tabulka pracovniku."""
        karta, _ = self._karta(rodic, "2. Výpočet", [
            ("Start", self.start), ("Pauza", lambda: self.pauza(True)), ("Resume", lambda: self.pauza(False)),
            ("Restart", self.restart)])
        self.stav = ttk.Label(karta, text="Připraveno. Načti nebo naklikej zadání a stiskni Start.\n")
        self.stav.pack(anchor="w")
        self.prubeh = ttk.Progressbar(karta)  # kolik ukolu uz je hotovo
        self.prubeh.pack(fill="x", pady=6)
        self.pracovnici = self._tabulka(karta, 4, [(nazev, 80) for nazev in (
            "pracovník", "PID", "úkol", "hotovo", "kroky", "řešení")])
        return karta

    def _postav_rozpisy(self, rodic):
        """Prava dolni karta: listovani mezi rozpisy a tabulka jednoho rozpisu."""
        karta, _ = self._karta(rodic, "3. Rozpisy", [
            ("Ukázat výsledky", self.nacti_vysledky), ("<", lambda: self.listuj(-1)), (">", lambda: self.listuj(1)),
            ("Do kalendáře", self.do_kalendare)])
        self.popis = ttk.Label(karta, style="Popis.TLabel", wraplength=560)
        self.popis.pack(side="bottom", anchor="w", pady=(8, 0))
        self.rozpis = self._tabulka(karta, 7, [("den", 60), ("denní služba", 220), ("noční služba", 220)])
        return karta

    @staticmethod
    def _napln(tabulka, radky):
        """Smaze stare radky tabulky a vlozi nove."""
        tabulka.delete(*tabulka.get_children())
        for radek in radky:
            tabulka.insert("", "end", values=radek)

    def report_callback_exception(self, typ, chyba, stopa):
        """Tkinter sem posle kazdou chybu z tlacitek: ukaze se uzivateli a aplikace bezi dal."""
        messagebox.showerror("Chyba", str(chyba))

    def pomoc(self):
        """Tlacitko Pomoc: ukaze navod ze souboru."""
        okno = tk.Toplevel(self)
        okno.title("Pomoc")
        text = tk.Text(okno, font=(vzhled.PISMO, 11), wrap="word", width=100, height=34, padx=16, pady=12)
        text.pack(fill="both", expand=True)
        with open(os.path.join(KOREN, "doc", "napoveda.txt"), encoding="utf-8") as soubor:
            text.insert("end", soubor.read())



    # zadani

    def nastav_zadani(self, radky):
        """Nahradi cele zadani, prekresli tabulku a rekne, co je v zadani spatne. Prazdne radky vynecha."""
        self.zadani = [radek.strip() for radek in radky if radek.strip()]
        polozky = []
        for cislo, radek in enumerate(self.zadani, 1):  # stejna cisla pouzivaji chybove hlasky
            typ, _, zbytek = radek.partition(" ")  # prvni slovo je typ
            # neznamy typ (poznamka nebo preklep) se ukaze tak, jak je
            polozky.append((cislo, NAZVY[typ][0], zbytek) if typ in NAZVY else (cislo, "", radek))
        self._napln(self.tabulka_zadani, polozky)
        try:
            Uloha(self.zadani)  # jen zkouska, jestli zadani dava smysl
            self.kontrola.config(text="Zadání je v pořádku. Změny platí od dalšího Start nebo Restart.")
        except ValueError as chyba:
            self.kontrola.config(text=f"Ještě nejde spustit: {chyba}")

    def uloz_radek(self, radek, index):
        """Zavola ji formular. index None = pridat na konec, jinak nahradit radek na tomto miste."""
        if index is None:
            self.nastav_zadani(self.zadani + [radek])
        else:
            self.nastav_zadani(self.zadani[:index] + [radek] + self.zadani[index + 1:])

    def jmena_lekaru(self):
        """Jmena pro nabidku ve formulari. Treba 'lekar jmeno=Adam,Eva kval=x' -> Adam a Eva."""
        jmena = []
        for radek in self.zadani:
            if radek.startswith("lekar jmeno="):
                jmena += radek.split()[1][len("jmeno="):].split(",")
        return jmena

    def _vybrane(self):
        """Poradi radku oznacenych v tabulce."""
        vybrane = [self.tabulka_zadani.index(polozka) for polozka in self.tabulka_zadani.selection()]
        if not vybrane:
            raise ValueError("Nejdřív klikni na řádek v tabulce.")
        return vybrane

    def uprav(self):
        """Otevre formular vyplneny hodnotami z vybraneho radku."""
        index = self._vybrane()[0]
        typ = self.zadani[index].split()[0]
        if typ in NAZVY:  # poznamka formular nema
            Formular(self, typ, index)

    def smaz(self):
        """Smaze vsechny vybrane radky."""
        vybrane = self._vybrane()
        self.nastav_zadani([radek for i, radek in enumerate(self.zadani) if i not in vybrane])

    def nove(self):
        """Tlacitko Nove: zaklad, do ktereho staci pridat lekare."""
        if not self.zadani or messagebox.askyesno("Nové zadání", "Smazat současné zadání?"):
            # cpu_count = pocet jader, vic procesu uz by pocitani nezrychlilo
            self.nastav_zadani([f"nastaveni dny=7 od=po procesy={os.cpu_count()} rezim=LIMIT limit=10",
                                "obsazeni pocet=1", "pocet kdo=* max=1 za=den"])

    def nacti(self):
        """Tlacitko Nacist: nahradi zadani obsahem souboru, ktery uzivatel vybere."""
        cesta = filedialog.askopenfilename(initialdir=CONFIG, filetypes=[("Konfigurace", "*.txt")])
        if cesta:  # prazdna cesta = uzivatel dal Storno
            with open(cesta, encoding="utf-8-sig") as soubor:
                self.nastav_zadani(soubor.read().splitlines())

    def uloz(self):
        """Tlacitko Ulozit: zapise zadani do souboru."""
        cesta = filedialog.asksaveasfilename(initialdir=CONFIG, defaultextension=".txt")
        if cesta:
            with open(cesta, "w", encoding="utf-8") as soubor:
                soubor.write("\n".join(self.zadani) + "\n")



    # rizeni vypoctu

    def start(self):
        """Tlacitko Start: ze zadani udela ulohu a spusti procesy."""
        if self.vypocet and self.vypocet.pocita():
            raise ValueError("Výpočet už běží, použij Restart.")
        radky = list(self.zadani)  # kopie, zadani se muze behem vypoctu menit
        uloha = Uloha(radky)  # chybna konfigurace vyvola ValueError s cislem radku
        # upozorneni na neeticky rozpis, vypocet to ale nezakaze
        if not any("za=den" in radek.split("#")[0] for radek in radky):
            messagebox.showwarning("Pozor", "Chybí pravidlo 'pocet kdo=* max=1 za=den'.\n"
                                            "Lékař může dostat 24 hodin v kuse.")
        self.vypocet = Vypocet(uloha, radky, VYSTUPY)
        self.vypocet.start()
        self.rozpisy = []  # stare vysledky uz neplati
        self.ukaz()

    def restart(self):
        """Tlacitko Restart: ukonci vypocet a zacne znovu s aktualnim zadanim."""
        Uloha(self.zadani)  # s chybnou konfiguraci se bezici vypocet nezahodi
        if self.vypocet:
            self.vypocet.ukonci("restart uživatelem")
        self.start()

    def pauza(self, pozastavit):
        """Tlacitka Pauza (True) a Resume (False)."""
        if not self.vypocet or not self.vypocet.pocita():
            raise ValueError("Žádný výpočet neběží.")
        self.vypocet.pauza(pozastavit)

    def konec(self):
        """Tlacitko Konec i krizek: nejdriv ukoncit procesy, potom zavrit okno."""
        if self.vypocet:
            self.vypocet.ukonci("ukončeno uživatelem")
        self.destroy()

    def obnov(self):
        """Kazdych 200 ms prekresli stav. Neceka ve smycce, jen se znovu naplanuje, takze okno reaguje."""
        bezi = bool(self.vypocet and self.vypocet.pocita())
        pauza = bezi and not self.vypocet.sdilene["bezi"].is_set()
        # povoli jen tlacitka, ktera ted davaji smysl
        for text, povoleno in [("Start", not bezi), ("Pauza", bezi and not pauza), ("Resume", pauza),
                               ("Restart", self.vypocet)]:
            self.tlacitka[text].config(state="normal" if povoleno else "disabled")
        if self.vypocet:
            souhrn, pracovnici = self.vypocet.stav()
            self.stav.config(text=souhrn)
            self.prubeh.config(maximum=max(1, len(self.vypocet.ukoly)), value=sum(self.vypocet.sdilene["hotovo"]))
            self._napln(self.pracovnici, pracovnici)
            # vypocet prave skoncil: jednou nacti vysledky
            if not bezi and self.zobrazeno is not self.vypocet:
                self.zobrazeno = self.vypocet
                self.nacti_vysledky()
        self.after(200, self.obnov)



    # vysledky

    def nacti_vysledky(self):
        """Nacte ze souboru 100 nejlepsich rozpisu a ukaze prvni."""
        if not self.vypocet:
            raise ValueError("Ještě neběžel žádný výpočet.")
        self.rozpisy, self.index = self.vypocet.nejlepsi(100), 0
        self.ukaz()

    def listuj(self, posun):
        """Sipky: posun je 1 (dalsi) nebo -1 (predchozi)."""
        if self.rozpisy:
            self.index = (self.index + posun) % len(self.rozpisy)  # za poslednim je zase prvni
            self.ukaz()

    def ukaz(self):
        """Zobrazi jeden rozpis do tabulky."""
        if not self.rozpisy:
            self.popis.config(text="Žádný rozpis.")
            self._napln(self.rozpis, [])
            return
        skore, smeny = self.rozpisy[self.index]
        nazvy = self.vypocet.uloha.nazvy_smen()
        # smeny jdou po dvojicich den, noc; z nazvu "po 1 den" se odrizne " den"
        self._napln(self.rozpis, [(nazvy[i][:-4], smeny[i], smeny[i + 1]) for i in range(0, len(smeny), 2)])
        # vsechna jmena do jednoho seznamu, count pak spocita sluzby kazdeho lekare
        jmena = ", ".join(smeny).split(", ")
        pocty = ", ".join(f"{lekar} {jmena.count(lekar)}" for lekar in self.vypocet.uloha.lekari)
        self.popis.config(text=f"Rozpis {self.index + 1} z {len(self.rozpisy)} nejlepších, skóre {skore}\n"
                               f"Počty služeb: {pocty}")

    def do_kalendare(self):
        """Tlacitko Do kalendare: zobrazeny rozpis ulozi jako soubory pro kalendar, kazdemu lekari zvlast."""
        if not self.rozpisy:
            raise ValueError("Není co uložit, nejdřív najdi rozpis.")
        smeny = self.rozpisy[self.index][1]  # hned na zacatku, nez se uzivatel rozhodne, muze dobehnout vypocet
        uloha, slozka = self.vypocet.uloha, self.vypocet.slozka
        od = uloha.nastaveni["od"]

        # rozpis zna jen den v tydnu, datum musi rict uzivatel
        navrh = nejblizsi_datum(od)
        text = simpledialog.askstring("Do kalendáře", f"Datum prvního dne rozpisu (den v týdnu: {od})", parent=self,
                                      initialvalue=f"{navrh.day}.{navrh.month}.{navrh.year}")
        if not text:  # uzivatel dal Cancel
            return
        try:
            prvni_den = datetime.strptime(text.replace(" ", ""), "%d.%m.%Y")
        except ValueError:
            raise ValueError("Datum napiš jako 4.1.2027.")
        if DNY[prvni_den.weekday()] != od:
            raise ValueError(f"{text} není {od}, ale {DNY[prvni_den.weekday()]}.")

        cil = uloz_kalendare(slozka, uloha.lekari, smeny, prvni_den)
        messagebox.showinfo("Hotovo", f"Každý lékař má svůj soubor ve složce:\n{cil}")
        if os.name == "nt":  # nt = Windows
            os.startfile(cil)  # otevre slozku v Pruzkumniku

    def _zkontroluj_minuly_beh(self):
        """Kdyz v poslednim zaznamu chybi KONEC, program nebo pocitac minule spadl."""
        zaznamy = sorted(glob.glob(os.path.join(VYSTUPY, "*", "prubeh.log")))
        if zaznamy:
            # nazev slozky zacina datem, takze posledni v abecede je nejnovejsi
            with open(zaznamy[-1], encoding="utf-8") as soubor:
                if "] KONEC:" not in soubor.read():
                    self.stav.config(text=f"POZOR: poslední výpočet neskončil řádně (nebo běží v jiném okně), viz\n{zaznamy[-1]}")


if __name__ == "__main__":  # na Windows nove procesy znovu nactou tento soubor, bez podminky by oteviraly dalsi okna
    if os.name == "nt":  # nt = Windows: bez tohoto je pismo na zvetsene obrazovce rozmazane
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    Okno().mainloop()  # mainloop ceka na kliknuti, dokud se okno nezavre
