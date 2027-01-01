"""Paralelni vypocet: procesy, jejich synchronizace, zaznam prubehu a ukladani vysledku."""
import csv                    # ukladani vysledku do tabulky
import multiprocessing as mp  # procesy a jejich synchronizace
import os
import signal
import threading              # vlakno dozorce
import time
from datetime import datetime

from hledani import Zastaveno, hledej, rozdel

KONTROLA = 1000  # po kolika krocich se pracovnik podiva na pauzu a stop


def zapis(slozka, zamek, text):
    """Prida radek do spolecneho zaznamu. Zamek: radky z ruznych procesu se nesmi promichat."""
    # with zamek: pocka, az bude zamek volny, zamkne a na konci zase odemkne. "a" = pripsat na konec souboru
    with zamek, open(os.path.join(slozka, "prubeh.log"), "a", encoding="utf-8") as soubor:
        soubor.write(f"{datetime.now():%H:%M:%S.%f} [PID {os.getpid()}] {text}\n")
        soubor.flush()             # z pameti Pythonu do systemu
        os.fsync(soubor.fileno())  # opravdu na disk, aby zaznam prezil i pad systemu



# prace jednoho procesu, s = sdilene promenne z tridy Vypocet

def zkontroluj(s):
    """Pri pauze ceka, pri stopu ukonci hledani."""
    # wait(1) spi nejvys 1 sekundu a vrati True, kdyz je bezi nastaveno
    while not s["bezi"].wait(1):  # pri pauze proces spi a nezatezuje procesor
        if not mp.parent_process().is_alive():  # okno spadlo, nema smysl cekat dal
            raise Zastaveno
    if s["stop"].is_set() or not mp.parent_process().is_alive():
        raise Zastaveno


def vezmi_ukol(s):
    """Vrati cislo dalsiho volneho ukolu."""
    with s["dalsi"].get_lock():  # precteni a zvyseni musi byt nedelitelne, jinak dva procesy dostanou stejny ukol
        ukol = s["dalsi"].value
        s["dalsi"].value += 1
    return ukol


def zapocitej(s, cislo, limit):
    """Pricte pracovnikovi jedno reseni. V rezimu LIMIT hlida, aby jich nebylo vic nez N."""
    if limit is None:
        s["reseni"][cislo] += 1  # do sve bunky pise jen tento proces, zamek neni potreba
        return
    with s["zamek_limitu"]:  # kontrola a pricteni musi byt nedelitelne, jinak by bylo reseni vic nez N
        if sum(s["reseni"]) >= limit:  # ostatni uz limit naplnili
            raise Zastaveno
        s["reseni"][cislo] += 1
        if sum(s["reseni"]) == limit:  # tohle bylo posledni potrebne reseni
            s["stop"].set()            # dej vedet vsem, ze maji skoncit


def vypocitej_ukol(cislo, uloha, hloubka, prace, tabulka, s):
    """Najde vsechna pokracovani jednoho zacatku rozpisu a ulozi je do tabulky."""
    # limit plati jen v rezimu LIMIT, jinak None = bez omezeni
    limit = uloha.nastaveni["limit"] if uloha.nastaveni["rezim"] == "LIMIT" else None

    def tik():
        """Vola se pri kazdem pokusu v hledani."""
        s["kroky"][cislo] += 1
        if s["kroky"][cislo] % KONTROLA == 0:  # jen kazdy tisici krok, castejsi kontrola by brzdila
            zkontroluj(s)

    for reseni in hledej(uloha, prace, hloubka, uloha.pocet_smen, tik):
        zapocitej(s, cislo, limit)
        if s["reseni"][cislo] <= uloha.nastaveni["ulozit"]:  # miliardy rozpisu by zaplnily disk
            tabulka.writerow([uloha.skore(reseni)] + uloha.citelne(reseni))


