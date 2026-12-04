import json
import os
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path

from ..dtos.camera_dto import (
    CAMERA_SETTING_NAMES,
    FOCUS_AREA_NORM_HEIGHT,
    FOCUS_AREA_NORM_WIDTH,
)

_gphoto2_lock = threading.Lock()
# gphoto2 translates its labels (`0,7692 s` in French, `0.7692s` in C): the labels stored in DB and given back to
# `--set-config-value` must always come from the same locale.
_GPHOTO2_ENV = {**os.environ, 'LC_ALL': 'C'}


def _run_gphoto2(args: list[str]) -> subprocess.CompletedProcess:
    with _gphoto2_lock:
        return subprocess.run(['gphoto2', *args], capture_output=True, encoding='utf-8', check=False, env=_GPHOTO2_ENV)


def _parse_iso_label(label: str) -> float:
    return float(label.replace(',', '.').strip())


def _parse_aperture_label(label: str) -> float:
    value = label.strip().lower()
    if value.startswith('f/'):
        value = value[2:]
    return float(value.replace(',', '.'))


def _parse_shutter_label(label: str) -> float:
    value = label.strip().rstrip('sS').replace(',', '.')
    return float(value)


_SETTING_CONFIGS: dict[CAMERA_SETTING_NAMES, tuple[str, Callable[[str], float]]] = {
    'shutterspeed': ('shutterspeed', _parse_shutter_label),
    'iso': ('iso', _parse_iso_label),
    'aperture': ('f-number', _parse_aperture_label),
}


def parse_gphoto2_config_output(output: str) -> dict:
    text = output.strip()
    if not text:
        return {}

    if text.startswith('{'):
        data = json.loads(text)
        if len(data) == 1:
            return next(iter(data.values()))
        return data

    config: dict = {}
    choices: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line == 'END':
            continue
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        key = key.strip()
        value = value.strip()
        if key == 'Choice':
            idx_label = value.split(' ', 1)
            if len(idx_label) == 2:
                choices.append({'id': int(idx_label[0]), 'label': idx_label[1]})
        else:
            config[key] = value

    if choices:
        config['Choices'] = choices
    return config


def _parse_choices(config: dict, parse_label: Callable[[str], float]) -> list[tuple[float, str]]:
    """(value, label) of the choices that are numbers: skips `Bulb`, `Time`, etc."""
    parsed: list[tuple[float, str]] = []
    for choice in config.get('Choices', []):
        if not isinstance(choice, dict):
            continue
        label = str(choice.get('label', ''))
        try:
            parsed.append((parse_label(label), label))
        except (TypeError, ValueError):
            continue
    return parsed


def _run_gphoto2_get_config(config_name: str) -> str:
    return _run_gphoto2(['--get-config', config_name]).stdout


def _run_gphoto2_set_config(config_name: str, value: str) -> None:
    _run_gphoto2(['--set-config', f'{config_name}={value}'])


def _set_value_args(setting: str, label: str) -> list[str]:
    # By label: `--set-config iso=32` reads 32 as a label first, so an index can select the wrong choice.
    return ['--set-config-value', f'{_SETTING_CONFIGS[setting][0]}={label}']


def capture_raw_to_file(raw_path: str, *, shutterspeed: str, iso: str, aperture: str) -> None:
    """Capture un fichier RAW via la CLI gphoto2 (caméra en mode RAW uniquement). Settings are gphoto2 labels."""
    Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
    result = _run_gphoto2(
        [
            *_set_value_args('shutterspeed', shutterspeed),
            *_set_value_args('iso', iso),
            *_set_value_args('aperture', aperture),
            '--capture-image-and-download',
            '--filename',
            raw_path,
            '--force-overwrite',
        ]
    )
    if result.returncode != 0:
        err = (result.stderr or result.stdout or '').strip()
        raise RuntimeError(err or 'capture-raw-failed')


def _get_config(config_name: str) -> dict:
    return parse_gphoto2_config_output(_run_gphoto2_get_config(config_name))


def get_gphoto2_camera_settings() -> dict:
    """For each setting: {'choices': [(value, label)], 'current': label}."""
    settings: dict = {}
    for setting, (config_name, parse_label) in _SETTING_CONFIGS.items():
        config = _get_config(config_name)
        settings[setting] = {'choices': _parse_choices(config, parse_label), 'current': str(config.get('Current', ''))}
    return settings


def set_camera_setting(setting: str, label: str) -> None:
    if setting not in _SETTING_CONFIGS:
        raise ValueError('unknown-camera-setting')
    result = _run_gphoto2(_set_value_args(setting, label))
    if result.returncode != 0:
        raise ValueError('invalid-camera-setting-value')


def trigger_autofocus() -> None:
    _run_gphoto2_set_config('autofocusdrive', '1')


def set_focus_area(norm_x: int, norm_y: int) -> None:
    """Active le viewfinder, déplace la zone AF Nikon puis déclenche l'autofocus."""
    from ... import config

    camera_width = int(config.CAMERA_FOCUS_AREA_WIDTH)
    camera_x = round(norm_x * camera_width / FOCUS_AREA_NORM_WIDTH)
    camera_y = round(norm_y * (camera_width * 2 / 3) / FOCUS_AREA_NORM_HEIGHT)

    _run_gphoto2(['--set-config', 'viewfinder=1', '--set-config', f'changeafarea={camera_x}x{camera_y}'])
    trigger_autofocus()
