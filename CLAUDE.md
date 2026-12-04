# NenuScanner

Photo scanning rig driven by a Raspberry Pi 5: a camera (gphoto2), 12 GPIO PWM LEDs, a serial turntable and an HDMI
live preview (MediaMTX). A scenario (poses × LEDs × shutter speeds) is run on an artifact ("objet") to produce an
acquisition; calibrations are acquisitions without artifact. The UI is in French, code and comments in English.

## Layout

- `server/`: Flask + flask-smorest + SQLAlchemy (SQLite), Poetry. `app/{controllers,dtos,models,services}`.
  Served by waitress (`server/__main__.py`, port from `FLASK_RUN_PORT`, default 5000 like `flask run`). API docs at
  `/swagger-ui`.
  - `server/config.py` is gitignored: copy `config.local.py` (dummy camera, no GPIO) for dev. **The Pi has its own
    `config.py`, which differs from `config.darkroom.py`: never overwrite it.**
  - No DB migrations: `poetry run db_init` only runs `create_all`. A new column on an existing table needs a manual
    `ALTER TABLE` on the Pi's `server/data/db.sqlite`.
  - Hardware modules (`leds.py`, `turntable.py`, `camera.py`): the first two open GPIO/serial at import, so never import
    the app in a second process on the Pi while the service runs. Each has a real and a dummy implementation behind
    `get()`, picked by `config.py` (`GPIO_CHIP`, `TURNTABLE_SERIAL_PORT`, `CAMERA`), so the whole app runs locally
    without the rig. `DummyCamera` renders each capture with Pillow (dev dependency): settings, lit LEDs and plate
    angle at shot time.
  - Rig state: LEDs report their brightness (`Leds.values()`); the turntable tracks `moving` and an `angle` counted
    from the turns made since the server started (no encoder). `/rig` serves the state and drives the rig directly
    (turntable and LED panels on the camera page). LEDs are one, all or none, like in scenarios: switching one on
    switches the others off.
  - Value tables: what each driver can apply, one row per value with a `raw_value` that only the driver reads:
    `shutter_speed_value`, `iso_value`, `aperture_value` (gphoto2 labels, read from the camera by `/camera/change`),
    `led_power_value` (potentiometer position, `leds.Leds.power_values`, 256 invented positions until the digital
    potentiometer arrives) and `turntable_increment` (motor steps, `turntable.Turntable.increments`, the divisors of
    6400 steps), the last two seeded by `db_init` from the drivers. Rows are never deleted or changed (assumed fixed
    for now). gphoto2 always runs with `LC_ALL=C` (its labels are translated) and is set by label
    (`--set-config-value`): `--set-config iso=32` sets ISO 32, not choice 32.
  - Exposure model, the same for shutter speeds and LED powers: absolute values in the camera settings (camera page:
    `absolute_shutter_speed_value`, `absolute_led_power`, one row per LED, always) × relative values in the scenario
    (`relative_shutter_speed_value`, `relative_led_power_value`); the hardware gets the closest row of the value table
    (`services/exposure_service.py`), stored per image (`effective_shutter_speed_value`, `effective_led_power_value`)
    and exported by the archive. Camera settings are copied for each acquisition, so it keeps its absolute values.
    "Toutes" and "Aucune" get powers 1 and 0 (the hardware cannot dim all LEDs). Until the potentiometer arrives,
    `GpioLed` lights fully whatever the power: the stored power is the one asked. An automatic acquisition turns by the
    increment closest to 360° / poses (`acquisition.effective_turntable_increment`: 7 poses turn by 45°, without
    closing the turn). The calibration choice compares effective values: the calibration's images against what the
    acquisition would get now.
  - Running acquisition: `acquisition_service.running_acquisition_id()`, in memory, set by the acquisition thread.
    Use it, not the RUNNING status in DB, to know whether the rig is busy: `/rig`, the inspect mode and the camera
    page lock themselves while it is set, and leaving a page must not switch the LEDs off. At startup, acquisitions
    left RUNNING by a stop are marked FAILED (images kept until a retry, which clears them).
  - The catch-all route in `server/__init__.py` serves files from `frontend/dist` (favicons, manifest copied from
    `frontend/public`) and falls back to `index.html` for client-side routes.
  - Archive download: `services/acquisition_download_service.py`, format by Corentin (flat `acquisition_XXXXX/`
    folders + normalized `descriptor.yaml`). Splitting archives per artifact is an open question with the client.
