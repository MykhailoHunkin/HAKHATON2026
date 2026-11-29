"""Port of Lab #2 of the TUKE IoT course (RPi Pico 2 WH + MicroPython).

The lab builds a smart device as a state machine around reusable hardware components
(SOLID, mixins, registry). A student project is several files, so the task code is stored
as one text blob with `# === file: <path> ===` markers; the browser runner materialises
those files and adds the MicroPython-only imports the lab assumes exist on the board.

Layout:
- `_PROVIDED` - files the lab hands out already written (constants, mixins, package inits);
- `_DONE`     - the reference implementation of every task in the lab;
- `_START`    - the same files as TODO skeletons, so the starter code fails the tests;
- `LAB_STUBS` - fake `machine` / `dht` / `neopixel` / `ds3231_gen` modules.
"""

from __future__ import annotations

from app.tutoring.course import Task, TestCase, task_from_dict

LAB_ID = "iot-lab-02-thsensor"
MARKER = "# === file: "

_PROVIDED: dict[str, str] = {
    "__init__.py": "",
    "hw/__init__.py": "",
    "hw/mixins/__init__.py": "",
    "hw/mixins/actuators/__init__.py": "",
    "hw/mixins/inputs/__init__.py": "",
    "hw/mixins/sensors/__init__.py": "",
    "states/__init__.py": "",
    "constants.py": '''"""Hardware wiring of the smart device. Nothing else in the project hardcodes a pin."""

DHT_PIN = 3
BTN_PIN = 20
DIAG_LED_PIN = 18

I2C_ID = 0
I2C_SDA_PIN = 4
I2C_SCL_PIN = 5

ALIAS_TEMP = 'temp'
ALIAS_HUMIDITY = 'humidity'
ALIAS_DIAG_LED = 'diag_led'
ALIAS_RTC = 'rtc'
ALIAS_BUTTON = 'button'
''',
    "hw/mixins/inputs/button.py": '''class ButtonMixin:
    def is_pressed(self) -> bool:
        """Return True if the button is currently pressed."""
        raise NotImplementedError
''',
    "hw/mixins/sensors/temperature.py": '''class TemperatureUnit:
    METRIC = 'metric'
    IMPERIAL = 'imperial'


class TemperatureMixin:
    def temperature(self, unit=TemperatureUnit.METRIC) -> int:
        """Return the measured temperature in the requested unit."""
        raise NotImplementedError
''',
    "hw/mixins/sensors/humidity.py": '''class HumidityMixin:
    def humidity(self) -> int:
        """Return the measured relative humidity in percent."""
        raise NotImplementedError
''',
    "hw/mixins/sensors/clock.py": '''class ClockMixin:
    def datetime(self, value=None):
        """Return (or set) the time as (year, month, day, weekday, hours, minutes, seconds, subseconds)."""
        raise NotImplementedError
''',
    "hw/mixins/actuators/onoff.py": '''class OnOffMixin:
    def on(self) -> None:
        """Turn the device on."""
        raise NotImplementedError

    def off(self) -> None:
        """Turn the device off."""
        raise NotImplementedError

    def toggle(self) -> None:
        """Turn the device on if it is off, and off if it is on."""
        raise NotImplementedError
''',
    "hw/mixins/actuators/colorlight.py": '''class ColorlightMixin:
    def color(self, value=None):
        """Return the current (r, g, b) colour, or set it when a colour is passed."""
        raise NotImplementedError
''',
}

