# BlipFalk – verifiering 29 december 2026

## Dator och radio

Omarchy 4.6.3, Linux 7.3.11-1-omarchy, Hyprland 0.57.2, Wayland, BlueZ 5.88, PipeWire 1.6.12 och uv 0.13.12. System-Python var 3.14.10. Projektet kördes med CPython 3.13.16, Qt/PySide6 6.12.1, Bleak 3.1.0 och dbus-fast 5.2.0.

I sandlådan fanns systembussens socket och hci0 i sysfs, men bussanslutningen nekades med EPERM. En separat läskontroll utanför sandlådan, följd av BlipFalks eget diagnostikkommando utan grafisk session, visade en aktiv Bluetooth-tjänst, fungerande D-Bus och **hci0 med Powered=false**. Roller central och peripheral rapporterades. AdvertisementMonitorManager1 var inte exponerat vid kontrollen. Stöd efter påslag är okänt.

[Wayland-fönster med avstängd radio](screenshots/wayland.png) öppnades på datorn. Inga Bluetooth- eller Hyprland-inställningar ändrades. Appen växlade inte över till simulering. Startaren installerades för det lokala kontot. .desktop-filen klarade desktop-file-validate och terminalkommandot svarade med BlipFalk 0.1.0. Qt-portalens inledande varning om saknat app-ID upphörde efter installation.

**Inga fysiska RSSI-observationer för en S24 samlades in.** BLE, BR/EDR, adressrotation, låst skärm, fysisk förflyttning, parkopplad jämförelse och urkoppling under aktiv fysisk skanning återstår. Ljudets vågform, intervall och tystnad vid stopp testades i kod. Hörbar uppspelning via den fysiska ljudutgången återstår.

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
