"""
Copyright (c) Jordan Maxwell, All Rights Reserved.
See LICENSE file in the project root for full license information.

Interactive CLI: scans for a train, connects, then reads commands like
``motor,set_speed,10`` or ``lighting,set_lights,True``.
"""

import ast
import asyncio
import inspect

from bleak.exc import BleakError

from lionchief import discover_train


def cast_argument(argument, arg_type):
    try:
        return ast.literal_eval(argument)
    except (ValueError, SyntaxError):
        return arg_type(argument)


async def execute_service_command(service_component: object, func_name: str, arguments: list) -> None:
    func_inst = getattr(service_component, func_name, None)
    if func_inst is None:
        raise ValueError("Function name (%s) not found" % func_name)

    argspec = inspect.getfullargspec(func_inst)
    params = argspec.args[1:]  # Ignore "self" parameter
    if len(arguments) < len(params):
        raise ValueError("Incorrect number of arguments supplied. Expected %s, got %s" % (len(params), len(arguments)))

    args = [cast_argument(arg, argspec.annotations.get(param, str)) for param, arg in zip(params, arguments)]
    result = func_inst(*args)
    if inspect.isawaitable(result):
        result = await result
    if result is not None:
        print(result)


async def main() -> None:
    train = None
    while train is None:
        print("Scanning for a LionChief train...")
        train = await discover_train(timeout=10)

    components = {"connection": train, "motor": train.motor, "sound": train.sound, "lighting": train.lighting}
    try:
        await train.connect()
        print(f"Connected to {train.name}. Commands: <component>,<method>,<args...>")
        while train.is_connected:
            parts = (await asyncio.to_thread(input, "Command: ")).split(",")
            if len(parts) < 2 or parts[0] not in components:
                print("Usage: <%s>,<method_name>,<..args>" % "|".join(components))
                continue
            try:
                await execute_service_command(components[parts[0]], parts[1], parts[2:])
            except ValueError as err:
                print(err)
    except (OSError, BleakError) as err:
        print(f"Connection failed: {err}")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        print("\nShutting down.")
        await train.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
