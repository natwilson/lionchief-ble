"""
Copyright (c) Jordan Maxwell, All Rights Reserved.
See LICENSE file in the project root for full license information.

LionChief BLE wire protocol.

Every command is written to the write characteristic as one frame::

    00 <cmd> <values...> <checksum>

where ``checksum = (-(cmd + sum(values))) & 0xFF``, i.e. the low byte that
makes ``cmd + values + checksum`` sum to 0 mod 256.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum

LIONCHIEF_SERVICE_UUID = "e20a39f4-73f5-4bc4-a12f-17d1ad07a961"
LIONCHIEF_WRITE_CHARACTERISTIC_UUID = "08590f7e-db05-467e-8757-72f6faeb13d4"
LIONCHIEF_NOTIFY_CHARACTERISTIC_UUID = "08590f7e-db05-467e-8757-72f6faeb14d3"

MAX_SPEED = 0x1F
MAX_MASTER_VOLUME = 0x07
MAX_SOUND_VOLUME = 0x07


class LionChiefBluetoothCharacteristics(object):
    """
    Class representing the Bluetooth characteristics used in the LionChief protocol.
    """

    # 0x2902 is the Client Characteristic Configuration *descriptor*, not a
    # characteristic. Kept only for backwards compatibility with upstream.
    LionChiefReadCharacteristic = "00002902-0000-1000-8000-00805f9b34fb"
    LionChiefWriteCharacteristic = LIONCHIEF_WRITE_CHARACTERISTIC_UUID
    LionChiefNotifyCharacteristic = LIONCHIEF_NOTIFY_CHARACTERISTIC_UUID


class LionChiefBluetoothCommands(object):
    """
    Opcodes, as confirmed on a real engine (LC010A00) unless noted.
    """

    SetSoundVolume = 0x44      # [source, 0-7]
    SetSpeed = 0x45            # [0-31]
    SetMovementDirection = 0x46  # [Direction]
    SetBellState = 0x47        # [1/0]
    SetHornState = 0x48        # [1/0]
    Disconnect = 0x4b          # [0, 0]: the engine drops the BLE link
    SetMasterVolume = 0x4c     # [0-7]
    PlayAnnouncement = 0x4d    # [Announcement, 0]
    SetLightsState = 0x51      # [1/0]

    # Upstream names, kept so old code still imports.
    SetEffectVolume = SetSoundVolume
    SetBellPitch = SetSoundVolume
    PlayVoiceLine = PlayAnnouncement
    # Upstream called 0x4c "steam volume"; on a real engine it is master volume.
    SetSteamVolume = SetMasterVolume


class Direction(object):
    """Values for :attr:`LionChiefBluetoothCommands.SetMovementDirection`."""

    Forward = 0x01
    Reverse = 0x02


class SoundSource(IntEnum):
    """First value of :attr:`LionChiefBluetoothCommands.SetSoundVolume`."""

    HORN = 0x01
    BELL = 0x02
    SPEECH = 0x03
    ENGINE = 0x04


class Announcement(IntEnum):
    """Values for :attr:`LionChiefBluetoothCommands.PlayAnnouncement`."""

    RANDOM = 0x00
    READY_TO_ROLL = 0x01
    HEY_THERE = 0x02
    SQUEAKY = 0x03
    WATER_AND_FIRE = 0x04
    FASTEST_FREIGHT = 0x05
    PENNA_FLYER = 0x06


@dataclass(frozen=True)
class TrainStatus:
    """
    A status notification: ``00 81 02 <speed> <direction> ...``.

    Only speed and direction are decoded; the rest is kept raw because it has
    not been confirmed against a real engine.
    """

    speed: int
    forward: bool
    raw: bytes


@dataclass(frozen=True)
class CommandEcho:
    """The engine echoes each frame it receives: ``00 <cmd> <values...>``."""

    command_id: int
    values: tuple[int, ...]


def parse_notification(data: bytes) -> TrainStatus | CommandEcho | None:
    """Decode one notification from the notify characteristic, or None."""

    data = bytes(data)
    if len(data) >= 5 and data[:3] == b"\x00\x81\x02":
        return TrainStatus(speed=data[3], forward=data[4] == Direction.Forward, raw=data)
    if len(data) >= 2 and data[0] == 0x00 and data[1] != 0x81:
        return CommandEcho(command_id=data[1], values=tuple(data[2:]))
    return None


def checksum(command_id: int, values: Iterable[int] = ()) -> int:
    """Return the checksum byte for ``command_id`` followed by ``values``."""
    return (-(command_id + sum(values))) & 0xFF


def build_frame(command_id: int, values: Iterable[int] | None = None) -> bytes:
    """
    Build the bytes for one command frame.

    Args:
        command_id (int): The opcode, 0-255.
        values (iterable of int): The command arguments, each 0-255.

    Returns:
        bytes: ``00 <cmd> <values...> <checksum>``.

    Raises:
        ValueError: If the opcode or any value is not a single byte.
    """

    payload = [command_id, *(values or ())]
    for byte in payload:
        if not isinstance(byte, int) or isinstance(byte, bool) or not 0 <= byte <= 0xFF:
            raise ValueError(f"Frame bytes must be ints in 0-255, got {byte!r}")

    return bytes([0x00, *payload, checksum(payload[0], payload[1:])])
