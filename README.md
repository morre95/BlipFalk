# BlipFalk

![BlipFalk med simulerad signal i Omarchy](docs/screenshots/dashboard-1280.png)

BlipFalk är en lokal Bluetooth-prototyp för Omarchy. Den mäter om en vald radiosignal blir starkare eller svagare när du rör dig. Appen startar varken parkoppling eller GATT-anslutningar. Mätaren visar dBm och relativa nivåer. Den visar ingen position, riktning i rummet eller beräknat avstånd.

**Går det att hitta en låst Galaxy S24?** Det är fortfarande oavgjort. Telefonen måste ge observerbara signaler, du måste kunna styrka deras ursprung och samma identifierare måste finnas kvar tillräckligt länge. En annan stark sändare får aldrig ersätta den valda. Läs [S24-protokollet](docs/s24.md) och [verifieringsresultaten](docs/verification.md).

## Start på Omarchy

Kör i projektroten med uv, Python 3.12 eller senare, Wayland och BlueZ. Första synkroniseringen kan behöva internet. Efter installationen fungerar appen lokalt utan nätverk eller root.

```bash
uv sync
uv run blipfalk
```

Installera eller uppdatera menyikonen och kommandot för ditt eget konto med `bash scripts/install.sh`. Startaren pekar på projektets `.venv/bin/blipfalk`. Låt projektet ligga kvar och se till att `~/.local/bin` finns i sökvägen. Använd Super + Space och sök efter BlipFalk. [Installations- och felsökningsguide](docs/omarchy.md).

### Prova utan radio

```bash
uv run blipfalk --simulate
uv run blipfalk --simulate --scenario "Återkomst" --seed 24
```

Starta skanning, välj raden med demomobilen och tryck **Starta följning**. Under **Inställningar** kan du byta scenario och frö när skanningen är stoppad. Välj **Flera enheter** för att prova sökning och sortering. Alla simulerade vyer och exporter är märkta **SIMULATION MODE**.

### Första fem minuterna med en egen telefon

1. Slå själv på Bluetooth på båda enheterna. Låt jämförelseläget vara av. Försök först med passiv BLE. Om det saknas monitorstöd kan du själv välja **Aktiv BLE**.
2. Starta skanning, välj en kandidat i **Enheter** och välj **Starta följning**. Om du saknar en kandidat kan du köra **Grundtest** medan skanningen är igång.
3. Öppna **S24 Discovery Lab** och välj **Låst skärm**. Markera **Egen testutrustning**. Ange din kontrollmetod och markera styrkt identitet endast när du har separat stöd för det.
4. Stäng telefonens Bluetooth-inställningar, lås skärmen och håll telefon och dator stilla. Välj **Starta test** och vänta 05:00 utan paus.
5. Kontrollera provfrekvens, längsta uppehåll och slutsignal. Välj **Exportera** och **Öppna rapport**. Upprepa rörelseprovet separat.

## Kommandon

```bash
uv run blipfalk --diagnostics
uv run blipfalk --verbose
uv run blipfalk --version
uv run pytest
uv run ruff check .
```

| Tangent | Funktion |
|---|---|
| Space | Starta eller stoppa skanning utanför textfält |
| Ctrl+L, Ctrl+D | Enheter, diagnostik |
| Ctrl+R, Ctrl+M | Nollställ topp, växla ljud |
| Ctrl+E | Exportera avslutat eller avbrutet test |
| Ctrl+, | Inställningar |
| Escape, Ctrl+Q | Stäng meny, avsluta appen |

## Lagring och teknik

Enhetslistan finns i minnet. Endast en manuellt vald adress får en tidsserie. Rapporter sparas på begäran i `$XDG_DATA_HOME/blipfalk/{physical,simulation}/{standard,paired}/` med en egen tidsstämplad katalog per export. Standardbas är `~/.local/share`. Loggexport sker separat. Adresser maskeras som standard och ingår inte som fält i rapporterna. Undvik identifierande uppgifter i fritext.

[Design och Figma-länkar](design/README.md) · [Mätmodell och framtida klienter](docs/architecture.md) · [Exempelrapport från simulering](docs/example/blipfalk.html) · [Provserie](docs/example/blipfalk.json)

Programkoden omfattas av [MIT-licensen](LICENSE). Typsnitten [Inter](https://github.com/google/fonts/tree/main/ofl/inter) och [JetBrains Mono](https://github.com/google/fonts/tree/main/ofl/jetbrainsmono) levereras med egna OFL-licenser i `src/blipfalk/assets/fonts/`.
