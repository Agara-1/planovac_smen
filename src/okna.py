"""Mensi pomocna okna: Pomoc, zadani jako text a zaznamy minulych behu."""
import glob
import os
import tkinter as tk
from tkinter import ttk

from formulare import FORMULARE
from uloha import KLICE
from vzhled import KARTA, PISMO, PRUH, SEDA, TEXT, TMAVE_ZELENA

NAVOD = """# Jak začít
1. Tlačítkem Nové začneš nové zadání, tlačítkem Načíst otevřeš hotový příklad.
2. Klikni na + Lékař a vyber jména. Můžeš přidat i vlastní.
3. Tlačítky + Obsazení a + Pravidlo naklikej zbytek.
4. Stiskni Start. Rozpisy se ukážou vpravo dole, šipkami mezi nimi listuješ.

# Tlačítka
Nastavení: počet dnů, režim hledání a počet procesů.
Upravit (nebo dvojklik na řádek): otevře vyplněný formulář.
Smazat: odstraní vybrané řádky. Víc řádků vybereš s klávesou Ctrl.
Jako text: celé zadání jako text, hodí se pro kopírování a vkládání.
Uložit, Načíst: zadání jako soubor ve složce config.
Start: zahájí hledání.
Pauza, Resume: pozastaví výpočet a zase ho obnoví.
Restart: ukončí výpočet a začne znovu podle aktuálního zadání.
Ukázat výsledky: i během výpočtu ukáže nejlepší dosud uložené rozpisy.
Do kalendáře: z ukázaného rozpisu udělá každému lékaři soubor .ics s jeho službami.
Záznamy: co dělaly jednotlivé procesy v tomto i minulých bězích.
Konec: ukončí výpočet i aplikaci.

# Kalendář ve formuláři
Klikni na číslo dne. Název nahoře označí třeba všechna pondělí, tlačítko vlevo celý týden.
Výjimku uděláš tak, že označíš všechna pondělí a na jedno klikneš znovu.

# Jak se řádky zapisují ručně
Jeden řádek je jeden údaj: typ klíč=hodnota klíč=hodnota
Mezera odděluje klíče, čárka odděluje víc hodnot: kdo=Adam,Eva
Hvězdička znamená všichni: kdo=*
Za znakem # je poznámka, program ji přeskočí.
Dny: po ut st ct pa so ne, vsedni, vikend, číslo dne v období (22) nebo rozsah (8-14).
Směny: den, noc. Když směnu nebo dny vynecháš, platí všechny.
"""


class TextoveOkno(tk.Toplevel):
    """Spolecny zaklad: okno s velkym textem a posuvnikem. Ostatni okna z neho dedi."""

    def __init__(self, okno, nazev, pismo):
        super().__init__(okno, background=KARTA, padx=14, pady=14)
        self.title(nazev)
        self.geometry(f"860x620+{okno.winfo_rootx() + 80}+{okno.winfo_rooty() + 30}")
        self.transient(okno)
        self.bind("<Escape>", lambda udalost: self.destroy())
        self.dole = ttk.Frame(self)  # misto na tlacitka
        self.dole.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(self.dole, text="Zavřít", command=self.destroy).pack(side="right")
        self.text = tk.Text(self, wrap="word", font=pismo, foreground=TEXT, background=PRUH, borderwidth=0,
                            highlightthickness=0, padx=16, pady=12, spacing1=3, undo=True)
        posuvnik = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=posuvnik.set)
        posuvnik.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)


class Pomoc(TextoveOkno):
    """Navod. Popis pravidel se bere ze slovniku FORMULARE, takze vzdy odpovida formularum."""

    def __init__(self, okno):
        super().__init__(okno, "Pomoc", (PISMO, 11))
        # tag je pojmenovany styl, ktery se priradi casti textu
        self.text.tag_configure("nadpis", font=(PISMO, 15, "bold"), foreground=TMAVE_ZELENA, spacing1=14)
        self.text.tag_configure("nazev", font=(PISMO, 11, "bold"), spacing1=12)
        self.text.tag_configure("kod", font=("Consolas", 11), foreground=SEDA)
        for radek in NAVOD.splitlines():
            if radek.startswith("# "):
                self.text.insert("end", radek[2:] + "\n", "nadpis")
            else:
                self.text.insert("end", radek + "\n")
        self.text.insert("end", "Přehled řádků a pravidel\n", "nadpis")
        for typ, (nazev, popis, priklad, _) in FORMULARE.items():
            self.text.insert("end", f"{nazev} ({typ})\n", "nazev")
            self.text.insert("end", popis + "\n")
            self.text.insert("end", f"klíče: {KLICE[typ]}\npříklad: {priklad}\n", "kod")
        self.text.configure(state="disabled")  # navod jde jen cist


class JakoText(TextoveOkno):
    """Cele zadani jako text, ktery jde upravit, zkopirovat nebo vlozit."""

    def __init__(self, okno):
        super().__init__(okno, "Zadání jako text", ("Consolas", 12))
        self.okno = okno
        self.text.insert("1.0", "\n".join(okno.zadani))
        ttk.Button(self.dole, text="Použít", style="Hlavni.TButton", command=self.pouzij).pack(side="right", padx=8)

    def pouzij(self):
        """Prevezme text zpet do tabulky. "1.0" znamena prvni radek, nulty znak."""
        self.okno.nastav_zadani(self.text.get("1.0", "end").splitlines())
        self.destroy()


class Zaznamy(TextoveOkno):
    """Zaznamy o praci procesu. Zustavaji na disku, takze jdou cist i po padu programu."""

    def __init__(self, okno, vystupy):
        super().__init__(okno, "Záznamy o běhu procesů", ("Consolas", 10))
        # nazev slozky zacina datem, obracene razeni da nejnovejsi nahoru
        self.soubory = sorted(glob.glob(os.path.join(vystupy, "*", "prubeh.log")), reverse=True)
        self.poradi = 0
        ttk.Button(self.dole, text="Novější", command=lambda: self.ukaz(-1)).pack(side="left")
        ttk.Button(self.dole, text="Starší", command=lambda: self.ukaz(1)).pack(side="left", padx=8)
        self.ukaz(0)

    def ukaz(self, posun):
        """Zobrazi zaznam o posun starsi (1) nebo novejsi (-1)."""
        # min a max hlidaji, aby se neslo za konec seznamu
        self.poradi = max(0, min(self.poradi + posun, len(self.soubory) - 1))
        self.text.delete("1.0", "end")
        if not self.soubory:
            self.text.insert("end", "Zatím žádný výpočet neproběhl.")
            return
        cesta = self.soubory[self.poradi]
        self.text.insert("end", f"Běh {self.poradi + 1} z {len(self.soubory)}: {cesta}\n\n")
        with open(cesta, encoding="utf-8") as soubor:
            self.text.insert("end", soubor.read())
