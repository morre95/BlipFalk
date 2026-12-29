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
            Heading { text: "Signalnivå"; Layout.alignment: Qt.AlignHCenter }
            Item {
                id: meter
                Layout.fillWidth: true; Layout.fillHeight: true
                property int count: Number(st.metrics["Observationer"])
                property real dim: Math.min(width,height,280)
                onCountChanged: if(st.fresh) pulse.restart()
                Canvas {
                    id: dial
                    anchors.centerIn: parent
                    width: meter.dim; height: width
                    property int level: st.intensity
                    onLevelChanged: requestPaint()
                    onPaint: {
                        let c=getContext("2d"); c.reset()
                        let r=width/2
                        if(r<20) return
                        function arc(radius,a,b,ink,w) {
                            c.beginPath(); c.lineCap="round"; c.strokeStyle=ink
                            c.lineWidth=w; c.arc(r,r,radius,a,b); c.stroke()
                        }
                        arc(r-8,0,Math.PI*2,Theme.edge,8)
                        arc(r-21,0,Math.PI*2,Theme.edge,2)
                        let a=.75*Math.PI
                        if (level) arc(r-8,a,a+1.5*Math.PI*level/6,Theme.cyan,8)
                    }
                }
                Rectangle {
                    anchors.centerIn: parent; width: meter.dim-8; height: width; radius: width/2
                    border.color: Theme.cyan; border.width: 2; color: "transparent"; opacity: 0
                    NumberAnimation on opacity { id: pulse; running: false; from: .7; to: 0; duration: 210 }
                }
                Column {
                    anchors.centerIn: parent
                    Caption { text: st.value; mono: true; size: Math.max(24,Math.min(46,meter.dim*.22)); font.bold: true; color: Theme.cyan; anchors.horizontalCenter: parent.horizontalCenter }
                    Caption { text: "dBm"; size: 13; color: Theme.sub; anchors.horizontalCenter: parent.horizontalCenter }
                }
            }
            Caption { text: st.level+"   ·   "+st.metrics["Signalålder"]; Layout.alignment: Qt.AlignHCenter; color: Theme.sub; size: 13 }
            Heading {
                text: (st.trend==="Starkare" ? "↗   " : st.trend==="Svagare" ? "↘   " : "")+st.trend
                color: st.trend==="Starkare" ? Theme.good : st.trend==="Förlorad signal" ? Theme.bad : st.trend==="Svagare" ? Theme.warn : Theme.ink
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
                model: ["Medel","Spridning","Topp","Observationer","Frekvens"]
                ColumnLayout {
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true; Layout.preferredWidth: 160
                    spacing: 6
                    Caption { text: modelData; size: 13; color: Theme.sub }
                    Caption { text: index===2 ? st.peak : st.metrics[index===1 ? "Standardavvikelse" : modelData]; mono: true; size: win.small ? 15 : 18 }
                }
            }
        }
    }
    Note { text: "Starkare signal kan tyda på att du närmar dig mobilen. Hinder och orientering påverkar också."; size: 13 }
}
