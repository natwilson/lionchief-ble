"""
Copyright (c) Jordan Maxwell, All Rights Reserved.
See LICENSE file in the project root for full license information.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Iterable

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    establish_connection,
)

from lionchief.lighting import LionChiefLightingController
from lionchief.motor import LionChiefMotorController
from lionchief.protocol import (
    LIONCHIEF_NOTIFY_CHARACTERISTIC_UUID,
    LIONCHIEF_SERVICE_UUID,
    LIONCHIEF_WRITE_CHARACTERISTIC_UUID,
    CommandEcho,
    TrainStatus,
    build_frame,
    parse_notification,
)
from lionchief.sound import LionChiefSoundController

_LOGGER = logging.getLogger(__name__)

DEFAULT_CONNECT_ATTEMPTS = 3


class LionChiefConnection(object):
    """
    Represents a connection to a LionChief train.

    The caller supplies the :class:`~bleak.backends.device.BLEDevice` (from
    Home Assistant's bluetooth integration, an ESPHome proxy, or
    :func:`discover_trains`); this class never scans by itself.
    """

    LionChiefServiceId = LIONCHIEF_SERVICE_UUID

    def __init__(
        self,
        ble_device: BLEDevice,
        advertisement_data: AdvertisementData | None = None,
        *,
        disconnected_callback: Callable[[LionChiefConnection], None] | None = None,
        notification_callback: Callable[[TrainStatus | CommandEcho], None] | None = None,
        max_attempts: int = DEFAULT_CONNECT_ATTEMPTS,
    ) -> None:
        """
        Initialize a LionChiefConnection object.

        Args:
            ble_device (BLEDevice): The train's BLE device.
            advertisement_data (AdvertisementData): Optional latest advertisement.
            disconnected_callback: Called with this connection when the link drops.
            notification_callback: Called with each decoded notification: a
                TrainStatus, or a CommandEcho for every frame the engine received.
            max_attempts (int): Connection attempts passed to bleak-retry-connector.
        """

        self._ble_device = ble_device
        self._advertisement_data = advertisement_data
        self._disconnected_callback = disconnected_callback
        self._notification_callback = notification_callback
        self._max_attempts = max_attempts
        self._client: BleakClientWithServiceCache | None = None
        self._connect_lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()

        self.motor = LionChiefMotorController(self)
        self.sound = LionChiefSoundController(self)
        self.lighting = LionChiefLightingController(self)

    @property
    def ble_device(self) -> BLEDevice:
        return self._ble_device

    @property
    def address(self) -> str:
        return self._ble_device.address

    @property
    def name(self) -> str:
        return self._ble_device.name or self._ble_device.address

    @property
    def manufacturer_data(self) -> dict[int, bytes]:
        if self._advertisement_data is None:
            return {}
        return dict(self._advertisement_data.manufacturer_data)

    @property
    def client(self) -> BleakClientWithServiceCache | None:
        return self._client

    # Upstream exposed the BleakClient as ``train``.
    train = client

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    def set_ble_device(
        self,
        ble_device: BLEDevice,
        advertisement_data: AdvertisementData | None = None,
    ) -> None:
        """
        Update the BLE device, e.g. when Home Assistant reports the train via a
        different adapter or proxy. Takes effect on the next connect.
        """

        self._ble_device = ble_device
        if advertisement_data is not None:
            self._advertisement_data = advertisement_data

    async def connect(self) -> None:
        """
        Connect to the train with bleak-retry-connector. No-op if already connected.
        """

        async with self._connect_lock:
            if self.is_connected:
                return

            _LOGGER.debug("Connecting to %s (%s)", self.name, self.address)
            self._client = await establish_connection(
                BleakClientWithServiceCache,
                self._ble_device,
                self.name,
                disconnected_callback=self._on_disconnected,
                max_attempts=self._max_attempts,
                ble_device_callback=lambda: self._ble_device,
            )
            _LOGGER.debug("Connected to %s", self.name)
            try:
                await self._client.start_notify(
                    LIONCHIEF_NOTIFY_CHARACTERISTIC_UUID, self._on_notification
                )
            except BleakError:
                # Commands still work without notifications.
                _LOGGER.debug("Could not subscribe to %s notifications", self.name, exc_info=True)

    def _on_notification(self, _sender: object, data: bytearray) -> None:
        _LOGGER.debug("Notification from %s: %s", self.name, bytes(data).hex())
        parsed = parse_notification(data)
        if parsed is not None and self._notification_callback is not None:
            self._notification_callback(parsed)

    async def disconnect(self) -> None:
        """
        Disconnect from the train. Sends nothing to the train first.
        """

        async with self._connect_lock:
            client, self._client = self._client, None
            if client is not None and client.is_connected:
                _LOGGER.debug("Disconnecting from %s", self.name)
                await client.disconnect()

    def _on_disconnected(self, client: BleakClientWithServiceCache) -> None:
        if client is not self._client:
            return
        _LOGGER.debug("%s disconnected", self.name)
        self._client = None
        if self._disconnected_callback is not None:
            self._disconnected_callback(self)

    async def send_train_command(
        self, command_id: int, values: Iterable[int] | None = None
    ) -> None:
        """
        Send a command to the train, connecting first if needed. If the write
        fails, reconnects and retries once.

        Args:
            command_id (int): The ID of the command.
            values (iterable of int): The values sent with the command. Not modified.
        """

        frame = build_frame(command_id, values)

        async with self._write_lock:
            for attempt in (1, 2):
                await self.connect()
                _LOGGER.debug("Sending command to %s: %s", self.name, frame.hex())
                try:
                    client = self._client
                    if client is None:
                        raise BleakError(f"{self.name} disconnected before write")
                    await client.write_gatt_char(
                        LIONCHIEF_WRITE_CHARACTERISTIC_UUID, frame
                    )
                    return
                except BleakError:
                    if attempt == 2:
                        raise
                    _LOGGER.debug("Write to %s failed; reconnecting", self.name, exc_info=True)
                    await self.disconnect()


def is_lionchief(advertisement_data: AdvertisementData) -> bool:
    """Return True if an advertisement includes the LionChief service UUID."""
    return LIONCHIEF_SERVICE_UUID in (u.lower() for u in advertisement_data.service_uuids)


async def discover_trains(timeout: float = 10.0) -> list[LionChiefConnection]:
    """
    Scan for nearby trains advertising the LionChief service.

    For standalone scripts; Home Assistant integrations should pass in the
    BLEDevice from HA's bluetooth integration instead.

    Args:
        timeout (float): Seconds to scan.

    Returns:
        A LionChiefConnection (not yet connected) for each train found.
    """

    found = await BleakScanner.discover(
        timeout=timeout, return_adv=True, service_uuids=[LIONCHIEF_SERVICE_UUID]
    )
    trains = [
        LionChiefConnection(device, adv)
        for device, adv in found.values()
        if is_lionchief(adv)
    ]
    for train in trains:
        _LOGGER.info("Train discovered: %s (%s)", train.name, train.address)
    return trains


async def discover_train(timeout: float = 10.0) -> LionChiefConnection | None:
    """
    Scan for trains and return the first one found, or None.
    """

    trains = await discover_trains(timeout)
    return trains[0] if trains else None
