"""Zadani ulohy: prevede radky konfigurace na data, se kterymi umi pracovat hledani.

Cislovani smen: den 0 ma smeny 0 (den) a 1 (noc), den 1 ma smeny 2 a 3 atd.
Sluzby jednoho lekare jsou jedno cele cislo, kde kazdy bit znamena jednu smenu.
"""
import random                       # zamichani poradi tymu
from itertools import combinations  # vsechny mozne tymy z lekaru

# Seznamy: poradi v seznamu je zaroven cislo dne (po = 0) a cislo smeny (den = 0, noc = 1)
DNY = ["po", "ut", "st", "ct", "pa", "so", "ne"]
SMENY = ["den", "noc"]

# Slovnik: typ radku -> klice, ktere v nem smi byt. Preklep tak skonci chybou, ne tichym ignorovanim.
# Poradi je dulezite: radky se zpracuji v tomto poradi (pravidla potrebuji uz znat lekare a smeny).
KLICE = {
    "nastaveni": "dny od procesy rezim limit timeout ulozit",
    "lekar": "jmeno kval",
    "obsazeni": "smena dny krome pocet",
    "nesmi": "kdo smena dny krome",
    "kvalifikace": "kval min smena dny krome",
    "spolu_ne": "kdo smena dny krome",
    "jen_s": "kdo s smena dny krome",
    "pocet": "kdo min max za smena dny krome",
    "po_sobe": "kdo max smena",
    "po_smene": "kdo smena nesmi",
    "preferuje": "kdo smena dny krome",
}



def rozeber(radek):
    """'nesmi kdo=Adam dny=po' -> ('nesmi', {'kdo': 'Adam', 'dny': 'po'})"""
    # prvni slovo je typ, hvezdicka sebere vsechna ostatni slova do seznamu casti
    typ, *casti = radek.split()
    if typ not in KLICE:
        raise ValueError(f"neznámý typ '{typ}', možnosti: {', '.join(KLICE)}")

    hodnoty = {}
    for cast in casti:
        # 'kdo=Adam' se rozdeli na 'kdo', '=' a 'Adam'
        klic, rovnitko, hodnota = cast.partition("=")
        # chyba: klic sem nepatri, chybi hodnota, nebo je klic zadany dvakrat
        if klic not in KLICE[typ].split() or not hodnota or klic in hodnoty:
            raise ValueError(f"'{cast}' sem nepatří, tvar je klíč=hodnota, klíče: {KLICE[typ]}")
        hodnoty[klic] = hodnota
    return typ, hodnoty


def pocet_bitu(cislo):
    """Kolik je v cisle jednicek, tedy kolik sluzeb."""
    # bin(9) je text '0b1001', count spocita jednicky
    return bin(cislo).count("1")


def den_v_tydnu(den, od):
    """Cislo dne v obdobi -> den v tydnu (0 = pondeli). % 7 je zbytek po deleni, po nedeli je zase pondeli."""
    return (den + DNY.index(od)) % 7


def preloz_dny(text, pocet_dnu, od):
    """'po,vikend,8-14' -> mnozina cisel dnu (uvnitr programu od nuly)."""
    skupiny = {"*": range(7), "vsedni": range(5), "vikend": (5, 6)}
    vysledek = set()  # mnozina: kazdy den je v ni nejvys jednou
    for cast in text.split(","):
        if cast in DNY or cast in skupiny:
            # nazev dne nebo skupiny: vyber vsechny dny obdobi, ktere na nej pripadnou
            hledane = skupiny.get(cast) or [DNY.index(cast)]
            vysledek |= {d for d in range(pocet_dnu) if den_v_tydnu(d, od) in hledane}
        else:
            # cislo '22' nebo rozsah '8-14', u samotneho cisla je konec stejny jako zacatek
            prvni, _, posledni = cast.partition("-")
            prvni, posledni = int(prvni), int(posledni or prvni)
            if not 1 <= prvni <= posledni <= pocet_dnu:
                raise ValueError(f"den {cast} není v období 1-{pocet_dnu}")
            vysledek |= set(range(prvni - 1, posledni))  # uzivatel pocita od 1, program od 0
    return vysledek