_DONE: dict[str, str] = {
    "identity.py": """DEVICE_ID = 'ab123cd'
""",
    "hw/base.py": '''class BaseDevice:
    """Common metadata for every peripheral: name, description, pins and capabilities."""

    name = 'Device'
    description = ''

    def __init__(self, alias=None):
        if alias is None:
            self.aliases = []
        elif isinstance(alias, str):
            self.aliases = [alias]
        else:
            self.aliases = list(alias)
        self.pins = {}

    def capabilities(self) -> list:
        found = []
        for parent in type(self).__mro__[1:]:
            if parent.__name__.endswith('Mixin') and parent.__name__ not in found:
                found.append(parent.__name__)
        return found

    def info(self) -> dict:
        return {
            'name': self.name,
            'aliases': list(self.aliases),
            'description': self.description,
            'pins': dict(self.pins),
            'capabilities': self.capabilities(),
        }
''',
    "hw/button.py": '''from machine import Pin

from .base import BaseDevice
from .mixins.inputs.button import ButtonMixin


class Button(ButtonMixin, BaseDevice):
    name = 'Button'
    description = 'Push button'

    def __init__(self, pin: int, alias=None):
        BaseDevice.__init__(self, alias)
        self.pins = {'data': pin}
        self._pin = Pin(pin, Pin.IN, Pin.PULL_UP)

    def is_pressed(self) -> bool:
        return not self._pin.value()
''',
    "hw/dht11.py": '''import time

import dht

from .base import BaseDevice
from .mixins.sensors.humidity import HumidityMixin
from .mixins.sensors.temperature import TemperatureMixin, TemperatureUnit

MIN_INTERVAL_S = 1.0


class DHT11(TemperatureMixin, HumidityMixin, BaseDevice):
    name = 'DHT11'
    description = 'Temperature and humidity sensor'

    def __init__(self, pin: int, alias=None):
        BaseDevice.__init__(self, alias)
        self.pins = {'data': pin}
        self._sensor = dht.DHT11(pin)
        self._measured_at = None

    def _read(self):
        now = time.time()
        if self._measured_at is None or now - self._measured_at >= MIN_INTERVAL_S:
            self._sensor.measure()
            self._measured_at = now
        return self._sensor.temperature, self._sensor.humidity

    def temperature(self, unit=TemperatureUnit.METRIC) -> int:
        celsius, _ = self._read()
        if unit == TemperatureUnit.IMPERIAL:
            return round(celsius * 9 / 5 + 32)
        return celsius

    def humidity(self) -> int:
        _, relative = self._read()
        return relative
''',
    "hw/ws2812b.py": '''from machine import Pin
from neopixel import NeoPixel

from .base import BaseDevice
from .mixins.actuators.colorlight import ColorlightMixin
from .mixins.actuators.onoff import OnOffMixin

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


class WS2812B(OnOffMixin, ColorlightMixin, BaseDevice):
    name = 'WS2812B'
    description = 'RGB LED controller'

    def __init__(self, pin: int, number: int, alias=None):
        BaseDevice.__init__(self, alias)
        self.pins = {'data': pin}
        self._led = NeoPixel(Pin(pin, Pin.OUT), number)
        self._color = WHITE

    def on(self) -> None:
        self._led[0] = self._color
        self._led.write()

    def off(self) -> None:
        self._led[0] = BLACK
        self._led.write()

    def toggle(self) -> None:
        if self._led[0] == BLACK:
            self.on()
        else:
            self.off()

    def color(self, value=None):
        if value is None:
            return self._color
        self._color = tuple(value)
        self.on()
''',
    "hw/ds3231.py": '''from ds3231_gen import DS3231 as DS3231Driver
from machine import I2C, Pin

from .base import BaseDevice
from .mixins.sensors.clock import ClockMixin


class DS3231(ClockMixin, BaseDevice):
    name = 'DS3231'
    description = 'Real-time clock'

    def __init__(self, i2c_id: int, sda: int, scl: int, alias=None):
        BaseDevice.__init__(self, alias)
        self.pins = {'sda': sda, 'scl': scl}
        self._rtc = DS3231Driver(I2C(i2c_id, scl=Pin(scl), sda=Pin(sda)))

    def datetime(self, value=None):
        if value is None:
            year, month, day, hours, minutes, seconds, weekday, _ = self._rtc.get_time()
            return (year, month, day, weekday, hours, minutes, seconds, 0)
        year, month, day, weekday, hours, minutes, seconds, _ = value
        self._rtc.set_time((year, month, day, hours, minutes, seconds, weekday, 0))
''',
    "hw/manager.py": '''class DeviceManager:
    """Registry of the peripherals of the smart device, searchable by alias or capability."""

    def __init__(self):
        self._devices = []

    def register(self, device):
        for registered in self._devices:
            for alias in device.aliases:
                if alias in registered.aliases:
                    raise ValueError(f'Device with alias "{alias}" already registered.')
        self._devices.append(device)
        return device

    def __iter__(self):
        return iter(self._devices)

    def get(self, alias_or_capability):
        for device in self._devices:
            if isinstance(alias_or_capability, str):
                if alias_or_capability in device.aliases:
                    return device
            elif isinstance(device, alias_or_capability):
                return device
        return None
''',
    "context.py": '''class Context:
    """Runs the state machine and gives every state access to the registered devices."""

    def __init__(self, devices, initial_state):
        self.devices = devices
        self.state = initial_state(self)

    def run(self):
        while self.state is not None:
            self.state.enter()
            next_state = self.state.exec()
            self.state.exit()
            self.state = next_state
''',
    "states/init.py": '''from constants import ALIAS_DIAG_LED

from states.measurement import Measurement


class Init:
    def __init__(self, context):
        self.context = context

    def enter(self):
        self.context.devices.get(ALIAS_DIAG_LED).color((0, 255, 0))

    def exec(self):
        return Measurement(self.context)

    def exit(self):
        pass
''',
    "states/measurement.py": '''from constants import ALIAS_HUMIDITY, ALIAS_TEMP

from states.sleep import Sleep


class Measurement:
    def __init__(self, context):
        self.context = context

    def enter(self):
        pass

    def exec(self):
        devices = self.context.devices
        print('Temperature:', devices.get(ALIAS_TEMP).temperature(), 'C')
        print('Humidity:', devices.get(ALIAS_HUMIDITY).humidity(), '%')
        return Sleep(self.context)

    def exit(self):
        pass
''',
    "states/sleep.py": '''from constants import ALIAS_DIAG_LED


class Sleep:
    def __init__(self, context):
        self.context = context

    def enter(self):
        pass

    def exec(self):
        self.context.devices.get(ALIAS_DIAG_LED).off()
        return None

    def exit(self):
        pass
''',
    "main.py": '''from constants import (
    ALIAS_DIAG_LED,
    ALIAS_HUMIDITY,
    ALIAS_RTC,
    ALIAS_TEMP,
    DHT_PIN,
    DIAG_LED_PIN,
    I2C_ID,
    I2C_SCL_PIN,
    I2C_SDA_PIN,
)
from context import Context
from hw.dht11 import DHT11
from hw.ds3231 import DS3231
from hw.manager import DeviceManager
from hw.ws2812b import WS2812B
from states.init import Init


def register_devices() -> DeviceManager:
    devices = DeviceManager()
    devices.register(DHT11(DHT_PIN, alias=[ALIAS_TEMP, ALIAS_HUMIDITY]))
    devices.register(WS2812B(DIAG_LED_PIN, 1, alias=ALIAS_DIAG_LED))
    devices.register(DS3231(I2C_ID, I2C_SDA_PIN, I2C_SCL_PIN, alias=ALIAS_RTC))
    return devices


if __name__ == '__main__':
    Context(register_devices(), Init).run()
''',
}

