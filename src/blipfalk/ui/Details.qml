import QtQuick
import QtQuick.Layouts
Sheet {
    Card {
        RowLayout {
            Heading { text: st.has ? st.chosen.name : "Ingen enhet vald"; Layout.fillWidth: true }
            ActionButton { text: "Enheter"; onClicked: win.navigate(1) }
            ActionButton { text: "Översikt"; onClicked: win.navigate(0) }
        }
        Note { text: st.lab.verified ? "Manuellt styrkt för testet" : "Identitet obekräftad. En roterande adress kan inte följas automatiskt."; color: Theme.warn }
        Pairs { values: st.details }
        Note { text: st.has ? "Senast observerat   "+st.chosen.rssi+" dBm   ·   "+st.chosen.count+" observationer   ·   "+st.chosen.status : "N/A" }
    }
    Card {
        Heading { text: "Identifiering" }
        Note { text: "Ange hur du själv har kontrollerat att signalen kommer från din telefon i S24 Discovery Lab. Uppgifter från BlueZ kan vara cachade." }
        ActionButton { text: "Öppna S24 Discovery Lab"; onClicked: win.navigate(4) }
    }
}