- `frontend/`: React + Vite + TanStack Router (file-based, `routeTree.gen.ts` is generated) + TanStack Query,
  shadcn/ui, vine schemas. `src/api/{queries,mutations}`, `src/lib/environment.ts` (API and MediaMTX URLs: localhost in
  dev, `window.location` in prod since Flask serves the frontend).
  - Shared pieces: `components/selectable-card.tsx` (card shell used by acquisition and artifact cards),
    `hooks/use-selection.ts` + `components/acquisition/selection-header.tsx` (multi-selection, select all, sticky
    action bar, Escape, leave-page guard via `useBlocker`), `lib/mediamtx.ts` (player URL that reloads after a stream
    restart), `api/queries/rig.queries.ts` (rig state polled every second, `useIsAcquisitionRunning`).
  - No tooltip component: icon buttons use `title` + `aria-label`.
- `mediamtx.yml` / `mediamtx.sh` / `mediamtx.service`: HDMI capture card (V4L2, MJPEG) → ffmpeg x264 → RTSP → WebRTC
  player on port 8889 (path `cam`), ffmpeg started on demand (`runOnDemand`, first frame in ~1-2 s, stopped 10 s after
  the last reader leaves). `nenuscanner.service` and `mediamtx.service` are **user** systemd units
  (symlinked from `~/.config/systemd/user` to the repo), linger enabled; mediamtx is `PartOf` nenuscanner, so
  restarting nenuscanner restarts it too. MediaMTX is pinned to 1.18 (1.19 breaks WebRTC in Firefox).
  - Local dev (optional, the live preview just stays empty without it): `mediamtx mediamtx.local.yml` from the repo
    root serves an ffmpeg test pattern on the same path, also on demand. Set `MEDIAMTX_RESTART_COMMAND = None` in
    `config.py` (default: the `systemctl` restart).

## Checks

```bash
cd frontend && npx tsc --noEmit -p . && npm run check-lint && npm run check-format
cd server && ruff check . && ruff format --check .
```

With `poetry install` in `server/`, the full app runs locally on dummy hardware (`config.local.py`, a fresh DB from
`poetry run db_init`): front on :3000, back on :5000, optional MediaMTX on :8889. Real hardware is only on the Pi.

## The Pi

- SSH: `ssh pi@nenuscanner.fr` (key auth, passwordless sudo). Checkout in `~/nenuscanner`, served on port 80
  (`http://nenuscanner.fr`), data in `server/data` (~300 GB of images, never copy it).
- **Node trap**: node/npm come from nvm, which is only loaded in the interactive part of `~/.bashrc`. A
  non-interactive `ssh pi@nenuscanner.fr 'cmd'` does not see `node` (`bash -lc` does not help either). Prefix with
  `. ~/.nvm/nvm.sh &&`. A colleague once hand-edited `frontend/dist` because of this: always rebuild instead.
- Turntable (`server/turntable.py`, `/dev/ttyAMA0`, 9600 bauds): Arduino firmware, text commands with the integer
  value glued to the name (`TURN30`, `FAN100`), answers end with `\r\n`. Probed on 2026-11-20: `CONN`→`OK`,
  `MOV?`→`MOV0/1`, `SPEED?`→`SPEED5` (rpm), `FAN?`→`FAN10`, `TEMP?`→`TEMP21`; `FAN0`..`FAN100` (else
  `ERR_MIN`/`ERR_MAX`); `TURN` while the driver is off → `ERR_ENA`. Avoid toggles (`FANX`, old `E`): their state cannot
  be read back. `turn()` powers driver and fan (100 %) on, waits for `MOV0`, then powers both off, because they vibrate
  during shots. The service holds the serial port: stop it before probing the plate by hand.
