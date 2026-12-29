import QtQuick
import QtQuick.Controls

ComboBox {
    id: picker
    indicator: Caption {
        x: picker.width-width-10
        y: (picker.height-height)/2
        text: "⌄"; size: 16; color: Theme.cyan
    }
    background: Rectangle {
        color: Theme.raised
        border.color: picker.visualFocus ? Theme.cyan : Theme.edge
        border.width: picker.visualFocus ? 2 : 1
        radius: 6
        implicitHeight: 36
    }
}
