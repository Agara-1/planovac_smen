"""Formular, ve kterem se naklika jeden radek zadani. Vsechny typy radku pouzivaji stejne okno."""
import tkinter as tk
from tkinter import ttk

from uloha import DNY, KLICE, SMENY, rozeber
from vzhled import KARTA

# typ radku -> (nazev, vysvetleni)
NAZVY = {
    "nastaveni": ("Nastavení", "VSE najde všechna řešení, LIMIT zadaný počet, TIMEOUT hledá jen určený čas."),
    "lekar": ("Lékař", "Vyber jména nebo napiš vlastní. Atestace dostanou všichni vybraní."),
    "obsazeni": ("Obsazení", "Kolik lékařů je na směně. Pozdější řádek přepíše dřívější."),
    "nesmi": ("Nemůže sloužit", "Kdy lékař nepracuje. Když může jen v noci, vyber den."),
    "kvalifikace": ("Kvalifikace na směně", "Na směně musí být aspoň tolik lékařů s danou atestací."),
    "spolu_ne": ("Nesmí sloužit spolu", "Z vybraných lékařů smí být na jedné směně nejvýš jeden."),
    "jen_s": ("Slouží jen s někým", "Lékař smí na směnu, jen když je tam i někdo z vybraných."),
    "pocet": ("Počet služeb", "Nejméně a nejvíc služeb za den, týden nebo celé období."),
    "po_sobe": ("Nejvíc dnů za sebou", "Kolik dnů po sobě smí lékař sloužit. Se směnou noc platí jen pro noční."),
    "po_smene": ("Odpočinek po směně", "Po dané směně nesmí lékař druhý den nastoupit na vybranou směnu."),
    "preferuje": ("Přání lékaře", "Nezávazné přání. Nic nezakazuje, jen zlepší skóre rozpisu."),
}

# klic -> (popisek, slova, ktera jdou naklikat); do policka jde vzdy napsat i neco jineho
POLICKA = {
    "jmeno": ("Jméno", "Adam Barbora Cyril David Eva Filip Gabriela Hana Ivan Jana".split()),
    "kval": ("Atestace", ["chirurgie", "intenzivni", "anesteziologie", "interna"]),
    "kdo": ("Kdo (* = všichni)", None),  # None = nabidnou se zadani lekari
    "s": ("S kým", None),
    "smena": ("Směna (nic = obě)", SMENY),
    "nesmi": ("Druhý den nesmí", SMENY),
    "dny": ("Dny (nic = všechny, jde i 8-14)", DNY + ["vsedni", "vikend"]),
    "krome": ("Kromě dnů", DNY + ["vsedni", "vikend"]),
    "pocet": ("Lékařů na směně", "1234"),
    "min": ("Nejméně", "123"),
    "max": ("Nejvíc", "12358"),
    "za": ("Za jakou dobu", ["den", "tyden", "obdobi"]),
    "od": ("První den období", DNY),
    "procesy": ("Počet procesů", "1248"),
    "rezim": ("Režim hledání", ["VSE", "LIMIT", "TIMEOUT"]),
    "limit": ("Počet řešení (LIMIT)", ["1", "10", "100"]),
    "timeout": ("Sekundy (TIMEOUT)", ["10", "60", "300"]),
    "ulozit": ("Uložit řešení z 1 procesu", ["100", "1000"]),
}
POCET_DNU = ("Počet dnů", ["1", "2", "7", "14", "28"])  # v nastaveni znamena klic dny neco jineho

# do techto policek jde vybrat vic slov, v ostatnich nove slovo nahradi stare
VIC = ["jmeno", "kval", "kdo", "s", "smena", "nesmi", "dny", "krome"]



class Formular(tk.Toplevel):
    """Male okno, ktere z policek slozi radek zadani. index = upravovany radek, None = novy."""

    def __init__(self, okno, typ, index=None):
        super().__init__(okno, background=KARTA, padx=20, pady=16)
        self.okno, self.typ, self.index = okno, typ, index
        self.hodnoty = {}  # klic -> promenna spojena s polickem
        self.title(NAZVY[typ][0])
        self.geometry(f"+{okno.winfo_rootx() + 20}+{okno.winfo_rooty() + 40}")  # poloha uvnitr hlavniho okna
        self.transient(okno)  # formular zustane nad hlavnim oknem
        self.bind("<Return>", lambda udalost: self.hotovo())  # klavesa Enter = tlacitko Hotovo
        ttk.Label(self, text=NAZVY[typ][1], style="Popis.TLabel").pack(anchor="w", pady=(0, 10))

        # pri uprave se policka predvyplni hodnotami z radku
        stare = {} if index is None else rozeber(okno.zadani[index].split("#")[0])[1]
        for klic in KLICE[typ].split():
            self.hodnoty[klic] = tk.StringVar(self, stare.get(klic, ""))
            self._policko(klic)
        ttk.Button(self, text="Hotovo", style="Hlavni.TButton", command=self.hotovo).pack(anchor="e", pady=(10, 0))

    def _policko(self, klic):
        """Jeden radek formulare: popisek, textove policko a tlacitka se slovy."""
        popisek, slova = POCET_DNU if (self.typ, klic) == ("nastaveni", "dny") else POLICKA[klic]
        ram = ttk.Frame(self)
        ram.pack(fill="x", pady=4)
        ttk.Label(ram, text=popisek, width=26).pack(side="left")
        ttk.Entry(ram, textvariable=self.hodnoty[klic], width=20).pack(side="left", padx=8)
        for slovo in slova or ["*"] + self.okno.jmena_lekaru():
            # slovo=slovo si zapamatuje hodnotu z tohoto pruchodu, jinak by vsechna tlacitka pridavala posledni
            ttk.Button(ram, text=slovo, command=lambda slovo=slovo: self.klik(klic, slovo)).pack(side="left", padx=1)

    def klik(self, klic, slovo):
        """Kliknuti na slovo ho prida do policka, druhe kliknuti ho zase odebere."""
        vybrana = self.hodnoty[klic].get().split(",")
        if slovo in vybrana:
            vybrana.remove(slovo)
        elif klic in VIC and vybrana != [""]:  # z prazdneho policka vznikne seznam [""]
            vybrana.append(slovo)
        else:
            vybrana = [slovo]
        self.hodnoty[klic].set(",".join(vybrana))

    def hotovo(self):
        """Slozi radek, preda ho hlavnimu oknu a zavre formular. Prazdna policka vynecha."""
        radek = self.typ
        for klic, promenna in self.hodnoty.items():
            hodnota = promenna.get().strip().replace(", ", ",").replace(" ", "_")  # mezera oddeluje klice
            if hodnota:
                radek += f" {klic}={hodnota}"
        self.okno.uloz_radek(radek, self.index)
        self.destroy()
