from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError

from lionchief import LIONCHIEF_WRITE_CHARACTERISTIC_UUID, LionChiefConnection
from lionchief.connection import is_lionchief
from lionchief.protocol import LIONCHIEF_SERVICE_UUID


def make_device(address="AA:BB:CC:DD:EE:FF", name="LC-0-1-0494-82B6"):
    return BLEDevice(address, name, details=None)


def make_client():
    client = MagicMock()
    client.is_connected = True
    client.write_gatt_char = AsyncMock()
    client.disconnect = AsyncMock()
    return client


@pytest.fixture
def establish():
    with patch("lionchief.connection.establish_connection", new_callable=AsyncMock) as mock:
        mock.side_effect = lambda *a, **kw: make_client()
        yield mock


def frames(client):
    return [c.args[1].hex() for c in client.write_gatt_char.await_args_list]


async def test_connect_uses_passed_device_and_retry_connector(establish):
    device = make_device()
    conn = LionChiefConnection(device)
    await conn.connect()

    establish.assert_awaited_once()
    args, kwargs = establish.await_args
    assert args[1] is device
    assert args[2] == "LC-0-1-0494-82B6"
    assert kwargs["max_attempts"] == 3
    assert kwargs["ble_device_callback"]() is device
    assert conn.is_connected

    await conn.connect()  # already connected: no second connect
    establish.assert_awaited_once()


async def test_set_ble_device_used_on_next_connect(establish):
    conn = LionChiefConnection(make_device())
    proxy_device = make_device(name="via-proxy")
    conn.set_ble_device(proxy_device)
    await conn.connect()
    assert establish.await_args.args[1] is proxy_device


async def test_commands_write_expected_frames(establish):
    conn = LionChiefConnection(make_device())
    await conn.motor.set_speed(31)
    await conn.motor.set_movement_direction(False)
    await conn.lighting.set_lights(True)
    await conn.sound.set_horn(True)
    await conn.sound.set_bell(False)
    await conn.sound.set_master_volume(7)

    client = conn.client
    assert client.write_gatt_char.await_args.args[0] == LIONCHIEF_WRITE_CHARACTERISTIC_UUID
    assert frames(client) == [
        "00451f9c",
        "004602b8",
        "005101ae",
        "004801b7",
        "004700b9",
        "004b07ae",
    ]


async def test_send_does_not_mutate_values_and_default_is_fresh(establish):
    conn = LionChiefConnection(make_device())
    values = [5]
    await conn.send_train_command(0x45, values)
    await conn.send_train_command(0x4D)
    await conn.send_train_command(0x4D)
    assert values == [5]
    assert frames(conn.client) == ["004505b6", "004db3", "004db3"]


async def test_range_validation(establish):
    conn = LionChiefConnection(make_device())
    with pytest.raises(ValueError):
        await conn.motor.set_speed(32)
    with pytest.raises(ValueError):
        await conn.motor.set_speed(-1)
    with pytest.raises(ValueError):
        await conn.sound.set_master_volume(8)
    establish.assert_not_awaited()


async def test_disconnect_sends_nothing(establish):
    conn = LionChiefConnection(make_device())
    await conn.connect()
    client = conn.client
    await conn.disconnect()
    client.write_gatt_char.assert_not_awaited()
    client.disconnect.assert_awaited_once()
    assert not conn.is_connected
    await conn.disconnect()  # idempotent


async def test_write_failure_reconnects_and_retries_once(establish):
    first, second = make_client(), make_client()
    first.write_gatt_char.side_effect = BleakError("gone")
    establish.side_effect = [first, second]

    conn = LionChiefConnection(make_device())
    await conn.lighting.set_lights(False)

    assert establish.await_count == 2
    first.disconnect.assert_awaited_once()
    assert frames(second) == ["005100af"]


async def test_write_failure_twice_raises(establish):
    bad = [make_client(), make_client()]
    for c in bad:
        c.write_gatt_char.side_effect = BleakError("gone")
    establish.side_effect = bad

    conn = LionChiefConnection(make_device())
    with pytest.raises(BleakError):
        await conn.motor.set_speed(0)


async def test_disconnected_callback(establish):
    callback = MagicMock()
    conn = LionChiefConnection(make_device(), disconnected_callback=callback)
    await conn.connect()
    client = conn.client
    on_disconnect = establish.await_args.kwargs["disconnected_callback"]

    on_disconnect(make_client())  # a stale client: ignored
    callback.assert_not_called()

    on_disconnect(client)
    callback.assert_called_once_with(conn)
    assert not conn.is_connected


def test_is_lionchief():
    adv = MagicMock(service_uuids=[LIONCHIEF_SERVICE_UUID.upper()])
    assert is_lionchief(adv)
    assert not is_lionchief(MagicMock(service_uuids=["0000180f-0000-1000-8000-00805f9b34fb"]))
