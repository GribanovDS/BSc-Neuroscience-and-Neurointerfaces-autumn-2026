# Состав команды: Логинова Вера, Мешкова Илона

# Курс "Нейронауки и нейроинтерфейсы" — неделя 13

## 🧠 Проектное занятие №3

На этом занятии мы подключим к проекту ESP32, научимся управлять моторами по Bluetooth Low Energy и свяжем движение машинки с прогресс-баром нейроинтерфейса

### Цель занятия

Понять путь управляющей команды от Python-программы на компьютере до моторов и собрать первый MVP управления машинкой с помощью мышечных артефактов в ЭЭГ

---

### По итогам занятия вы сможете

1. Объяснить роль ESP32, драйвера MX1508, `aioble` и `bleak`
2. Загрузить MicroPython-прошивку машинки или дирижабля на ESP32
3. Найти устройство и отправить ему команду по Bluetooth Low Energy
4. Управлять движением машинки через прогресс-бар из `final_mvp.py`
5. Подготовить проект к управлению по мощности альфа-ритма

## Структура занятия

```text
lesson_3/
├── README.md
├── aioble/
├── MX1508.py
├── main_car.py
├── main_airship.py
├── test_ble.py
└── final_mvp.py
```

Файлы выполняются на двух разных устройствах

```text
Neiry HeadBand
      │ ЭЭГ
      ▼
Компьютер: final_mvp.py + CapsuleSDK + bleak
      │ Bluetooth Low Energy
      ▼
ESP32: main.py + aioble + MX1508.py
      │ Широтно-имупльсная модуляция (ШИМ)
      ▼
Драйвер MX1508 → моторы
```

На ESP32 работают:

- папка `aioble`
- файл `MX1508.py`
- `main_car.py` или `main_airship.py`, загруженный на плату под именем `main.py`

На компьютере работают:

- `test_ble.py`
- `final_mvp.py`
- CapsuleSDK
- библиотеки `bleak`, `numpy` и `matplotlib`

## Что такое ESP32

ESP32 — это микроконтроллер с процессором, памятью, цифровыми выводами, ШИМ, Wi-Fi и Bluetooth

В этом проекте ESP32 выполняет роль бортового компьютера. Он принимает команды по Bluetooth, преобразует их в направление и скорость вращения моторов и передаёт сигналы драйверу MX1508

ESP32 работает отдельно от компьютера. После подачи питания плата запускает файл `main.py`, который хранится в её внутренней памяти

На плате используется MicroPython. Это версия Python для микроконтроллеров, поэтому доступные модули отличаются от обычного Python на компьютере

Например:

- `machine` управляет выводами и ШИМ
- `bluetooth` предоставляет Bluetooth-интерфейс ESP32
- `aioble` реализует асинхронный Bluetooth Low Energy
- обычные `numpy`, `matplotlib` и `bleak` на ESP32 не используются

## Введение в Thonny

Thonny — это простая и удобная среда разработки (IDE) для Python и MicroPython. Она позволяет подключаться к ESP32 по USB, загружать скрипты напрямую на устройство и отлаживать программы в реальном времени

