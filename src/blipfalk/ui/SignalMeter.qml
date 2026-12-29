import QtQuick
import QtQuick.Layouts

Item {
    id: meter
    property int maximum: 280
    property int flashes: 0
    readonly property real dim: Math.max(0, Math.min(width, height, maximum))
    readonly property int level: st.intensity
    readonly property int session: st.selection
    readonly property bool live: visible && st.following
    onSessionChanged: clear()
    onLiveChanged: if (!live) clear()
    function clear() {
        flashes=0
        if (!pulses) return
        for (let i=0; i<pulses.count; i++) {
            const item=pulses.itemAt(i)
            if (item) item.cancel()
        }
    }
    Connections {
        target: win.bridge
        enabled: meter.live
        function onSampleArrived() {
            const item=pulses.itemAt(meter.flashes % pulses.count)
            if (item) item.flash()
            meter.flashes++
        }
    }
    Canvas {
        anchors.centerIn: parent
        width: meter.dim; height: width
        property int intensity: meter.level
        onIntensityChanged: requestPaint()
        onPaint: {
            let c=getContext("2d"); c.reset()
            let r=width/2
            if (r<30) return
            function arc(radius,a,b,ink,w) {
                c.beginPath(); c.lineCap="round"; c.strokeStyle=ink
                c.lineWidth=w; c.arc(r,r,radius,a,b); c.stroke()
            }
            const thickness=Math.max(6, Math.min(16, width*.033))
            const outer=r-thickness/2-3
            const a=.75*Math.PI
            arc(outer,0,Math.PI*2,Theme.edge,thickness)
            arc(outer-thickness-6,0,Math.PI*2,Theme.edge,2)
            if (intensity) arc(outer,a,a+1.5*Math.PI*intensity/6,Theme.cyan,thickness)
        }
    }
    Column {
        anchors.centerIn: parent
        Caption {
            text: st.value; mono: true
            size: Math.max(22,Math.min(meter.maximum*.22, meter.dim*.24))
            font.bold: true; color: st.fresh ? Theme.cyan : Theme.sub
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Caption {
            text: "dBm"; size: Math.max(13,Math.min(28,meter.dim*.055))
            color: Theme.sub; anchors.horizontalCenter: parent.horizontalCenter
        }
    }
    // A separate short-lived dot for each sample, even within a single UI frame.
    Repeater {
        id: pulses
        model: 16
        Rectangle {
            id: dot
            required property int index
            readonly property real angle: Math.PI*(.73 - index*.46/15)
            readonly property real distance: meter.dim*.5 - Math.min(16,meter.dim*.033) - 13
            width: Math.max(4,Math.min(10,meter.dim*.022)); height: width; radius: width/2
            x: (meter.width-width)/2 + Math.cos(angle)*distance
            y: (meter.height-height)/2 + Math.sin(angle)*distance
            color: Theme.cyan; opacity: 0
            function flash() { fade.restart() }
            function cancel() { fade.stop(); opacity=0 }
            NumberAnimation {
                id: fade; target: dot; property: "opacity"
                from: 1; to: 0; duration: 300; easing.type: Easing.InQuad
            }
        }
    }
}
