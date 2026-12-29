# BlipFalk på Omarchy

## Installation

Projektet använder Python ≥ 3.12 och en låst uv-miljö. Kontrollera att uv, BlueZ, bluez-utils, PipeWire och en fungerande Wayland-session finns. Den medföljande PySide6-distributionen innehåller Qt. Ingen systeminstallation av Bleak behövs. Kör som vanlig användare i projektroten.

```bash
uv sync --locked
uv run blipfalk --diagnostics
uv run blipfalk --simulate
bash scripts/install.sh
blipfalk --version
```

Stäng simuleringsfönstret innan nästa kommando. Installationsskriptet skapar en symlänk i `~/.local/bin` och skriver .desktop-filen i `$XDG_DATA_HOME/applications`. Ikoner hamnar i `$XDG_DATA_HOME/icons/hicolor`. Om XDG_DATA_HOME saknas används `~/.local/share`. Flyttas projektet behöver symlänken uppdateras. För att avinstallera tar du bort just den länken, `applications/blipfalk.desktop`, respektive `apps/blipfalk.png` under de åtta storlekarna i hicolor och `scalable/apps/blipfalk{,-symbolic}.svg`. Egna rapporter ligger separat.

## Felsökning utan att ändra systeminställningar

```bash
systemctl is-active bluetooth
busctl --system get-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Powered
uv run blipfalk --diagnostics
uv run blipfalk --verbose
```

- **Nekad D-Bus-åtkomst.** Kör diagnostik i din vanliga terminal i den lokala sessionen. En blockerad sandlåda kan se sockets och sysfs trots att anslutningen nekas. Se skillnaden mellan D-Bus, tjänst och adapter i diagnostiken. Starta inte appen som root.
- **Ingen adapter eller avstängd radio.** Kontrollera valt hci-namn, hårdvarubrytare och systemets Bluetooth-meny. Slå själv på Bluetooth om du vill skanna. Vänta tre sekunder på nästa statuskontroll. Efter urkoppling eller vila måste skanningen och följningen startas om.
- **Passiv BLE fungerar inte.** Monitorgränssnittet och stödet för or_patterns måste finnas. Även då kan filtret missa annonseringar. Välj själv Aktiv BLE för en separat mätning. Andra program kan påverka delad discovery. Klassiskt sökläge fungerar bara om adaptern stöder det och motparten är synlig.
- **Få observationer.** Kontrollera rätt adapter och jämförelseläge. Jämför öppen och låst skärm i labbet. Anteckna om en adress försvinner. Byt aldrig till närmaste sändare för att fylla en lucka.
- **Ingen puls.** Kontrollera ljudutgång med `wpctl status`, volym och Ctrl+M. Ljudet kräver aktiv följning och färsk RSSI. Utgången måste acceptera mono 48 kHz, 16 bitar.
- **Problem med grafik eller startikon.** Kontrollera Wayland-sessionen och att `~/.local/bin` finns i PATH. Prova `QT_QUICK_BACKEND=software uv run blipfalk`. Om Qt-portalen saknar app-ID kör du installationsskriptet och startar om appen.
- **Rapporten öppnas inte.** Kontrollera filvägen i labbet och öppna filen i en lokal webbläsare. HTML innehåller ett inbyggt SVG-diagram utan externa beroenden.
