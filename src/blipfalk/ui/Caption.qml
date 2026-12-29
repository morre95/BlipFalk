import QtQuick
import QtQuick.Layouts
Text {
    property bool mono: false
    property int size: 14
    color: Theme.ink
    font.family: mono ? Theme.mono : "Inter"
    font.pixelSize: size
    textFormat: Text.PlainText
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
    Layout.minimumWidth: 0
}