_START: dict[str, str] = {
    "identity.py": """# TODO: a lowercase identifier of this device, letters and digits only.
DEVICE_ID = ''
""",
    "hw/base.py": '''class BaseDevice:
    """Common metadata for every peripheral: name, description, pins and capabilities."""

    name = 'Device'
    description = ''

    def __init__(self, alias=None):
        # TODO: store the aliases as a list - an argument may be None, a string or a list.
        self.aliases = []
        self.pins = {}

    def capabilities(self) -> list:
        # TODO: return the names of the parent classes whose name ends with 'Mixin'.
        return []

    def info(self) -> dict:
        # TODO: return name, aliases, description, pins and capabilities.
        return {}
''',
    "hw/button.py": '''from machine import Pin

from .base import BaseDevice
from .mixins.inputs.button import ButtonMixin


class Button(ButtonMixin, BaseDevice):
    name = 'Button'
    description = 'Push button'

    def __init__(self, pin: int, alias=None):
        # TODO: call BaseDevice.__init__ explicitly, then store the pin and create machine.Pin.
        pass

    def is_pressed(self) -> bool:
        # TODO: the pin is pulled up, so it reads 0 while the button is pressed.
        pass
''',
    "hw/dht11.py": '''import dht

from .base import BaseDevice
from .mixins.sensors.humidity import HumidityMixin
from .mixins.sensors.temperature import TemperatureMixin, TemperatureUnit


class DHT11(TemperatureMixin, HumidityMixin, BaseDevice):
    name = 'DHT11'
    description = 'Temperature and humidity sensor'

    def __init__(self, pin: int, alias=None):
        # TODO: call BaseDevice.__init__, store the pin and create dht.DHT11(pin).
        pass

    def temperature(self, unit=TemperatureUnit.METRIC) -> int:
        # TODO: measure at most once per second and convert for TemperatureUnit.IMPERIAL.
        pass

    def humidity(self) -> int:
        # TODO: return the relative humidity from the same measurement.
        pass
''',
    "hw/ws2812b.py": '''from machine import Pin
from neopixel import NeoPixel

from .base import BaseDevice
from .mixins.actuators.colorlight import ColorlightMixin
from .mixins.actuators.onoff import OnOffMixin


class WS2812B(OnOffMixin, ColorlightMixin, BaseDevice):
    name = 'WS2812B'
    description = 'RGB LED controller'

    def __init__(self, pin: int, number: int, alias=None):
        # TODO: create the NeoPixel strip and remember the current colour.
        pass

    def on(self) -> None:
        # TODO: light the diode in the last colour (white before the first colour is set).
        pass

    def off(self) -> None:
        pass

    def toggle(self) -> None:
        pass

    def color(self, value=None):
        # TODO: return the colour, or set it and light the diode.
        pass
''',
    "hw/ds3231.py": '''from ds3231_gen import DS3231 as DS3231Driver
from machine import I2C, Pin

from .base import BaseDevice
from .mixins.sensors.clock import ClockMixin


class DS3231(ClockMixin, BaseDevice):
    name = 'DS3231'
    description = 'Real-time clock'

    def __init__(self, i2c_id: int, sda: int, scl: int, alias=None):
        # TODO: open the I2C bus and create the ds3231_gen driver.
        pass

    def datetime(self, value=None):
        # TODO: the driver uses (y, m, d, h, min, s, weekday, 0); reorder to machine.RTC order.
        pass
''',
    "hw/manager.py": '''class DeviceManager:
    """Registry of the peripherals of the smart device, searchable by alias or capability."""

    def __init__(self):
        self._devices = []

    def register(self, device):
        # TODO: raise ValueError when an alias is already registered.
        pass

    def __iter__(self):
        pass

    def get(self, alias_or_capability):
        # TODO: look up by alias (str) or by capability (class); return None when missing.
        pass
''',
    "context.py": '''class Context:
    """Runs the state machine and gives every state access to the registered devices."""

    def __init__(self, devices, initial_state):
        # TODO: keep the devices and create the initial state, passing this context to it.
        pass

    def run(self):
        # TODO: while there is a state - enter(), exec(), exit(), then move on.
        pass
''',
    "states/init.py": '''from constants import ALIAS_DIAG_LED


class Init:
    def __init__(self, context):
        self.context = context

    def enter(self):
        # TODO: light the diagnostic diode green.
        pass

    def exec(self):
        # TODO: return the next state.
        pass

    def exit(self):
        pass
''',
    "states/measurement.py": '''from constants import ALIAS_HUMIDITY, ALIAS_TEMP


class Measurement:
    def __init__(self, context):
        self.context = context

    def enter(self):
        pass

    def exec(self):
        # TODO: print the temperature and the humidity, then return the next state.
        pass

    def exit(self):
        pass
''',
    "states/sleep.py": '''from constants import ALIAS_DIAG_LED


class Sleep:
    def __init__(self, context):
        self.context = context

    def enter(self):
        pass

    def exec(self):
        # TODO: turn the diagnostic diode off and end the state machine.
        pass

    def exit(self):
        pass
''',
    "main.py": '''from constants import ALIAS_DIAG_LED, ALIAS_HUMIDITY, ALIAS_RTC, ALIAS_TEMP
from constants import DHT_PIN, DIAG_LED_PIN, I2C_ID, I2C_SCL_PIN, I2C_SDA_PIN
from context import Context
from hw.dht11 import DHT11
from hw.ds3231 import DS3231
from hw.manager import DeviceManager
from hw.ws2812b import WS2812B
from states.init import Init

_ORDER = (
    '__init__.py', 'hw/__init__.py', 'hw/mixins/__init__.py', 'hw/mixins/actuators/__init__.py',
    'hw/mixins/inputs/__init__.py', 'hw/mixins/sensors/__init__.py', 'states/__init__.py',
    'constants.py', 'identity.py', 'hw/base.py', 'hw/manager.py', 'hw/button.py', 'hw/dht11.py',
    'hw/ws2812b.py', 'hw/ds3231.py', 'context.py', 'states/init.py', 'states/measurement.py',
    'states/sleep.py', 'main.py',
)


def register_devices() -> DeviceManager:
    # TODO: register the DHT sensor, the NeoPixel diode and the clock with their aliases.
    return DeviceManager()


if __name__ == '__main__':
    Context(register_devices(), Init).run()
''',
}

