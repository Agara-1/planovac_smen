"""Testy. Spusteni ze slozky projektu: python -m unittest discover test"""
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime
from itertools import combinations, product

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# testy jsou v jine slozce, Python musi vedet, kde hledat nase soubory
sys.path.insert(0, os.path.join(KOREN, "src"))

from formulare import NAZVY, POLICKA
from hledani import hledej, rozdel
from kalendar import sluzby_lekare, uloz_kalendare
from uloha import KLICE, Uloha
from vypocet import Vypocet


def config(nazev):
    """Radky konfigurace ze slozky config."""
    with open(os.path.join(KOREN, "config", nazev), encoding="utf-8") as soubor:
        return soubor.read().splitlines()


def vsechny(radky):
    """Vsechna reseni spocitana bez procesu, jen v tomto programu."""
    uloha = Uloha(radky)
    return [tuple(uloha.citelne(p)) for p in hledej(uloha, [0] * len(uloha.lekari), 0, uloha.pocet_smen)]


def spocitej(radky, slozka):
    """Spusti opravdovy paralelni vypocet a pocka na konec."""
    vypocet = Vypocet(Uloha(radky), radky, slozka)
    vypocet.start()
    vypocet.dozorce.join(60)
    return vypocet



# jsou vysledky spravne a uplne?

class Spravnost(unittest.TestCase):
    def test_v01_ma_ctyri_reseni(self):
        """Kazdy den jsou 2 moznosti, dva dny tedy 2 * 2 = 4."""
        self.assertEqual(set(vsechny(config("v01.txt"))), {
            ("Adam", "Barbora", "Adam", "Barbora"), ("Adam", "Barbora", "Barbora", "Adam"),
            ("Barbora", "Adam", "Adam", "Barbora"), ("Barbora", "Adam", "Barbora", "Adam")})

    def test_vt2_proti_hrube_sile(self):
        """Hruba sila projde vsech 5^8 rozpisu na 4 dny a pravidla overi jinak napsanym kodem."""
        radky = [r.replace("dny=7", "dny=4") for r in config("vt2.txt") if "vikend" not in r]
        ocekavane = set()
        for r in product(["Adam", "Barbora", "Cyril", "David", "Eva"], repeat=8):
            if (r[0] != r[1] and r[2] != r[3] and r[4] != r[5] and r[6] != r[7]   # jedna sluzba denne
                    and "Adam" not in (r[0], r[1], r[4], r[5])                    # po a st
                    and "Cyril" not in r[::2]                                     # jen noci
                    and r.count("David") >= 2 and r.count("Eva") <= 3
                    and r[1] != r[2] and r[3] != r[4] and r[5] != r[6]):          # po noci ne den
                ocekavane.add(r)
        nalezene = vsechny(radky)
        self.assertEqual(len(nalezene), len(set(nalezene)))  # nic dvakrat
        self.assertEqual(set(nalezene), ocekavane)           # nic nechybi a nic neprebyva

    def test_tymova_pravidla_proti_hrube_sile(self):
        """Kvalifikace, spolu_ne, jen_s a po_sobe overene jinak napsanym kodem."""
        radky = ["nastaveni dny=2", "lekar jmeno=A kval=x", "lekar jmeno=B kval=x", "lekar jmeno=C", "lekar jmeno=D",
                 "obsazeni pocet=2", "kvalifikace kval=x min=1", "spolu_ne kdo=A,B", "jen_s kdo=D s=A",
                 "po_sobe kdo=C max=1"]
        dvojice = [d for d in combinations("ABCD", 2) if d != ("A", "B") and ("A" in d or "B" in d)
                   and ("D" not in d or "A" in d)]
        ocekavane = {tuple(", ".join(d) for d in r) for r in product(dvojice, repeat=4)
                     if not (any("C" in d for d in r[:2]) and any("C" in d for d in r[2:]))}
        self.assertEqual(set(vsechny(radky)), ocekavane)

    def test_r5x_nema_reseni(self):
        """V patek jsou 2 lekari na 4 mista. Bez konference uz rozpis existuje."""
        self.assertEqual(vsechny(config("r5x.txt")), [])
        uloha = Uloha([r for r in config("r5x.txt") if "konference" not in r])
        # next vezme jen prvni reseni, kdyby zadne nebylo, test skonci chybou
        next(hledej(uloha, [0] * len(uloha.lekari), 0, uloha.pocet_smen))

    def test_ukoly_se_neprekryvaji(self):
        """Reseni ze vsech ukolu dohromady jsou uplna a zadne neni dvakrat."""
        uloha = Uloha(config("v01.txt"))
        hloubka, ukoly = rozdel(uloha, 2)
        casti = [tuple(r) for u in ukoly for r in hledej(uloha, u, hloubka, uloha.pocet_smen)]
        self.assertEqual(len(casti), 4)
        self.assertEqual(len(set(casti)), 4)



# odmitne program spatne zadani?

