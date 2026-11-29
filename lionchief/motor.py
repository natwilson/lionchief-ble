"""
Copyright (c) Jordan Maxwell, All Rights Reserved.
See LICENSE file in the project root for full license information.
"""

from lionchief.protocol import MAX_SPEED, Direction, LionChiefBluetoothCommands


class LionChiefMotorController(object):
    """
    Class for controlling the motor functions of a LionChief train
    """

    def __init__(self, train: object) -> None:
        """
        Initialize a LionChiefMotorController object.

        Args:
            train (object): The train object.
        """

        self.train = train

    async def set_speed(self, speed: int) -> None:
        """
        Set the speed of the train.

        Args:
            speed (int): The speed of the train, 0 (stopped) to 31.
        """

        if not 0 <= speed <= MAX_SPEED:
            raise ValueError(f"Speed must be between 0 and {MAX_SPEED}, got {speed}")
        await self.train.send_train_command(LionChiefBluetoothCommands.SetSpeed, [speed])

    async def set_movement_direction(self, forward: bool) -> None:
        """
        Set the state of the train's movement direction.

        Args:
            forward (bool): True for forward, False for reverse.
        """

        await self.train.send_train_command(
            LionChiefBluetoothCommands.SetMovementDirection,
            [Direction.Forward if forward else Direction.Reverse],
        )

    async def stop(self) -> None:
        """Set speed to 0."""
        await self.set_speed(0)