class Uloha:
    """Cele zadani jedne nemocnice prevedene na cisla."""

    def __init__(self, radky):
        # vychozi hodnoty, radek 'nastaveni' je muze prepsat
        self.nastaveni = {"dny": 7, "od": "po", "procesy": 4, "rezim": "VSE",
                          "limit": 10, "timeout": 60, "ulozit": 1000}
        self.lekari = []      # jmena, lekar je dal jen index do tohoto seznamu
        self.kvalifikace = [] # ke kazdemu lekari mnozina atestaci
        self.tymy = None      # tymy[smena] = seznam pripustnych tymu, tym je n-tice indexu lekaru
        self.preference = []  # dvojice (lekar, maska preferovanych smen)

        # 1. krok: ocislovat radky a vynechat poznamky a prazdne radky
        zaznamy = []
        for cislo, radek in enumerate(radky, 1):  # cisluje se od 1, stejne jako to vidi uzivatel
            radek = radek.split("#")[0].strip()  # za # je poznamka
            if radek:
                zaznamy.append((cislo, radek))

        # 2. krok: zpracovat radky v poradi podle typu (z[1] je text radku)
        # sorted je stabilni: radky stejneho typu zustanou v puvodnim poradi, takze pozdejsi prepise drivejsi
        for cislo, radek in sorted(zaznamy, key=lambda z: self._poradi_typu(z[1])):
            try:
                typ, p = rozeber(radek)
                # pred prvnim obsazenim nebo pravidlem uz zname pocet dnu, smeny jdou pripravit
                if typ not in ("nastaveni", "lekar") and self.tymy is None:
                    self._priprav_smeny()
                getattr(self, "_" + typ)(p)  # typ 'nesmi' zavola metodu _nesmi
            except KeyError as chyba:    # chybi povinny klic, treba jmeno
                raise ValueError(f"řádek {cislo} ({radek}): chybí {chyba}")
            except ValueError as chyba:  # spatna hodnota, k chybe se prida cislo radku
                raise ValueError(f"řádek {cislo} ({radek}): {chyba}")

        # 3. krok: bez lekaru nebo bez obsazeni neni co pocitat
        if not self.lekari or self.tymy is None:
            raise ValueError("konfigurace musí mít aspoň jeden řádek lekar a jeden obsazeni")
        self._dokonci()

    @staticmethod
    def _poradi_typu(radek):
        """Poradi typu ve slovniku KLICE: nastaveni 0, lekar 1, obsazeni 2 atd."""
        typ = radek.split()[0]
        # neznamy typ dostane 0, chybu pak ohlasi funkce rozeber
        return list(KLICE).index(typ) if typ in KLICE else 0

    def _priprav_smeny(self):
        """Zalozi pro kazdou smenu prazdna mista na tymy a na pravidla."""
        self.dny = self.nastaveni["dny"]
        self.pocet_smen = 2 * self.dny  # kazdy den ma denni a nocni smenu
        self.tymy = [[()] for _ in range(self.pocet_smen)]  # () je prazdny tym: zatim nikdo neni potreba
        self.omezeni = [[] for _ in range(self.pocet_smen)]  # omezeni[smena] = pravidla, ktera ji hlidaji



    # pomocne preklady textu na cisla

    def _preloz_smeny(self, text):
        """'den,noc' -> [0, 1]"""
        return [SMENY.index(s) for s in text.split(",")]

    def _sloty(self, p):
        """Cisla vsech smen, kterych se radek tyka (podle klicu dny, krome, smena)."""
        dny = preloz_dny(p.get("dny", "*"), self.dny, self.nastaveni["od"])  # bez klice dny plati vsechny dny
        if "krome" in p:
            dny -= preloz_dny(p["krome"], self.dny, self.nastaveni["od"])  # vyjimky se odectou
        # cislo smeny = 2 * den + smena, napriklad utery noc = 2 * 1 + 1 = 3
        sloty = [2 * d + s for d in sorted(dny) for s in self._preloz_smeny(p.get("smena", "den,noc"))]
        if not sloty:
            raise ValueError("pravidlo se netýká žádné směny")
        return sloty

    def _kdo(self, text):
        """'Adam,Eva' -> cisla lekaru, * znamena vsichni"""
        if text == "*":
            return list(range(len(self.lekari)))
        for jmeno in text.split(","):
            if jmeno not in self.lekari:
                raise ValueError(f"neznámý lékař {jmeno}")
        return [self.lekari.index(jmeno) for jmeno in text.split(",")]



    # zakladni udaje

    def _nastaveni(self, p):
        """Zkontroluje hodnoty z radku nastaveni a ulozi je."""
        for klic, hodnota in p.items():
            if klic == "od":
                DNY.index(hodnota)  # neznamy den vyvola ValueError
            elif klic == "rezim":
                if hodnota not in ("VSE", "LIMIT", "TIMEOUT"):
                    raise ValueError("rezim je VSE, LIMIT nebo TIMEOUT")
            else:
                # vsechno ostatni je cislo, z textu '7' se udela 7
                hodnota = int(hodnota)
                if hodnota < 1:
                    raise ValueError(f"{klic} musí být aspoň 1")
            self.nastaveni[klic] = hodnota

    def _lekar(self, p):
        """Prida lekare a jejich atestace. Na jednom radku jich muze byt vic: jmeno=Adam,Eva"""
        for jmeno in p["jmeno"].split(","):
            if jmeno in self.lekari:
                raise ValueError("lékař je zadán dvakrát")
            self.lekari.append(jmeno)
            # obe pole rostou spolu, takze lekar cislo 2 ma atestace v kvalifikace[2]
            self.kvalifikace.append(set(p.get("kval", "").split(",")))

    def _obsazeni(self, p):
        """Vytvori pro smeny vsechny mozne tymy, treba ze 3 lekaru po 2: (0,1), (0,2), (1,2)."""
        for slot in self._sloty(p):
            self.tymy[slot] = list(combinations(range(len(self.lekari)), int(p["pocet"])))



    # pravidla o tymu: nevyhovujici tymy se vyskrtnou jeste pred vypoctem

    def _vyskrtni(self, p, vyhovuje):
        """Necha jen tymy, pro ktere funkce vyhovuje vrati pravdu."""
        for slot in self._sloty(p):
            self.tymy[slot] = [tym for tym in self.tymy[slot] if vyhovuje(tym)]

    def _nesmi(self, p):
        """Lekar v danou dobu nemuze: pryc s tymy, kde je nekdo z kdo."""
        kdo = set(self._kdo(p["kdo"]))
        # & u mnozin jsou spolecne prvky, tym vyhovi, kdyz zadne nejsou
        self._vyskrtni(p, lambda tym: not kdo & set(tym))

    def _kvalifikace(self, p):
        """V tymu musi byt aspon min lekaru s danou atestaci."""
        # True se pocita jako 1, takze sum rekne, kolik lekaru atestaci ma
        self._vyskrtni(p, lambda tym: sum(p["kval"] in self.kvalifikace[l] for l in tym) >= int(p["min"]))

    def _spolu_ne(self, p):
        """Z uvedenych lekaru smi byt v tymu nejvys jeden."""
        kdo = set(self._kdo(p["kdo"]))
        self._vyskrtni(p, lambda tym: len(kdo & set(tym)) <= 1)

    def _jen_s(self, p):
        """Lekar slouzi jen s nekym z uvedenych."""
        kdo, s = set(self._kdo(p["kdo"])), set(self._kdo(p["s"]))
        # tym vyhovi, kdyz v nem lekar vubec neni, nebo je tam i nekdo z povolenych
        self._vyskrtni(p, lambda tym: not kdo & set(tym) or s & set(tym))



    # pravidla o lekari: vsechna maji tvar "v okne smen ma mit min az max sluzeb"

    def _pridej_okno(self, lekar, bity, sloty, nejmene, nejvic):
        """Ulozi jedno omezeni. Okno je cislo s jednickami na mistech smen, ktere se pocitaji."""
        okno = sum(1 << b for b in bity)  # 1 << 3 je dvojkove 1000
        for slot in sloty:  # pravidlo se pripise jen ke smenam, ktere ho mohou porusit
            self.omezeni[slot].append((lekar, okno, nejmene, nejvic))

    def _pocet(self, p):
        """Nejmene a nejvic sluzeb za den, tyden nebo cele obdobi."""
        # chybejici min je 0, chybejici max je pocet vsech smen, tedy bez omezeni
        nejmene, nejvic = int(p.get("min", 0)), int(p.get("max", self.pocet_smen))
        if nejmene > nejvic or not ("min" in p or "max" in p):
            raise ValueError("zadej min nebo max, min nesmí být větší než max")
        prvni = DNY.index(self.nastaveni["od"])
        za = p.get("za", "obdobi")
        if za not in ("den", "tyden", "obdobi"):
            raise ValueError("za je den, tyden nebo obdobi")

        # rozdeli smeny do skupin: kazdy den, kazdy tyden, nebo vse dohromady
        okna = {}
        for slot in self._sloty(p):
            den = slot // 2  # celociselne deleni: smeny 2 a 3 patri dni 1
            klic = {"den": den, "tyden": (den + prvni) // 7, "obdobi": 0}[za]
            okna.setdefault(klic, []).append(slot)  # setdefault zalozi prazdny seznam, kdyz jeste neni

        # kazdy lekar musi dodrzet limit v kazde skupine
        for lekar in self._kdo(p["kdo"]):
            for okno in okna.values():
                self._pridej_okno(lekar, okno, okno, nejmene, nejvic)

    def _po_sobe(self, p):
        """Nejvic max dni za sebou: v kazdych max + 1 sousednich dnech smi byt nejvys max sluzeb."""
        nejvic = int(p["max"])
        for lekar in self._kdo(p["kdo"]):
            for zacatek in range(self.dny - nejvic):  # okno se posouva po jednom dni
                dny = range(zacatek, zacatek + nejvic + 1)  # o den delsi okno, nez je dovoleno
                if "smena" in p:
                    sloty = bity = [2 * d + SMENY.index(p["smena"]) for d in dny]
                else:  # nezalezi na smene: pocitaji se bity dnu, viz bity_smeny v _dokonci
                    sloty = [2 * d + s for d in dny for s in (0, 1)]
                    bity = [self.pocet_smen + d for d in dny]
                self._pridej_okno(lekar, bity, sloty, 0, nejvic)

    def _po_smene(self, p):
        """Po dane smene nesmi lekar druhy den nastoupit na smenu z klice nesmi."""
        for lekar in self._kdo(p["kdo"]):
            for den in range(self.dny - 1):  # posledni den uz nema nasledujici den
                for dalsi in self._preloz_smeny(p["nesmi"]):
                    dvojice = [2 * den + SMENY.index(p["smena"]), 2 * (den + 1) + dalsi]
                    self._pridej_okno(lekar, dvojice, dvojice, 0, 1)  # z dvojice smi mit jen jednu

    def _preferuje(self, p):
        """Prani lekare. Nic nezakazuje, jen ovlivni poradi tymu a skore."""
        for lekar in self._kdo(p["kdo"]):
            self.preference.append((lekar, sum(1 << s for s in self._sloty(p))))



    # priprava na hledani

    def _dokonci(self):
        """Zavola se jednou na konci, kdyz uz jsou vsechny radky zpracovane."""
        # Pridelena smena nastavi dva bity: bit smeny a bit "ten den slouzi".
        self.bity_smeny = [1 << s | 1 << (self.pocet_smen + s // 2) for s in range(self.pocet_smen)]

        # muze[lekar] = maska smen, kde je aspon v jednom pripustnem tymu (potreba pro pravidla s min)
        self.muze = [0] * len(self.lekari)
        for slot, tymy in enumerate(self.tymy):
            for tym in tymy:
                for lekar in tym:
                    self.muze[lekar] |= 1 << slot  # | prida smenu, opakovane pridani nevadi

        for slot, tymy in enumerate(self.tymy):
            # Zamichani, aby prvni nalezene rozpisy nedavaly vse Adamovi. Pevne seminko = opakovatelny vysledek.
            random.Random(slot).shuffle(tymy)
            # tymy s vice splnenymi pranimi dopredu, minus otoci razeni od nejvetsiho
            tymy.sort(key=lambda tym: -self._splnena_prani(tym, slot))

        # Nejdriv smeny s nejmene moznostmi: slepa ulicka se pozna hned, ne po milionech pokusu.
        self.poradi = sorted(range(self.pocet_smen), key=lambda s: len(self.tymy[s]))

    def _splnena_prani(self, tym, slot):
        """Kolik prani se splni, kdyz smenu slot dostane tento tym."""
        # >> posune bit smeny na konec, & 1 ho precte; sum pocita True jako 1
        return sum(lekar in tym and maska >> slot & 1 for lekar, maska in self.preference)

    def pripustne(self, slot, prace, volne):
        """Neporusilo obsazeni smeny slot zadne pravidlo? volne = maska dosud neobsazenych smen."""
        for lekar, okno, nejmene, nejvic in self.omezeni[slot]:
            # & vybere jen sluzby v okne, pocet_bitu je spocita
            if pocet_bitu(prace[lekar] & okno) > nejvic:
                return False
            # i kdyby dostal vsechny zbyle smeny, ktere muze, na minimum uz nedosahne
            if nejmene and pocet_bitu((prace[lekar] | volne & self.muze[lekar]) & okno) < nejmene:
                return False
        return True  # zadne pravidlo neni porusene



    # vystup pro lidi

    def skore(self, prace):
        """Vyssi je lepsi: splnene preference minus rozdil mezi nejvic a nejmene vytizenym lekarem."""
        maska_smen = (1 << self.pocet_smen) - 1  # same jednicky na bitech smen, bity dnu se nepocitaji
        sluzby = [pocet_bitu(x & maska_smen) for x in prace]
        # & vybere sluzby, ktere si lekar pral
        splnene = sum(pocet_bitu(prace[lekar] & maska) for lekar, maska in self.preference)
        return splnene - (max(sluzby) - min(sluzby))

    def nazvy_smen(self):
        """Nazvy jako 'po 1 den' a 'po 1 noc'."""
        od = self.nastaveni["od"]
        return [f"{DNY[den_v_tydnu(den, od)]} {den + 1} {smena}" for den in range(self.dny) for smena in SMENY]

    def citelne(self, prace):
        """Pro kazdou smenu text se jmeny lekaru."""
        smeny = []
        for slot in range(self.pocet_smen):
            # podminka: ma lekar nastaveny bit teto smeny?
            smeny.append(", ".join(jmeno for lekar, jmeno in enumerate(self.lekari) if prace[lekar] >> slot & 1))
        return smeny
