# Plánovač směn v malé nemocnici

Okenní aplikace v Pythonu, která sestaví rozpis denních a nočních služeb lékařů. Uživatel naklikne lékaře, počet lékařů na směně a pravidla, například kdo kdy nemůže nebo kdo s kým nesmí sloužit. Program pak několika procesy zároveň prohledá možnosti a ukáže nejlepší rozpisy.

![Okno aplikace](doc/okno.png)

## Co umí

- najít všechny rozpisy, zadaný počet, nebo hledat po určený čas
- ukazovat práci každého procesu, pozastavit ji, obnovit a začít znovu
- uložit každému lékaři jeho služby jako soubor do kalendáře
- uložit rozpisy do tabulky pro Excel a průběh do záznamu, který zůstane i po pádu

## Spuštění

Potřebuješ Python 3.8 nebo novější z python.org, při instalaci zaškrtni „Add python.exe to PATH“. Nic dalšího se neinstaluje.

- Windows: dvojklik na `bin/planovac.bat`
- jinak: ve složce projektu `python src/main.py`

Na vyzkoušení stiskni **Načíst**, vyber `v01.txt` ze složky `config` a dej **Start**. Vyjdou 4 rozpisy.

## Dokumentace

Autor, návod, konfigurace, architektura, testy a známá omezení jsou v souboru [doc/dokumentace.md](doc/dokumentace.md).

Školní projekt do předmětu PV, 2027. Vznikl s pomocí nástroje AI (Claude).
