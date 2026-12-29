import QtQuick
import QtQuick.Layouts
Sheet {
    Card {
        Image { source: "../assets/brand/blipfalk-wordmark.svg"; sourceSize.width: 510; Layout.preferredWidth: 255; Layout.preferredHeight: 72; fillMode: Image.PreserveAspectFit }
        Heading { text: "BlipFalk   /   0.1.0" }
        Note { text: "Mät Bluetooth-signal från din egen telefon utan att initiera parkoppling eller GATT-anslutningar. Signalen kan försvinna även när mobilen är nära. Namn och tillverkare räcker inte för identifiering." }
        Note { text: "Ingen molntjänst. Bara manuellt exporterade rapporter och loggar sparas. Inställningar gäller för den aktuella körningen." }
    }
    Card {
        Heading { text: "Kortkommandon" }
        Pairs { values: ({"Space":"Starta eller stoppa skanning","Ctrl+L":"Enheter","Ctrl+D":"Diagnostik","Ctrl+R":"Nollställ topp","Ctrl+M":"Ljudpulser","Ctrl+E":"Exportera avslutat test","Ctrl+,":"Inställningar","Escape":"Stäng meny","Ctrl+Q":"Avsluta"}) }
    }
}
