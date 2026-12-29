import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Sheet {
    id: sheet
    readonly property bool edit: !st.scanning && !st.busy
    component NumberField: ColumnLayout {
        property string label
        property alias value: field.value
        property alias from: field.from
        property alias to: field.to
        Layout.fillWidth: true
        Caption { text: label; size: 13; color: Theme.sub }
        SpinBox { id: field; editable: true; Layout.fillWidth: true; from: 1; to: 100 }
    }
    Card {
        Heading { text: "Skanning" }
        Note { text: sheet.edit ? "Passivt läge kräver BlueZ-monitor och matchande flaggor. Aktiv BLE skickar skanningsförfrågningar utan att ansluta. Klassisk discovery söker BR/EDR. Radioläget kan inte verifieras." : "Stoppa skanningen för att byta adapter, metod eller jämförelseläge." }
        RowLayout {
            enabled: sheet.edit
            Pick { model: st.adapters; currentIndex: st.adapters.indexOf(st.adapter); displayText: st.adapter; Layout.preferredWidth: 132; onActivated: win.val("adapter",currentText) }
            Pick { model: st.modes; currentIndex: st.modes.indexOf(st.scanMode); Layout.preferredWidth: 194; onActivated: win.val("mode",currentText) }
            CheckBox { checked: st.paired; text: "Bara redan parkopplade enheter"; onClicked: win.act("paired") }
        }
    }
    Card {
        visible: st.sim
        enabled: sheet.edit
        Heading { text: "SIMULATION MODE"; color: Theme.warn }
        RowLayout {
            Pick { model: st.scenarios; currentIndex: st.scenarios.indexOf(st.scenario); Layout.preferredWidth: 244; onActivated: win.val("scenario",currentText) }
            Caption { text: "Slumpfrö" }
            TextField { id: seed; text: st.seed; Layout.fillWidth: true; validator: IntValidator {} }
            ActionButton { text: "Spara frö"; onClicked: win.val("seed",seed.text) }
        }
    }
    Card {
        enabled: !st.testing
        RowLayout {
            Heading { text: "Signalfilter"; Layout.fillWidth: true }
            Pick { id: filter; objectName: "filter"; model: st.filters; currentIndex: 2; Layout.preferredWidth: 210 }
        }
        RowLayout {
            spacing: 12
            NumberField { id: windowTime; label: "Fönster (s)"; value: st.config.window; to: 60 }
            NumberField { id: minimum; label: "Minst prov"; value: st.config.minimum; from: 2 }
            NumberField { id: stale; label: "Förlust (s)"; value: st.config.stale; to: 120 }
            NumberField { id: threshold; label: "Trend (0,1 dB/s)"; value: st.config.threshold*10; to: 200 }
            NumberField { id: hyst; label: "Hysteres (dB)"; value: st.config.hysteresis; from: 0; to: 10 }
        }
        ActionButton { objectName: "apply"; text: "Använd och börja ny signalserie"; onClicked: win.act("config",{method:filter.currentText,window:windowTime.value,minimum:minimum.value,stale:stale.value,threshold:threshold.value/10,hysteresis:hyst.value}) }
    }
    Card {
        Heading { text: "Ljudpulser" }
        RowLayout {
            NumberField { id: vol; label: "Volym (%)"; value: st.audio.volume; from: 0 }
            NumberField { id: hz; label: "Tonhöjd (Hz)"; value: st.audio.hz; from: 100; to: 2400 }
            NumberField { id: fast; label: "Kortast (ms)"; value: st.audio.fast; from: 80; to: 5000 }
            NumberField { id: slow; label: "Längst (ms)"; value: st.audio.slow; from: 80; to: 5000 }
        }
        ActionButton { text: "Spara ljudinställningar"; onClicked: win.act("audio",{volume:vol.value,hz:hz.value,fast:fast.value,slow:slow.value}) }
    }
}
