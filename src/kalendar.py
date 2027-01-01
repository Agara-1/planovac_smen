"""Neco navic: kazdy lekar dostane soubor se svymi sluzbami, ktery jde otevrit v kalendari."""
import os
from datetime import datetime, timedelta, timezone

from uloha import DNY

ZACATEK_SMENY = [7, 19]  # hodina, kdy zacina denni a nocni smena
DELKA_SMENY = 12         # hodin


def nejblizsi_datum(od):
    """Nejblizsi datum, ktere pripada na den od, treba nejblizsi pondeli. Nabidne se uzivateli."""
    datum = datetime.now()
    while DNY[datum.weekday()] != od:  # weekday vraci 0 pro pondeli, stejne jako poradi v DNY
        datum += timedelta(days=1)
    return datum


def sluzby_lekare(jmeno, smeny, prvni_den):
    """Text souboru iCalendar pro jednoho lekare. smeny = jmena po smenach, sude jsou denni, liche nocni."""
    radky = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Planovac smen//CS"]
    for slot, jmena in enumerate(smeny):
        if jmeno not in jmena.split(", "):
            continue  # tuto smenu ma nekdo jiny
        zacatek = prvni_den + timedelta(days=slot // 2, hours=ZACATEK_SMENY[slot % 2])
        konec = zacatek + timedelta(hours=DELKA_SMENY)  # nocni skonci az druhy den, datum se posune samo
        radky += ["BEGIN:VEVENT",
                  f"UID:{zacatek:%Y%m%dT%H%M}-{jmeno}@planovac",  # jednoznacne oznaceni udalosti
                  f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%S}Z",  # kdy udalost vznikla, format ji vyzaduje
                  f"DTSTART:{zacatek:%Y%m%dT%H%M%S}",
                  f"DTEND:{konec:%Y%m%dT%H%M%S}",
                  f"SUMMARY:{['Denní', 'Noční'][slot % 2]} služba",
                  "END:VEVENT"]
    return "\r\n".join(radky + ["END:VCALENDAR", ""])  # format predepisuje konce radku \r\n


def uloz_kalendare(slozka, lekari, smeny, prvni_den):
    """Ulozi kazdemu lekari, ktery ma aspon jednu sluzbu, soubor jmeno.ics. Vrati novou slozku."""
    # cas v nazvu: dalsi export neprepise predchozi
    cil = os.path.join(slozka, f"kalendare_{datetime.now():%H-%M-%S}")
    os.makedirs(cil, exist_ok=True)
    for jmeno in lekari:
        text = sluzby_lekare(jmeno, smeny, prvni_den)
        if "VEVENT" in text:
            # newline="" = Python nemeni konce radku, na Windows by jinak udelal \r\r\n
            with open(os.path.join(cil, jmeno + ".ics"), "w", encoding="utf-8", newline="") as soubor:
                soubor.write(text)
    return cil
