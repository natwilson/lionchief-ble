# lionchief-ble

Async Python control of Lionel LionChief Bluetooth locomotives, built on
[bleak](https://github.com/hbldh/bleak) and
[bleak-retry-connector](https://github.com/Bluetooth-Devices/bleak-retry-connector).

Based on [thetestgame/pyLionChief](https://github.com/thetestgame/pyLionChief)
(MIT, Jordan Maxwell), reworked for Home Assistant. The import name is still
`lionchief`, so don't install it alongside `pyLionChief`. Changes from pyLionChief:

- `LionChiefConnection` takes a `BLEDevice` instead of scanning, so it works
  with Home Assistant's bluetooth integration and ESPHome Bluetooth proxies.
- Connects with `bleak-retry-connector` (`establish_connection`), reconnects
  on demand, and retries a failed write once.
- Checksum is `(-sum) & 0xFF`, which is always a single byte.
- `send_train_command` no longer uses or mutates a mutable default list.
- `disconnect()` just closes the BLE link. Upstream sent `0x4b 00 00` first,
  which makes the engine drop the link itself.
- Opcodes checked against a real engine: master volume is `0x4c` (upstream
  called it steam volume), per-sound volume is `0x44 <source> <0-7>`.
- Per-sound volumes (horn, bell, speech, engine), all seven announcements,
  and `motor.stop()`.
- Subscribes to the engine's notifications and decodes its status frame
  (speed, direction). The engine doesn't acknowledge commands, so a write
  that succeeds doesn't prove the engine acted on it.
- Speed (0–31) and volumes (0–7) are range-checked.
- Dependencies declared in `pyproject.toml`; tests under `tests/`.

## Install

```
pip install lionchief-ble
```

From a checkout: `pip install -e '.[test]'`.

## Usage

```python
from lionchief import Announcement, LionChiefConnection

# ble_device: a bleak BLEDevice, e.g. from
# homeassistant.components.bluetooth.async_ble_device_from_address(...)
train = LionChiefConnection(ble_device, notification_callback=print)
await train.motor.set_movement_direction(forward=True)
await train.motor.set_speed(12)       # 0-31; connects on first command
await train.lighting.set_lights(True)
await train.sound.set_horn(True)
await train.sound.set_bell(False)
await train.sound.set_master_volume(5)  # 0-7
await train.sound.set_engine_volume(0)  # silence the idle rumble
await train.sound.play_announcement(Announcement.READY_TO_ROLL)
await train.motor.stop()
await train.disconnect()
```

Outside Home Assistant, `await discover_train(timeout=10)` scans and returns a
`LionChiefConnection` or `None`. `examples/cli.py` is an interactive console.

## Protocol

| | |
|---|---|
| Service | `e20a39f4-73f5-4bc4-a12f-17d1ad07a961` |
| Write characteristic | `08590f7e-db05-467e-8757-72f6faeb13d4` |
| Notify characteristic | `08590f7e-db05-467e-8757-72f6faeb14d3` |
| Frame | `00 <cmd> <values...> <checksum>`, checksum = `(-(cmd + sum(values))) & 0xFF`. The test engine accepted frames both with and without the checksum byte. |

Confirmed on an LC010A00 engine:

| Command | Opcode | Values |
|---|---|---|
| Sound volume | `44` | source (`01` horn, `02` bell, `03` speech, `04` engine), `00`–`07` |
| Speed | `45` | `00`–`1f`; the test engine needed about `06` to start moving |
| Direction | `46` | `01` forward, `02` reverse |
| Bell | `47` | `01` on / `00` off (rings until off) |
| Horn | `48` | `01` on / `00` off (sounds until off) |
| Disconnect | `4b` | `00 00`; the engine drops the link and beeps until reconnected |
| Master volume | `4c` | `00`–`07` |
| Announcement | `4d` | `00` random, `01` Ready to Roll, `02` Hey There, `03` Squeaky, `04` Water and Fire, `05` Fastest Freight, `06` Penna Flyer; then `00` |
| Lights | `51` | `01` on / `00` off |

Notifications: the engine sends status frames `00 81 02 <speed> <direction> ...`
(seen once, while connected and stopped: `00 81 02 00 01 00 cc 0d`). It
does not echo or acknowledge commands.

See also [Property404/lionchief-controller](https://github.com/Property404/lionchief-controller).

## Tests

```
pytest
```

## Disclaimer

This is an independent, community project. It is not affiliated with,
endorsed by, or supported by Lionel, LLC. "Lionel" and "LionChief" are
trademarks of Lionel, LLC, used here only to describe compatibility.
Use it at your own risk.

## License

MIT; see `LICENSE`.
