import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Sheet {
    id: diag
    property string content: win.page===3 ? st.logs.filter(r=>level.currentIndex===0 || r[0]===level.currentText).map(r=>r[1]).reverse().join("\n") : ""
    RowLayout {
        Layout.fillWidth: true; spacing: 16
        Card {
            Layout.alignment: Qt.AlignTop
            Layout.preferredWidth: 1
            Heading { text: "System och radio" }
            Pairs { values: st.environment }
        }
        Card {
            Layout.alignment: Qt.AlignTop
            Layout.preferredWidth: 1
            Heading { text: "Vald signal" }
            Pairs { values: st.metrics }
        }
    }
    Note { text: "Signalålder gäller senaste RSSI under följning. Annonsdata kan komma utan RSSI. Åldern för andra adresser gäller senaste RSSI i övriga listan. Antalet sända och förlorade radiopaket är okänt." }
    Card {
        RowLayout {
            Heading { text: "Händelselogg"; Layout.fillWidth: true }
            Pick { id: level; model: ["Alla","DEBUG","INFO","WARNING","ERROR"]; Layout.preferredWidth: 134 }
            ActionButton { text: st.frozen ? "Återuppta" : "Pausa"; onClicked: win.act("freeze") }
            ActionButton { text: "Rensa"; onClicked: win.act("clear") }
            ActionButton { text: "Kopiera"; onClicked: win.val("copy",diag.content) }
            ActionButton { text: "Export"; onClicked: win.val("logExport",diag.content) }
        }
        ScrollView {
            Layout.fillWidth: true; Layout.preferredHeight: 180
            TextArea { text: diag.content; textFormat: TextEdit.PlainText; readOnly: true; selectByMouse: true; font.family: Theme.mono; font.pixelSize: 13; wrapMode: Text.Wrap }
        }
    }
    Card {
        Heading { text: "Annonsering" }
        Pairs { values: st.details }
    }
}
