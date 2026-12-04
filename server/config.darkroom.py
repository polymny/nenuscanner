from os.path import join

DATA_DIR = 'data'
BACKUPS_DIR = 'data-backups'
DATABASE_PATH = join(DATA_DIR, 'db.sqlite')

GPIO_CHIP = 'gpiochip0'
LEDS_UUIDS = [17, 27, 22, 5, 6, 13, 19, 26, 21, 20, 16, 12]
TURNTABLE_SERIAL_PORT = '/dev/ttyAMA0'
# Second plate (FT232H, takes precedence over the serial one). "FT232H_MOTOR" is the serial number programmed in the
# FT232H EEPROM; use 'ftdi://ftdi:232h/1' if it is not programmed.
# TURNTABLE_FTDI_URL = 'ftdi://ftdi:232h:FT232H_MOTOR/1'
# TURNTABLE_SPEED = 5  # degrees per second
# TURNTABLE_RAMP_STEPS = 200
# Wait after each automatic plate turn during an acquisition, before the next shot.
# TURNTABLE_SETTLE_SECONDS = 5
CAMERA = 'real'
# Lets the UI power the machine off (POST /system/shutdown). Leave unset on development machines.
ALLOW_SHUTDOWN = True
CAMERA_RAW_EXTENSION = 'nef'
# Largeur du repère AF Nikon (changeafarea), capteur FX 3:2.
CAMERA_FOCUS_AREA_WIDTH = 8256
