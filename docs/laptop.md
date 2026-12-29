# BlipFalk 0.2.1 på laptopen

## Starta från versionsarkivet

Kopiera `BlipFalk-0.2.1.tar.gz` till en tom mapp på laptopen. Packa upp den där så att en eventuell tidigare projektkopia finns kvar.

```bash
tar -xzf BlipFalk-0.2.1.tar.gz
cd BlipFalk-0.2.1
uv sync --locked
uv run blipfalk --version
uv run blipfalk --diagnostics
uv run blipfalk
```

Versionskommandot ska visa **BlipFalk 0.2.1**. Första installationen kan behöva internet för beroenden. Starta från den nya mappen om en äldre menyikon pekar på en annan installation.

## Prova exporten först

I **S24 Discovery Lab** visas sökvägen under **Testresultat**. Mappen skapas först när något skrivs där. Starta skanning i det läge du vill testa, välj **Grundtest** utan vald signal och bekräfta egen testutrustning. Starta testet och välj **Avbryt** efter några sekunder. Ett avbrutet test ger **INCONCLUSIVE** och går att exportera. Välj **Exportera**, vänta på bekräftelsen och klicka på **Öppna mapp**. Kontrollera att den nya tidsstämplade undermappen innehåller `blipfalk.json`, `blipfalk.csv` och `blipfalk.html`. Detta kontrollerar endast sparandet.

## Checklista för fysisk provning

En bock betyder att försöket har genomförts och resultatet dokumenterats. Skriv labbets utfall bredvid bocken, även när det är **PARTIAL**, **FAIL** eller **INCONCLUSIVE**. Anteckna datum, appversion, laptopmodell, skanningsmetod, telefonens systemversion och eventuellt strömsparläge. Utelämna adresser och personuppgifter.

### Börja här – åtta minuters mätning

Kör utan simulering, parkoppling eller app på telefonen. Starta skanning och använd vid behov **Enheter → Hitta rätt signal**. Kontrollera [identiteten separat](s24.md). Tillverkarnamn och signalstyrka räcker inte. Välj en egen signal och starta följning. Låt adapter, metod och filter vara oförändrade. Kontrollera **Egen testutrustning** i S24 Discovery Lab och lämna identiteten obekräftad vid tvekan.

Tryck **Ctrl+E** efter varje test och vänta tills rapporten sparats innan du byter test. En färsk slutsignal innebär att det sista värdet är yngre än gränsen **Förlust**, normalt fem sekunder. Alla PASS kräver styrkt identitet.

- [ ] **Upptäckbarhet, 2 × 60 s.** Låt dator och telefon ligga stilla. Mät med telefonens Bluetooth-sida öppen. Stäng sidan, lås skärmen och tryck **Starta steg**. Anteckna antal prov och om signalen fanns kvar vid slutet i båda lägena. PASS kräver minst 12 prov och färsk slutsignal i vardera läget.
- [ ] **Låst skärm, 5 min.** Låt båda enheterna ligga stilla med telefonen låst. Anteckna antal prov, längsta lucka och slutsignal. PASS kräver minst 60 prov, högst 15 s lucka och färsk slutsignal.
- [ ] **Rörelse, 1 min.** Lämna telefonen låst på samma plats. Börja en bit bort med fri gångväg. Markera **M** när du börjar gå mot mobilen och **F** när du börjar gå från den. Sikta på fyra sträckor med ungefär 15 s vardera. När nedräkningen visar 1:00, 0:45, 0:30 och 0:15 blir följden M, F, M, F om du vänder enligt planen. Markera alltid när du faktiskt byter håll. **F11** visar sökläget och **Esc** tar dig tillbaka. Anteckna rätt, fel, osäkra och medianfördröjning. PASS kräver minst tre markeringar och minst 75 % rätt, alltså tre av fyra sträckor i det här upplägget.

Om signalen bara syns med Bluetooth-sidan öppen, spara det resultatet. Om adressen byts, markera identiteten som osäker. Välj aldrig en annan sändare för att få klart serien. Ett sådant avbrott är i sig ett viktigt resultat.

### Kompletterande prov

