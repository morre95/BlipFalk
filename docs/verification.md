# BlipFalk – verifiering 29 december 2026

## Fysisk provning på laptop

- [x] Användaren har provat BlipFalk på sin laptop och uppger att appen fungerar bra.
- [x] Användaren uppger att alla tester har genomförts och att export har begärts på laptopen. Sökningen i hemkatalogen hittade endast projektets exempelrapporter.

Det finns ännu inga rapporter här som visar vilken signal som följdes, skärmläge eller träffsäkerhet vid rörelse på laptopen. [Checklistan för laptopprovet](laptop.md#checklista-för-fysisk-provning) skiljer genomförda försök från godkända resultat. Den stationära datorns mätningar redovisas separat.

## Rapportexport i 0.2.1

I en lokal reproduktion avbröts exporten om appen stängdes innan skrivuppgiften hunnit starta. Orsaken till de saknade laptoprapporterna är fortfarande okänd. Nu inväntas en begärd export under normal avstängning. Testerna kontrollerar alla tre filer vid omedelbart avslut, mappval med och utan XDG-inställning, synligt skrivfel, nytt exportförsök och att mappen kan öppnas efter testbyte.

## Sökläge och inställningar i 0.2.0

75 automatiska tester passerade. Qt-testet kontrollerar bland annat sex inkommande prov mellan två vyuppdateringar, helskärm och återgång, markeringar med M och F samt att tangenttryck i ett textfält och under paus lämnar rörelseprovet orört. Ändringar i filter och mätfönster provades via gränssnittet. Ny instans av kontrollern läste sparade inställningar utan att återskapa ett enhetsval, en aktiv skanning, aktiverat ljud eller parkopplingsläget.

[Sökläget](screenshots/search.png) provades med simulerad radio. En simulerad tidslucka på 60 s avbröt följningen innan nästa observation togs emot. Ett separat simulerat adapterbortfall avbröt skanning och labbtest.

På den stationära datorn rapporterade Qt 40 000 µs bearbetat ljud utan fel för en kort testpuls vid fem procents appvolym. Första öppningen av ljudströmmen tog omkring 0,56 s. Förhandslyssningens tidsgräns börjar därför efter öppningen. Kontroll av hörbarheten på laptopen återstår.

### Reproducerbar filterjämförelse

Kör `uv run python scripts/compare_filters.py`. För varje frekvens används samma 32 frön per filter. Varje simulerat rörelseprov varar i 60 s med växlingar efter 20 och 40 s, en förändring på 1,7 dB/s och normalfördelat brus med standardavvikelse 2 dB före avrundning. I ett separat stillastående prov räknas andelen observationer som visar Starkare eller Svagare. Alla metoder använde standardfönstret 4 s och identifierade förväntad huvudtrend på 96 av 96 sträckor i denna modell.

| Prov/s | Tid till väntad trend efter vändning, EMA | Adaptiv | Falsk trend i vila, EMA | Adaptiv |
|---|---:|---:|---:|---:|
| 2 | 4,50 s | 4,00 s | 2,2 % | 2,9 % |
| 4 | 4,25 s | 3,75 s | 2,0 % | 1,6 % |
| 8 | 4,38 s | 3,75 s | 1,8 % | 0,8 % |

Tiderna är medianer över 64 vändningar per rad och filter. Vid två prov per sekund gav Adaptiv fler felutslag i vila. Underlaget är syntetiskt och säger inget om telefonens synlighet eller mottagarens faktiska prestanda.

## Svag signal och kontroll av telefonens adress

I en kort fysisk kontroll låg medianen för den valda signalen på −93 dBm direkt från BlueZ och −93,1 dBm efter standardfiltret. Med telefonens Bluetooth-sida öppen syntes en separat publik adress med telefonikon och modellnamn under delad discovery med klassisk sökning. Adressens slut stämde med användarens kontroll i telefonen. Med låst skärm gav den adressen inga nya värden under 22 s klassisk sökning följt av 22 s aktiv BLE. Testet gjordes med ofullständig extern antennanslutning. Den korta mätningen avgör inte om en låst mobil går att hitta med fungerande antenn eller i andra miljöer.

Den nya jämförelsevyn i Qt tog emot 26 RSSI-observationer under ett 12-sekunderssteg med fysisk aktiv BLE. Den väntade sedan på nästa manuella steg. Ingen adress valdes och ingen följningsserie skapades. Stängning frigjorde skannern. Rörelsemönstret nära, långt bort och nära igen har kontrollerats med syntetiska mätdata. 59 automatiska tester passerade, liksom Ruff-kontrollerna och paketbygget.

## Uppföljning av återkommande signalbortfall

Med **hci0 påslagen** var BlueZ 5.88 aktiv och monitorstöd för passiv BLE saknades fortfarande. Under 65 s av pågående discovery rapporterade D-Bus 12 RSSI-uppdateringar och 419 uppdateringar av tillverkar- eller tjänstedata utan RSSI. Två adresser hade luckor på 22,12 respektive 22,29 s mellan RSSI-värden trots fortsatta datauppdateringar. Inga ändringar av Powered eller Discovering observerades under perioden.

Två efterföljande körningar av Linux-backenden på cirka 60 s vardera använde samma tre observerade, oparade adresser. Första körningen använde det tidigare filtret. Den andra lade till [ett uttryckligt RSSI-villkor](architecture.md) i Aktiv BLE. Samma adress jämfördes bara med sig själv. Inga adresser eller namn sparades.

| Aktiv BLE | RSSI-observationer | Ändring under 8 dB, inklusive lika värden | Luckor ≥ 5 s mellan observationer |
|---|---:|---:|---:|
| Tidigare filter | 19 | 0 | 2 |
| Med RSSI ≥ −127 dBm | 524 | 519 | 1 |

Detta är sammanlagda observationer från flera enheter. Proven gjordes i följd med delad BlueZ-discovery och utgör ingen kontrollerad jämförelse av gång och stillastående. En återstående lucka var 10,65 s. Ett separat prov med den uppdaterade Qt-skannern gav 576 observationer från fyra adresser på 89,54 s. Den längsta tystnaden mellan två observationer i hela flödet var 3,58 s. En enskild adress hade en lucka på 7,91 s medan andra fortsatte rapportera. Mätningen avslutades rent.

**Slutsats.** RSSI-filtreringen förklarar många glesa uppdateringar. Kvarvarande luckor kan uppstå för enskilda adresser. Detta försök kontrollerade varken telefonens identitet eller hur rörelse påverkar just telefonen. Appens tidsgräns för gammal signal är fortfarande 5 s som standard. Vid detta tillfälle passerade 52 tester och Ruff, inklusive kontroll av att annonsdata aldrig förnyar styrkevärdet.

## Ursprunglig verifiering med avstängd radio

Omarchy 4.6.3, Linux 7.3.11-1-omarchy, Hyprland 0.57.2, Wayland, BlueZ 5.88, PipeWire 1.6.12 och uv 0.13.12. System-Python var 3.14.10. Projektet kördes med CPython 3.13.16, Qt/PySide6 6.12.1, Bleak 3.1.0 och dbus-fast 5.2.0.

I sandlådan fanns systembussens socket och hci0 i sysfs, men bussanslutningen nekades med EPERM. En separat läskontroll utanför sandlådan, följd av BlipFalks eget diagnostikkommando utan grafisk session, visade en aktiv Bluetooth-tjänst, fungerande D-Bus och **hci0 med Powered=false**. Roller central och peripheral rapporterades. AdvertisementMonitorManager1 var inte exponerat vid kontrollen. Stöd efter påslag är okänt.

[Wayland-fönster med avstängd radio](screenshots/wayland.png) öppnades på datorn. Inga Bluetooth- eller Hyprland-inställningar ändrades. Appen växlade inte över till simulering. Startaren installerades för det lokala kontot. .desktop-filen klarade desktop-file-validate och terminalkommandot svarade med BlipFalk 0.1.0. Qt-portalens inledande varning om saknat app-ID upphörde efter installation.

**Inga fysiska RSSI-observationer för en bekräftad S24 samlades in.** BR/EDR, adressrotation, låst skärm, fysisk förflyttning, parkopplad jämförelse och urkoppling under aktiv fysisk skanning återstår. Ljudets vågform, intervall och tystnad vid stopp testades i kod. Hörbar uppspelning via den fysiska ljudutgången återstår.

## Simulerade femminutersprov

Båda körningarna använde riktig Qt-tid, simulerad radio, scenariot Närmande och frö 24. Scenariot tränar signalvisningen och följer ingen fysisk mobil. Identiteten lämnades obekräftad.

| Prov | Tid | Provantal | Frekvens | Längsta lucka | Slutålder | Resultat |
|---|---|---|---|---|---|---|
| 1 | 300 s | 1 119 | 3,73/s | 0,284 s | 0,230 s | INCONCLUSIVE |
| 2 | 300 s | 1 110 | 3,70/s | 0,321 s | 0,019 s | INCONCLUSIVE |

[JSON från första körningen](example/blipfalk.json) och [HTML renderad från samma data](example/blipfalk.html) visar hela provserien och diagrammet. HTML öppnades i en temporär Chromium-profil och [granskades visuellt](screenshots/report.png). Schemaläggningen gör att antalet prov kan skilja sig även med samma frö.

Första versionens standardexekverare väntade 300 s vid avslut efter export i den begränsade miljön. Ett isolerat test bekräftade att sandlådan nekade sändning på en lokal socketpair. Exporten har nu en egen arbetstråd. Andra femminuterskörningen avslutade utan väntan eller varning. Efter ytterligare förenkling av återkopplingen från tråden verifierades samma arbetsflöde i Qt-testet med framflyttad testtid.

## Reproducerbara kontroller

- `uv sync`, `uv run blipfalk`, `uv run blipfalk --simulate`, `uv run blipfalk --diagnostics`, `uv run blipfalk --verbose` och `uv run blipfalk --version` kördes. GUI-kommandona provades i Wayland med automatisk skärmbild och avslut.
- `uv run pytest` gav 51 godkända testfall. `uv run ruff check .` var rent. En wheel byggdes och kontrollerades för QML, typsnitt, ikon och startpunkt.
- Qt-testet skickar riktiga klick och tangenttryckningar till Qt Quick. Det byter filter, skannar, väljer en signal, följer, startar och pausar labbet, exporterar, aktiverar öppningsknappen, ändrar fönsterstorlek och stänger. Testet läser filen via en ersättare för webbläsaranropet. Operativsystemets val av standardwebbläsare är separat från Chromium-kontrollen.
- Testerna för Linux simulerar BlueZ-meddelanden och kontrollerar bland annat transportval, inga observationer från gamla värden och städning vid stopp. Det verifierar programlogik, medan radiobeteendet kräver fysisk provning.
- [1024 × 700](screenshots/dashboard-1024.png), [1280 × 800](screenshots/dashboard-1280.png) och [1440 × 900](screenshots/dashboard-1440.png) kontrollerades under dynamisk storleksändring. En extra körning med QT_SCALE_FACTOR=2 gav 2560 × 1600 för standardfönstret. [Skanner](screenshots/scanner.png), [testguide](screenshots/lab.png), [diagnostik](screenshots/diagnostics.png) och [inställningar](screenshots/settings.png) dokumenterar samma prototyp.
- För nya bilder kan du köra `uv run python scripts/screenshots.py /tmp/blipfalk-bilder --preview`. Byt till `--full` för ett femminutersprov i realtid. Skriptet använder en temporär XDG-katalog som tas bort vid avslut.
