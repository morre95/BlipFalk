import QtQuick
import QtQuick.Layouts
Rectangle {
    default property alias items: content.data
    property int pad: 20
    property alias gap: content.spacing
    Layout.fillWidth: true
    implicitHeight: content.implicitHeight+pad*2
    color: Theme.panel
    radius: 12
    ColumnLayout {
        id: content
        anchors.fill: parent
        anchors.margins: parent.pad
        spacing: 12
    }
}
