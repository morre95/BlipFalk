import QtQuick
import QtQuick.Layouts
ColumnLayout {
    id: pairs
    required property var values
    Layout.fillWidth: true
    spacing: 8
    Repeater {
        model: Object.keys(pairs.values)
        RowLayout {
            required property string modelData
            Layout.fillWidth: true
            Caption { text: modelData; size: 13; color: Theme.sub; Layout.preferredWidth: 148 }
            Note { text: String(pairs.values[modelData]); color: Theme.ink; mono: true; size: 13 }
        }
    }
}
