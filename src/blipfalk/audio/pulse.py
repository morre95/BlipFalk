from array import array
from math import pi, sin


def period(dbm, fast, slow):
    return slow + (fast - slow) * max(0, min(1, (dbm + 95) / 50))


def tone(hz):
    return array(
        "h",
        (int(20000 * sin(2 * pi * hz * i / 48000) * sin(pi * i / 1920) ** 2) for i in range(1920)),
    ).tobytes()


class Pulse:
    def __init__(self):
        self.sink = None
        self.next = 0

    def stop(self):
        if self.sink:
            self.sink.reset()
            self.sink.deleteLater()
            self.sink = None
        self.next = 0

    def play(self, now, dbm, volume, hz, fast, slow):
        if now < self.next:
            return
        self._write(volume, hz)
        self.next = now + period(dbm, fast, slow)

    def preview(self, volume, hz):
        self._write(volume, hz)

    def _write(self, volume, hz):
        if not self.sink:
            from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices

            device = QMediaDevices.defaultAudioOutput()
            fmt = QAudioFormat()
            fmt.setChannelCount(1)
            fmt.setSampleRate(48000)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            if device.isNull() or not device.isFormatSupported(fmt):
                raise RuntimeError("Ingen ljudutgång för 48 kHz mono.")
            self.sink = QAudioSink(device, fmt)
            self.io = self.sink.start()
            if not self.io:
                raise RuntimeError("Ljudströmmen kunde inte öppnas.")
        self.sink.setVolume(volume / 100)
        data = tone(hz)
        if self.io.write(data) != len(data):
            raise RuntimeError("Ljudströmmen kunde inte ta emot pulsen.")
