import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    readonly property var check: st.comparison
    readonly property bool done: !!check.done
    readonly property bool running: !!check.running
    readonly property var positions: ["Nära", "Långt bort", "Nära igen"]
    function choose(row) {
        if (row.selected) win.act("closeComparison")
        else win.val("select",row.key)
        win.navigate(0)
    }
    spacing: 12
    Card {
        pad: win.small ? 14 : 18
        gap: 10
        RowLayout {
            Heading { text: "Hitta rätt signal"; Layout.fillWidth: true }
            ActionButton {
                objectName: "measure"
                primary: true
                enabled: !panel.running && !st.busy
                text: panel.done ? "Gör om" : panel.running ? "Mäter  ·  "+panel.check.left+" s" : "Mät i "+(panel.check.duration || 0)+" s"
                onClicked: win.act(panel.done ? "compare" : "measure")
            }
            ActionButton {
                objectName: "closeComparison"
                text: panel.done ? "Stäng" : "Avbryt"
                onClicked: win.act("closeComparison")
            }
        }
        RowLayout {
            visible: !panel.done
            spacing: 12
            Repeater {
                model: panel.positions
                ColumnLayout {
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                    Caption {
                        text: (index < panel.check.step ? "✓" : index+1)+"   "+modelData
                        color: index===panel.check.step ? Theme.cyan : Theme.sub
                        font.weight: Font.DemiBold
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 5; radius: 3
                        color: Theme.edge
                        Rectangle {
                            height: parent.height; radius: 3
                            color: index===panel.check.step ? Theme.cyan : Theme.good
                            width: parent.width * (index < panel.check.step ? 1 :
                                index===panel.check.step && panel.running ? 1-panel.check.left/panel.check.duration : 0)
                        }
                    }
                }
            }
        }
        Note {
            color: panel.done && !panel.check.matches ? Theme.warn : Theme.ink
            text: panel.done ? (panel.check.matches ? "Signaler som följde förflyttningen  ·  "+panel.check.matches+". Kontrollera adressen innan du väljer."
                : "Ingen tydlig träff. Kontrollera att telefonen syns. Prova med Bluetooth-sidan öppen och jämför sedan med låst skärm.")
                : panel.running ? "Låt allt ligga stilla tills tiden är ute. Antal signaler i detta steg  ·  "+panel.check.seen
                : ["Lägg din mobil 20–50 cm från datorn. Låt datorn stå kvar på samma plats under hela testet.",
                   "Lägg mobilen i ett annat rum. Gå tillbaka till datorn innan du startar mätningen.",
                   "Lägg tillbaka mobilen på den första platsen med samma sida upp. Starta sista mätningen."][panel.check.step || 0]
        }
    }
    Card {
        visible: !panel.done
        pad: win.small ? 14 : 18
        Heading { text: "Så jämför du" }
        Note { text: "Flytta bara mobilen mellan mätningarna. Behåll samma skärmläge under alla tre steg. Börja gärna med låst skärm." }
        Note { text: "Vi jämför rå RSSI för varje adress i skanningen, även rader som är dolda av sökfilter. Inget sparas på disk och ingen signal väljs automatiskt." }
        Note { visible: st.sim; color: Theme.warn; text: "I simuleringen styr scenariot signalstyrkan. Mobilens placering påverkar inte mätningen." }
    }
    Item { visible: !panel.done; Layout.fillHeight: true }

    RowLayout {
        visible: panel.done
        Layout.leftMargin: 14; Layout.rightMargin: 18
        spacing: 10
        Repeater {
            model: ["Signal", "Nära", "Långt bort", "Nära igen", "Skillnad", "Bedömning", ""]
            Caption {
                required property int index
                required property string modelData
                text: modelData; color: Theme.sub; size: 12
                Layout.preferredWidth: [1,76,76,76,80,120,58][index]
                Layout.fillWidth: index===0
            }
        }
    }
    ListView {
        id: results
        visible: panel.done
        Layout.fillHeight: true; Layout.fillWidth: true
        clip: true; spacing: 8
        ScrollBar.vertical: ScrollBar {}
        model: panel.check.results.length
        delegate: Rectangle {
            required property int index
            readonly property var r: panel.check.results[index] || ({key:-1,medians:[],counts:[]})
            readonly property var d: st.devices[r.key] || ({})
            width: results.width-4; height: 74; radius: 10
            color: Theme.panel
            border.width: d.selected ? 1 : 0
            border.color: Theme.cyan
            RowLayout {
                anchors.fill: parent; anchors.margins: 14; spacing: 10
                ColumnLayout {
                    Layout.fillWidth: true; Layout.preferredWidth: 1
                    Caption { text: (d.selected ? "Vald  ·  " : "")+(d.name==="N/A" ? d.maker : d.name); font.weight: Font.DemiBold; Layout.fillWidth: true }
                    Caption { text: d.addr || ""; mono: true; size: 12; color: Theme.sub; Layout.fillWidth: true }
                }
                Repeater {
                    model: 3
                    ColumnLayout {
                        required property int index
                        Layout.preferredWidth: 76
                        Caption { text: r.medians[index] || "—"; mono: true }
                        Caption { text: (r.counts[index] || 0)+" prov"; size: 12; color: Theme.sub }
                    }
                }
                Caption {
                    text: r.delta==null ? "—" : (r.delta>0 ? "+" : "")+String(r.delta).replace(".",",")+" dB"
                    color: r.clear ? Theme.good : Theme.sub
                    Layout.preferredWidth: 80; mono: true; size: 13
                }
                Caption {
                    text: d.stale ? "RSSI saknas nu" : r.clear ? "Tydlig skillnad" : r.delta==null ? "För lite data" : "Otydlig skillnad"
                    color: r.clear && !d.stale ? Theme.good : Theme.warn
                    Layout.preferredWidth: 120; size: 13
                }
                ActionButton {
                    objectName: "match"+index
                    text: d.selected ? "Visa" : "Välj"; compact: true; Layout.preferredWidth: 58
                    enabled: !d.stale && st.selectable && !st.busy
                    onClicked: panel.choose(d)
                }
            }
        }
        Caption { anchors.centerIn: parent; visible: results.count===0; text: "Inga nya RSSI-värden under mätningen."; color: Theme.sub }
    }
    Note {
        visible: panel.done
        text: "Median i dBm. Minst "+panel.check.minimum+" prov över "+panel.check.span+" s per steg. Båda närvärdena ska vara minst "+panel.check.threshold+" dB högre än värdet långt bort med liten överlappning. En träff bekräftar inte identiteten."
        size: 13
    }
}
