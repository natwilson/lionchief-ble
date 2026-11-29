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

LIONCHIEF_SERVICE_UUID = "e20a39f4-73f5-4bc4-a12f-17d1ad07a961"
LIONCHIEF_WRITE_CHARACTERISTIC_UUID = "08590f7e-db05-467e-8757-72f6faeb13d4"

MAX_SPEED = 0x1F
MAX_MASTER_VOLUME = 0x07


class LionChiefBluetoothCharacteristics(object):
    """
    Class representing the Bluetooth characteristics used in the LionChief protocol.
    """

    # 0x2902 is the Client Characteristic Configuration *descriptor*, not a
    # characteristic. Kept only for backwards compatibility with upstream.
    LionChiefReadCharacteristic = "00002902-0000-1000-8000-00805f9b34fb"
    LionChiefWriteCharacteristic = LIONCHIEF_WRITE_CHARACTERISTIC_UUID


class LionChiefBluetoothCommands(object):
    """
    Class representing the Bluetooth commands used in the LionChief protocol.
    """

    SetHornState = 0x48
    SetBellState = 0x47
    SetBellPitch = 0x44
    PlayVoiceLine = 0x4d
    SetSpeed = 0x45
    SetMovementDirection = 0x46
    SetMasterVolume = 0x4b
    SetSteamVolume = 0x4c
    SetEffectVolume = 0x44
    SetLightsState = 0x51

    # Upstream named 0x4b "Disconnect" and sent it with [0, 0] before
    # disconnecting, which sets the master volume to 0. The alias is kept so
    # old code still imports, but nothing in this library sends it on disconnect.
    Disconnect = SetMasterVolume


class Direction(object):
    """Values for :attr:`LionChiefBluetoothCommands.SetMovementDirection`."""

    Forward = 0x01
    Reverse = 0x02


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
