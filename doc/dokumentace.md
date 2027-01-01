# Dokumentace: Plánovač směn v malé nemocnici

| | |
|---|---|
| Autor | Michal Sakal, třída C4c |
| Kontakt | sakal@spsejecna.cz |
| Škola | SPŠE Ječná |
| Datum vypracování | 1. 1. 2027 |
| Typ | školní projekt do předmětu PV |

![Okno aplikace](okno.png)

## Obsah

1. [Spuštění](#spuštění)
2. [Ovládání](#ovládání)
3. [Specifikace požadavků](#specifikace-požadavků)
4. [Konfigurace](#konfigurace)
5. [Architektura](#architektura)
6. [Běh aplikace](#běh-aplikace)
7. [Výstupy a datové formáty](#výstupy-a-datové-formáty)
8. [Chybové stavy](#chybové-stavy)
9. [Testování a zhodnocení](#testování-a-zhodnocení)
10. [Verze a známá omezení](#verze-a-známá-omezení)
11. [Závislosti](#závislosti)
12. [Licence a autorství](#licence-a-autorství)

## Spuštění

**Co je potřeba:** Python 3.8 nebo novější s modulem tkinter. Instalace z python.org ho pro Windows obsahuje. Při instalaci zaškrtni „Add python.exe to PATH“. Nic dalšího se neinstaluje.

**Ověření:** v příkazovém řádku napiš `python --version`. Musí se vypsat verze.

**Složky** musí vypadat takto:

```
planovac/
  README.md                 krátký popis a spuštění
  bin/planovac.bat          spuštění dvojklikem
  config/                   ukázková zadání v01, vt2, vu3, o4v, r5x
  doc/dokumentace.md        tato dokumentace
  doc/napoveda.txt          text okna Pomoc
  doc/okno.png, formular.png
  src/                      zdrojové kódy, spouští se main.py
  test/test_planovac.py     automatické testy
```

**Spuštění bez vývojového prostředí**

- Windows: dvojklik na `bin/planovac.bat`
- jinak: ve složce `planovac` příkaz `python src/main.py`

**Spuštění v PyCharmu:** pravým na `src/main.py` a Run.

**První výpočet**

1. Stiskni **Načíst** a vyber `v01.txt` ze složky `config`.
2. Stiskni **Start**. Vyjdou 4 řešení.
3. Šipkami `<` a `>` listuj mezi rozpisy.
4. Dvojklikem na řádek tabulky otevři formulář, něco změň a stiskni **Restart**. Počítá se podle nového zadání.

**Když to nejde**

| Problém | Řešení |
|---|---|
| `Python was not found` nebo `python` není rozpoznán | `planovac.bat` hledá Python i v obvyklých složkách instalace. Když ho nenajde, není nainstalovaný: nainstaluj ho z python.org a zaškrtni Add to PATH |
| `No module named 'uloha'` | soubory `.py` nejsou společně ve složce `src` |
| `No module named 'tkinter'` | v instalaci Pythonu chybí tcl/tk, doplň ho přes Modify |
| Načíst neukazuje soubory | chybí složka `config` vedle `src` |

## Ovládání

![Formulář pravidla](formular.png)

| Tlačítko | Co udělá |
|---|---|
| Nové | připraví základ zadání, stačí přidat lékaře |
| Načíst, Uložit | otevře nebo uloží zadání jako textový soubor |
| + Přidat | nabídka všech typů řádků, otevře formulář, ve kterém se údaj nakliká nebo napíše |
| Upravit (nebo dvojklik) | otevře vyplněný formulář vybraného řádku |
| Smazat | odstraní vybrané řádky, víc jich jde vybrat s klávesou Ctrl |
| Start | zahájí hledání podle zadání v okně |
| Pauza, Resume | pozastaví a obnoví pracovníky |
| Restart | ukončí výpočet a začne znovu s aktuálním zadáním |
| Ukázat výsledky, `<`, `>` | i během výpočtu ukáže nejlepší dosud uložené rozpisy |
| Do kalendáře | zeptá se na datum prvního dne a každému lékaři uloží soubor s jeho službami |
| Pomoc | návod, popis tlačítek a příklady všech řádků |
| Konec (i křížek) | ukončí všechny procesy a zavře okno |

Pod tabulkou zadání se po každé změně ukáže, jestli je zadání v pořádku, nebo co v něm chybí.

## Specifikace požadavků

Zadavatelem je malá nemocnice, uživatelem vedoucí lékař, který plánuje směny.

| Označení | Požadavek |
|---|---|
| P1 | Uživatel naklikáním nebo textem popíše lékaře, obsazení směn a pravidla. Do kódu nezasahuje. |
| P2 | Program najde všechny rozpisy (VSE), přesně N rozpisů (LIMIT), nebo hledá po daný čas (TIMEOUT). |
| P3 | Hledání běží v několika procesech zároveň, jejich počet volí uživatel. |
| P4 | Během výpočtu jde zjistit stav, pozastavit, pokračovat, začít znovu a okamžitě skončit. |
| P5 | Po startu se nic nepočítá, čeká se na uživatele. |
| P6 | Průběh se zapisuje na disk, aby šel zkoumat i po pádu programu nebo systému. |
| P7 | Žádný rozpis se nenajde dvakrát a žádný se nevynechá. |

```mermaid
flowchart LR
  U((Uživatel)) --> A[sestavit zadání]
  U --> B[spustit výpočet]
  U --> C[sledovat, pozastavit, obnovit]
  U --> D[prohlížet rozpisy]
  U --> E[uložit služby lékařů do kalendáře]
```

## Konfigurace

Řádky vytvoří formuláře, nebo je lze psát ručně. Jeden řádek je jeden údaj nebo pravidlo ve tvaru `typ klíč=hodnota klíč=hodnota`. Za `#` je poznámka. Jména a hodnoty nesmí obsahovat mezeru (lze psát `Jan_Novak`).

| Řádek | Význam | Příklad |
|---|---|---|
| nastaveni | viz další tabulka | `nastaveni dny=7 rezim=LIMIT limit=10` |
| lekar | jeden nebo víc lékařů a jejich atestace | `lekar jmeno=Adam,Eva kval=chirurgie` |
| obsazeni | kolik lékařů je na směně, pozdější řádek přepíše dřívější | `obsazeni smena=den dny=vikend pocet=2` |
| nesmi | kdy lékař nemůže | `nesmi kdo=Barbora dny=po krome=22` |
| kvalifikace | aspoň min lékařů s atestací na směně | `kvalifikace kval=chirurgie min=1` |
| spolu_ne | z uvedených smí být na směně nejvýš jeden | `spolu_ne kdo=Eva,Filip dny=vsedni` |
| jen_s | slouží jen s někým z uvedených | `jen_s kdo=David s=Adam,Gabriela` |
| pocet | nejméně a nejvíc služeb za den, tyden nebo obdobi | `pocet kdo=David min=2 za=tyden` |
| po_sobe | nejvíc dní (nebo daných směn) za sebou | `po_sobe kdo=Gabriela smena=noc max=1` |
| po_smene | po směně nesmí druhý den nastoupit | `po_smene kdo=* smena=noc nesmi=den` |
| preferuje | nezávazné přání, ovlivní pořadí a skóre | `preferuje kdo=Ivan smena=noc` |

Společné klíče: `kdo` je seznam jmen nebo `*` (všichni). `smena` je `den`, `noc`, bez ní platí obě. `dny` je seznam z: `po ut st ct pa so ne`, `vsedni`, `vikend`, číslo dne v období (`22`) nebo rozsah (`8-14`), bez něj platí všechny. `krome` dny ubere.

| Klíč v nastaveni | Hodnoty | Výchozí |
|---|---|---|
| dny | délka období, celé číslo od 1 | 7 |
| od | první den období, po až ne | po |
| procesy | počet výpočetních procesů, ideálně počet jader | 4 |
| rezim | VSE, LIMIT, TIMEOUT | VSE |
| limit | počet řešení pro LIMIT | 10 |
| timeout | sekundy pro TIMEOUT, pauza se nepočítá | 60 |
| ulozit | kolik řešení uloží každý proces, ostatní jen počítá | 1000 |

Skóre rozpisu = počet splněných přání minus rozdíl služeb mezi nejvíc a nejméně vytíženým lékařem. Řadí se podle něj jen uložené rozpisy.

## Architektura

```mermaid
flowchart LR
  main[main.py: okno] --> uloha[uloha.py: konfigurace a pravidla]
  main --> formulare[formulare.py: formuláře]
  main --> vzhled[vzhled.py: barvy a styl]
  formulare --> uloha
  formulare --> vzhled
  main --> vypocet[vypocet.py: procesy a synchronizace]
  main --> kalendar[kalendar.py: export do kalendáře]
  kalendar --> uloha
  kalendar --> ics[(vystupy: jmeno.ics)]
  vypocet --> hledani[hledani.py: backtracking]
  vypocet --> disk[(vystupy: prubeh.log, reseni_N.csv)]
```

Pravidla používají myšlenku vzoru Strategy: typ řádku určí metodu, která ho zpracuje. Nové pravidlo = řádek v `KLICE`, jedna metoda a název v `NAZVY`. Formulář vznikne sám z klíčů daného typu. Hledání je generátor (vzor Iterator).

**Pravidla se převádějí na dva tvary.** Pravidla o týmu (nesmi, kvalifikace, spolu_ne, jen_s) předem vyškrtnou nevyhovující týmy. Pravidla o lékaři (pocet, po_sobe, po_smene) se převedou na tvar „v této skupině směn má mít min až max služeb“. Hledání tak zná jen jednu kontrolu.

| Primitivum | K čemu je | Co by se stalo bez něj |
|---|---|---|
| Event `bezi` | pauza, pracovníci na něm spí | pauza by nešla, nebo by čekání vytěžovalo procesor |
| Event `stop` | společné ukončení | ostatní by po nalezení N řešení počítali dál |
| Value `dalsi` se zámkem | výdej čísla úkolu | dva procesy by dostaly stejný úkol |
| Lock `zamek_limitu` | nedělitelné „zkontroluj a přičti“ | řešení by mohlo být víc než N |
| Lock `zamek_logu` | jeden zapisující do logu | řádky by se mohly promíchat |
| Array bez zámku | statistiky, každý píše jen do své buňky | se zámkem by se procesy zbytečně brzdily |

Procesy jsou použity místo vláken, protože v běžném Pythonu dovolí GIL vykonávat kód Pythonu jen jednomu vláknu najednou. Vlákno je použito jen na dozorce, který většinou spí.

## Běh aplikace

```mermaid
sequenceDiagram
  actor U as Uživatel
  participant O as Okno
  participant V as Výpočet
  participant P as Pracovníci
  U->>O: Start
  O->>V: Uloha, rozdělení na úkoly
  V->>P: spuštění procesů
  loop dokud jsou úkoly
    P->>P: vezmi číslo úkolu pod zámkem, hledej, ulož řešení
  end
  O->>V: každých 200 ms stav
  P-->>V: procesy skončily
  V->>V: dozorce zapíše KONEC
  O->>U: nejlepší rozpisy
```

```mermaid
stateDiagram-v2
  [*] --> Připraveno
  Připraveno --> Počítá: Start
  Počítá --> Pauza: Pauza
  Pauza --> Počítá: Resume
  Počítá --> Hotovo: vše prohledáno, limit, timeout
  Počítá --> Počítá: Restart
  Pauza --> Počítá: Restart
  Hotovo --> Počítá: Start
```

## Výstupy a datové formáty

Každý běh má vlastní složku `vystupy/datum_čas_PID`, proto lze mít spuštěné dva programy najednou.

- `reseni_N.csv`: středník, UTF-8, jde otevřít v Excelu. První sloupec je skóre, další jsou směny se jmény.
- `prubeh.log`: čas, PID a událost (začátek a konec úkolu, pauza, konec). Hlavička obsahuje konfiguraci.
- `kalendare_čas/jméno.ics`: služby jednoho lékaře ve formátu iCalendar (RFC 5545), UTF-8. Každá služba je jedna událost `VEVENT` se začátkem, koncem a názvem. Denní trvá od 7 do 19 hodin, noční od 19 do 7 hodin druhého dne. Časy nemají časové pásmo, kalendář je bere jako místní. Lékař bez služeb soubor nedostane.

**Import a export zadání.** Tlačítka Načíst a Uložit pracují s textovým souborem `.txt` v kódování UTF-8. Jeho řádky popisuje kapitola Konfigurace. Povinný je aspoň jeden řádek `lekar` a jeden `obsazeni`, ostatní jsou nepovinné. Načtení nahradí celé současné zadání a chyba se vypíše pod tabulkou.

## Chybové stavy

| Stav | Chování |
|---|---|
| chyba v konfiguraci | číslo řádku a příčina pod tabulkou, po Start i v okně, běžící výpočet pokračuje |
| rozpis neexistuje | HOTOVO, řešení 0, je potřeba zmírnit nebo smazat některé pravidlo |
| export bez rozpisu, špatné datum nebo jiný den v týdnu | okno s vysvětlením, nic se neuloží |
| havárie pracovníka | závěr „některý proces havaroval, výsledek není úplný“ |
| pád programu nebo systému | v logu chybí KONEC, program na to při dalším startu upozorní |
| chybí pravidlo max=1 za=den | varování před 24 hodinami v kuse |

## Testování a zhodnocení

Automatické testy se spouštějí ve složce `planovac` příkazem `python -m unittest discover test`. Je jich 14 a všechny prošly 1. 1. 2027 na Linuxu s Pythonem 3.12. Ručně byla předchozí verze vyzkoušena na domácím počítači s Windows: naklikání zadání, všechny tři režimy, pauza a pokračování, export do kalendáře. Soubory pro kalendář přečetla i nezávislá knihovna icalendar. Na školním PC zatím neověřeno.

| Ukázka ze zadání | Výsledek |
|---|---|
| V01 | 4 rozpisy, shodné s ručním výčtem |
| VT2 | 4 066 278 rozpisů, souhlasí s nezávislým výpočtem jiným algoritmem |
| VU3 | 10 různých rozpisů |
| O4V | rozpis nalezen |
| R5X | neexistuje: v pátek jsou 2 lékaři na 4 místa |

Úplnost ověřuje i test, který zkrácenou VT2 a týmová pravidla porovná s hrubou silou.

**Zhodnocení požadavků**

| Požadavek | Splněno | Čím je ověřen |
|---|---|---|
| P1 zadání bez zásahu do kódu | ano | pět ukázek ze zadání je jen ve složce `config` |
| P2 tři režimy hledání | ano | testy a ruční zkouška |
| P3 skutečně paralelní výpočet | ano | test běží ve více procesech, tabulka v okně ukazuje jejich PID |
| P4 ovládání během výpočtu | ano | test pauzy, ruční zkouška ostatních tlačítek |
| P5 žádný výpočet po startu | ano | ruční zkouška |
| P6 záznam čitelný po pádu | ano | každý řádek se hned ukládá na disk |
| P7 žádné řešení dvakrát ani vynechané | ano | test porovnává výsledek s hrubou silou |

## Verze a známá omezení

**Verze**

- 1.5 (1. 1. 2027): kratší kód, jeden společný formulář pro všechny řádky, kontrola zadání pod tabulkou.
- 1.4 (1. 1. 2027): export služeb do kalendáře.
- 1.3 (1. 1. 2027): dlouhé funkce rozdělené na kratší, chování stejné.
- 1.2 (1. 1. 2027): zadání se naklikává v tabulce a kalendáři, okno Záznamy, zelený vzhled.
- 1.1 (1. 1. 2027): nový vzhled, formuláře pro zadání, okno Pomoc.
- 1.0 (1. 1. 2027): první verze.

**Známá omezení**

- Směny jsou jen denní a noční. Pravidla typu „aspoň dva volné víkendy“ nelze zapsat.
- Týmy se generují předem, takže velké počty (například 10 lékařů z 30 na směnu) zaplní paměť.
- Začátky směn pro kalendář (7 a 19 hodin) se nastavují jen v kódu, v konstantě `ZACATEK_SMENY`.
- Po pádu se výpočet nedopočítá, začíná se znovu.
- Kdyby někdo násilně ukončil pracovníka přesně ve chvíli, kdy drží zámek, ostatní by na něj čekali. Konec a Restart je po 2 sekundách ukončí.
- Program nehlídá zákoník práce, jen zadaná pravidla. Ivan z O4V tak může sloužit 28 nocí po sobě, dokud se nepřidá `po_sobe kdo=* max=5`.

## Závislosti

Aplikace nepoužívá žádné knihovny třetích stran, externí služby, databázi ani síť. Potřebuje jen Python 3.8 nebo novější a jeho standardní knihovnu:

| Modul | Použití |
|---|---|
| multiprocessing, threading | procesy, zámky, události, dozorce |
| tkinter | okno |
| csv, os, glob, signal, time, datetime | soubory, záznamy, čas |
| itertools, random | tvorba a zamíchání týmů |
| ctypes | ostré písmo na Windows |

## Licence a autorství

- Školní projekt, pravidla plánování jsou modelová. Použití mimo výuku jen se souhlasem autora.
- Python a jeho standardní knihovna jsou pod licencí PSF.
- Zdrojové kódy a dokumentace vznikly s pomocí nástroje AI (Claude), což zadání předmětu dovoluje. Obrázky ve složce `doc` jsou snímky této aplikace.
- Projekt neobsahuje převzatý kód, proto nemá složku `lib`.
