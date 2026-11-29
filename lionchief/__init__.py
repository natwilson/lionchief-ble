"""Control Lionel LionChief Bluetooth locomotives."""

from lionchief.connection import (
    LionChiefConnection,
    discover_train,
    discover_trains,
    is_lionchief,
)
from lionchief.protocol import (
    LIONCHIEF_NOTIFY_CHARACTERISTIC_UUID,
    LIONCHIEF_SERVICE_UUID,
    LIONCHIEF_WRITE_CHARACTERISTIC_UUID,
    MAX_MASTER_VOLUME,
    MAX_SOUND_VOLUME,
    MAX_SPEED,
    Announcement,
    CommandEcho,
    Direction,
    LionChiefBluetoothCommands,
    SoundSource,
    TrainStatus,
    build_frame,
    checksum,
    parse_notification,
)

__version__ = "2.0.0"

__all__ = [
    "LIONCHIEF_NOTIFY_CHARACTERISTIC_UUID",
    "LIONCHIEF_SERVICE_UUID",
    "LIONCHIEF_WRITE_CHARACTERISTIC_UUID",
    "MAX_MASTER_VOLUME",
    "MAX_SOUND_VOLUME",
    "MAX_SPEED",
    "Announcement",
    "CommandEcho",
    "Direction",
    "LionChiefBluetoothCommands",
    "LionChiefConnection",
    "SoundSource",
    "TrainStatus",
    "build_frame",
    "checksum",
    "discover_train",
    "discover_trains",
    "is_lionchief",
    "parse_notification",
]
