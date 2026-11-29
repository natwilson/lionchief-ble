"""Control Lionel LionChief Bluetooth locomotives."""

from lionchief.connection import (
    LionChiefConnection,
    discover_train,
    discover_trains,
    is_lionchief,
)
from lionchief.protocol import (
    LIONCHIEF_SERVICE_UUID,
    LIONCHIEF_WRITE_CHARACTERISTIC_UUID,
    MAX_MASTER_VOLUME,
    MAX_SPEED,
    Direction,
    LionChiefBluetoothCommands,
    build_frame,
    checksum,
)

__version__ = "2.0.0"

__all__ = [
    "LIONCHIEF_SERVICE_UUID",
    "LIONCHIEF_WRITE_CHARACTERISTIC_UUID",
    "MAX_MASTER_VOLUME",
    "MAX_SPEED",
    "Direction",
    "LionChiefBluetoothCommands",
    "LionChiefConnection",
    "build_frame",
    "checksum",
    "discover_train",
    "discover_trains",
    "is_lionchief",
]
