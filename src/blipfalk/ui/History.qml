import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

Card {
    id: graph
    Layout.fillHeight: true
    Layout.preferredWidth: 520
    pad: win.small ? 12 : 20
    property int range: 30
    property real zoom: 1
    property bool frozen: false
    property int selection: st.selection
    onSelectionChanged: {
        frozen=false
        trace=({points:[],span:30})
        plot.requestPaint()
    }
    property var trace: ({points:[],span:30})
    function update() {
        if (!frozen && visible) {
            let frame=win.bridge.series(range/zoom)
            if (!range && zoom>1) frame=win.bridge.series(frame.span/zoom)
            trace=frame
            plot.requestPaint()
        }
    }
    Timer { interval: 200; running: graph.visible && !graph.frozen; repeat: true; triggeredOnStart: true; onTriggered: graph.update() }
    RowLayout {
        Heading { text: "Signalhistorik"; Layout.fillWidth: true }
        ActionButton { compact: true; text: graph.frozen ? "Fortsätt" : "Pausa"; glyph: graph.frozen ? "play" : "pause"; onClicked: graph.frozen=!graph.frozen }
    }
    RowLayout {
        spacing: 4
        Repeater {
            model: ["15 s","30 s","60 s","5 min","Alla"]
            ActionButton {
                required property string modelData
                required property int index
                property int secs: [15,30,60,300,0][index]
                compact: true; text: modelData; selected: graph.range===secs; flatStyle: true
                enabled: !graph.frozen
                onClicked: { graph.range=secs; graph.zoom=1; graph.update() }
            }
        }
        Item { Layout.fillWidth: true }
        ActionButton { compact: true; text: "+"; tip: "Zooma in"; enabled: !graph.frozen && graph.zoom<8; onClicked: graph.zoom*=2 }
        ActionButton { compact: true; text: "−"; tip: "Zooma ut"; enabled: !graph.frozen && graph.zoom>1; onClicked: graph.zoom/=2 }
        ActionButton { compact: true; glyph: "reset"; tip: "Återställ diagram"; onClicked: { graph.frozen=false; graph.zoom=1; graph.range=30 } }
    }
    Canvas {
        id: plot
        Layout.fillHeight: true; Layout.fillWidth: true
        onPaint: {
            let ctx=getContext("2d");ctx.reset()
            let points=graph.trace.points, span=graph.trace.span
            let left=40,w=width-left-6,h=height-34
            if (h<=10 || w<=0) return
            let low=-110,high=-30
            for(let p of points) {
                low=Math.min(low,Math.floor(p[1]/10)*10)
                high=Math.max(high,Math.ceil(Math.max(p[1],p[3])/10)*10)
            }
            function y(v){return 9+h*(high-v)/(high-low)}
            function x(v){return left+v*w}
            ctx.font='12px "JetBrains Mono"'
            ctx.fillStyle=Theme.sub; ctx.lineWidth=1; ctx.strokeStyle=Theme.edge
            for(let j=0;j<=4;j++){
                let v=low+(high-low)*j/4
                ctx.fillText(Math.round(v).toString(),0,y(v)+4)
                ctx.beginPath();ctx.moveTo(left,y(v));ctx.lineTo(width,y(v));ctx.stroke()
            }
            for(let k=0;k<=4;k++){
                let s=span*(1-k/4)
                ctx.fillText(k===4 ? (graph.frozen||!st.following?"Slut":"Nu") : "−"+(s>=120 ? Math.round(s/60)+"m":s.toFixed(s<5?1:0)+"s"),x(k/4)-22,height-3)
            }
            for(let key of [1,3,2]){
                let color=[null,Theme.purple,Theme.cyan,Theme.warn][key]
                ctx.strokeStyle=color;ctx.fillStyle=color
                ctx.lineWidth=key===2?2.5:1.4
                ctx.setLineDash(key===3?[6,5]:[])
                ctx.beginPath()
                for(let i=0;i<points.length;i++){
                    let p=points[i]
                    if(i===0 || p[4]){
                        ctx.moveTo(x(p[0]),y(p[key]))
                        ctx.fillRect(x(p[0])-1,y(p[key])-1,3,3)
                        if (p[4]) {
                            ctx.fillStyle=Theme.warn
                            ctx.fillText("⋮",x(p[0])-6,13)
                            ctx.fillStyle=color
                        }
                    } else {
                        if (key===3) ctx.lineTo(x(p[0]),y(points[i-1][key]))
                        ctx.lineTo(x(p[0]),y(p[key]))
                    }
                }
                ctx.stroke()
            }
        }
        Caption { anchors.centerIn: parent; visible: !graph.trace.points.length; color: Theme.sub; text: "Inga observationer i tidsfönstret"; size: 13 }
    }
    RowLayout {
        spacing: 18
        Caption { text: "─  Rå RSSI"; size: 13; color: Theme.purple }
        Caption { text: "━  "+st.config.method; size: 13; color: Theme.cyan; Layout.fillWidth: true }
        Caption { text: "┄  Topp"; size: 13; color: Theme.warn }
        Caption { text: "dBm"; mono: true; size: 12; color: Theme.sub }
    }
}
