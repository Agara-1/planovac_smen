"""Barvy a pismo na jednom miste. Zadna logika programu, jen vzhled."""
from tkinter import ttk

# barvy v zapisu #RRGGBB (cervena, zelena, modra)
POZADI = "#e9f5ee"
KARTA = "#ffffff"
TEXT = "#1c2b22"
SEDA = "#5f7468"
ZELENA = "#16a34a"
TMAVE_ZELENA = "#14532d"
SVETLE_ZELENA = "#dcf3e4"

PISMO = "Bahnschrift"  # kdyz ho pocitac nema, tkinter sam pouzije jine


def nastav(okno):
    """Nastavi styl vsem prvkum ttk."""
    styl = ttk.Style(okno)
    styl.theme_use("clam")  # vestaveny styl, kteremu jdou na Windows menit barvy

    # "." znamena vychozi nastaveni pro vsechny prvky
    styl.configure(".", font=(PISMO, 11), background=KARTA, foreground=TEXT, troughcolor=POZADI,
                   bordercolor=SVETLE_ZELENA, lightcolor=KARTA, darkcolor=KARTA, focuscolor="")
    styl.configure("Pozadi.TFrame", background=POZADI)
    styl.configure("Hlavicka.TFrame", background=TMAVE_ZELENA)
    styl.configure("Nadpis.TLabel", font=(PISMO, 20, "bold"), background=TMAVE_ZELENA, foreground="white")
    styl.configure("Karta.TLabel", font=(PISMO, 14, "bold"), foreground=ZELENA)
    styl.configure("Popis.TLabel", foreground=SEDA)
    styl.configure("TEntry", padding=6)
    styl.configure("TProgressbar", background=ZELENA)
    styl.configure("Treeview", rowheight=30, fieldbackground=KARTA)
    styl.map("Treeview", background=[("selected", ZELENA)], foreground=[("selected", "white")])

    # vsechna tlacitka: (styl, barva, barva pisma)
    for nazev, barva, pismo in [("TButton", SVETLE_ZELENA, TMAVE_ZELENA), ("Hlavni.TButton", ZELENA, "white"),
                                ("Hlavni.TMenubutton", ZELENA, "white")]:
        styl.configure(nazev, background=barva, foreground=pismo, padding=(12, 6), width=0, relief="flat")
        # stavy: disabled = nejde stisknout, active = mys nad tlacitkem
        styl.map(nazev, background=[("disabled", POZADI), ("active", TMAVE_ZELENA)],
                 foreground=[("disabled", SEDA), ("active", "white")])
