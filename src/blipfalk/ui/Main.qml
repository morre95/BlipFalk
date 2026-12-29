import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

ApplicationWindow {
    id: win
    required property var bridge
    readonly property var st: bridge.data
    readonly property bool canScan: !st.busy && (st.scanning || (st.powered && !st.problem && (st.scanMode!=="Passiv BLE" || st.passive)))
    property int page: 0
    property bool searching: false
    property int previousVisibility: Window.Windowed
    readonly property bool editing: activeFocusItem instanceof TextInput || activeFocusItem instanceof TextEdit
    readonly property bool movement: st.lab.index===4 && st.lab.state==="running"
    readonly property bool canMark: movement && !editing && (page===4 || searching)
    readonly property bool following: st.following
    onFollowingChanged: if (!following && searching) leaveSearch()
    readonly property bool small: width<1130 || height<760
    readonly property int pad: small ? 16 : 24
    readonly property var pages: ["Översikt","Enheter","Enhetsdetaljer","Diagnostik","S24 Discovery Lab","Kalibrering","Inställningar","Om BlipFalk"]
    readonly property var subtitles: ["Följ signalen från en vald enhet.","Välj en signal för den här sessionen.","Granska den valda signalens identitet och radiodata.","Kontrollera adapter, mätvärden och logg.","Testa din egen telefon med kontrollerade mätningar.","Jämför dina mätningar med de relativa signalnivåerna.","Ställ in skanning, filter och lokala ljudpulser.","Lokal mätning av Bluetooth-signal för Omarchy."]
    function act(name,args) { bridge.action(name,args || {}) }
    function val(name,v) { act(name, {value:v}) }
    function showSearch() {
        if (!st.following || searching) return
        previousVisibility=visibility
        searching=true
        visibility=Window.FullScreen
        finder.forceActiveFocus()
    }
    function leaveSearch() {
        if (!searching) return
        searching=false
        visibility=previousVisibility
        work.forceActiveFocus()
    }
    function navigate(n) { leaveSearch(); page=n; work.forceActiveFocus() }
    width: 1280; height: 800
    minimumWidth: 960; minimumHeight: 660
    visible: true
    title: "BlipFalk  ·  "+(searching ? "Sökläge" : pages[page])+(st.sim ? "  ·  SIMULATION MODE" : "")
    color: Theme.bg
    font.family: "Inter"; font.pixelSize: 14
    palette.window: Theme.panel
    palette.windowText: Theme.ink
    palette.text: Theme.ink
    palette.buttonText: Theme.ink
    palette.button: Theme.raised
    palette.base: Theme.bg
    palette.light: Theme.edge
    palette.mid: Theme.edge
    palette.dark: Theme.raised
    palette.placeholderText: Theme.sub
    palette.highlight: Theme.primary
    palette.highlightedText: Theme.bg
    palette.accent: Theme.primary
    Shortcut { sequence: "Space"; autoRepeat: false; enabled: win.canScan && !win.editing; onActivated: win.act("scan") }
    Shortcut { sequence: "F11"; autoRepeat: false; enabled: win.following || win.searching; onActivated: win.searching ? win.leaveSearch() : win.showSearch() }
    Shortcut { sequence: "M"; autoRepeat: false; enabled: win.canMark; onActivated: win.val("mark","Mot") }
    Shortcut { sequence: "F"; autoRepeat: false; enabled: win.canMark; onActivated: win.val("mark","Från") }
    Shortcut { sequence: "Ctrl+D"; onActivated: win.navigate(3) }
    Shortcut { sequence: "Ctrl+L"; onActivated: win.navigate(1) }
    Shortcut { sequence: "Ctrl+R"; onActivated: win.act("reset") }
    Shortcut { sequence: "Ctrl+E"; onActivated: win.act("export") }
    Shortcut { sequence: "Ctrl+M"; onActivated: win.act("sound") }
    Shortcut { sequence: "Ctrl+,"; onActivated: win.navigate(6) }
    Shortcut { sequence: "Ctrl+Q"; onActivated: win.close() }
    Shortcut { sequence: "Escape"; autoRepeat: false; onActivated: win.searching ? win.leaveSearch() : work.forceActiveFocus() }

    SearchView {
        id: finder
        anchors.fill: parent
        visible: win.searching
    }

    RowLayout {
        visible: !win.searching
        anchors.fill: parent
        spacing: 0
        Rectangle {
            color: Theme.panel
            Layout.preferredWidth: win.small ? 184 : 208
            Layout.fillHeight: true
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: win.small ? 12 : 16
                spacing: 8
                Image {
                    source: "../assets/brand/blipfalk-wordmark.svg"
                    Layout.preferredWidth: win.small ? 140 : 152
                    Layout.preferredHeight: 44
                    Layout.leftMargin: 4
                    Layout.bottomMargin: 28
                    sourceSize.width: 360
                    fillMode: Image.PreserveAspectFit
                }
                Repeater {
                    model: win.pages.slice(0,6)
                    Button {
                        required property int index
                        required property string modelData
                        property bool current: win.page===index
                        objectName: "nav"+index
                        Layout.fillWidth: true; Layout.preferredHeight: 44
                        text: modelData
                        leftPadding: win.small ? 6 : 12
                        rightPadding: 2
                        background: Rectangle {
                            color: parent.current ? Theme.raised : parent.hovered ? Theme.bg : "transparent"
                            radius: 8
                            border.width: parent.visualFocus ? 2 : 0
                            border.color: Theme.cyan
                        }
                        contentItem: RowLayout {
                            spacing: win.small ? 8 : 10
                            Image { source: "../assets/icons/"+["home","scan","device","diagnose","lab","tune","settings","info"][index]+".svg"; sourceSize.width: 36; Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
                            Caption { Layout.fillWidth: true; text: modelData; size: 13; color: win.page===index ? Theme.primary : Theme.sub; font.weight: Font.Medium }
                        }
                        onClicked: win.navigate(index)
                    }
                }
                Item { Layout.fillHeight: true }
                Repeater {
                    model: 2
                    Button {
                        required property int index
                        objectName: "nav"+(index+6)
                        Layout.fillWidth: true; Layout.preferredHeight: 44
                        text: win.pages[index+6]
                        leftPadding: win.small ? 6 : 12
                        background: Rectangle {
                            radius: 8; color: win.page===index+6 ? Theme.raised : parent.hovered ? Theme.bg : "transparent"
                            border.width: parent.visualFocus ? 2 : 0; border.color: Theme.cyan
                        }
                        contentItem: RowLayout {
                            spacing: 10
                            Image { source: "../assets/icons/"+(index===0 ? "settings" : "info")+".svg"; sourceSize.width: 36; Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
                            Caption { Layout.fillWidth: true; text: win.pages[index+6]; size: 13; color: win.page===index+6 ? Theme.primary : Theme.sub; font.weight: Font.Medium }
                        }
                        onClicked: win.navigate(index+6)
                    }
                }
            }
        }
        ColumnLayout {
            spacing: 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            Rectangle {
                Layout.fillWidth: true; Layout.preferredHeight: win.small ? 56 : 64
                color: Theme.panel
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: win.pad; anchors.rightMargin: win.pad
                    spacing: win.small ? 10 : 16
                    Image { source: "../assets/icons/bt.svg"; sourceSize.width: 44; Layout.preferredWidth: 22; Layout.preferredHeight: 22 }
                    Caption { text: st.adapter+"   /   "+st.scanMode; size: 13; font.weight: Font.Medium }
                    Caption { text: st.busy ? "Vänta…" : st.scanning ? "●  Skannar" : st.powered ? "○  Redo" : "×  Ej redo"; size: 13; color: st.scanning ? Theme.good : st.powered ? Theme.sub : Theme.warn }
                    Item { Layout.fillWidth: true }
                    Caption { visible: st.sim || st.paired; text: (st.sim ? "SIMULATION MODE" : "")+(st.paired ? "  •  Parkopplad" : ""); color: Theme.warn; size: 12; font.weight: Font.DemiBold }
                    ActionButton { glyph: st.sound ? "sound":"mute"; tip: "Ljudpulser · Ctrl+M"; selected: st.sound; onClicked: win.act("sound") }
                    ActionButton {
                        objectName: "scan"; text: st.scanning ? "Stoppa skanning" : "Starta skanning"
                        primary: !st.scanning; enabled: win.canScan
                        tip: "Space"; onClicked: { win.act("scan"); if(!st.scanning && !st.problem && win.page===0) win.navigate(1) }
                    }
                }
            }
            ColumnLayout {
                Layout.fillHeight: true; Layout.fillWidth: true
                Layout.margins: win.pad; Layout.bottomMargin: win.small ? 8 : 16
                spacing: win.small ? 10 : 16
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        spacing: 4; Layout.fillWidth: true
                        Caption { text: win.pages[page]; size: win.small ? 23 : 26; font.bold: true }
                        Caption { text: win.subtitles[page]; Layout.fillWidth: true; color: Theme.sub; size: 14 }
                    }
                    ActionButton {
                        objectName: "compare"
                        visible: (win.page===0 || (win.page===1 && !st.comparison.open)) && st.scanning && !st.testing
                        enabled: !st.busy
                        text: st.comparison.open ? "Visa jämförelse" : "Hitta rätt signal"
                        onClicked: { if (!st.comparison.open) win.act("compare"); win.navigate(1) }
                    }
                    ActionButton {
                        objectName: "searchMode"
                        visible: win.page===0 || win.page===4
                        enabled: st.following
                        primary: st.following
                        text: "Sökläge  F11"
                        tip: st.following ? "Visa signalen i helskärm" : "Välj en enhet och starta följning först"
                        onClicked: win.showSearch()
                    }
                    ActionButton { visible: win.page===0; glyph: "reset"; tip: "Nollställ topp · Ctrl+R"; onClicked: win.act("reset") }
                    ActionButton { visible: win.page===0; glyph: "diagnose"; tip: "Diagnostik · Ctrl+D"; onClicked: win.navigate(3) }
                }
                Rectangle {
                    visible: alert.text!==""
                    Layout.fillWidth: true; Layout.preferredHeight: 44
                    color: Theme.raised; radius: 8
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 6
                        Caption { id: alert; Layout.leftMargin: 8; Layout.fillWidth: true; size: 13; color: Theme.warn
                            text: st.problem || (!st.passive && st.scanMode==="Passiv BLE" && st.powered ? "Passivt monitorstöd saknas. Aktiv BLE kan användas utan parkoppling." : "") }
                        ActionButton { visible: !st.problem; compact: true; text: "Välj Aktiv BLE"; onClicked: win.val("mode","Aktiv BLE") }
                        ActionButton { visible: !!st.problem; compact: true; text: "Diagnostik"; onClicked: win.navigate(3) }
                    }
                }
                StackLayout {
                    id: work
                    currentIndex: win.page
                    Layout.fillWidth: true; Layout.fillHeight: true
                    Dashboard {}
                    Scanner {}
                    Details {}
                    Diagnostics {}
                    Lab {}
                    Calibration {}
                    SettingsPage {}
                    About {}
                }
            }
            Rectangle {
                Layout.fillWidth: true; Layout.preferredHeight: 32; color: Theme.panel
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 12
                    Caption { text: "BlipFalk"; size: 12; color: Theme.primary; font.weight: Font.DemiBold }
                    Caption { text: st.notice; Layout.fillWidth: true; size: 12; color: Theme.sub; ToolTip.text: text; ToolTip.visible: hoveredNotice.hovered && truncated; HoverHandler {id: hoveredNotice} }
                    Caption { text: st.paired ? "Jämförelse" : "Ingen parkoppling"; size: 12; color: Theme.sub }
                }
            }
        }
    }
}