LAB_REFERENCE_FILES: dict[str, str] = {**_PROVIDED, **_DONE}
LAB_STARTER_FILES: dict[str, str] = {**_PROVIDED, **_START}

LAB_STUBS: dict[str, str] = {
    "machine.py": '''class Pin:
    IN = 0
    OUT = 1
    PULL_UP = 2
    PULL_DOWN = 3
    instances = []

    def __init__(self, pin, mode=None, pull=None):
        self.pin = pin
        self.mode = mode
        self.pull = pull
        self._value = 1
        Pin.instances.append(self)

    def value(self, value=None):
        if value is None:
            return self._value
        self._value = value


class I2C:
    def __init__(self, ident=0, scl=None, sda=None, freq=400000):
        self.ident = ident
        self.scl = scl
        self.sda = sda
        self.freq = freq


def unique_id():
    return b'\\xab\\x12\\x3c\\xd0'
''',
    "neopixel.py": '''class NeoPixel:
    instances = []

    def __init__(self, pin, number):
        self.pin = pin
        self.number = number
        self.buffer = [(0, 0, 0)] * number
        NeoPixel.instances.append(self)

    def __setitem__(self, index, colour):
        self.buffer[index % self.number] = tuple(colour)

    def __getitem__(self, index):
        return self.buffer[index % self.number]

    def __len__(self):
        return self.number

    def fill(self, colour):
        self.buffer = [tuple(colour)] * self.number

    def write(self):
        pass
''',
    "dht.py": '''import time


class DHT11:
    """The real driver raises OSError when measured more often than once per second."""

    instances = []
    MIN_INTERVAL_S = 1.0

    def __init__(self, pin):
        self.pin = pin
        self.temperature = 23
        self.humidity = 45
        self.measures = 0
        self._measured_at = None
        DHT11.instances.append(self)

    def measure(self):
        now = time.time()
        if self._measured_at is not None and now - self._measured_at < self.MIN_INTERVAL_S:
            raise OSError('DHT sensor must not be measured more often than once per second')
        self._measured_at = now
        self.measures += 1
''',
    "ds3231_gen.py": '''class DS3231:
    """Stand-in for the peterhinch driver: time order is (y, m, d, h, min, s, weekday, 0)."""

    def __init__(self, i2c):
        self.i2c = i2c
        self._time = (2026, 11, 1, 12, 22, 40, 6, 0)

    def get_time(self):
        return self._time

    def set_time(self, value):
        self._time = tuple(value)
''',
}


