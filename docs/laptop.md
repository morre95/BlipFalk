# BlipFalk 0.2.0 på laptopen

## Starta från versionsarkivet

Kopiera `BlipFalk-0.2.0.tar.gz` till en tom mapp på laptopen. Packa upp den där så att en eventuell tidigare projektkopia finns kvar.

```bash
tar -xzf BlipFalk-0.2.0.tar.gz
cd BlipFalk-0.2.0
uv sync --locked
uv run blipfalk --version
uv run blipfalk --diagnostics
uv run blipfalk
```

Versionskommandot ska visa **BlipFalk 0.2.0**. Första installationen kan behöva internet för beroenden. Starta från den nya mappen om en äldre menyikon pekar på en annan installation.

## Kontrollera funktionerna

1. **Ljud.** Innan du följer någon signal, öppna Inställningar. Välj låg volym, spara och klicka på **Prova sparat ljud**. Kontrollera att du hör en kort puls. Upprepa efter omstart för att kontrollera att volym och tonhöjd finns kvar.
2. **Identitet.** Börja utan parkoppling. Starta skanning. Välj Aktiv BLE manuellt om passivt läge saknas. Prova **Hitta rätt signal** under Enheter. Kontrollera identiteten separat enligt [S24-protokollet](s24.md). Vid tvekan, lämna identiteten obekräftad.
3. **Låst skärm.** Välj en egen signal, starta följning och välj Låst skärm i S24 Discovery Lab. Bekräfta egen utrustning, stäng telefonens Bluetooth-sida och lås skärmen. Starta testet och håll båda enheterna stilla i fem minuter. Exportera med **Ctrl+E**. Minst 60 prov, högst 15 sekunders uppehåll och en färsk slutsignal krävs för godkänt resultat med styrkt identitet.
4. **Rörelse.** Behåll telefonen på samma plats. Starta Rörelse i labbet. Öppna sökläget med **F11** och markera varje sträcka i början av rörelsen. Växla exempelvis mellan **M** mot mobilen och **F** från den var femtonde sekund på en fri sträcka. Håll uppsikt över gångvägen. **Ctrl+M** styr ljudet. **Esc** tar dig tillbaka till labbet. Exportera innan du byter test. Jämför gärna samma sträcka med EMA och Adaptiv under liknande förhållanden.
5. **Stabilitet.** Kör ett separat stabilitetstest. Kontrollera att samma adress finns kvar vid slutet. Om identiteten blir osäker, markera det i labbet. Slutför även Upptäckbarhet och Avstånd enligt testprotokollet.

## Avbrott på fysisk utrustning

Gör dessa prov separat från mätningarna ovan. Spara pågående arbete först.

- Vid ett normalt vilotillfälle under följning, låt datorn vila mer än fem sekunder. Efter återupptagning ska mätaren sakna aktuell styrka, ljudet vara tyst och skanningen kräva manuell omstart.
- Om en separat USB-adapter finns tillgänglig kan den användas för ett urkopplingsprov. Använd en adapter som inga andra enheter behöver. När adaptern försvinner ska följning och ljud upphöra. Inget automatiskt byte till en annan adapter eller signal ska ske.
- Ett pågående labbtest som avbrutits av vila eller förlorad adapter ska bli **INCONCLUSIVE**. Om bara den valda signalen tystnar ska skanningen däremot fortsätta vänta på samma adress.

Spara testresultaten separat med **Ctrl+E**. Rapporter finns normalt i `~/.local/share/blipfalk/physical/standard/`. Undvik namn och adresser i fritexten.
