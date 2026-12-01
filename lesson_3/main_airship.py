import asyncio
import bluetooth
import time

import aioble

from MX1508 import *


_UART_SERVICE_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_RX_CHAR_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX_CHAR_UUID = bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E")

ble_name = "airship_blue"

CONTROL_INTERVAL_MS = 20
WATCHDOG_TIMEOUT_MS = 1500
RAMP_STEP = 50
DEFAULT_SPEED = 1000
MAX_SPEED = 1023

uart_service = aioble.Service(_UART_SERVICE_UUID)
rx_characteristic = aioble.Characteristic(
    uart_service,
    _UART_RX_CHAR_UUID,
    write=True,
    capture=True,
)
tx_characteristic = aioble.Characteristic(
    uart_service,
    _UART_TX_CHAR_UUID,
    read=True,
    notify=True,
)

motor_L = MX1508(4, 3)
motor_R = MX1508(1, 0)

target_left = 0
target_right = 0
current_left = 0
current_right = 0
last_command_ms = time.ticks_ms()

aioble.register_services(uart_service)


def clamp_speed(value):
    return min(MAX_SPEED, max(0, int(value)))


def clamp_motor(value):
    return min(MAX_SPEED, max(-MAX_SPEED, int(value)))


def stop_motors():
    motor_L.stop()
    motor_R.stop()


def drive_motor(motor, value):
    value = clamp_motor(value)
    if value > 0:
        motor.forward(value)
    elif value < 0:
        motor.reverse(-value)
    else:
        motor.stop()


def apply_drive(left, right):
    drive_motor(motor_L, left)
    drive_motor(motor_R, right)


def ramp(current, target):
    if current < target:
        return min(current + RAMP_STEP, target)
    if current > target:
        return max(current - RAMP_STEP, target)
    return current


def set_targets(left, right):
    global target_left, target_right, last_command_ms
    target_left = clamp_motor(left)
    target_right = clamp_motor(right)
    last_command_ms = time.ticks_ms()


def parse_command(data):
    try:
        text = data.decode("utf-8").strip()
    except Exception:
        return None, DEFAULT_SPEED

    if text == "ping":
        return "ping", DEFAULT_SPEED

    # Computer sends old airship format: AA516, AA615, AA507, etc.
    if text.startswith("AA"):
        text = text[2:]

    print(text)

    parts = text.split(",", 1)
    cmd = parts[0]
    speed = DEFAULT_SPEED
    if len(parts) == 2 and parts[1]:
        try:
            speed = clamp_speed(parts[1])
        except Exception:
            speed = DEFAULT_SPEED

    return cmd, speed


def set_motion_from_command(cmd, speed):
    if cmd == "516":
        set_targets(speed, speed)
    elif cmd == "615":
        set_targets(-speed, -speed)
    elif cmd == "813":
        set_targets(-speed, speed)
    elif cmd == "714":
        set_targets(speed, -speed)
    elif cmd == "507" or cmd == "606" or cmd == "705" or cmd == "804":
        set_targets(0, 0)


async def motor_task():
    global current_left, current_right

    while True:
        now = time.ticks_ms()
        if time.ticks_diff(now, last_command_ms) > WATCHDOG_TIMEOUT_MS:
            set_targets(0, 0)

        current_left = ramp(current_left, target_left)
        current_right = ramp(current_right, target_right)
        apply_drive(current_left, current_right)

        await asyncio.sleep_ms(CONTROL_INTERVAL_MS)


async def handle_connection(connection):
    print(ble_name)
    print("Новое подключение:", connection.device)
    set_targets(0, 0)

    while connection.is_connected():
        try:
            _conn, data = await rx_characteristic.written()
            cmd, speed = parse_command(data)

            if cmd == "ping":
                tx_characteristic.write(b"pong")
                continue

            set_motion_from_command(cmd, speed)
            await asyncio.sleep_ms(0)

        except Exception as e:
            print("Ошибка приема:", e)
            break

    print("Устройство отключено")
    set_targets(0, 0)


async def ble_task():
    print("BLE сервер запущен. Ожидание команд...")

    while True:
        await asyncio.sleep_ms(50)

        async with await aioble.advertise(
            250000,
            name=ble_name,
            services=[_UART_SERVICE_UUID],
        ) as connection:
            await handle_connection(connection)


async def main():
    stop_motors()
    asyncio.create_task(motor_task())
    await ble_task()


try:
    asyncio.run(main())
finally:
    set_targets(0, 0)
    stop_motors()