def bundle(files: dict[str, str], order: tuple[str, ...] | None = None) -> str:
    """Serialise the project into the single text blob the editor holds."""
    head = '"""Smart device of Lab #2 - one project, many modules."""'
    names = order or tuple(files)
    parts = [head]
    for name in names:
        if name in files:
            parts.append(f"{MARKER}{name} ===")
            parts.append(files[name].rstrip("\n") + "\n")
    return "\n".join(parts)


def split_bundle(text: str) -> dict[str, str]:
    """Inverse of `bundle`. Empty dict when the text holds no markers."""
    files: dict[str, str] = {}
    name: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if name is None:
            return
        body = "".join(buf).rstrip("\n")
        files[name] = body + "\n" if body else ""

    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith(MARKER) and stripped.endswith("==="):
            flush()
            name, buf = stripped[len(MARKER) : -3].strip(), []
        elif name is not None:
            buf.append(line)
    flush()
    return files


_LAB_TESTS: list[TestCase] = [
    TestCase(
        "the state machine runs to the end",
        "from context import Context\n"
        "from main import register_devices\n"
        "from states.init import Init\n"
        "ctx = Context(register_devices(), Init)\n"
        "ctx.run()\n"
        "assert ctx.state is None, 'run() must stop once a state returns None'\n",
    ),
    TestCase(
        "run() calls enter, exec and exit in that order",
        "from context import Context\n"
        "trace = []\n"
        "class Step:\n"
        "    def __init__(self, name, nxt=None):\n"
        "        self.name = name\n"
        "        self.nxt = nxt\n"
        "    def enter(self):\n"
        "        trace.append('enter:' + self.name)\n"
        "    def exec(self):\n"
        "        trace.append('exec:' + self.name)\n"
        "        return self.nxt\n"
        "    def exit(self):\n"
        "        trace.append('exit:' + self.name)\n"
        "second = Step('second')\n"
        "ctx = Context(object(), lambda context: Step('first', second))\n"
        "ctx.run()\n"
        "assert trace == ['enter:first', 'exec:first', 'exit:first', "
        "'enter:second', 'exec:second', 'exit:second'], trace\n",
    ),
    TestCase(
        "Init lights the diode green and moves to Measurement",
        "import neopixel\n"
        "from constants import ALIAS_DIAG_LED\n"
        "from context import Context\n"
        "from main import register_devices\n"
        "from states.init import Init\n"
        "devices = register_devices()\n"
        "led = devices.get(ALIAS_DIAG_LED)\n"
        "assert led is not None, 'the diagnostic diode must be registered under ALIAS_DIAG_LED'\n"
        "state = Init(Context(devices, Init))\n"
        "state.enter()\n"
        "assert tuple(led.color()) == (0, 255, 0), led.color()\n"
        "assert tuple(neopixel.NeoPixel.instances[-1].buffer[0]) == (0, 255, 0), "
        "neopixel.NeoPixel.instances[-1].buffer\n"
        "assert type(state.exec()).__name__ == 'Measurement', state.exec()\n",
    ),
    TestCase(
        "Measurement prints the temperature and the humidity",
        "import io\n"
        "from context import Context\n"
        "from main import register_devices\n"
        "from states.measurement import Measurement\n"
        "state = Measurement(Context(register_devices(), Measurement))\n"
        "out = io.StringIO()\n"
        "import sys\n"
        "old, sys.stdout = sys.stdout, out\n"
        "try:\n"
        "    nxt = state.exec()\n"
        "finally:\n"
        "    sys.stdout = old\n"
        "printed = out.getvalue()\n"
        "assert '23' in printed, printed\n"
        "assert '45' in printed, printed\n"
        "assert type(nxt).__name__ == 'Sleep', nxt\n",
    ),
    TestCase(
        "Sleep turns the diode off and ends the machine",
        "import neopixel\n"
        "from context import Context\n"
        "from main import register_devices\n"
        "from states.sleep import Sleep\n"
        "state = Sleep(Context(register_devices(), Sleep))\n"
        "assert state.exec() is None, 'Sleep must return None'\n"
        "buffer = neopixel.NeoPixel.instances[-1].buffer\n"
        "assert all(tuple(pixel) == (0, 0, 0) for pixel in buffer), buffer\n",
    ),
    TestCase(
        "Button reports its capabilities and info",
        "from constants import BTN_PIN\n"
        "from hw.base import BaseDevice\n"
        "from hw.button import Button\n"
        "from hw.mixins.inputs.button import ButtonMixin\n"
        "btn = Button(BTN_PIN)\n"
        "assert isinstance(btn, ButtonMixin), 'Button must inherit ButtonMixin'\n"
        "assert isinstance(btn, BaseDevice), 'Button must inherit BaseDevice'\n"
        "assert btn.capabilities() == ['ButtonMixin'], btn.capabilities()\n"
        "info = {'name': 'Button', 'aliases': [], 'description': 'Push button', "
        "'pins': {'data': 20}, 'capabilities': ['ButtonMixin']}\n"
        "assert btn.info() == info, btn.info()\n",
    ),
    TestCase(
        "Button inverts the pulled-up pin",
        "from constants import BTN_PIN\n"
        "from hw.button import Button\n"
        "from machine import Pin\n"
        "btn = Button(BTN_PIN)\n"
        "pin = Pin.instances[-1]\n"
        "pin.value(1)\n"
        "assert btn.is_pressed() is False, 'a released button must read False'\n"
        "pin.value(0)\n"
        "assert btn.is_pressed() is True, 'a pressed button must read True'\n",
    ),
    TestCase(
        "DHT11 measures once for temperature and humidity",
        "import dht\n"
        "from constants import DHT_PIN\n"
        "from hw.dht11 import DHT11\n"
        "sensor = DHT11(DHT_PIN)\n"
        "driver = dht.DHT11.instances[-1]\n"
        "assert sensor.temperature() == 23, sensor.temperature()\n"
        "assert sensor.humidity() == 45, sensor.humidity()\n"
        "assert driver.measures == 1, f'measured {driver.measures} times: cache one reading'\n"
        "assert sensor.capabilities() == ['TemperatureMixin', 'HumidityMixin'], "
        "sensor.capabilities()\n",
    ),
    TestCase(
        "WS2812B keeps its colour across off and toggle",
        "import neopixel\n"
        "from constants import DIAG_LED_PIN\n"
        "from hw.ws2812b import WS2812B\n"
        "led = WS2812B(DIAG_LED_PIN, 1)\n"
        "pixels = neopixel.NeoPixel.instances[-1]\n"
        "led.on()\n"
        "assert tuple(pixels.buffer[0]) == (255, 255, 255), pixels.buffer\n"
        "led.color((0, 255, 0))\n"
        "assert tuple(led.color()) == (0, 255, 0), led.color()\n"
        "led.off()\n"
        "assert tuple(pixels.buffer[0]) == (0, 0, 0), pixels.buffer\n"
        "led.toggle()\n"
        "assert tuple(pixels.buffer[0]) == (0, 255, 0), 'toggle must restore the last colour'\n"
        "assert led.capabilities() == ['OnOffMixin', 'ColorlightMixin'], led.capabilities()\n",
    ),
    TestCase(
        "DS3231 reorders the driver time",
        "from constants import I2C_ID, I2C_SCL_PIN, I2C_SDA_PIN\n"
        "from hw.ds3231 import DS3231\n"
        "rtc = DS3231(I2C_ID, I2C_SDA_PIN, I2C_SCL_PIN)\n"
        "rtc.datetime((2026, 11, 1, 6, 12, 22, 40, 0))\n"
        "value = rtc.datetime()\n"
        "assert tuple(value) == (2026, 11, 1, 6, 12, 22, 40, 0), value\n"
        "assert rtc.capabilities() == ['ClockMixin'], rtc.capabilities()\n",
    ),
    TestCase(
        "DeviceManager iterates and rejects a duplicate alias",
        "from constants import ALIAS_DIAG_LED, ALIAS_HUMIDITY, ALIAS_TEMP, DHT_PIN, DIAG_LED_PIN\n"
        "from hw.dht11 import DHT11\n"
        "from hw.manager import DeviceManager\n"
        "from hw.ws2812b import WS2812B\n"
        "devices = DeviceManager()\n"
        "devices.register(DHT11(DHT_PIN, alias=[ALIAS_TEMP, ALIAS_HUMIDITY]))\n"
        "devices.register(WS2812B(DIAG_LED_PIN, 1, alias=ALIAS_DIAG_LED))\n"
        "seen = [(d.name, list(d.aliases)) for d in devices]\n"
        "assert seen == [('DHT11', ['temp', 'humidity']), ('WS2812B', ['diag_led'])], seen\n"
        "try:\n"
        "    devices.register(DHT11(DHT_PIN, alias=ALIAS_TEMP))\n"
        "except ValueError as exc:\n"
        "    assert str(exc) == 'Device with alias \"temp\" already registered.', str(exc)\n"
        "else:\n"
        "    raise AssertionError('a duplicate alias must raise ValueError')\n",
    ),
    TestCase(
        "DeviceManager finds devices by alias and by capability",
        "from constants import ALIAS_DIAG_LED, ALIAS_HUMIDITY, ALIAS_TEMP, DHT_PIN, DIAG_LED_PIN\n"
        "from hw.dht11 import DHT11\n"
        "from hw.manager import DeviceManager\n"
        "from hw.mixins.actuators.colorlight import ColorlightMixin\n"
        "from hw.mixins.sensors.temperature import TemperatureMixin\n"
        "from hw.ws2812b import WS2812B\n"
        "devices = DeviceManager()\n"
        "devices.register(DHT11(DHT_PIN, alias=[ALIAS_TEMP, ALIAS_HUMIDITY]))\n"
        "devices.register(WS2812B(DIAG_LED_PIN, 1, alias=ALIAS_DIAG_LED))\n"
        "assert devices.get(ALIAS_DIAG_LED).name == 'WS2812B', devices.get(ALIAS_DIAG_LED)\n"
        "assert devices.get(ALIAS_TEMP) is devices.get(ALIAS_HUMIDITY), 'both aliases, one sensor'\n"
        "assert devices.get(TemperatureMixin).name == 'DHT11', devices.get(TemperatureMixin)\n"
        "assert devices.get(ColorlightMixin).name == 'WS2812B', devices.get(ColorlightMixin)\n"
        "assert devices.get('blabla') is None, devices.get('blabla')\n",
    ),
    TestCase(
        "the device keeps its constants and identity",
        "import re\n"
        "import constants\n"
        "import identity\n"
        "assert (constants.DHT_PIN, constants.BTN_PIN, constants.DIAG_LED_PIN) == (3, 20, 18), "
        "'DHT on GP3, button on GP20, diode on GP18'\n"
        "assert re.fullmatch('[a-z0-9]+', identity.DEVICE_ID), identity.DEVICE_ID\n",
    ),
    TestCase(
        "Context takes its devices from outside",
        "from context import Context\n"
        "from hw.manager import DeviceManager\n"
        "from main import register_devices\n"
        "devices = register_devices()\n"
        "ctx = Context(devices, lambda context: None)\n"
        "assert isinstance(ctx.devices, DeviceManager), ctx.devices\n"
        "assert isinstance(devices, DeviceManager), devices\n"
        "for forbidden in ('sensor', 'diag_led', 'btn'):\n"
        "    assert not hasattr(ctx, forbidden), f'Context must not own hardware: {forbidden}'\n"
        "assert devices.get('rtc') is not None, 'the clock must be registered as ALIAS_RTC'\n",
    ),
]

