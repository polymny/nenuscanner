"""Turntable drivers, picked by `config.py`:

- `SerialTurntable` (`TURNTABLE_SERIAL_PORT`): first plate, an Arduino over serial. One text command per line, answers
  end with \\r\\n. Protocol (firmware "nenu360"): CONN, DRV0/DRV1 (driver), TURN<degrees> in [-360, 360], MOV?
  (MOV0/MOV1), SPEED<rpm>/SPEED?, STOP, FAN<percent>/FANX/FAN?, TEMP?. Values are integers glued to the command name.
- `Ft232hTurntable` (`TURNTABLE_FTDI_URL`): second plate, no firmware. The Pi drives the stepper driver and the fan
  through an FT232H USB bridge, after Jérôme Briot's driver (github.com/JeromeBriot/nenu360-turntable-ft232h-python).
"""

import atexit
import logging
import threading
import time

from serial import Serial

from . import config

logger = logging.getLogger(__name__)

COMMAND_TIMEOUT_SECONDS = 2.0
MAX_COMMAND_RETRIES = 3
TURN_TIMEOUT_SECONDS = 120.0
MOVE_POLL_SECONDS = 0.2
# Fan speed while the driver is on (percent). The fan is off the rest of the time (noise, vibrations during shots),
# so it blows at full speed during the short rotations.
DEFAULT_FAN_SPEED = 100


class Turntable:
    # No encoder: the angle is counted from the turns made since the service started, in [0, 360).
    angle: float = 0
    moving = False
    # Whether the last exchange with the plate succeeded.
    connected = True
    # Smallest rotation the plate makes, as a fraction of a turn.
    steps_per_turn = 360

    def increments(self) -> list[tuple[float, str]]:
        """Rotations the plate makes exactly, a whole number of them making a full turn: (degrees, raw value given
        back to `turn_increment`, here a number of steps)."""
        return [
            (360 * steps / self.steps_per_turn, str(steps))
            for steps in range(1, self.steps_per_turn + 1)
            if self.steps_per_turn % steps == 0
        ]

    def turn_increment(self, raw_value: str) -> None:
        self.turn(int(raw_value) * 360 / self.steps_per_turn)

    def power_off(self) -> None:
        pass

    def turn(self, degrees: float) -> None:
        self.moving = True
        try:
            self._turn(degrees)
            self.angle = (self.angle + degrees) % 360
        finally:
            self.moving = False

    def _turn(self, degrees: float) -> None:
        pass

    def close(self) -> None:
        pass


class DummyTurntable(Turntable):
    # Like the FT232H plate.
    steps_per_turn = 6400

    def power_off(self) -> None:
        logger.info('DummyTurntable: DRV0, FAN0')

    def _turn(self, degrees: float) -> None:
        logger.info('DummyTurntable: TURN%g', degrees)
        # Same speed as the real plate (SPEED5, i.e. 30 degrees per second).
        time.sleep(abs(degrees) / 30)


