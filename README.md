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
- `disconnect()` no longer sends opcode `0x4b`, which is master volume and so
  muted the engine on every disconnect.
- Speed (0–31) and master volume (0–7) are range-checked.
- Dependencies declared in `pyproject.toml`; tests under `tests/`.

## Install

```
pip install lionchief-ble
```

From a checkout: `pip install -e '.[test]'`.

## Usage

```python
from lionchief import LionChiefConnection

# ble_device: a bleak BLEDevice, e.g. from
# homeassistant.components.bluetooth.async_ble_device_from_address(...)
train = LionChiefConnection(ble_device)
await train.motor.set_movement_direction(forward=True)
await train.motor.set_speed(12)       # 0-31; connects on first command
await train.lighting.set_lights(True)
await train.sound.set_horn(True)
await train.sound.set_bell(False)
await train.sound.set_master_volume(5)  # 0-7
await train.disconnect()
```

Outside Home Assistant, `await discover_train(timeout=10)` scans and returns a
`LionChiefConnection` or `None`. `examples/cli.py` is an interactive console.

## Protocol

| | |
|---|---|
| Service | `e20a39f4-73f5-4bc4-a12f-17d1ad07a961` |
| Write characteristic | `08590f7e-db05-467e-8757-72f6faeb13d4` |
| Frame | `00 <cmd> <values...> <checksum>`, checksum = `(-(cmd + sum(values))) & 0xFF` |

| Command | Opcode | Values |
|---|---|---|
| Speed | `45` | `00`–`1f` |
| Direction | `46` | `01` forward, `02` reverse |
| Bell | `47` | `01` on / `00` off |
| Horn | `48` | `01` on / `00` off |
| Master volume | `4b` | `00`–`07` |
| Lights | `51` | `01` on / `00` off |

See also [Property404/lionchief-controller](https://github.com/Property404/lionchief-controller).

## Tests

```
pytest
```

## License

MIT; see `LICENSE`.
