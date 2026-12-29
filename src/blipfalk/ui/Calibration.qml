import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
Sheet {
    Card {
        Heading { text: "Relativa signalnivåer" }
        Note { text: "Ange fem stigande gränser i dBm, med mellanslag. En stark signal har ett mindre negativt värde. −60 dBm är starkare än −80 dBm." }
        RowLayout {
            TextField { id: levels; Component.onCompleted: text=st.config.limits.join(" "); font.family: Theme.mono; Layout.fillWidth: true }
            ActionButton { text: "Spara gränser"; primary: true; enabled: !st.testing; onClicked: win.val("limits",levels.text) }
        }
        Repeater {
            model: ["Mycket svag","Svag","Måttlig","God","Stark","Mycket stark"]
            RowLayout {
                required property int index
                required property string modelData
                Caption { text: modelData; Layout.preferredWidth: 148 }
                Rectangle { color: st.intensity===index+1 ? Theme.cyan : Theme.edge; radius: 4; implicitHeight: 10; implicitWidth: (index+1)*42 }
                Item { Layout.fillWidth: true }
                Caption { text: (index===0 ? "< "+st.config.limits[0] : "≥ "+st.config.limits[index-1])+" dBm"; mono: true }
            }
        }
    }
    Card {
        Heading { text: "Jämför med egna mätningar" }
        Note { text: "Vald signal   ·   "+st.level+"    /    Median "+st.metrics["Median"]+"    /    Standardavvikelse "+st.metrics["Standardavvikelse"] }
        Note { text: "Använd avståndstestet för att mäta på kända platser. Nivåerna kan överlappa och motsvarar inga fasta avstånd. Ändringar startar en ny signalserie." }
        Repeater { model: st.lab.index===3 ? st.lab.results : []; Note { required property string modelData; text: modelData } }
        ActionButton { text: "Öppna S24 Discovery Lab"; onClicked: win.navigate(4) }
    }
}