class SerialTurntable(Turntable):
    def __init__(self, port: str):
        self._lock = threading.Lock()
        self._fan_speed = getattr(config, 'TURNTABLE_FAN_SPEED', DEFAULT_FAN_SPEED)
        self.connected = False
        self._ser = Serial(port=port, baudrate=9600, dsrdtr=False, rtscts=False, timeout=COMMAND_TIMEOUT_SECONDS)
        try:
            self._command('CONN')
            self.power_off()
        except RuntimeError:
            # Do not prevent the server from starting: turns will fail loudly instead.
            logger.exception('Turntable not responding on %s', port)

    def _send(self, command: str) -> str | None:
        self._ser.reset_input_buffer()
        self._ser.write(f'{command}\n'.encode())
        response = self._ser.readline().decode(errors='replace').strip()
        logger.debug('Turntable %s -> %r', command, response)
        return response or None

    def _command(self, command: str, expected_prefix: str = 'OK') -> str:
        """Sends an idempotent command, retrying on timeout or unexpected answer."""
        response = None
        for _ in range(MAX_COMMAND_RETRIES):
            response = self._send(command)
            if response is not None and response.startswith(expected_prefix):
                self.connected = True
                return response
            logger.warning('Turntable: unexpected answer %r to %s', response, command)
        self.connected = False
        raise RuntimeError(f'turntable-command-failed:{command}:{response}')

    def _set_power(self, on: bool) -> None:
        self._command('DRV1' if on else 'DRV0')
        self._command(f'FAN{self._fan_speed if on else 0}')

    def _wait_until_stopped(self) -> None:
        deadline = time.monotonic() + TURN_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            time.sleep(MOVE_POLL_SECONDS)
            if self._command('MOV?', 'MOV') == 'MOV0':
                return
        self._command('STOP')
        raise RuntimeError('turntable-turn-timeout')

    def power_off(self) -> None:
        with self._lock:
            self._set_power(False)

    def _turn(self, degrees: float) -> None:
        """Rotates and waits for the end of the move, then powers the driver and fan off: they vibrate, and nothing
        must move during shots."""
        with self._lock:
            self._set_power(True)
            try:
                # Not retried: if the OK got lost, a retry would turn the plate twice.
                response = self._send(f'TURN{round(degrees)}')
                if response != 'OK':
                    self.connected = response is not None
                    raise RuntimeError(f'turntable-turn-failed:{response}')
                self._wait_until_stopped()
            finally:
                self._set_power(False)

    def close(self) -> None:
        with self._lock:
            if self._ser.is_open:
                self._ser.close()


# FT232H GPIOs (ADBUS) wired to the stepper driver, all active high: 0x00 is the rest state, driver off.
FT232H_ENA = 0x20  # AD5
FT232H_DIR = 0x40  # AD6, set = counterclockwise
FT232H_STEP = 0x80  # AD7, rising edge
FT232H_I2C_FREQUENCY = 100_000
# 200 motor steps × 16 microsteps × 2 (gear ratio).
FT232H_STEPS_PER_TURN = 6400
# Jérôme's tested values (MobaTools-like ramp: speed grows linearly over the first and last RAMP_STEPS steps).
FT232H_DEFAULT_SPEED = 5  # degrees per second
FT232H_DEFAULT_RAMP_STEPS = 200
FT232H_RAMP_START = 16
# While disconnected, polling the state retries the USB bridge at most this often, to notice when it is plugged in.
FT232H_RECONNECT_SECONDS = 5.0
# EMC2301 fan controller on the FT232H I2C bus.
EMC2301_ADDRESS = 0x2F
EMC2301_REG_PWM_BASE_FREQ = 0x2D
EMC2301_REG_FAN_SETTING = 0x30
EMC2301_REG_PWM_DIVIDE = 0x31
EMC2301_REG_FAN_CONFIG1 = 0x32
EMC2301_RPM_MODE = 0x80


