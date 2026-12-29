"""BlueZ discovery via Bleak, counting only new RSSI fields on the system bus."""

import asyncio
from contextlib import suppress

from bleak import BleakScanner
from bleak.assigned_numbers import AdvertisementDataType
from dbus_fast import BusType, Message, MessageFlag, MessageType, Variant
from dbus_fast.aio import MessageBus

from .base import MODES, NA, Adapter, Observation, clock

ADAPTER = "org.bluez.Adapter1"
MONITOR = "org.bluez.AdvertisementMonitorManager1"
DEVICE = "org.bluez.Device1"
BLUEZ = "org.bluez"
DBUS = "org.freedesktop.DBus"
# InterfacesAdded is emitted by ObjectManager at "/", not the Device1 object path.
RULE = "type='signal',sender='org.bluez'"
# BlueZ 5.88 removes its 8 dB delta threshold only for a proximity filter.
# Use the lowest legal RSSI, so even weak valid observations are eligible.
RSSI_FLOOR = -127


def plain(props):
    return {key: v.value for key, v in props.items()}


async def call(bus, path, interface, member, signature="", body=None, destination=BLUEZ):
    reply = await asyncio.wait_for(
        bus.call(
            Message(
                destination=destination,
                path=path,
                interface=interface,
                member=member,
                signature=signature,
                body=body or [],
                flags=MessageFlag.NO_AUTOSTART,
            )
        ),
        3,
    )
    if reply.message_type == MessageType.ERROR:
        raise RuntimeError(f"{reply.error_name} · {reply.body[0] if reply.body else member}")
    return reply.body


