#!/usr/bin/env python3
"""
Task 3 – Circle Path and Return to Launch
  1. Arm and take off to TARGET_ALT
  2. Configure CIRCLE_RADIUS and CIRCLE_RATE ArduCopter parameters
  3. Engage CIRCLE mode – drone orbits one full revolution
  4. Switch to RTL – drone auto-returns to home and lands

ArduCopter CIRCLE mode details:
  - The orbit centre is set as the point directly ahead of the drone
    at the moment CIRCLE mode is engaged, at the configured radius.
  - CIRCLE_RADIUS parameter is in centimetres.
  - CIRCLE_RATE is degrees per second (positive = CW from above).
"""

from pymavlink import mavutil
import time

# ── Configuration ─────────────────────────────────────────────────────────────
CONNECTION      = 'udp:127.0.0.1:14550'
TARGET_ALT      = 15    # metres
CIRCLE_RADIUS_M = 15    # metres (converted to cm for the parameter)
CIRCLE_RATE     = 20    # deg/s  →  one revolution ≈ 18 s
ARM_TIMEOUT     = 90    # seconds


# ── Helpers ───────────────────────────────────────────────────────────────────

def connect(conn_str: str) -> mavutil.mavfile:
    print(f"Connecting to {conn_str} ...")
    master = mavutil.mavlink_connection(conn_str)
    master.wait_heartbeat()
    print(f"Heartbeat OK  sys={master.target_system}  comp={master.target_component}")
    return master


def set_mode(master: mavutil.mavfile, mode_name: str) -> None:
    mode_id = master.mode_mapping()[mode_name]
    master.mav.set_mode_send(
        master.target_system,
        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
        mode_id,
    )
    deadline = time.time() + 30
    while time.time() < deadline:
        hb = master.recv_match(type='HEARTBEAT', blocking=True, timeout=2)
        if hb and hb.custom_mode == mode_id:
            print(f"Mode: {mode_name}")
            return
    raise RuntimeError(f"Timed out setting mode {mode_name}")


def arm_vehicle(master: mavutil.mavfile) -> None:
    print("Arming motors (waiting for pre-arm checks)...")
    deadline = time.time() + ARM_TIMEOUT
    while time.time() < deadline:
        master.arducopter_arm()
        hb = master.recv_match(type='HEARTBEAT', blocking=True, timeout=3)
        if hb and (hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED):
            print("Motors armed!")
            return
        time.sleep(2)
    raise RuntimeError("Arming timed out")


def takeoff(master: mavutil.mavfile, altitude: float) -> None:
    print(f"Taking off to {altitude} m ...")
    master.mav.command_long_send(
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
        0, 0, 0, 0, 0, 0, 0, altitude,
    )
    deadline = time.time() + 60
    while time.time() < deadline:
        msg = master.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=2)
        if msg:
            alt = msg.relative_alt / 1000.0
            print(f"  Altitude: {alt:.1f} m")
            if alt >= altitude * 0.95:
                print("Target altitude reached.")
                return
    raise RuntimeError("Takeoff timed out")


def get_alt(master: mavutil.mavfile) -> float:
    msg = master.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=3)
    return msg.relative_alt / 1000.0 if msg else 0.0


def set_param(master: mavutil.mavfile, name: str, value: float, retries: int = 3) -> None:
    # Send PARAM_SET multiple times (fire-and-forget); MAVProxy may not forward
    # PARAM_VALUE echoes on its UDP output, but the command still reaches SITL.
    for attempt in range(retries):
        master.mav.param_set_send(
            master.target_system,
            master.target_component,
            name.encode('ascii'),
            float(value),
            mavutil.mavlink.MAV_PARAM_TYPE_REAL32,
        )
        # Drain incoming messages for a short window, catch echo if it arrives
        deadline = time.time() + 2
        while time.time() < deadline:
            msg = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=0.5)
            if msg:
                pid = msg.param_id.rstrip('\x00').rstrip()
                if pid == name:
                    print(f"  {name} = {msg.param_value}")
                    return
        time.sleep(0.3)
    # Even if echo not received the parameter was sent; log and continue
    print(f"  {name} = {value} (sent {retries}x; echo not returned by MAVProxy)")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    master = connect(CONNECTION)
    print("\n=== Task 3: Circle Path ===\n")

    # Step 1: arm + climb
    set_mode(master, 'GUIDED')
    arm_vehicle(master)
    takeoff(master, TARGET_ALT)
    time.sleep(2)   # brief stabilisation pause

    # Step 2: configure circle parameters
    circle_radius_cm = CIRCLE_RADIUS_M * 100
    circle_time      = 360.0 / CIRCLE_RATE          # seconds per full revolution
    total_wait       = int(circle_time) + 6          # +6 s ramp-up buffer

    print(f"\nConfiguring circle parameters:")
    set_param(master, 'CIRCLE_RADIUS', circle_radius_cm)
    set_param(master, 'CIRCLE_RATE',   CIRCLE_RATE)
    time.sleep(1)

    # Step 3: engage CIRCLE mode – drone orbits centre point
    print(f"\nEngaging CIRCLE mode  (r={CIRCLE_RADIUS_M} m, "
          f"rate={CIRCLE_RATE}°/s, ~{circle_time:.0f} s / revolution)")
    set_mode(master, 'CIRCLE')

    print("Orbiting...")
    for remaining in range(total_wait, 0, -1):
        msg = master.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=2)
        alt = msg.relative_alt / 1000.0 if msg else 0.0
        vfr = master.recv_match(type='VFR_HUD', blocking=False)
        hdg = int(vfr.heading) if vfr else -1
        print(f"  [{remaining:2d}s left]  Heading: {hdg:3d}°  Alt: {alt:.1f} m")
        time.sleep(1)

    print("\nFull circle complete!")

    # Step 4: return to launch and auto-land
    print("Returning to launch (RTL)...")
    set_mode(master, 'RTL')

    print("Descending to home...")
    while True:
        alt = get_alt(master)
        print(f"  Alt: {alt:.1f} m")
        if alt < 0.5:
            break
        time.sleep(2)

    print("\nTask 3 complete – circle flown, drone returned and landed!")
    master.close()


if __name__ == '__main__':
    main()