class Ft232hTurntable(Turntable):
    steps_per_turn = FT232H_STEPS_PER_TURN

    def __init__(self, url: str):
        self._url = url
        self._lock = threading.Lock()
        self._i2c = None
        self._last_connection_attempt = 0.0
        self._speed = getattr(config, 'TURNTABLE_SPEED', FT232H_DEFAULT_SPEED)
        self._ramp_steps = getattr(config, 'TURNTABLE_RAMP_STEPS', FT232H_DEFAULT_RAMP_STEPS)
        self._fan_speed = getattr(config, 'TURNTABLE_FAN_SPEED', DEFAULT_FAN_SPEED)
        try:
            self._connect()
        except RuntimeError:
            # Do not prevent the server from starting: the next turn reconnects.
            logger.exception('Turntable not responding on %s', url)

    @property
    def connected(self) -> bool:
        if self._i2c is None and time.monotonic() - self._last_connection_attempt > FT232H_RECONNECT_SECONDS:
            # Non-blocking: a turn in progress holds the lock.
            if self._lock.acquire(blocking=False):
                try:
                    self._connect()
                except RuntimeError:
                    pass
                finally:
                    self._lock.release()
        return self._i2c is not None

    def _connect(self) -> None:
        self._last_connection_attempt = time.monotonic()
        try:
            self._open()
        except RuntimeError as error:
            # The first I2C transaction NACKs when the previous process did not close the bridge (killed), and that
            # transaction is enough to unblock the bus.
            logger.warning('Turntable: %s, retrying once', error)
            self._open()

    def _open(self) -> None:
        # Imported here so that the other drivers do not need libusb.
        from pyftdi.i2c import I2cController

        i2c = I2cController()
        try:
            i2c.configure(self._url, frequency=FT232H_I2C_FREQUENCY)
            self._gpio = i2c.get_gpio()
            self._gpio.set_direction(FT232H_ENA | FT232H_DIR | FT232H_STEP, FT232H_ENA | FT232H_DIR | FT232H_STEP)
            self._fan = i2c.get_port(EMC2301_ADDRESS)
            # 26 kHz direct PWM, as fans following the Intel 25 kHz spec (Noctua) expect.
            self._fan.write_to(EMC2301_REG_PWM_BASE_FREQ, b'\x00')
            self._fan.write_to(EMC2301_REG_PWM_DIVIDE, b'\x01')
            config1 = self._fan.read_from(EMC2301_REG_FAN_CONFIG1, 1)[0]
            self._fan.write_to(EMC2301_REG_FAN_CONFIG1, bytes([config1 & ~EMC2301_RPM_MODE]))
        except Exception as error:
            try:
                i2c.terminate()
            except Exception:
                pass
            raise RuntimeError(f'turntable-not-connected:{error}') from error
        self._i2c = i2c
        self._set_power(False)

    def _write_gpio(self, state: int) -> None:
        self._state = state
        self._gpio.write(state)

    def _set_power(self, on: bool) -> None:
        self._write_gpio(FT232H_ENA if on else 0)
        self._fan.write_to(EMC2301_REG_FAN_SETTING, bytes([round(self._fan_speed * 255 / 100) if on else 0]))
        # Every I2C transaction rewrites the whole ADBUS byte, GPIOs included.
        self._gpio.write(self._state)

    def _disconnect(self) -> None:
        try:
            self._gpio.write(0)
            self._i2c.terminate()
        except Exception:
            pass
        self._i2c = None

    def power_off(self) -> None:
        with self._lock:
            if self._i2c is None:
                return
            try:
                self._set_power(False)
            except Exception:
                logger.exception('Turntable: power off failed, disconnecting')
                self._disconnect()

    def _step_delays(self, steps: int):
        delay = 360 / FT232H_STEPS_PER_TURN / self._speed
        ramp = min(self._ramp_steps, steps // 2)
        for i in range(steps):
            distance_to_end = min(i, steps - 1 - i)
            yield delay if distance_to_end >= ramp else delay * ramp / min(FT232H_RAMP_START + distance_to_end, ramp)

    def _turn(self, degrees: float) -> None:
        with self._lock:
            if self._i2c is None:
                self._connect()
            try:
                self._set_power(True)
                # Lets the driver wake up before the first step.
                time.sleep(0.01)
                direction = 0 if degrees >= 0 else FT232H_DIR
                self._write_gpio(FT232H_ENA | direction)
                # Deadlines rather than plain sleeps: the USB writes take time too, and would slow the plate down.
                deadline = time.monotonic()
                for delay in self._step_delays(round(abs(degrees) * FT232H_STEPS_PER_TURN / 360)):
                    # Each write is a USB transfer, far longer than the minimum pulse width of the driver.
                    self._write_gpio(FT232H_ENA | direction | FT232H_STEP)
                    self._write_gpio(FT232H_ENA | direction)
                    deadline += delay
                    time.sleep(max(0.0, deadline - time.monotonic()))
                self._set_power(False)
            except Exception as error:
                self._disconnect()
                raise RuntimeError(f'turntable-turn-failed:{error}') from error

    def close(self) -> None:
        with self._lock:
            if self._i2c is not None:
                try:
                    self._set_power(False)
                finally:
                    self._disconnect()


def _build_turntable() -> Turntable:
    if (url := getattr(config, 'TURNTABLE_FTDI_URL', None)) is not None:
        return Ft232hTurntable(url)
    if (port := getattr(config, 'TURNTABLE_SERIAL_PORT', None)) is not None:
        return SerialTurntable(port)
    return DummyTurntable()


_turntable = _build_turntable()


def guard_close() -> None:
    """Ferme le port série. Safe to call at shutdown."""
    _turntable.close()


atexit.register(guard_close)


def get() -> Turntable:
    return _turntable
