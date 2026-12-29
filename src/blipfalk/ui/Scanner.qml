import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

ColumnLayout {
    spacing: 12
    ComparisonPanel { visible: st.comparison.open; Layout.fillWidth: true; Layout.fillHeight: true }
    RowLayout {
        visible: !st.comparison.open
        spacing: 10
        TextField { id: query; Layout.fillWidth: true; placeholderText: "Sök namn eller adress"; selectByMouse: true }
        Pick { id: kind; model: ["Alla namn","Med namn","Okända"]; Layout.preferredWidth: 144 }
        TextField { id: maker; placeholderText: "Tillverkare"; Layout.preferredWidth: 144 }
        Pick { id: sort; model: ["Signalstyrka","Namn","Senast sedd","Antal prov","Tillverkare"]; Layout.preferredWidth: 164 }
        ActionButton { text: st.reveal ? "Maskera" : "Visa adress"; onClicked: win.act("reveal") }
    }
    RowLayout {
        visible: !st.comparison.open
        Layout.leftMargin: 16; Layout.rightMargin: 16
        spacing: 12
        Repeater {
            model: ["Namn och adress","Tillverkare","Signal","RSSI-ålder","Prov","Status"]
            Caption {
                required property string modelData
                required property int index
                Layout.preferredWidth: [1,114,124,80,54,104][index]; Layout.fillWidth: index===0
                text: modelData; size: 12; color: Theme.sub; font.weight: Font.Medium
            }
        }
    }
    ListView {
        id: devices
        visible: !st.comparison.open
        Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 8
        ScrollBar.vertical: ScrollBar {}
        property var rows: st.devices.filter(d=> (d.name+" "+d.addr).toLowerCase().includes(query.text.toLowerCase()) &&
            d.maker.toLowerCase().includes(maker.text.toLowerCase()) &&
            (kind.currentIndex===0 || (kind.currentIndex===1)===(d.name!=="N/A"))).sort((a,b)=>
            [Number(a.stale)-Number(b.stale) || b.rssi-a.rssi,a.name.localeCompare(b.name),a.age-b.age,b.count-a.count,a.maker.localeCompare(b.maker)][sort.currentIndex])
        model: rows.length
        delegate: Button {
            required property int index
            property var d: devices.rows[index] || ({name:"",age:0})
            objectName: "candidate"+index
            width: devices.width-4; height: 88; padding: 14
            enabled: st.scanning && st.selectable
            Accessible.name: "Välj "+d.name
            background: Rectangle {
                color: parent.hovered || parent.d.selected ? Theme.raised : Theme.panel
                border.width: parent.visualFocus || parent.d.selected ? 2 : 0
                border.color: Theme.cyan; radius: 10
            }
            contentItem: RowLayout {
                spacing: 12
                ColumnLayout {
                    Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 3
                    Caption { text: (d.phoneHint ? "Telefon  ·  " : "")+d.name; font.weight: Font.DemiBold; Layout.fillWidth: true }
                    Caption { text: d.addr+"  ·  "+d.kind; mono: true; size: 12; color: Theme.sub; Layout.fillWidth: true }
                    Caption { text: "UUID   "+d.uuid; size: 12; color: Theme.sub; Layout.fillWidth: true }
                }
                Caption { text: d.maker || ""; Layout.preferredWidth: 114 }
                RowLayout {
                    Layout.preferredWidth: 124; spacing: 3
                    Repeater {
                        model: 6
                        Rectangle { required property int index; Layout.alignment: Qt.AlignBottom; implicitHeight: 4+index*3; implicitWidth: 4; radius: 1; color: index<d.bars && !d.stale ? Theme.cyan : Theme.edge }
                    }
                    Caption { mono: true; text: d.stale ? " N/A" : " "+d.rssi+" dBm"; size: 12 }
                }
                Caption { text: d.age.toFixed(1)+" s"; mono: true; size: 13; Layout.preferredWidth: 80 }
                Caption { text: String(d.count); mono: true; size: 13; Layout.preferredWidth: 54 }
                Caption { text: d.status||""; size: 13; color: d.stale && !d.recentData ? Theme.bad : Theme.warn; Layout.preferredWidth: 104 }
            }
            onClicked: { win.val("select",d.key); win.navigate(st.testing ? 4 : 0) }
        }
        Caption { anchors.centerIn: parent; visible: devices.count===0; text: st.scanning ? "Inga matchande observationer ännu." : "Starta skanning för att se enheter."; color: Theme.sub }
    }
    Note {
        visible: !st.comparison.open
        text: !st.selectable ? "Enheten är låst under testet."
            : st.scanMode==="Klassisk BR/EDR" ? "Öppna mobilens Bluetooth-sida. Jämför den publika adressen med telefonens statusinformation. Synligheten kan vara tillfällig."
            : "En Samsung-rad kan vara en annan enhet. Saknas mobilen? Prova Klassisk BR/EDR med mobilens Bluetooth-sida öppen."
        size: 13
    }
}
