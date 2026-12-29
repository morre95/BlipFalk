import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

ColumnLayout {
    spacing: win.small ? 10 : 16
    Card {
        pad: win.small ? 12 : 16
        RowLayout {
            spacing: win.small ? 10 : 16
            Image { source: "../assets/icons/device.svg"; sourceSize.width: 48; Layout.preferredHeight: 24; Layout.preferredWidth: 24 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Heading { text: st.has ? st.chosen.name : "Ingen enhet vald"; Layout.fillWidth: true }
                Caption { text: st.has ? st.chosen.addr : "Välj en egen testenhet i skannern."; color: Theme.sub; size: 12; mono: st.has; Layout.fillWidth: true }
            }
            Caption { visible: st.has; text: st.lab.verified ? "✓  Manuellt styrkt" : "◇  Obekräftad"; size: 13; color: st.lab.verified ? Theme.good : Theme.warn }
            ActionButton { text: st.has ? "Byt enhet" : "Välj enhet"; onClicked: win.navigate(1); enabled: !st.testing; flatStyle: st.has }
            ActionButton { objectName: "follow"; text: st.following ? "Stoppa följning" : "Starta följning"; primary: !st.following; enabled: st.has && st.scanning; onClicked: win.act("follow") }
        }
    }
    RowLayout {
        Layout.fillHeight: true; Layout.fillWidth: true
        spacing: win.small ? 10 : 16
        Card {
            Layout.fillHeight: true
            Layout.preferredWidth: win.width*.26
            Layout.maximumWidth: win.width*.26
            pad: win.small ? 12 : 16
            gap: 8
            Heading { text: "Signalnivå  ·  "+st.config.method; size: 15; Layout.alignment: Qt.AlignHCenter }
            SignalMeter {
                objectName: "dashboardMeter"
                Layout.fillWidth: true; Layout.fillHeight: true
            }
            Caption { text: st.level+"   ·   "+st.metrics["Signalålder"]; Layout.alignment: Qt.AlignHCenter; color: Theme.sub; size: 13 }
            Heading {
                text: (st.trend==="Starkare" ? "↗   " : st.trend==="Svagare" ? "↘   " : "")+st.trend
                color: st.trend==="Starkare" ? Theme.good : st.trend==="Förlorad signal" ? Theme.bad : st.trend==="Svagare" || st.trend==="Väntar på RSSI" ? Theme.warn : Theme.ink
                Layout.alignment: Qt.AlignHCenter; size: win.small ? 15 : 17
            }
        }
        History {}
    }
    Card {
        pad: win.small ? 12 : 16
        RowLayout {
            Layout.fillWidth: true
            Repeater {
                model: ["Rå RSSI","Medel","Spridning","Topp","Observationer","Frekvens"]
                ColumnLayout {
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true; Layout.preferredWidth: 160
                    spacing: 6
                    Caption { text: modelData; size: 13; color: Theme.sub }
                    Caption { text: index===3 ? st.peak : st.metrics[index===2 ? "Standardavvikelse" : modelData]; mono: true; size: win.small ? 15 : 18 }
                }
            }
        }
    }
    Note {
        text: st.trend==="Väntar på RSSI" ? "BlueZ rapporterar annonsdata för vald adress. Styrkan är okänd tills ett nytt RSSI-värde kommer."
              : st.fresh && st.intensity===1 && !st.testing ? "Mycket svag signal. Om mobilen ligger nära, kontrollera adressen och prova Hitta rätt signal."
              : "Starkare signal kan tyda på att du närmar dig mobilen. Hinder och orientering påverkar också."
        size: 13
    }
}