_LAB_RAW: dict = {
    "id": LAB_ID,
    "step": 9,
    "title": "IoT Lab 2: smart device as a state machine",
    "summary": "Build a MicroPython device from components: a state machine, mixins, a device "
    "manager and a synchronous reading loop.",
    "topic": "Algorithms",
    "difficulty": "Hard",
    "xp": 180,
    "goal": "Turn a straight-line script into a state machine whose peripherals are swappable "
    "components, so the same code runs on real hardware and on a simulator.",
    "description": [
        "This is Lab #2 of the TUKE IoT course, ported to run here in the browser: the hardware "
        "modules (`machine`, `dht`, `neopixel`, `ds3231_gen`) are replaced by simulators.",
        "The editor holds a whole MicroPython project. Each block starts with a "
        "`# === file: path ===` line - that is how the file is named when the tests run.",
        "Read the task order top to bottom: the state machine first, then one class per "
        "peripheral, then the manager that hands peripherals out.",
    ],
    "requirements": [
        "`Context(devices, initial_state)` creates the first state itself and `run()` loops "
        "`enter()` -> `exec()` -> `exit()` until a state returns `None`.",
        "`Init` lights the diagnostic diode green, `Measurement` prints the temperature and the "
        "humidity, `Sleep` turns the diode off and ends the machine.",
        "`BaseDevice.capabilities()` returns the names of the parents whose class name ends with "
        "`Mixin`; `info()` returns name, aliases, description, pins and capabilities.",
        "`DHT11.temperature()` and `DHT11.humidity()` must share one measurement - the real sensor "
        "raises `OSError` when read more than once per second.",
        "`WS2812B` remembers its colour: after `off()` a `toggle()` lights it in the same colour.",
        "`DeviceManager.register()` raises `ValueError` for a duplicate alias; `get()` looks up by "
        "alias (str) or by capability (class) and returns `None` when nothing matches.",
        "`register_devices()` in `main.py` is the only place that knows pins and aliases.",
    ],
    "examples": [
        {"call": "btn.capabilities()", "result": "['ButtonMixin']"},
        {"call": "devices.get(TemperatureMixin).name", "result": "'DHT11'"},
    ],
    "starter_code": bundle(LAB_STARTER_FILES),
    "function_names": [],
    "tests": [{"name": t.name, "code": t.code} for t in _LAB_TESTS],
    "hints": [
        "Which of your files does the very first test import? Start there: a `Context` needs the "
        "manager and a state *class*, and it must create that state itself.",
        "A state is a small object with `enter`, `exec` and `exit`. `exec` returns the next state "
        "object - and `None` is the signal to stop. The context sets `self.state = next_state` "
        "after `exit()`.",
        "Build the outermost piece first. `Context.run()` is a loop that keeps going while "
        "`self.state` is not `None`; each pass calls `enter()` on the state, then `exec()`, then "
        "`exit()`, and only then stores what `exec()` gave back as the new `self.state`. "
        "`BaseDevice.capabilities()` is the mirror image: `type(self).__mro__[1:]` hands you every "
        "parent class in order, and you keep only the ones whose `__name__` ends with `Mixin`. "
        "Peripherals come last - each one just fills in the methods its mixins promised.",
    ],
    "quick_prompts": [
        "What is a mixin?",
        "Show an example with mixins",
        "Why call BaseDevice.__init__ directly?",
        "What does the registry pattern solve?",
    ],
    "material_ids": [],
    "lab": True,
}

LABS: tuple[Task, ...] = (task_from_dict(_LAB_RAW),)
_LABS = {task.id: task for task in LABS}


def lab_task_by_id(task_id: str) -> Task | None:
    return _LABS.get(task_id)


def lab_files() -> dict[str, str]:
    return dict(LAB_REFERENCE_FILES)
