# Head controller behaviour, independent of the board. board.py supplies the
# real hardware; tests on a PC supply a fake one. Runs on MicroPython.
import math

import config as K
import hbproto as P

try:
    from time import ticks_diff  # MicroPython: wrap-safe tick arithmetic
except ImportError:
    def ticks_diff(a, b):
        return a - b


def gap_to_pos(gap_mm):
    # Rack and pinion: each finger moves r*theta, the gap grows by 2*r*theta.
    theta = (gap_mm - K.GAP_CLOSED_MM) / (2.0 * K.PINION_PITCH_RADIUS_MM)
    return int(K.POS_CLOSED + theta * K.COUNTS_PER_REV / (2 * math.pi))


def pos_to_gap(pos):
    theta = (pos - K.POS_CLOSED) * 2 * math.pi / K.COUNTS_PER_REV
    return max(0.0, K.GAP_CLOSED_MM + 2.0 * K.PINION_PITCH_RADIUS_MM * theta)


def force_to_torque_limit(force_n):
    # Two racks on one pinion: pinion torque = 2 * F * r.
    torque_nm = 2.0 * force_n * K.PINION_PITCH_RADIUS_MM / 1000.0
    return max(K.TORQUE_LIMIT_MIN, int(1000 * torque_nm / K.STALL_TORQUE_NM))


def volts_to_kpa(v_adc):
    v = v_adc / K.VAC_DIVIDER_GAIN
    frac = (v - K.VAC_V_AT_MIN) / (K.VAC_V_AT_0KPA - K.VAC_V_AT_MIN)
    return max(K.VAC_MIN_KPA, min(0.0, K.VAC_MIN_KPA * (1.0 - frac)))


class HeadController:
    def __init__(self, hw, now_ms):
        self.hw = hw
        self.last_rx = now_ms
        self.hb_lost = False
        self.estop = False
        self.pump_on_since = None
        self.magnet_on_since = None
        self.servo_fault = False
        self.safe_all()

    # -------------------------------------------------- actuators
    def safe_all(self):
        """Pinch-safe state: fingers go limp, suction vents, magnet off."""
        self.hw.pump(False)
        self.hw.valve(False)
        self.hw.magnet(False)
        self.pump_on_since = None
        self.magnet_on_since = None
        try:
            self.hw.servo.set_torque(False)
        except Exception:
            self.servo_fault = True

    def _suction(self, on, now):
        self.hw.pump(on)
        self.hw.valve(on)
        self.pump_on_since = now if on else None

    def _magnet(self, on, now):
        self.hw.magnet(on)
        self.magnet_on_since = now if on else None

    # -------------------------------------------------- periodic
    def tick(self, now):
        estop = not self.hw.estop_ok()
        if estop and not self.estop:
            self.safe_all()
        self.estop = estop
        # Heartbeat loss: freeze. Keep holding whatever is held (dropping a toy
        # mid-air is worse than holding still) but accept no motion until the
        # host speaks again. Fingers keep their last torque limit.
        self.hb_lost = ticks_diff(now, self.last_rx) > K.HEARTBEAT_TIMEOUT_MS
        if self.pump_on_since is not None and ticks_diff(now, self.pump_on_since) > K.PUMP_MAX_ON_MS:
            self._suction(False, now)
        if self.magnet_on_since is not None and ticks_diff(now, self.magnet_on_since) > K.MAGNET_MAX_ON_MS:
            self._magnet(False, now)
        self.hw.led(not estop and not self.hb_lost)

    # -------------------------------------------------- commands
    def flags(self):
        f = 0
        if self.estop:
            f |= P.F_ESTOP
        if self.hb_lost:
            f |= P.F_HEARTBEAT_LOST
        if self.pump_on_since is not None:
            f |= P.F_PUMP_ON
        if self.magnet_on_since is not None:
            f |= P.F_MAGNET_ON
        if self.servo_fault:
            f |= P.F_SERVO_FAULT
        return f

    def handle(self, seq, cmd, payload, now):
        self.last_rx = now
        self.hb_lost = False

        def ack():
            return P.encode(seq, P.ACK)

        def nack(code):
            return P.encode(seq, P.NACK, bytes([code]))

        if cmd == P.PING:
            return P.encode(seq, P.PONG, bytes(K.FW_VERSION))
        if cmd == P.GET_CAPS:
            return P.encode(seq, P.CAPS, P.pack_caps(P.M_GRIP | P.M_SUCTION | P.M_MAGNET, int(K.GAP_MAX_MM),
                                                     int(K.FW_FORCE_LIMIT_N), 600, 500))
        if cmd == P.READ_SENSORS:
            return P.encode(seq, P.SENSORS, self._read_sensors())
        if cmd == P.RELEASE_ALL:
            # Allowed even in e-stop: releasing is always safe.
            self._suction(False, now)
            self._magnet(False, now)
            if not self.estop:
                self.hw.servo.goto(gap_to_pos(K.GAP_MAX_MM))
            return ack()
        if cmd not in (P.GRIP, P.SUCTION, P.MAGNET):
            return nack(P.E_UNKNOWN_CMD)
        if self.estop:
            return nack(P.E_ESTOP)
        if cmd == P.GRIP:
            if len(payload) != 2:
                return nack(P.E_BAD_ARG)
            gap, force = payload[0], payload[1]
            if gap > K.GAP_MAX_MM:
                return nack(P.E_BAD_ARG)
            if force > K.FW_FORCE_LIMIT_N:
                return nack(P.E_LIMIT)
            try:
                self.hw.servo.set_torque_limit(force_to_torque_limit(force))
                self.hw.servo.set_torque(True)
                self.hw.servo.goto(gap_to_pos(gap))
                self.servo_fault = False
            except Exception:
                self.servo_fault = True
                return nack(P.E_LIMIT)
            return ack()
        if len(payload) != 1 or payload[0] > 1:
            return nack(P.E_BAD_ARG)
        if cmd == P.SUCTION:
            self._suction(payload[0] == 1, now)
        else:
            self._magnet(payload[0] == 1, now)
        return ack()

    def _read_sensors(self):
        pos = load = None
        try:
            pos = self.hw.servo.position()
            load = self.hw.servo.load_pct()
        except Exception:
            pass
        if pos is None or load is None:
            self.servo_fault = True
        gap = pos_to_gap(pos) if pos is not None else 0.0
        return P.pack_sensors(gap, abs(load or 0.0), volts_to_kpa(self.hw.vacuum_volts()),
                              self.hw.tof_mm(), self.hw.metal(), self.flags())
