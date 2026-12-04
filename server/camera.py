"""Camera driving the captures: gphoto2 on the rig, a dummy one elsewhere (`config.CAMERA`)."""

import math
import time
from pathlib import Path

from . import config, leds, turntable
from .app.services import exiftool_service, gphoto2_service


class Camera:
    # Extension of the files written by `capture` at `raw_path`.
    raw_extension: str

    # Settings are given as raw values: what `get_settings` lists for them (gphoto2 labels on the rig).

    def capture(self, raw_path: str, preview_path: str, *, shutterspeed: str, iso: str, aperture: str) -> None:
        raise NotImplementedError

    def get_settings(self) -> dict:
        """For each setting ('shutterspeed', 'iso', 'aperture'): {'choices': [(value, raw value)], 'current': raw
        value}."""
        raise NotImplementedError

    def set_setting(self, setting: str, raw_value: str) -> None:
        raise NotImplementedError

    def autofocus(self) -> None:
        pass

    def set_focus_area(self, x: int, y: int) -> None:
        pass


class Gphoto2Camera(Camera):
    raw_extension = getattr(config, 'CAMERA_RAW_EXTENSION', 'nef')

    def capture(self, raw_path, preview_path, *, shutterspeed, iso, aperture):
        gphoto2_service.capture_raw_to_file(raw_path, shutterspeed=shutterspeed, iso=iso, aperture=aperture)
        exiftool_service.write_jpeg_preview_from_raw(raw_path, preview_path)

    def get_settings(self):
        return gphoto2_service.get_gphoto2_camera_settings()

    def set_setting(self, setting, raw_value):
        gphoto2_service.set_camera_setting(setting, raw_value)

    def autofocus(self):
        gphoto2_service.trigger_autofocus()

    def set_focus_area(self, x, y):
        gphoto2_service.set_focus_area(x, y)


_DUMMY_VALUES = {
    'shutterspeed': [1 / 1000, 1 / 500, 1 / 250, 1 / 125, 1 / 60, 1 / 30, 1 / 15, 1 / 8, 1 / 4, 1 / 2, 1.0, 2.0],
    'iso': [64.0, 100.0, 200.0, 400.0, 800.0, 1600.0, 3200.0],
    'aperture': [2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0],
}
# Labelled like gphoto2 does on the rig's Nikon (in the C locale).
_DUMMY_LABELS = {
    'shutterspeed': lambda value: f'{value:.4f}s',
    'iso': lambda value: f'{value:g}',
    'aperture': lambda value: f'f/{value:g}',
}


def _draw_rig(draw, led_values: list[float], angle: int, center: tuple[int, int]) -> None:
    """LEDs on a ring around the plate like the rig panel (LED 1 at the top, clockwise), plate marker at its angle."""
    cx, cy = center

    def polar(radius: float, degrees: float) -> tuple[float, float]:
        rad = math.radians(degrees - 90)
        return cx + radius * math.cos(rad), cy + radius * math.sin(rad)

    draw.ellipse((cx - 100, cy - 100, cx + 100, cy + 100), fill='dimgray', outline='white', width=3)
    draw.line((polar(60, angle), polar(100, angle)), fill='orange', width=8)
    draw.text((cx, cy), f'{angle}°', fill='white', font_size=36, anchor='mm')
    for index, value in enumerate(led_values):
        x, y = polar(175, 360 * index / len(led_values))
        draw.ellipse((x - 22, y - 22, x + 22, y + 22), fill='gold' if value > 0 else 'dimgray', outline='white')
        draw.text((x, y), str(index + 1), fill='black' if value > 0 else 'white', font_size=20, anchor='mm')


class DummyCamera(Camera):
    # Raw and preview are the same JPEG.
    raw_extension = 'jpg'
    # Lets the UI show the progress of an acquisition step by step.
    capture_delay_seconds = 1.0

    def __init__(self):
        self._choices = {
            setting: [(value, _DUMMY_LABELS[setting](value)) for value in values]
            for setting, values in _DUMMY_VALUES.items()
        }
        self._current = {'shutterspeed': '0.0167s', 'iso': '100', 'aperture': 'f/8'}

    def capture(self, raw_path, preview_path, *, shutterspeed, iso, aperture):
        # Lazy: Pillow is a dev dependency only.
        from PIL import Image, ImageDraw

        # What the rig actually does at shot time, so that a simulated acquisition can be checked photo by photo.
        led_values = leds.get().values()
        angle = turntable.get().angle
        time.sleep(self.capture_delay_seconds)

        image = Image.new('RGB', (800, 600), 'gray')
        draw = ImageDraw.Draw(image)
        lit = ', '.join(str(i + 1) for i, value in enumerate(led_values) if value > 0) or 'none'
        text = '\n'.join(
            [Path(raw_path).stem, '', f'shutter {shutterspeed}', f'ISO {iso}', aperture, '']
            + [f'LEDs {lit}', f'plate {angle}°']
        )
        draw.multiline_text((30, 30), text, fill='white', font_size=26)
        _draw_rig(draw, led_values, angle, center=(570, 330))

        Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        image.save(raw_path, 'JPEG')
        if preview_path != raw_path:
            image.save(preview_path, 'JPEG')

    def get_settings(self):
        return {s: {'choices': choices, 'current': self._current[s]} for s, choices in self._choices.items()}

    def set_setting(self, setting, raw_value):
        if setting not in self._choices:
            raise ValueError('unknown-camera-setting')
        if raw_value not in (label for _, label in self._choices[setting]):
            raise ValueError('invalid-camera-setting-value')
        self._current[setting] = raw_value


_camera = Gphoto2Camera() if config.CAMERA == 'real' else DummyCamera()


def get() -> Camera:
    return _camera
