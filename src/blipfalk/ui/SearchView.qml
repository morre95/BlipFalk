import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

FocusScope {
    id: view
    readonly property real scaleFactor: Math.min(width/1080, height/740, 1.8)
    readonly property bool rising: st.trend==="Starkare"
    readonly property bool falling: st.trend==="Svagare"
    readonly property color ink: rising ? Theme.good : falling ? Theme.warn : st.fresh ? Theme.cyan :
                                st.trend==="Förlorad signal" ? Theme.bad : Theme.warn
    readonly property string hint: st.trend==="Förlorad signal" ? "Ingen färsk signal. Väntar på samma adress."
        : st.trend==="Väntar på RSSI" ? "Annonsdata finns. Väntar på ett nytt styrkevärde."
        : !st.fresh ? "Väntar på ett nytt mätvärde."
        : st.trend==="Stabil" ? "Ingen tydlig förändring just nu."
        : rising ? "Signalen ökar. Du kan vara på väg närmare."
        : falling ? "Signalen minskar. Du kan vara på väg längre bort."
        : "Samlar tillräckligt med prov för att bedöma trenden."
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Math.round(32*view.scaleFactor)
        spacing: Math.round(24*view.scaleFactor)
        RowLayout {
            spacing: 16
            Image { source: "../assets/brand/blipfalk-wordmark.svg"; sourceSize.width: 400; Layout.preferredWidth: 148; Layout.preferredHeight: 44; fillMode: Image.PreserveAspectFit }
            Caption { text: "Sökläge"; color: Theme.sub; size: 18 }
            Item { Layout.fillWidth: true }
            Caption { visible: st.sim || st.paired; text: (st.sim ? "SIMULATION MODE" : "")+(st.paired ? "  ·  Parkopplad" : ""); color: Theme.warn; font.bold: true }
            ActionButton {
                text: st.sound ? "Ljud på" : "Ljud av"
                glyph: st.sound ? "sound" : "mute"; selected: st.sound
                onClicked: win.act("sound"); tip: "Ctrl+M"
            }
            ActionButton { objectName: "leaveSearch"; text: "Avsluta sökläge  Esc"; onClicked: win.leaveSearch() }
        }
        Card {
            Layout.fillHeight: true
            pad: Math.round(30*view.scaleFactor)
            RowLayout {
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: Math.round(44*view.scaleFactor)
                SignalMeter {
                    objectName: "searchMeter"
                    maximum: 760
                    Layout.fillHeight: true; Layout.fillWidth: true; Layout.preferredWidth: 48
                }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.preferredWidth: 52
                    spacing: Math.round(12*view.scaleFactor)
                    Caption {
                        Layout.fillWidth: true; size: Math.round(23*view.scaleFactor); font.weight: Font.DemiBold
                        text: st.has && st.chosen.name!=="N/A" ? st.chosen.name : "Vald signal"
                    }
                    Caption {
                        Layout.fillWidth: true; color: st.lab.verified ? Theme.good : Theme.warn
                        text: (st.has ? st.chosen.addr : "")+(st.lab.verified ? "   ·   Manuellt styrkt" : "   ·   Obekräftad")
                        size: Math.round(16*view.scaleFactor)
                    }
                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.edge; Layout.topMargin: 8; Layout.bottomMargin: 8 }
                    Caption {
                        objectName: "searchTrend"
                        Layout.fillWidth: true
                        text: (view.rising ? "↗  " : view.falling ? "↘  " : st.trend==="Stabil" ? "→  " : "")+st.trend
                        font.bold: true; size: Math.round(62*view.scaleFactor); color: view.ink
                        fontSizeMode: Text.HorizontalFit; minimumPixelSize: 22
                    }
                    Note { Layout.maximumWidth: 540*view.scaleFactor; text: view.hint; size: Math.round(21*view.scaleFactor) }
                    RowLayout {
                        Layout.topMargin: 10; spacing: 16
                        Repeater {
                            model: 6
                            Rectangle {
                                required property int index
                                Layout.fillWidth: true; Layout.preferredHeight: Math.round(10*view.scaleFactor)
                                radius: 4; color: index<st.intensity ? Theme.cyan : Theme.edge
                            }
                        }
                    }
                    Caption { text: st.fresh ? st.level+"   ·   "+st.config.method : "Signalnivå saknas"; size: Math.round(18*view.scaleFactor); color: Theme.sub }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 16
            Repeater {
                model: ["Rå RSSI", "Signalålder", "Trend", "Topp"]
                ColumnLayout {
                    required property string modelData
                    Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 4
                    Caption { text: modelData; size: Math.round(17*view.scaleFactor); color: Theme.sub }
                    Caption {
                        text: modelData==="Topp" ? st.peak : st.metrics[modelData]
                        size: Math.round(28*view.scaleFactor); mono: true
                        fontSizeMode: Text.HorizontalFit; minimumPixelSize: 16; Layout.fillWidth: true
                    }
                }
            }
        }
        RowLayout {
            visible: st.testing || (st.lab.index===4 && st.lab.state==="done")
            spacing: 12
            Caption { text: st.lab.state==="done" ? "Test klart" : st.lab.time; mono: true; color: Theme.cyan; size: 20 }
            Caption {
                Layout.fillWidth: true; size: 16
                text: st.lab.state==="done" ? "Öppna labbet för resultat och rapport." : st.lab.state==="paused" ? "Pausat"
                    : win.movement ? (st.lab.lastDirection ? "Senast markerat  ·  "+st.lab.lastDirection+"  ("+st.lab.marks+")" : "Markera när du byter håll") : st.lab.step
            }
            ActionButton { visible: win.movement; text: "Mot  M"; selected: st.lab.lastDirection==="Mot"; onClicked: win.val("mark","Mot") }
            ActionButton { visible: win.movement; text: "Från  F"; selected: st.lab.lastDirection==="Från"; onClicked: win.val("mark","Från") }
            ActionButton { text: "Till labbet"; onClicked: win.navigate(4) }
        }
    }
}