- Установленное приложение Thonny (рекомендуется версия 3.13.3) — IDE для работы с MicroPython.
    - [Ссылка для скачивания](https://github.com/thonny/thonny/releases/tag/v3.3.13)

### Подготовка ESP32 в Thonny

Подключите ESP32 к компьютеру по USB и выберите в Thonny интерпретатор `MicroPython (ESP32)` и последовательный порт платы

На ESP32 нужно загрузить следующую структуру:

```text
/
├── aioble/
│   ├── __init__.py
│   ├── central.py
│   ├── client.py
│   ├── core.py
│   ├── device.py
│   ├── l2cap.py
│   ├── peripheral.py
│   ├── security.py
│   └── server.py
├── MX1508.py
└── main.py
```

Папку `aioble` нужно перенести целиком с сохранением имени и структуры

Для машинки загрузите `main_car.py` под именем `main.py`

Для дирижабля загрузите `main_airship.py` под именем `main.py`

Одновременно на плате должен находиться только один основной `main.py`

После загрузки нажмите кнопку перезапуска в Thonny или перезагрузите ESP32. В консоли появится сообщение о запуске BLE-сервера

### Зачем нужна папка aioble

`aioble` — библиотека Bluetooth Low Energy для MicroPython

Она позволяет ESP32:

- объявить себя доступным Bluetooth-устройством
- создать BLE-сервис и характеристики
- дождаться подключения компьютера
- принимать команды без остановки работы моторов
- отправлять ответы обратно на компьютер

`aioble` и `bleak` решают разные стороны одной задачи:

| Библиотека | Где работает | Роль |
|---|---|---|
| `aioble` | ESP32 | Создаёт BLE-сервер и принимает команды |
| `bleak` | Компьютер | Ищет ESP32, подключается и отправляет команды |

## Прошивка машинки main_car.py

`main_car.py` превращает ESP32 в BLE-сервер с именем `neuro_car_ХХХ` и управляет двумя моторами через MX1508

### Импорты

```python
import asyncio
import bluetooth
import time

import aioble

from MX1508 import MX1508
```

`asyncio` позволяет одновременно ждать Bluetooth-команды и следить за безопасной остановкой

`bluetooth` создаёт UUID сервиса

`aioble` отвечает за соединение

`MX1508` управляет моторами

### Nordic UART Service

```python
_UART_SERVICE_UUID = bluetooth.UUID(
    "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
)
_UART_RX_CHAR_UUID = bluetooth.UUID(
    "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
)
_UART_TX_CHAR_UUID = bluetooth.UUID(
    "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
)
```

В проекте используется Nordic UART Service. Он передаёт короткие текстовые сообщения по BLE так, как будто между устройствами работает последовательный порт

- RX-характеристика принимает команды от компьютера
- TX-характеристика отправляет ответы с ESP32

Компьютер и ESP32 должны использовать одинаковые UUID

### Имя устройства, watchdog и моторы

```python
BLE_DEVICE_NAME = "neuro_car_red"
WATCHDOG_TIMEOUT = 10

motor_L = MX1508(4, 2)
motor_R = MX1508(18, 19)
```

По имени `neuro_car_red` компьютер находит нужную машинку среди окружающих BLE-устройств

Числа в `MX1508(4, 2)` и `MX1508(18, 19)` — номера GPIO, соединённых со входами драйверов левого и правого мотора. Если провода подключены к другим выводам, номера нужно изменить

`WATCHDOG_TIMEOUT` задаёт время без команд, после которого моторы автоматически останавливаются

### Создание BLE-сервиса

```python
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

aioble.register_services(uart_service)
```

RX разрешает компьютеру записывать команды

TX разрешает ESP32 отправлять `ACK` или ответ на `ping`

### Преобразование скорости

Команды машинки используют скорость от 0 до 100 процентов, а PWM на ESP32 работает в диапазоне от 0 до 1023

```python
def pct_to_duty(percent):
    percent = max(0, min(100, int(percent)))
    return int(1023 * percent / 100)
```

Значения меньше нуля превращаются в 0, значения больше 100 — в 100

### Базовые движения

```python
def stop():
    motor_L.stop()
    motor_R.stop()


def forward_pct(percent):
    duty = pct_to_duty(percent)
    motor_L.forward(duty)
    motor_R.forward(duty)


def backward_pct(percent):
    duty = pct_to_duty(percent)
    motor_L.reverse(duty)
    motor_R.reverse(duty)
```

Для движения вперёд оба мотора вращаются в прямом направлении

Для движения назад оба мотора вращаются в обратном направлении

Если один мотор физически установлен зеркально, направления в коде или подключение проводов нужно скорректировать

### Формат команд

Основной формат машинки:

| Команда | Действие |
|---|---|
| `F,70` | Вперёд со скоростью 70% |
| `B,60` | Назад со скоростью 60% |
| `S` | Остановка |
| `T` или `ping` | Проверка соединения |

Функция `parse_command` отделяет направление от скорости:

```python
cmd = msg[0].upper()
speed_pct = None

if "," in msg:
    try:
        speed_pct = int(msg.split(",", 1)[1])
    except ValueError:
        speed_pct = None
```

Прошивка также понимает старые числовые команды:

```python
if msg.startswith("516"):
    return "F", _parse_optional_speed(msg, default=70)
if msg.startswith("615"):
    return "B", _parse_optional_speed(msg, default=60)
if msg.startswith("507"):
    return "S", None
```

Поэтому `AA516`, `AA615` и `AA507` из `test_ble.py` также работают с машинкой

### Получение команды

```python
while connection.is_connected():
    _conn, data = await rx_characteristic.written()
    msg = data.decode("utf-8").strip()
    cmd, speed_pct = parse_command(msg)

    if cmd == "F":
        forward_pct(speed_pct if speed_pct is not None else 70)
        await send_text("ACK\n")
    elif cmd == "B":
        backward_pct(speed_pct if speed_pct is not None else 60)
        await send_text("ACK\n")
    elif cmd == "S":
        stop()
        await send_text("ACK\n")
```

`await rx_characteristic.written()` приостанавливает эту задачу до получения нового сообщения, но не блокирует остальные асинхронные задачи

После выполнения команды ESP32 отправляет подтверждение `ACK`

### Защитная остановка

```python
async def watchdog_loop(connection):
    while connection.is_connected():
        if time.time() - last_command_time > WATCHDOG_TIMEOUT:
            stop()
        await asyncio.sleep_ms(200)
```

Если компьютер перестал отправлять команды, соединение зависло или программа закрылась, watchdog останавливает моторы

### Реклама и ожидание подключения

```python
async def main():
    stop()

    while True:
        async with await aioble.advertise(
            250000,
            name=BLE_DEVICE_NAME,
            services=[_UART_SERVICE_UUID],
        ) as connection:
            await handle_connection(connection)
```

ESP32 объявляет имя и UUID сервиса, ждёт компьютер, обрабатывает соединение и после отключения снова становится доступным для поиска

## Драйвер моторов MX1508.py

GPIO ESP32 не может напрямую питать мотор. Мотор требует большего тока, а при его переключении возникают электрические помехи

MX1508 — это двухканальный драйвер моторов. ESP32 подаёт на его входы слабые управляющие ШИМ-сигналы, а драйвер коммутирует питание мотора

Для одного мотора используются два входа:

- ШИМ на первом входе и 0 на втором вращают мотор в одну сторону
- 0 на первом входе и ШИМ на втором вращают мотор в другую сторону
- 0 на обоих входах останавливает мотор

### Создание ШИМ-выходов

```python
from machine import Pin, PWM


class MX1508:
    def __init__(self, in1, in2, freq=1000):
        self.freq = freq
        self.sp = 0
        self.p_in1 = PWM(Pin(in1, Pin.OUT), freq=self.freq, duty=self.sp)
        self.p_in2 = PWM(Pin(in2, Pin.OUT), freq=self.freq, duty=self.sp)
        self.p_in1.duty(0)
        self.p_in2.duty(0)
```

`in1` и `in2` — номера GPIO

`freq=1000` задаёт частоту PWM 1000 Гц

`sp` хранит текущую скорость от 0 до 1023

### Остановка

```python
def stop(self):
    self.p_in1.duty(0)
    self.p_in2.duty(0)
```

Оба управляющих входа выключаются

### Прямое направление

```python
def forward(self, speed=None):
    if speed is not None:
        self.sp = min(1023, max(0, speed))
    self.p_in2.duty(0)
    self.p_in1.duty(self.sp)
```

PWM подаётся на первый вход, второй остаётся выключенным

### Обратное направление

```python
def reverse(self, speed=None):
    if speed is not None:
        self.sp = min(1023, max(0, speed))
    self.p_in1.duty(0)
    self.p_in2.duty(self.sp)
```

PWM подаётся на второй вход, поэтому полярность на моторе меняется

### Изменение и чтение скорости

```python
def speed(self, speed=None):
    if speed is None:
        return self.sp
    self.sp = min(1023, max(0, speed))
```

Метод без аргумента возвращает сохранённую скорость, а с аргументом задаёт новую

Важно: новая скорость начнёт действовать при следующем вызове `forward` или `reverse`

## Проверка Bluetooth через test_ble.py

`test_ble.py` выполняется на компьютере, а не на ESP32

Он использует библиотеку `bleak` для поиска устройства, подключения и записи команды в RX-характеристику Nordic UART Service

### Установка bleak

`bleak` обязательно должен быть установлен именно в тот Python, которым запускается `test_ble.py`

Из корня репозитория выполните:

```bash
python -m pip install -r requirements.txt
```

Либо установите только Bluetooth-зависимость:

```bash
python -m pip install bleak
```

Проверьте установку:

```bash
python -c "from bleak import BleakScanner; print('bleak готов')"
```

Использование `python -m pip` важно, потому что команда `pip` может относиться к другому интерпретатору

Если скрипт запускается в Thonny, выберите локальный Python, а не `MicroPython (ESP32)`, и установите `bleak` в этот интерпретатор через менеджер пакетов Thonny

`bleak` не нужно и невозможно загружать на ESP32

На macOS при первом запуске разрешите Terminal или Thonny использовать Bluetooth в системных настройках

### Настройки устройства

По умолчанию тест ищет дирижабль:

```python
DEVICE_NAME = "airship_blue"
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UART_RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
```

Для проверки машинки замените имя:

```python
DEVICE_NAME = "neuro_car_red"
```

Имя должно точно совпадать со значением в прошивке ESP32

### Преобразование клавиш в команды

```python
COMMANDS = {
    "f": "516",
    "b": "615",
    "s": "507",
    "l": "813",
    "r": "714",
}
```

Функция `build_payload` добавляет префикс `AA`

```python
return f"AA{COMMANDS[direction]}".encode("utf-8")
```

Например, клавиша `f` превращается в байты `b"AA516"`

Для `main_car.py` используйте команды `f`, `b` и `s`. Команды `l` и `r` реализованы в `main_airship.py`

### Поиск устройства

```python
scanner = BleakScanner(on_detected)
await scanner.start()
await asyncio.sleep(20)
await scanner.stop()
```

Сканирование длится 20 секунд. Callback `on_detected` сравнивает имя найденного устройства с `DEVICE_NAME`

Если в аудитории несколько устройств с одинаковыми именами, скрипт завершится с ошибкой, чтобы не подключиться к чужой машинке

### Подключение и отправка

```python
async with BleakClient(device) as client:
    while True:
        key = input("> ").strip().lower()

        if key == "q":
            await client.write_gatt_char(
                UART_RX_CHAR_UUID,
                b"AA507",
            )
            break

        payload = build_payload(key)
        await client.write_gatt_char(
            UART_RX_CHAR_UUID,
            payload,
        )
```

При выходе через `q` сначала отправляется команда остановки

### Запуск

Сначала включите ESP32 и убедитесь, что BLE-сервер запущен. Затем из корня репозитория выполните:

```bash
python lesson_3/test_ble.py
```

Доступные команды:

```text
f — вперёд
b — назад
l — поворот в одну сторону
r — поворот в другую сторону
s — остановка
q — остановка и выход
```

Первую проверку проводите с поднятыми колёсами машинки или отключёнными пропеллерами

## Демонстрация MVP в final_mvp.py

`final_mvp.py` объединяет код первого занятия с управлением машинкой

Он выполняет четыре задачи:

1. Подключается к машинке через `bleak`
2. Подключается к Neiry HeadBand через CapsuleSDK
3. Рассчитывает peak-to-peak амплитуду ЭЭГ и обновляет прогресс-бар
4. Отправляет направление движения в зависимости от направления изменения прогресса

### Настройки нейроинтерфейса

```python
DEVICE_TYPE = DeviceType.Noise
BIPOLAR_CHANNELS = False
TARGET_SERIAL = None

P2P_WINDOW_SECONDS = 0.5
P2P_THRESHOLD = 0.00004
```

Для реальной демонстрации замените тип устройства:

```python
DEVICE_TYPE = DeviceType.Band
```

Укажите серийный номер своей Capsule, если рядом работают несколько устройств

Не запускайте физическую машинку с `DeviceType.Noise`: случайный тестовый сигнал будет формировать случайные команды движения

### Настройки машинки

```python
BLE_DEVICE_NAME = "neuro_car_black"
UART_RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
DEFAULT_SPEED = 800
DRIVE_START_DELAY_SECONDS = 5
COMMAND_RESEND_SECONDS = 0.8
```

Имя в `final_mvp.py` и имя в прошивке ESP32 должны совпадать

В текущем `main_car.py` используется имя `neuro_car_red`. Если на плату загружена эта прошивка, измените одну из констант так, чтобы имена совпали

`final_mvp.py` отправляет скорость `800`. `main_car.py` интерпретирует скорость как проценты и ограничивает её значением 100, поэтому с этой прошивкой машинка будет двигаться на максимальной скорости. Для более спокойной демонстрации установите, например:

```python
DEFAULT_SPEED = 50
```

### BLE-контроллер

`BleCarController` создаёт отдельный поток с циклом `asyncio`

Это необходимо, потому что Bluetooth-функции `bleak` асинхронные, а окно Matplotlib и CapsuleSDK уже используют основной поток программы

```python
self.loop = asyncio.new_event_loop()
self.thread = threading.Thread(
    target=self.run_loop,
    daemon=True,
)
self.thread.start()
```

Метод `send` ставит асинхронную отправку в BLE-цикл и сразу возвращает управление графическому интерфейсу

```python
future = asyncio.run_coroutine_threadsafe(
    self.send_async(command),
    self.loop,
)
```

Поэтому графики не останавливаются во время передачи команды

### Команды движения

```python
def car_command(direction):
    if direction == "F":
        return f"F,{DEFAULT_SPEED}"
    if direction == "B":
        return f"B,{DEFAULT_SPEED}"
    return "S"
```

`F` означает forward, `B` — backward, `S` — stop

Одинаковая команда повторяется каждые 0,8 секунды. Это подтверждает, что управляющая программа продолжает работать, и не позволяет watchdog остановить моторы во время длительного движения

### От peak-to-peak к прогрессу

Для каждого канала берётся разница между максимальным и минимальным значением в окне 0,5 секунды

```python
p2p_by_channel = [
    float(np.ptp(values[-window_size:]))
    for values in channels
]
p2p = max(p2p_by_channel)
```

Если хотя бы на одном канале peak-to-peak превышает порог, прогресс растёт. Иначе прогресс уменьшается

```python
active = p2p > P2P_THRESHOLD
progress = np.clip(
    progress + (2 if active else -1),
    0,
    100,
)
```

В этом MVP высокий peak-to-peak обычно возникает из-за сокращения мышц лица или челюсти. Это мышечный артефакт, а не распознавание мысленной команды

### От прогресса к движению

```python
drive_car("F" if active else "B")
```

Когда условие выше порога выполняется и прогресс заполняется, машинка получает `F,800`

Когда сигнал ниже порога и прогресс убывает, машинка получает `B,800`

После подключения сначала отправляется команда остановки:

```python
car.send(car_command("S"), wait=True)
```

Команды движения включаются только через пять секунд после запуска интерфейса. Это даёт время убрать руки от колёс и поставить машинку на безопасную поверхность

### Безопасное завершение

При закрытии окна выполняется `car.close()`

Перед отключением BLE-контроллер отправляет `S`, дожидается завершения отправок и разрывает соединение

```python
await self.client.write_gatt_char(
    UART_RX_CHAR_UUID,
    b"S",
)
await self.client.disconnect()
```

### Запуск final_mvp.py

Перед запуском проверьте:

1. ESP32 включена и рекламирует правильное имя
2. Колёса не касаются стола во время первого теста
3. `bleak` установлен в текущий Python
4. Bluetooth на компьютере включён
5. В `final_mvp.py` указаны правильные `BLE_DEVICE_NAME`, `DEVICE_TYPE` и `TARGET_SERIAL`

Запустите:

```bash
python lesson_3/final_mvp.py
```

Программа сначала ищет машинку в течение 20 секунд, затем подключается к ней и начинает поиск нейроинтерфейса

## Домашнее задание

- Выберите в команде нейропилота, который будет работать в Neiry HeadBand

- На основе `lesson_2/eeg_progressbar_control.py` и `lesson_3/final_mvp.py` реализуйте управление машинкой по мощности альфа-ритма

- Совершитьте тестовые заезды с машинкой
