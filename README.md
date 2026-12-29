# BlipFalk 0.2.1

![BlipFalk i sökläge med simulerad signal](docs/screenshots/search.png)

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

### Sökläge på laptopen

Starta följning och tryck **F11**. Sökläget förstorar signalen och trenden. Pilen visar hur styrkan ändras över tid. Tryck **Ctrl+M** för ljud och **Esc** för att gå tillbaka. Under **Rörelse** markerar du **M** när du börjar gå mot mobilen och **F** när du börjar gå från den. [Prova funktionen på laptopen](docs/laptop.md).

**Adaptiv** är det nya standardfiltret. Välj **EMA** under Inställningar om du vill jämföra med föregående version. Ett filter kan bara bearbeta signaler som datorn faktiskt tar emot.

### Första fem minuterna med en egen telefon

1. Slå själv på Bluetooth på båda enheterna. Låt jämförelseläget vara av. Försök först med passiv BLE. Om det saknas monitorstöd kan du själv välja **Aktiv BLE**.
2. Starta skanning och öppna **Enheter → Hitta rätt signal**. Mät med mobilen nära, i ett annat rum och nära igen. [Kontrollera vilken adress du följer](docs/s24.md) innan du väljer en rad och trycker **Starta följning**.
3. Öppna **S24 Discovery Lab** och välj **Låst skärm**. Markera **Egen testutrustning**. Ange din kontrollmetod och markera styrkt identitet endast när du har separat stöd för det.
4. Stäng telefonens Bluetooth-inställningar, lås skärmen och håll telefon och dator stilla. Välj **Starta test** och vänta 05:00 utan paus.
5. Kontrollera provfrekvens, längsta uppehåll och slutsignal. Välj **Exportera** och vänta på bekräftelsen. **Öppna rapport** visar HTML-filen och **Öppna mapp** visar rapporterna för det aktuella läget. Kontrollera att filerna finns innan du går vidare.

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
| F11, Esc | Växla sökläge under följning, lämna sökläget |
| M, F | Markera Mot eller Från under ett aktivt rörelsetest i labbet eller sökläget |
| Ctrl+L, Ctrl+D | Enheter, diagnostik |
| Ctrl+R, Ctrl+M | Nollställ topp, växla ljud |
| Ctrl+E | Exportera avslutat eller avbrutet test |
| Ctrl+, | Inställningar |
| Escape, Ctrl+Q | Stäng meny, avsluta appen |

## Lagring och teknik

Skanningsmetod, manuellt valt adaptergränssnitt, filter, signalgränser och ljudparametrar sparas under `$XDG_CONFIG_HOME/blipfalk/` eller `~/.config/blipfalk/`. Riktig radio använder `settings.json` och simuleringen använder `simulation.json`. Enhetsval, omaskerade adresser, ljud på/av, parkopplingsfilter och aktiva tester hör bara till körningen. Skanning startar alltid manuellt.

Enhetslistan finns i minnet. Endast en manuellt vald adress får en tidsserie. Rapporter sparas på begäran i `$XDG_DATA_HOME/blipfalk/{physical,simulation}/{standard,paired}/` med en egen tidsstämplad katalog per export. Standardbas är `~/.local/share`. Loggexport sker separat. Adresser maskeras som standard och ingår inte som fält i rapporterna. Undvik identifierande uppgifter i fritext.

[Design och Figma-länkar](design/README.md) · [Mätmodell och framtida klienter](docs/architecture.md) · [Exempelrapport från simulering](docs/example/blipfalk.html) · [Provserie](docs/example/blipfalk.json)

Programkoden omfattas av [MIT-licensen](LICENSE). Typsnitten [Inter](https://github.com/google/fonts/tree/main/ofl/inter) och [JetBrains Mono](https://github.com/google/fonts/tree/main/ofl/jetbrainsmono) levereras med egna OFL-licenser i `src/blipfalk/assets/fonts/`.