def pracovnik(cislo, uloha, hloubka, ukoly, slozka, s):
    """Kod jednoho vypocetniho procesu: bere si ukoly, dokud nejake jsou."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl+C resi jen hlavni proces
    zapis(slozka, s["zamek_logu"], f"pracovník {cislo} START")

    # Kazdy proces ma vlastni soubor s vysledky. buffering=1: kazdy radek se hned zapise.
    cesta = os.path.join(slozka, f"reseni_{cislo}.csv")
    with open(cesta, "w", newline="", encoding="utf-8-sig", buffering=1) as soubor:
        tabulka = csv.writer(soubor, delimiter=";")  # strednik kvuli ceskemu Excelu
        tabulka.writerow(["skore"] + uloha.nazvy_smen())  # hlavicka tabulky
        try:
            while True:
                zkontroluj(s)
                ukol = vezmi_ukol(s)
                if ukol >= len(ukoly):  # ukoly dosly
                    break
                s["ukol"][cislo] = ukol + 1  # pro okno, lide pocitaji od 1
                zapis(slozka, s["zamek_logu"], f"pracovník {cislo} začal úkol {ukol + 1}")
                vypocitej_ukol(cislo, uloha, hloubka, ukoly[ukol], tabulka, s)
                s["hotovo"][cislo] += 1
                zapis(slozka, s["zamek_logu"],
                      f"pracovník {cislo} dokončil úkol {ukol + 1}, jeho řešení celkem {s['reseni'][cislo]}")
        except Zastaveno:  # prisel stop, timeout nebo byl naplnen limit
            zapis(slozka, s["zamek_logu"], f"pracovník {cislo} zastaven uprostřed práce")

    s["ukol"][cislo] = 0  # 0 znamena, ze nepracuje
    zapis(slozka, s["zamek_logu"], f"pracovník {cislo} KONEC")



# rizeni vsech procesu z okna

class Vypocet:
    """Jeden beh vypoctu. Restart vytvori novy objekt, takze nic nezustane z minuleho behu."""

    def __init__(self, uloha, radky, vystupy):
        self.uloha = uloha
        n = uloha.nastaveni["procesy"]

        # cas a PID v nazvu: dva spustene programy si neprepisi vysledky
        self.slozka = os.path.join(vystupy, f"{datetime.now():%Y-%m-%d_%H-%M-%S-%f}_{os.getpid()}")
        os.makedirs(self.slozka)

        # Procesy nemaji spolecne promenne, vse spolecne musi byt tady. "q" je velke cele cislo.
        self.sdilene = {
            "bezi": mp.Event(),          # nastaveno = pocita se, shozeno = pauza
            "stop": mp.Event(),          # nastaveno = vsichni konci
            "dalsi": mp.Value("q", 0),   # cislo dalsiho volneho ukolu, ma vlastni zamek
            "zamek_limitu": mp.Lock(),   # hlida presny pocet reseni v rezimu LIMIT
            "zamek_logu": mp.Lock(),     # do zaznamu pise vzdy jen jeden
            # pole ve sdilene pameti, kazdy pracovnik zapisuje jen do sve bunky
            "kroky": mp.Array("q", n, lock=False),   # kolik tymu uz zkusil
            "reseni": mp.Array("q", n, lock=False),  # kolik nasel rozpisu
            "hotovo": mp.Array("q", n, lock=False),  # kolik dokoncil ukolu
            "ukol": mp.Array("q", n, lock=False),    # na kterem ukolu prave pracuje
        }

        # Ukolu je vic nez procesu: kdo skonci driv, vezme si dalsi a neceka na ostatni.
        hloubka, self.ukoly = rozdel(uloha, n * 16)
        self.cas = 0.0      # cisty cas vypoctu bez pauz
        self.duvod = None   # proc vypocet skoncil predcasne
        self.zaver = None   # veta o vysledku, vyplni ji dozorce po skonceni
        self.log("KONFIGURACE: " + " | ".join(r.strip() for r in radky if r.strip()))
        self.log(f"ZAČÁTEK: {n} procesů, {len(self.ukoly)} úkolů")

        # procesy se tady jen pripravi, spusti je az metoda start
        self.procesy = [mp.Process(target=pracovnik, daemon=True,  # daemon: skonci spolu s hlavnim procesem
                                   args=(i, uloha, hloubka, self.ukoly, self.slozka, self.sdilene))
                        for i in range(n)]
        self.dozorce = threading.Thread(target=self._dozor, daemon=True)

    def log(self, text):
        """Zapise do zaznamu zpravu z hlavniho procesu."""
        zapis(self.slozka, self.sdilene["zamek_logu"], text)

    def start(self):
        """Spusti vsechny pracovniky a dozorce."""
        self.sdilene["bezi"].set()  # zelena pro pracovniky
        for proces in self.procesy:
            proces.start()
        self.dozorce.start()

    def _dozor(self):
        """Vlakno v hlavnim procesu: meri cas, hlida timeout a zapise konec. Okno je pritom volne."""
        nastaveni = self.uloha.nastaveni
        minule = time.monotonic()  # hodiny, ktere nerozhodi zmena systemoveho casu

        # bezi, dokud pracuje aspon jeden proces
        while any(p.is_alive() for p in self.procesy):
            time.sleep(0.05)
            ted = time.monotonic()
            if self.sdilene["bezi"].is_set():  # cas pauzy se nepocita
                self.cas += ted - minule
            minule = ted
            if nastaveni["rezim"] == "TIMEOUT" and self.cas >= nastaveni["timeout"] and not self.duvod:
                self.duvod = "vypršel čas"
                self.sdilene["stop"].set()

        # vsechny procesy skoncily, zjisti proc
        if any(p.exitcode != 0 for p in self.procesy):  # 0 = proces skoncil v poradku
            self.duvod = "některý proces havaroval, výsledek není úplný"
        elif self.sdilene["stop"].is_set() and not self.duvod:
            self.duvod = "nalezen požadovaný počet"
        self.zaver = self.duvod or "prohledáno vše, výsledek je úplný"
        self.log(f"KONEC: {self.zaver}. Řešení: {sum(self.sdilene['reseni'])}, čas {self.cas:.1f} s")



    # ovladani z okna

    def pauza(self, pozastavit):
        """True = pozastavit, False = pokracovat."""
        if pozastavit:
            self.sdilene["bezi"].clear()  # cervena, pracovnici usnou
        else:
            self.sdilene["bezi"].set()    # zelena, pracovnici se probudi
        self.log("PAUZA" if pozastavit else "RESUME")

    def ukonci(self, duvod):
        """Ukonci vsechny procesy a pocka na ne."""
        if self.pocita():
            self.duvod = duvod
            self.sdilene["stop"].set()
            self.sdilene["bezi"].set()  # pozastavene procesy se musi probudit, aby si vsimly stopu
            for proces in self.procesy:
                proces.join(2)  # ceka na konec procesu, nejvys 2 sekundy
                if proces.is_alive():
                    proces.terminate()  # pojistka, kdyby proces nereagoval
            self.dozorce.join()

    def pocita(self):
        """Bezi jeste vypocet? Dozorce zije presne tak dlouho jako vypocet."""
        return self.dozorce.is_alive()



    # informace pro okno

    def stav(self):
        """Souhrnna veta a jeden radek tabulky pro kazdeho pracovnika."""
        s = self.sdilene
        if not self.pocita():
            faze = f"HOTOVO: {self.zaver}"
        elif s["bezi"].is_set():
            faze = "POČÍTÁ"
        else:
            faze = "PAUZA"
        # kazdy pracovnik ma svou bunku, sum da soucet za vsechny
        souhrn = (f"{faze}\nČas {self.cas:.1f} s, řešení {sum(s['reseni'])}, "
                  f"úkoly {sum(s['hotovo'])} z {len(self.ukoly)}")

        pracovnici = []
        for i, proces in enumerate(self.procesy):
            ukol = s["ukol"][i] if proces.is_alive() else 0
            pracovnici.append((i, proces.pid, ukol or "nepracuje", s["hotovo"][i], s["kroky"][i], s["reseni"][i]))
        return souhrn, pracovnici

    def nejlepsi(self, kolik):
        """Nejlepsi ulozene rozpisy ze souboru vsech pracovniku: seznam dvojic (skore, jmena po smenach)."""
        nalezene = []
        for i in range(len(self.procesy)):
            cesta = os.path.join(self.slozka, f"reseni_{i}.csv")
            if not os.path.exists(cesta):  # proces ho hned po startu jeste nemusel vytvorit
                continue
            with open(cesta, newline="", encoding="utf-8-sig") as soubor:
                radky = list(csv.reader(soubor, delimiter=";"))
            for radek in radky[1:]:  # [1:] preskoci hlavicku
                nalezene.append((int(radek[0]), radek[1:]))  # skore a jmena
        # minus = od nejvyssiho skore, [:kolik] vezme jen prvnich nekolik
        return sorted(nalezene, key=lambda dvojice: -dvojice[0])[:kolik]
