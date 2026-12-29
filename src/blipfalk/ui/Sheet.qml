import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
Flickable {
    id: sheet
    default property alias cards: stack.data
    clip: true
    contentWidth: width
    contentHeight: stack.implicitHeight+12
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    ColumnLayout {
        id: stack
        spacing: 16
        width: sheet.width-12
    }
    Connections {
        target: sheet.Window.window
        function onActiveFocusItemChanged() {
            const item=sheet.Window.window.activeFocusItem
            if (!sheet.visible || !item || !item.activeFocus || !item.visible) return
            let p=item
            while (p && p!==stack) p=p.parent
            if (!p) return
            let y=item.mapToItem(stack,0,0).y
            if (y<sheet.contentY) sheet.contentY=Math.max(0,y-16)
            else if (y+item.height>sheet.contentY+sheet.height)
                sheet.contentY=Math.min(sheet.contentHeight-sheet.height, y+item.height-sheet.height+16)
        }
    }
}
