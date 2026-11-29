"""
Copyright (c) Jordan Maxwell, All Rights Reserved.
See LICENSE file in the project root for full license information.
"""

from lionchief.protocol import (
    MAX_MASTER_VOLUME,
    MAX_SOUND_VOLUME,
    Announcement,
    LionChiefBluetoothCommands,
    SoundSource,
)


class LionChiefAudioDevices(object):
    """Upstream name for :class:`~lionchief.protocol.SoundSource`."""

    Horn = SoundSource.HORN
    Bell = SoundSource.BELL
    Speech = SoundSource.SPEECH
    Engine = SoundSource.ENGINE


def _check_volume(name: str, volume: int, maximum: int) -> None:
    if not 0 <= volume <= maximum:
        raise ValueError(f"{name} must be between 0 and {maximum}, got {volume}")


class LionChiefSoundController(object):
    """
    Class for controlling the sound functions of a LionChief train
    """

    def __init__(self, train: object) -> None:
        """
        Initialize a LionChiefSoundController object.

        Args:
            train (object): The train object.
        """

        self.train = train

    async def set_master_volume(self, volume: int) -> None:
        """
        Set the train's master volume.

        Args:
            volume (int): The volume, 0 (mute) to 7.
        """

        _check_volume("Master volume", volume, MAX_MASTER_VOLUME)
        await self.train.send_train_command(LionChiefBluetoothCommands.SetMasterVolume, [volume])

    async def set_sound_volume(self, source: SoundSource, volume: int) -> None:
        """
        Set the volume of one sound source.

        Args:
            source (SoundSource): Horn, bell, speech or engine.
            volume (int): The volume, 0 (off) to 7.
        """

        _check_volume(f"{SoundSource(source).name.title()} volume", volume, MAX_SOUND_VOLUME)
        await self.train.send_train_command(
            LionChiefBluetoothCommands.SetSoundVolume, [SoundSource(source), volume]
        )

    async def set_horn_volume(self, volume: int) -> None:
        await self.set_sound_volume(SoundSource.HORN, volume)

    async def set_bell_volume(self, volume: int) -> None:
        await self.set_sound_volume(SoundSource.BELL, volume)

    async def set_speech_volume(self, volume: int) -> None:
        await self.set_sound_volume(SoundSource.SPEECH, volume)

    async def set_engine_volume(self, volume: int) -> None:
        """Set the engine (idle rumble / chuff) volume; 0 silences it."""
        await self.set_sound_volume(SoundSource.ENGINE, volume)

    async def set_horn(self, state: bool) -> None:
        """
        Set the state of the train's horn. It sounds until turned off.

        Args:
            state (bool): The state of the horn (True for on, False for off).
        """

        await self.train.send_train_command(LionChiefBluetoothCommands.SetHornState, [1 if state else 0])

    async def set_bell(self, state: bool) -> None:
        """
        Set the state of the train's bell. It rings until turned off.

        Args:
            state (bool): The state of the bell (True for on, False for off).
        """

        await self.train.send_train_command(LionChiefBluetoothCommands.SetBellState, [1 if state else 0])

    async def play_announcement(self, announcement: Announcement = Announcement.RANDOM) -> None:
        """
        Play a conductor announcement.

        Args:
            announcement (Announcement): Which one; RANDOM by default.
        """

        await self.train.send_train_command(
            LionChiefBluetoothCommands.PlayAnnouncement, [Announcement(announcement), 0]
        )

    async def play_voice_line(self) -> None:
        """Upstream name: play a random announcement."""
        await self.play_announcement(Announcement.RANDOM)