- [ ] **Grundtest, 60 s.** Dokumentera hur du kontrollerade att det var din S24 och hur många prov som kom nära datorn. Minst fyra krävs för PASS.
- [ ] **Avstånd.** Följ labbets ordning och mät 30 s per position. Hoppa över omöjliga lägen. Jämför median och spridning för minst tre uppmätta avstånd med minst fyra prov vardera. PASS kräver minst 6 dB lägre median längst bort än närmast.
- [ ] **Stabilitet, förslagsvis 15 min.** Följ samma signal med låst skärm. Kontrollera identiteten igen vid slutet och bekräfta i labbet före export om den fortfarande är styrkt. Vid 15 minuter krävs minst 180 prov, högst 15 s lucka och färsk slutsignal för PASS.
- [ ] **Ljud och inställningar.** Innan följning, spara låg volym och prova **Prova sparat ljud**. Kontrollera efter omstart att valda värden finns kvar. Under följning, slå på ljud med **Ctrl+M**. Bekräfta att pulserna tystnar vid förlorad signal och när du stoppar följningen.
- [ ] **Signalbortfall och återkomst.** Om det går, gå utanför räckvidden och tillbaka. Kontrollera att gammal styrka försvinner, skanningen fortsätter och bara samma adress kan återuppta följningen. Anteckna om du inte kunde framkalla ett bortfall.

**Frivilliga jämförelser.** Upprepa rörelseprovet på samma sträcka med EMA och Adaptiv och jämför antal rätt och fördröjning. Om telefonen redan är parkopplad kan du köra separata försök enligt [S24-protokollet](s24.md). Håll de resultaten åtskilda från standardprovet.

## Avbrott på fysisk utrustning

Gör dessa prov separat från mätningarna ovan. Spara pågående arbete först.

- [ ] **Vila.** Vid ett normalt vilotillfälle under följning, låt datorn vila mer än fem sekunder. Efter återupptagning ska mätaren sakna aktuell styrka, ljudet vara tyst och skanningen kräva manuell omstart.
- [ ] **Urkoppling, endast om tillämpligt.** Om en separat USB-adapter finns tillgänglig kan den användas för ett urkopplingsprov. Använd en adapter som inga andra enheter behöver. När adaptern försvinner ska följning och ljud upphöra. Inget automatiskt byte till en annan adapter eller signal ska ske.

Ett pågående labbtest som avbrutits av vila eller förlorad adapter ska bli **INCONCLUSIVE**.

## Underlag till dokumentationen

Rapporterna finns normalt i `~/.local/share/blipfalk/physical/standard/` med en tidsstämplad mapp per export. En `blipfalk.json` per test räcker. Kontrollera fritexten innan du delar rapporten. Du kan också lämna en kort sammanfattning per prov.

| Test | Utfall | Mätvärden eller iakttagelser |
|---|---|---|
| Upptäckbarhet | | Öppet och låst, antal prov och slutsignal per steg |
| Låst skärm | | Antal prov, längsta lucka och slutsignal |
| Rörelse | | Filter, rätt, fel, osäkra och fördröjning |

### Om rapportmappen saknas

Leta på datorn och användarkontot där du körde testet. Om **Öppna rapport** finns kvar i labbet, använd den och kontrollera den lokala sökvägen i webbläsaren. JSON och CSV ligger bredvid HTML-filen. Om du ser ett osparat test, exportera och vänta på bekräftelsen innan du stänger appen eller byter test.

BlipFalk använder `XDG_DATA_HOME` om variabeln har ett värde. Annars används `~/.local/share`. Följande kommandon visar sökvägen och letar efter rapporter för både vanliga och parkopplade fysiska prov utan att ändra filerna.

```bash
printf '%s\n' "${XDG_DATA_HOME:-$HOME/.local/share}/blipfalk"
find "${XDG_DATA_HOME:-$HOME/.local/share}/blipfalk/physical" -name 'blipfalk.json' -print
```

Om skrivbordets startare har en annan miljö än terminalen kan du söka i hela hemkatalogen med `find "$HOME" -iname blipfalk.json -o -iname blipfalk.html`. Filerna i projektets `docs/example/` är simulerade exempel. Vid ett exportfel, kontrollera **Ctrl+D → Händelselogg** innan du stänger appen. Att själv skapa en tom mapp återställer inga testresultat.
