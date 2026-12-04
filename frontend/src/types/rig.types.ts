export interface RigState {
  /** Brightness in [0, 1] of LEDs 1..N. */
  leds: Array<number>;
  turntable: {
    /** Counted from the turns made since the server started (no encoder), in [0, 360). */
    angle: number;
    moving: boolean;
    /** False when the plate does not answer (unplugged, powered off). */
    connected: boolean;
  };
  /** The rig must not be touched while an acquisition runs. */
  runningAcquisitionId: number | null;
}