- Second turntable (`Ft232hTurntable`, picked when `TURNTABLE_FTDI_URL` is set, in use since 2026-12-04, the Pi's
  `config.py` keeps `TURNTABLE_SERIAL_PORT` too but the FT232H wins): no firmware, the Pi
  bit-bangs the stepper driver (6400 steps per turn, ramp) and sets the EMC2301 fan over an FT232H USB bridge
  (`pyftdi`). From Jérôme Briot's repo `github.com/JeromeBriot/nenu360-turntable-ft232h-python` (its TMP117
  temperature sensor is left out). `99-ft232h.rules` (copied into `/etc/udev/rules.d` on the Pi) gives the non-root
  service access to it. It must be plugged in USB (serial `FT232H_MOTOR`), not on the old plate's serial port. A
  positive angle turns clockwise seen from above (checked on 2026-12-04). The EMC2301 fan starts at 100 % on power-up
  until the driver connects. The service holds the bridge: stop it before probing with pyftdi by hand.
- Both plates report `connected` in `/rig/state` (turntable panel: "Plateau non connecté"): the serial one from its last
  command, the FT232H one retries the USB bridge every 5 s while polled, so plugging it in is noticed.
- Services: `systemctl --user {status,restart} nenuscanner|mediamtx`, logs with `journalctl --user -u <unit>`.
  The backend also restarts MediaMTX via `POST /camera/restart-stream`.
- Clock: no RTC battery and the network blocks NTP (UDP 123). `htpdate` syncs over HTTP (servers in
  `/etc/default/htpdate`: archive.raspberrypi.com, deb.debian.org, www.ntp.org, no Google), started after
  network-online and dnsmasq (`/etc/systemd/system/htpdate.service.d/wait-network.conf`). A wrong clock breaks HTTPS,
  hence `git pull`.
- Power: `vcgencmd pmic_read_adc` gives per-rail I and V (sum I×V ≈ board power, USB devices excluded). Benchmark of
  MediaMTX variants: Trilium note "Mesure conso MediaMTX" (Nenufar > Choses à faire).

## Deploy

Commit and push from the local repo, then on the Pi:

```bash
ssh pi@nenuscanner.fr 'cd ~/nenuscanner && git pull --ff-only && cd frontend && . ~/.nvm/nvm.sh && npm run build'
```

- Frontend-only change: no restart needed (Flask serves `dist` from disk).
- Backend change: also `systemctl --user restart nenuscanner` (cuts the live stream for a few seconds; ask first if
  someone may be using the rig).
- `git pull` refuses if a pulled file is modified on the Pi: compare with `git hash-object`, then `git restore` it.

## Developing against the Pi

The real data only lives on the Pi, so the local frontend talks to the Pi's API through an SSH tunnel:

```bash
ssh -N -L 5000:localhost:80 -L 8889:localhost:8889 pi@nenuscanner.fr
cd frontend && npm run dev   # http://localhost:3000
```

In dev, `environment.ts` targets `127.0.0.1:5000` (API) and `127.0.0.1:8889` (MediaMTX); the API has CORS enabled.
**Everything hits real data**: downloads can be tens of GB, deletions are real. The tunnel and a local backend (dummy
hardware, local DB) both use port 5000: run one or the other.

Backend changes cannot be tested locally with real data: temporarily copy the changed files into the Pi's checkout
(`scp`), restart the service, test, then `git restore` them before the real `git pull`.

Vite HMR sometimes keeps a stale module after several edits to the same file: if behaviour does not match the code,
restart the dev server and reload the page.
