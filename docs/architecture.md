# BlipFalk – mätmodell och gränssnitt

## Från adapter till observation

`BluetoothBackend` i [base.py](../src/blipfalk/bluetooth/base.py) har asynkrona `probe()`, `start(adapter, mode, emit)` och `stop()` samt en explicit flagga `simulated`. Backend skickar en fryst `Observation` per RSSI-händelse. Tiden är lokal monoton tid i sekunder. På Linux används CLOCK_BOOTTIME, som även räknar vila. Enhetslistan hålls i minne. En manuellt vald identifierare får en egen följningsserie. Ett aktivt test har en separat tidsbas, filter och provserie per steg.

- **Passiv BLE.** [Bleak på Linux](https://bleak.readthedocs.io/en/latest/backends/linux.html) registrerar monitor via BlueZ. Vi kontrollerar or_patterns och söker flaggbyten 0–7. En annons utan sådana flaggor kan missas. Det finns ingen automatisk upptrappning.
- **Aktiv BLE.** BleakScanner begär DuplicateData för annonsdata och ett RSSI-filter på −127 dBm, lägsta giltiga gräns. I [BlueZ 5.88](https://github.com/bluez/bluez/blob/5.88/src/adapter.c#L7368-L7372) krävs ett närhetsfilter för att undvika [standardtröskeln på 8 dB](https://github.com/bluez/bluez/blob/5.88/src/device.c#L6941-L6977). Detta är ett tillfälligt filter för skanningsklienten. Det ger ingen garanti om antalet mätningar.
- **Klassisk discovery.** Egen D-Bus-anslutning och [Adapter1](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Adapter.rst) med transport bredr och RSSI-gräns −127 dBm. Endast vår egen session stoppas. Namn och telefonikon kan komma efter RSSI. Metoden `label()` uppdaterar dessa uppgifter oberoende av styrkans tidsstämpel.
- **Tidigare parkoppling** är ett filter på Device1.Paired. Appen anropar aldrig Pair, Connect eller GATT. Annonserat namn, UUID-lista, tillverkarfält och TX kommer från BlueZ och kan vara ofullständiga eller cachade. Tillverkarnamnen är en liten lokal uppslagstabell. Övriga ID visas i hex.

Delad discovery gör att det faktiska radioläget inte kan garanteras. Observationer kräver ett RSSI-fält i InterfacesAdded eller PropertiesChanged från vald adapter. Vi räknar inte gammal RSSI vid rena namnändringar. Upprepade lika styrkor vid olika tidpunkter är giltiga. Någon säker mappning mellan radiosändning och D-Bus-händelse finns inte.

Qt driver en kort icke-blockerande asyncio-iteration via timer var 12 ms. Status och adapteruppslag hanteras asynkront. Export går i en separat arbetstråd. Vid avslut avbryts uppgifter, ljudström och skanning stängs och påbörjad filskrivning får slutföras. En simulering väljs genom startargumentet och byter aldrig till hårdvara. Slumpfrö styr seriens ordning och värden. Verklig schemaläggning påverkar tiderna.

## Signal

Från 0.2.0 är **Adaptiv** förvalt. Filtret mäter hur långt de två senaste råvärdena ligger på samma sida om föregående skattning. Det mindre av avstånden ger ett mått på samstämmighet, noll om värdena ligger på olika sidor. Vikten för nya observationer är 1 − exp(−k Δt / fönster). Mellan 2 och 6 dB samstämmighet växer k linjärt från 1,2 till 12. Förändringen före viktning begränsas till det större av 3 dB och dubbla samstämmigheten. Luckor tömmer fönstret även för detta filter.

För Adaptiv beräknas trenden med regression på det filtrerade värdet plus två tredjedelar av skillnaden till råvärdet, begränsat till ±2 dB korrigering per prov. Det minskar fördröjningen vid vändningar. Själva styrkevärdet, rådata och statistiken får ingen sådan korrigering. Övriga metoder använder filtrerade värden direkt i regressionen.

Varje nytt accepterat prov för den valda signalen skickar en Qt-signal direkt till den synliga mätaren. Den har 16 återanvändbara pulspunkter som lyser i 300 ms. Vid mycket täta skurar återanvänds punkterna. Provserien och räknaren påverkas inte av skärmens uppdateringstakt.

Råvärde, glidande medel och median använder faktiska prov. EMA använder vikten 1 − exp(−3 Δt / fönster). Det skalära Kalmanfiltret har startvarians 16, processbrus 12 Δt / fönster och mätvarians 9. Parametrarna är prototypvärden utan telefonkalibrering. Grundvärden för trend är 4 s, minst 4 prov och minst 1 s tidsspann. Tröskeln är ±1 dB/s. En etablerad trend släpper under 60 % av tröskeln. Nivågränserna har 2 dB hysteres totalt. Fem sekunder utan observation ger förlorad signal och tyst ljud. Återkomst startar om filter och regression.

Vid utebliven RSSI och färska uppdateringar av ManufacturerData eller ServiceData för vald adress visas **Väntar på RSSI**. Bara tidpunkten för senaste dataändring används för denna status. Inga extra RSSI-prov skapas och den gamla signalstyrkan får inte hålla ljudet eller trenden vid liv. Saknas båda typerna av uppdateringar visas **Förlorad signal**. Följningen av samma adress fortsätter i båda fallen.

Intervall är genomsnittlig tid mellan observationer. Längsta luckan omfattar även start och slut utan signal. Frekvens är antal observationer dividerat med aktiv mättid. Variationen är populationsstandardavvikelse för råa värden. Median och övrig statistik kommer från rådata. Diagrammet kan glesa ut långa serier för visning. CSV och JSON innehåller samtliga testprov med tid relativt respektive steg. Paus i diagrammet fryser bara vyn. Paus i testet räknas bort och bryter filterhistoriken.

Appen använder standardbibliotekets statistik och filer. SQLite och NumPy behövdes inte för dessa datamängder. Ingen automatisk databas över omgivande enheter skapas.

## Jämförelse av signaler

**Hitta rätt signal** använder tre manuellt startade mätfönster på 12 s för BLE och 45 s för glesare klassisk discovery. Varje adress i aktuellt parkopplingsläge får en tillfällig frekvenstabell per RSSI-nivå. Endast antal, median och kvartilgränser behålls mellan stegen. Ingen tidsserie skapas för andra adresser. Jämförelsen försvinner vid stängning, nytt försök, val av signal eller skanningsstopp och ingår aldrig i logg eller rapport.

Varje steg kräver minst fyra nya prov med minst tre sekunder mellan första och sista. Båda närmedianerna måste ligga minst 8 dB över medianen längre bort. Dessutom ska den nedre kvartilen för båda närmätningarna ligga över den övre kvartilen längre bort. Gränserna är försiktiga tumregler för denna jämförelse. Identitetsstatus och vald adress ändras aldrig av resultatet.

## Framtida stöd

**Windows** kan implementeras med ett eget backend för Bleak/WinRT, där skanningsläge och status rapporteras efter vad plattformen faktiskt stöder. Importera Linuxmodulen endast på Linux. Validera monotona tider, avbrytbarhet, adresslivslängd, dubbletter och den lokala ICO-filen på en fysisk Windows-dator innan stöd deklareras.

**Android och ESP32** kan använda en framtida lokal adapter som levererar samma observationer från exempelvis USB i JSON Lines. Förhandla protokollversion och kapacitet först. Använd sessionslokalt ID, relativa tidsstämplar, RSSI i dBm, källa och valfria metadata. Låt mottagaren hantera luckor, sessionsbyte och enhetsval och håll klockor från olika källor åtskilda. En sådan klient är inte ett krav för S24-provet och ingår inte i prototypen.