class Chyby(unittest.TestCase):
    def test_chybne_radky(self):
        """Kazdy z techto radku musi vyvolat ValueError."""
        for radek in ["nesmi kdo=Nikdo", "nesmi kdo=Adam dny=99", "pocet kdo=Adam mx=3", "blabla", "nesmi dny=po",
                      "pocet kdo=Adam min=3 max=1", "nastaveni rezim=NECO", "lekar jmeno=Adam",
                      "obsazeni smena=rano pocet=1", "obsazeni pocet=dva"]:
            with self.subTest(radek), self.assertRaises(ValueError):
                Uloha(config("v01.txt") + [radek])



# odpovidaji formulare tomu, co program umi precist?

class Formulare(unittest.TestCase):
    def test_formulare_maji_stejne_klice(self):
        """Kazdy typ radku ma nazev a kazdy klic ma policko."""
        self.assertEqual(list(NAZVY), list(KLICE))
        self.assertEqual(set(POLICKA), {klic for klice in KLICE.values() for klic in klice.split()})

    def test_vic_lekaru_na_jednom_radku(self):
        """'jmeno=Adam,Eva' znamena dva lekare se stejnou atestaci."""
        uloha = Uloha(["lekar jmeno=Adam,Eva kval=x", "obsazeni pocet=1"])
        self.assertEqual((uloha.lekari, uloha.kvalifikace), (["Adam", "Eva"], [{"x"}, {"x"}]))



# sedi sluzby v souborech pro kalendar s rozpisem?

class Kalendar(unittest.TestCase):
    def test_export(self):
        """Adam ma v pondeli 4.1. denni a v utery nocni, ktera konci az ve stredu rano."""
        smeny = ["Adam, Eva", "Barbora", "Eva", "Adam"]
        text = sluzby_lekare("Adam", smeny, datetime(2027, 1, 4))
        self.assertEqual(text.count("BEGIN:VEVENT"), 2)
        self.assertIn("DTSTART:20270104T070000\r\nDTEND:20270104T190000", text)
        self.assertIn("DTSTART:20270105T190000\r\nDTEND:20270106T070000", text)
        # Cyril zadnou sluzbu nema, soubor tedy nedostane
        with tempfile.TemporaryDirectory() as slozka:
            cil = uloz_kalendare(slozka, ["Adam", "Barbora", "Cyril", "Eva"], smeny, datetime(2027, 1, 4))
            self.assertEqual(sorted(os.listdir(cil)), ["Adam.ics", "Barbora.ics", "Eva.ics"])


# funguji procesy, limit, timeout, pauza a ukonceni?

class Paralelne(unittest.TestCase):
    def setUp(self):
        """Pred kazdym testem zalozi docasnou slozku, po testu se sama smaze."""
        self.docasna = tempfile.TemporaryDirectory()
        self.addCleanup(self.docasna.cleanup)

    def test_procesy_najdou_totez_co_jeden(self):
        """Paralelni vypocet nesmi nic ztratit ani pridat."""
        radky = config("vt2.txt") + ["nesmi kdo=Eva", "nesmi kdo=Adam dny=ne"]
        vypocet = spocitej(radky, self.docasna.name)
        self.assertEqual(sum(vypocet.sdilene["reseni"]), len(vsechny(radky)))
        self.assertIn("úplný", vypocet.zaver)

    def test_limit_je_presny(self):
        """LIMIT 10 da presne 10 ruznych rozpisu."""
        vypocet = spocitej(config("vu3.txt"), self.docasna.name)
        rozpisy = [tuple(r) for _, r in vypocet.nejlepsi(100)]
        self.assertEqual((len(rozpisy), len(set(rozpisy))), (10, 10))

    def test_timeout(self):
        """Po jedne sekunde se vypocet sam zastavi."""
        vypocet = spocitej(config("vu3.txt") + ["nastaveni rezim=TIMEOUT timeout=1"], self.docasna.name)
        self.assertEqual(vypocet.duvod, "vypršel čas")
        self.assertLess(vypocet.cas, 3)

    def test_pauza_resume_a_ukonceni(self):
        """Pri pauze se pocet kroku nemeni, po resume zase roste."""
        radky = config("vu3.txt") + ["nastaveni rezim=VSE"]
        vypocet = Vypocet(Uloha(radky), radky, self.docasna.name)
        vypocet.start()
        time.sleep(1)
        vypocet.pauza(True)
        time.sleep(0.5)
        pred = sum(vypocet.sdilene["kroky"])
        time.sleep(0.5)
        self.assertEqual(sum(vypocet.sdilene["kroky"]), pred)
        vypocet.pauza(False)
        time.sleep(0.5)
        self.assertGreater(sum(vypocet.sdilene["kroky"]), pred)
        vypocet.pauza(True)
        vypocet.ukonci("test")  # musi jit ukoncit i z pauzy
        self.assertFalse(any(p.is_alive() for p in vypocet.procesy))

    def test_havarie_pracovnika_se_ohlasi(self):
        """Jeden proces nasilne zabijeme, program to musi priznat."""
        radky = config("vu3.txt") + ["nastaveni rezim=TIMEOUT timeout=3"]
        vypocet = Vypocet(Uloha(radky), radky, self.docasna.name)
        vypocet.start()
        time.sleep(1)
        vypocet.procesy[0].kill()
        vypocet.dozorce.join(20)
        self.assertIn("havaroval", vypocet.zaver)


if __name__ == "__main__":
    unittest.main()