async def objects(bus):
    return (await call(bus, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects"))[0]


def adapters(items):
    result = []
    for path, ifaces in sorted(items.items()):
        if ADAPTER not in ifaces:
            continue
        props = plain(ifaces[ADAPTER])
        monitor = plain(ifaces.get(MONITOR, {}))
        passive = "or_patterns" in monitor.get("SupportedMonitorTypes", [])
        features = [
            *props.get("Roles", []),
            *monitor.get("SupportedMonitorTypes", []),
            *monitor.get("SupportedFeatures", []),
        ]
        result.append(
            Adapter(path.rsplit("/", 1)[1], props["Powered"], passive, ", ".join(features) or NA)
        )
    return result


class LinuxBlueZBackend:
    simulated = False

    def __init__(self):
        self.bus = None
        self.scanner = None
        self.classic = False
        self.emit = None
        self.cache = {}
        self.labels: dict[str, tuple[str, bool]] = {}
        self.payload_times: dict[str, float] = {}
        self.path = ""
        self.bus_status = NA
        self.service = NA
        self.failure = None

    def last_payload(self, address: str) -> float | None:
        return self.payload_times.get(address)

    def label(self, observation):
        return self.labels.get(observation.address, (observation.name, False))

    async def probe(self):
        bus = None
        self.bus_status = "Ej åtkomlig"
        self.service = NA
        try:
            bus = await asyncio.wait_for(MessageBus(bus_type=BusType.SYSTEM).connect(), 3)
            self.bus_status = "OK"
            self.service = "Ej åtkomlig"
            result = adapters(await objects(bus))
            self.service = "Aktiv"
            if self.bus and not self.bus.connected:
                raise RuntimeError("D-Bus-anslutningen bröts.")
            if self.failure:
                raise RuntimeError(self.failure)
            return result
        finally:
            if bus:
                bus.disconnect()

    def _signal(self, msg):
        if msg.message_type != MessageType.SIGNAL or not self.emit:
            return
        path = msg.path
        if msg.member == "InterfacesAdded":
            path, ifaces = msg.body
            props = ifaces.get(DEVICE, {})
            invalid = []
        elif msg.member == "InterfacesRemoved":
            path, removed = msg.body
            if ADAPTER in removed and path == self.path:
                self.failure = "Adaptern kopplades ur."
            if DEVICE in removed:
                removed_device = self.cache.pop(path, {})
                self.payload_times.pop(removed_device.get("Address"), None)
                self.labels.pop(removed_device.get("Address"), None)
            return
        elif msg.member == "PropertiesChanged":
            interface, props, invalid = msg.body
            if interface == ADAPTER and path == self.path:
                changed = plain(props)
                if changed.get("Powered") is False or (
                    changed.get("Discovering") is False and self.mode != MODES[0]
                ):
                    self.failure = "Adaptern eller discovery stängdes av."
            if interface != DEVICE:
                return
        else:
            return
        if not path.startswith(self.path + "/dev_"):
            return
        values = self.cache.setdefault(path, {})
        previous = values.get("Address")
        if previous and "Address" in props and props["Address"].value != previous:
            values.clear()
        values.update(plain(props))
        for key in invalid:
            values.pop(key, None)
        address = values.get("Address")
        if previous and previous != address:
            self.payload_times.pop(previous, None)
            self.labels.pop(previous, None)
        if not address:
            return
        # Classic discovery can report the phone name after its only RSSI.
        self.labels[address] = (values.get("Name") or NA, values.get("Icon") == "phone")
        # Only live, non-empty data fields count here. GetManagedObjects and
        # unrelated changes (e.g. Name) carry no evidence of a recent advert.
        if any(key in props and values.get(key) for key in ("ManufacturerData", "ServiceData")):
            self.payload_times[address] = clock()
        # Never count cached RSSI on another property change, even if Bleak calls back.
        if "RSSI" not in props or "RSSI" not in values or not RSSI_FLOOR <= values["RSSI"] <= 20:
            return
        self.emit(
            Observation(
                address,
                values["RSSI"],
                clock(),
                values.get("Name") or NA,
                values.get("AddressType", NA),
                next(iter(values.get("ManufacturerData", {})), None),
                tuple(values.get("UUIDs", [])),
                values.get("TxPower"),
                values.get("Paired", False),
            )
        )

    async def start(self, adapter, mode, emit):
        await self.stop()
        self.path = f"/org/bluez/{adapter}"
        self.mode = mode
        try:
            self.bus = bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            items = await objects(bus)
            target = next((a for a in adapters(items) if a.name == adapter), None)
            if not target or not target.powered:
                raise RuntimeError("Adaptern saknas eller är avstängd.")
            self.cache = {
                p: plain(v[DEVICE])
                for p, v in items.items()
                if DEVICE in v and p.startswith(self.path + "/")
            }
            await call(bus, "/org/freedesktop/DBus", DBUS, "AddMatch", "s", [RULE], DBUS)
            bus.add_message_handler(self._signal)
            pending = []
            self.emit = pending.append
            if mode == MODES[2]:
                await call(
                    bus,
                    self.path,
                    ADAPTER,
                    "SetDiscoveryFilter",
                    "a{sv}",
                    [{"Transport": Variant("s", "bredr"), "RSSI": Variant("n", RSSI_FLOOR)}],
                )
                await call(bus, self.path, ADAPTER, "StartDiscovery")
                self.classic = True
            else:
                passive = mode == MODES[0]
                if passive and not target.passive:
                    raise RuntimeError("Passivt monitorstöd saknas. Välj Aktiv BLE manuellt.")
                args = {"adapter": adapter}
                if passive:
                    args["or_patterns"] = [
                        (0, AdvertisementDataType.FLAGS, bytes([n])) for n in range(8)
                    ]
                else:
                    # DuplicateData affects ManufacturerData/ServiceData, not RSSI.
                    args["filters"] = {"DuplicateData": True, "RSSI": RSSI_FLOOR}
                self.scanner = BleakScanner(
                    scanning_mode="passive" if passive else "active", bluez=args
                )
                await self.scanner.start()
            self.emit = emit
            for observation in pending:
                emit(observation)
        except BaseException:
            with suppress(Exception):
                await self.stop()
            raise

    async def stop(self):
        self.emit = None
        self.failure = None
        try:
            if self.scanner:
                await asyncio.wait_for(self.scanner.stop(), 3)
            if self.classic:
                await call(self.bus, self.path, ADAPTER, "StopDiscovery")
        finally:
            self.scanner = None
            self.classic = False
            if self.bus:
                self.bus.disconnect()
                self.bus = None
            self.cache.clear()
            self.labels.clear()
            self.payload_times.clear()
