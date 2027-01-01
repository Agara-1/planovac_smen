"""Hledani rozpisu: backtracking (zkus tym, zkontroluj pravidla, pokracuj, pripadne se vrat)."""


class Zastaveno(Exception):
    """Vyvola ji tik(), kdyz se ma hledani okamzite opustit z libovolne hloubky rekurze."""


def hledej(uloha, prace, hloubka, cil, tik=lambda: None):
    """Postupne vraci vsechna pripustna obsazeni prvnich cil smen z uloha.poradi.

    prace[lekar] = bity jeho sluzeb, hloubka = kolik smen uz je obsazeno.
    """
    # konec rekurze: vsechny pozadovane smeny jsou obsazene, mame reseni
    if hloubka == cil:
        yield prace  # vrati jedno reseni a pocka, az si nekdo rekne o dalsi
        return

    slot = uloha.poradi[hloubka]  # ktera smena je ted na rade
    volne = sum(1 << s for s in uloha.poradi[hloubka + 1:])  # maska smen, ktere jeste zbyvaji

    for tym in uloha.tymy[slot]:  # zkusi postupne kazdy mozny tym
        tik()  # pocita kroky a obcas zkontroluje pauzu a stop
        nove = prace[:]  # kopie, takze pri navratu neni co vracet zpet
        for lekar in tym:
            nove[lekar] |= uloha.bity_smeny[slot]  # | prida lekari tuto smenu
        # kdyz je pravidlo porusene, cela vetev se preskoci a zkusi se dalsi tym
        if uloha.pripustne(slot, nove, volne):
            # funkce zavola sama sebe pro dalsi smenu a preda dal vse, co najde
            yield from hledej(uloha, nove, hloubka + 1, cil, tik)


def rozdel(uloha, kolik):
    """Rozdeli hledani na aspon kolik nezavislych ukolu. Ukol = zacatek rozpisu (hloubka, prace)."""
    ukoly = []
    # zkousi obsadit 0, 1, 2... prvnich smen, dokud neni zacatku rozpisu dost
    for hloubka in range(uloha.pocet_smen + 1):
        # na zacatku nema nikdo zadnou sluzbu, proto same nuly
        ukoly = list(hledej(uloha, [0] * len(uloha.lekari), 0, hloubka))
        if len(ukoly) >= kolik or not ukoly:  # staci, nebo zadny zacatek neexistuje
            break
    return hloubka, ukoly
