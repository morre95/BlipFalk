import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Sheet {
    id: guide
    readonly property var lab: st.lab
    readonly property bool running: lab.state==="running"
    readonly property bool setup: lab.state==="idle" || lab.state==="done"
    function start() {
        win.act("test",{note:note.text,phone:phone.text,own:own.checked,verified:verified.checked})
    }
    property int selection: st.selection
    onSelectionChanged: { own.checked=false; verified.checked=false; note.text=""; proof.text="" }
    ActionButton { visible: st.comparison.open; text: "Avsluta först jämförelsen i Enheter"; onClicked: win.navigate(1) }
    Card {
        pad: win.small ? 14 : 20
        RowLayout {
            Pick { id: tests; objectName: "tests"; model: lab.tests; currentIndex: lab.index; enabled: guide.setup && !st.exporting; onActivated: win.val("experiment",currentIndex); Layout.preferredWidth: 220 }
            Pick { visible: lab.index===5; model: ["5 min","15 min","30 min","60 min"]; enabled: guide.setup; onActivated: win.val("minutes",[5,15,30,60][currentIndex]) }
            Caption { Layout.fillWidth: true; text: lab.step; font.weight: Font.DemiBold; color: Theme.cyan }
            Caption { text: lab.state==="done" ? "Klart" : lab.time; mono: true; size: 24 }
        }
        ProgressBar {
            Layout.fillWidth: true; value: lab.state==="done" ? 1 : lab.progress
            background: Rectangle { implicitHeight: 6; radius: 3; color: Theme.edge }
            contentItem: Item { Rectangle { width: parent.parent.visualPosition*parent.width; height: parent.height; radius: 3; color: Theme.cyan } }
        }
        Note { text: lab.instruction; color: Theme.ink }
        Note { text: lab.criteria; size: 13 }
        RowLayout {
            visible: guide.setup
            TextField { id: phone; text: "Samsung Galaxy S24"; Layout.preferredWidth: 208; placeholderText: "Mobilmodell" }
            TextField { id: note; objectName: "note"; Layout.fillWidth: true; placeholderText: "Hur kontrollerade du identiteten? Undvik personuppgifter." }
        }
        RowLayout {
            visible: guide.setup
            CheckBox { id: own; objectName: "own"; text: "Egen testutrustning" }
            CheckBox { id: verified; objectName: "verified"; text: "Jag har styrkt identiteten" }
            Caption { text: st.paired ? "Parkopplad jämförelse" : "Utan parkoppling"; color: Theme.warn; size: 13; Layout.fillWidth: true }
        }
        RowLayout {
            Caption { text: st.has ? st.chosen.name+"   ·   "+(st.following ? st.trend : "Följning av") : "Ingen kandidat"; Layout.fillWidth: true; color: Theme.sub; size: 13 }
            ActionButton { text: "Välj enhet"; visible: !st.following; onClicked: win.navigate(1) }
            ActionButton { text: "Starta följning"; visible: st.has && st.scanning && !st.following; onClicked: win.act("follow") }
            ActionButton {
                objectName: "labStart"; primary: true
                text: guide.running ? "Pausa" : lab.state==="paused" ? "Fortsätt" : lab.state==="ready" ? "Starta steg" : lab.state==="done" ? "Nytt test" : "Starta test"
                enabled: (st.following || (lab.index===0 && st.scanning && !st.has)) && !st.exporting && !st.comparison.open
                onClicked: guide.running ? win.act("pause") : guide.start()
            }
            ActionButton { text: "Hoppa över"; visible: st.testing && lab.index===3; onClicked: win.act("skip") }
            ActionButton { text: "Avbryt"; ink: Theme.bad; visible: st.testing; onClicked: win.act("abort") }
        }
        RowLayout {
            visible: lab.canIdentify
            TextField { id: proof; Layout.fillWidth: true; placeholderText: "Beskriv din separata identitetskontroll" }
            ActionButton { text: "Styrk identitet"; enabled: !st.exporting; onClicked: win.val("identify",proof.text) }
        }
        RowLayout {
            visible: st.testing
            ActionButton { text: "Mot  M"; visible: lab.index===4; enabled: guide.running; selected: lab.lastDirection==="Mot"; onClicked: win.val("mark","Mot") }
            ActionButton { text: "Från  F"; visible: lab.index===4; enabled: guide.running; selected: lab.lastDirection==="Från"; onClicked: win.val("mark","Från") }
            TextField { id: mark; objectName: "markText"; Layout.fillWidth: true; placeholderText: "Manuell markering"; enabled: guide.running }
            ActionButton { text: "Markera ("+lab.marks+")"; enabled: guide.running; onClicked: {win.val("mark",mark.text || "Markering"); mark.clear()} }
            ActionButton { text: "Identitet osäker"; onClicked: win.act("uncertain") }
        }
    }
    Card {
        RowLayout {
            Heading { text: "Testresultat"; Layout.fillWidth: true }
            ActionButton { text: "Identitet osäker"; visible: lab.state==="done" && lab.verified && !st.exporting; onClicked: win.act("uncertain") }
            ActionButton { objectName: "export"; text: st.exporting ? "Sparar…" : "Exportera"; glyph: "export"; enabled: lab.state==="done" && !st.exporting; onClicked: win.act("export") }
            ActionButton { objectName: "open"; text: "Öppna rapport"; visible: !!st.report; onClicked: win.act("open") }
        }
        Note { text: lab.result || "Avsluta ett test för att exportera JSON, CSV och HTML."; color: lab.result ? Theme.cyan : Theme.sub }
        Note { visible: !!st.exportError; text: st.exportError; color: Theme.bad }
        Note {
            visible: lab.state==="done" && !st.report && !st.exporting && !st.exportError
            text: "Resultatet är inte sparat. Exportera med Ctrl+E innan du byter test eller avslutar."
            color: Theme.warn
        }
        ActionButton { visible: lab.recheck; enabled: !st.exporting; text: "Jag har kontrollerat identiteten igen"; onClicked: win.act("recheck") }
        RowLayout {
            Layout.fillWidth: true
            Note { text: "Rapportmapp  ·  "+st.reportFolder; size: 12; mono: true; wrapMode: Text.WrapAnywhere }
            ActionButton { objectName: "openFolder"; text: "Öppna mapp"; onClicked: win.act("openFolder") }
        }
        Repeater { model: lab.results; Note { required property string modelData; text: modelData; size: 13 } }
        Note { visible: !!st.report; text: st.report; size: 12; mono: true }
        Note { visible: st.sim; text: "SIMULATION MODE   ·   Resultatet säger inget om en fysisk telefon."; color: Theme.warn; size: 13 }
    }
}
