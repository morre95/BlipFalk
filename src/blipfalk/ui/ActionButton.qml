import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Button {
    id: b
    property bool primary: false
    property bool flatStyle: false
    property bool selected: false
    property bool compact: false
    property string glyph: ""
    property string tip: ""
    property color ink: primary ? Theme.bg : (selected ? Theme.cyan : Theme.ink)
    implicitHeight: compact ? 30 : 36
    implicitWidth: inner.implicitWidth + (compact ? 18 : 28)
    focusPolicy: Qt.StrongFocus
    opacity: enabled ? 1 : 0.52
    Accessible.name: text || tip
    ToolTip.visible: hovered && tip !== ""
    ToolTip.text: tip
    ToolTip.delay: 450
    background: Rectangle {
        color: b.down ? Theme.edge : b.primary ? (b.hovered ? Theme.cyan : Theme.primary) :
            b.selected || b.hovered ? Theme.edge : b.flatStyle ? "transparent" : Theme.raised
        border.width: b.visualFocus ? 2 : 0
        border.color: b.primary ? Theme.ink : Theme.cyan
        radius: 8
    }
    contentItem: Item {
        Row {
            id: inner
            anchors.centerIn: parent
            spacing: 8
            Image { visible: b.glyph!==""; source: visible ? "../assets/icons/"+b.glyph+".svg" : ""; width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter }
            Caption { visible: b.text!==""; text: b.text; color: b.ink; size: 13; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        }
    }
}
