import pytest

from lionchief.protocol import build_frame, checksum


@pytest.mark.parametrize(
    ("command", "values", "expected"),
    [
        (0x45, [0x00], "004500bb"),  # stop
        (0x45, [0x1F], "00451f9c"),  # full speed
        (0x46, [0x01], "004601b9"),  # forward
        (0x46, [0x02], "004602b8"),  # reverse
        (0x48, [0x01], "004801b7"),  # horn on
        (0x47, [0x00], "004700b9"),  # bell off
        (0x51, [0x01], "005101ae"),  # lights on
        (0x4C, [0x07], "004c07ad"),  # master volume 7
    ],
)
def test_known_frames(command, values, expected):
    assert build_frame(command, values).hex() == expected


def test_checksum_zero_sum_is_a_byte():
    # Upstream computed 256 - sum, giving 256 (rejected by bytes()) when the
    # bytes summed to exactly 0.
    assert build_frame(0x00, [0x00]).hex() == "000000" + "00"


@pytest.mark.parametrize("values", [[0x00], [0x80, 0x80], [0xFF, 0x01]])
def test_checksum_zero_when_sum_is_multiple_of_256(values):
    command = (-sum(values)) & 0xFF
    assert checksum(command, values) == 0
    assert build_frame(command, values)[-1] == 0


def test_frame_bytes_sum_to_zero_mod_256():
    for command in range(256):
        for value in (0, 1, 0x1F, 0x7F, 0xFF):
            frame = build_frame(command, [value])
            assert frame[0] == 0
            assert sum(frame) % 256 == 0


def test_no_values():
    assert build_frame(0x4D).hex() == "004db3"
    assert build_frame(0x4D, None) == build_frame(0x4D, [])


def test_values_not_mutated():
    values = [0x01]
    build_frame(0x51, values)
    assert values == [0x01]


@pytest.mark.parametrize("bad", [-1, 256, 1.0, True, "1"])
def test_rejects_non_byte_values(bad):
    with pytest.raises(ValueError):
        build_frame(0x45, [bad])


def test_parse_status_frame_seen_on_real_engine():
    from lionchief.protocol import TrainStatus, parse_notification

    status = parse_notification(bytes.fromhex("008102000100cc0d"))
    assert status == TrainStatus(speed=0, forward=True, raw=bytes.fromhex("008102000100cc0d"))
    assert parse_notification(bytes.fromhex("0081020602")).forward is False


@pytest.mark.parametrize(
    ("data", "command", "values"),
    [("004602", 0x46, (2,)), ("00440400", 0x44, (4, 0)), ("004d0100", 0x4D, (1, 0)), ("004500", 0x45, (0,))],
)
def test_parse_command_echoes_seen_on_real_engine(data, command, values):
    from lionchief.protocol import CommandEcho, parse_notification

    assert parse_notification(bytes.fromhex(data)) == CommandEcho(command, values)


@pytest.mark.parametrize("data", ["", "00", "0181", "008102"])
def test_parse_ignores_unknown(data):
    from lionchief.protocol import parse_notification

    assert parse_notification(bytes.fromhex(data)) is None
