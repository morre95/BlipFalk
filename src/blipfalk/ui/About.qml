import QtQuick
import QtQuick.Layouts
Sheet {
    Card {
        Image { source: "../assets/brand/blipfalk-wordmark.svg"; sourceSize.width: 510; Layout.preferredWidth: 255; Layout.preferredHeight: 72; fillMode: Image.PreserveAspectFit }
        Heading { text: "BlipFalk   /   "+st.version }
        Note { text: "Mät Bluetooth-signal från din egen telefon utan att initiera parkoppling eller GATT-anslutningar. Signalen kan försvinna även när mobilen är nära. Namn och tillverkare räcker inte för identifiering." }
        Note { text: "Inställningar sparas lokalt. Ljud, adressvisning och jämförelse med parkopplade enheter är av vid start. Rapporter och loggar sparas bara på begäran." }
    }
    Card {
        Heading { text: "Kortkommandon" }
        Note { text: "F11 öppnar sökläget under följning. Avsluta med Escape eller F11. I rörelsetestet markerar M rörelse mot mobilen och F rörelse från den, även i helskärm." }
        Pairs { values: ({"Space":"Starta eller stoppa skanning","Ctrl+L":"Enheter","Ctrl+D":"Diagnostik","Ctrl+R":"Nollställ topp","Ctrl+M":"Ljudpulser","Ctrl+E":"Exportera avslutat test","Ctrl+,":"Inställningar","Escape":"Stäng meny","Ctrl+Q":"Avsluta"}) }
    }
}
