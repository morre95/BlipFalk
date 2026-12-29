# BlipFalk – mätmodell och gränssnitt

## Från adapter till observation

`BluetoothBackend` i [base.py](../src/blipfalk/bluetooth/base.py) har asynkrona `probe()`, `start(adapter, mode, emit)` och `stop()` samt en explicit flagga `simulated`. Backend skickar en fryst `Observation` per RSSI-händelse. Tiden är lokal monoton tid i sekunder. På Linux används CLOCK_BOOTTIME, som även räknar vila. Enhetslistan hålls i minne. En manuellt vald identifierare får en egen följningsserie. Ett aktivt test har en separat tidsbas, filter och provserie per steg.

- **Passiv BLE.** [Bleak på Linux](https://bleak.readthedocs.io/en/latest/backends/linux.html) registrerar monitor via BlueZ. Vi kontrollerar or_patterns och söker flaggbyten 0–7. En annons utan sådana flaggor kan missas. Det finns ingen automatisk upptrappning.
- **Aktiv BLE.** BleakScanner startar LE-discovery med DuplicateData. Därmed begär appen upprepade dataändringar. BlueZ avgör vilka signaler som faktiskt rapporteras.
- **Klassisk discovery.** Egen D-Bus-anslutning och [Adapter1](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Adapter.rst) med transport bredr. Endast vår egen session stoppas.
- **Tidigare parkoppling** är ett filter på Device1.Paired. Appen anropar aldrig Pair, Connect eller GATT. Annonserat namn, UUID-lista, tillverkarfält och TX kommer från BlueZ och kan vara ofullständiga eller cachade. Tillverkarnamnen är en liten lokal uppslagstabell. Övriga ID visas i hex.

Delad discovery gör att det faktiska radioläget inte kan garanteras. Observationer kräver ett RSSI-fält i InterfacesAdded eller PropertiesChanged från vald adapter. Vi räknar inte gammal RSSI vid rena namnändringar. Upprepade lika styrkor vid olika tidpunkter är giltiga. Någon säker mappning mellan radiosändning och D-Bus-händelse finns inte.

Qt driver en kort icke-blockerande asyncio-iteration via timer var 12 ms. Status och adapteruppslag hanteras asynkront. Export går i en separat arbetstråd. Vid avslut avbryts uppgifter, ljudström och skanning stängs och påbörjad filskrivning får slutföras. En simulering väljs genom startargumentet och byter aldrig till hårdvara. Slumpfrö styr seriens ordning och värden. Verklig schemaläggning påverkar tiderna.

## Signal

Råvärde, glidande medel och median använder faktiska prov. EMA använder vikten 1 − exp(−3 Δt / fönster). Det skalära Kalmanfiltret har startvarians 16, processbrus 12 Δt / fönster och mätvarians 9. Parametrarna är prototypvärden utan telefonkalibrering. Trend är linjär regression på filtrerad RSSI i ett tidsfönster. Grundvärden är 4 s, minst 4 prov och minst 1 s tidsspann. Tröskeln är ±1 dB/s. En etablerad trend släpper under 60 % av tröskeln. Nivågränserna har 2 dB hysteres totalt. Fem sekunder utan observation ger förlorad signal och tyst ljud. Återkomst startar om filter och regression.

Intervall är genomsnittlig tid mellan observationer. Längsta luckan omfattar även start och slut utan signal. Frekvens är antal observationer dividerat med aktiv mättid. Variationen är populationsstandardavvikelse för råa värden. Median och övrig statistik kommer från rådata. Diagrammet kan glesa ut långa serier för visning. CSV och JSON innehåller samtliga testprov med tid relativt respektive steg. Paus i diagrammet fryser bara vyn. Paus i testet räknas bort och bryter filterhistoriken.

Appen använder standardbibliotekets statistik och filer. SQLite och NumPy behövdes inte för dessa datamängder. Ingen automatisk databas över omgivande enheter skapas.

## Framtida stöd

**Windows** kan implementeras med ett eget backend för Bleak/WinRT, där skanningsläge och status rapporteras efter vad plattformen faktiskt stöder. Importera Linuxmodulen endast på Linux. Validera monotona tider, avbrytbarhet, adresslivslängd, dubbletter och den lokala ICO-filen på en fysisk Windows-dator innan stöd deklareras.

**Android och ESP32** kan använda en framtida lokal adapter som levererar samma observationer från exempelvis USB i JSON Lines. Förhandla protokollversion och kapacitet först. Använd sessionslokalt ID, relativa tidsstämplar, RSSI i dBm, källa och valfria metadata. Låt mottagaren hantera luckor, sessionsbyte och enhetsval och håll klockor från olika källor åtskilda. En sådan klient är inte ett krav för S24-provet och ingår inte i prototypen.
