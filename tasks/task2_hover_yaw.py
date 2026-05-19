#!/usr/bin/env python3
"""
Task 2 – Hover and Yaw
  1. Arm and take off to TARGET_ALT
  2. Hover for PRE_YAW_HOVER seconds to stabilise
  3. Rotate 360° clockwise using MAV_CMD_CONDITION_YAW
  4. Land
"""

from pymavlink import mavutil
import time

# ── Configuration ─────────────────────────────────────────────────────────────
CONNECTION    = 'udp:127.0.0.1:14550'
TARGET_ALT    = 10   # metres
PRE_YAW_HOVER = 5    # seconds to hover before rotating
YAW_DEGREES   = 360  # degrees to rotate
YAW_RATE      = 30   # deg/s  →  360/30 = 12 s for full circle
ARM_TIMEOUT   = 90   # seconds


# ── Helpers (shared with other task scripts) ──────────────────────────────────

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


def get_heading(master: mavutil.mavfile) -> int:
    """Return heading in degrees 0-359 from VFR_HUD."""
    msg = master.recv_match(type='VFR_HUD', blocking=True, timeout=2)
    return int(msg.heading) if msg else -1


# ── Yaw command ───────────────────────────────────────────────────────────────

def send_yaw(master: mavutil.mavfile,
             degrees: float,
             rate_deg_s: float,
             clockwise: bool = True) -> None:
    """
    MAV_CMD_CONDITION_YAW:
      param1 – target angle (deg, relative mode)
      param2 – angular speed (deg/s)
      param3 – direction: 1 = CW, -1 = CCW
      param4 – 0 = absolute heading, 1 = relative offset
    """
    direction = 1 if clockwise else -1
    master.mav.command_long_send(
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_CMD_CONDITION_YAW,
        0,          # confirmation
        degrees,    # param1
        rate_deg_s, # param2
        direction,  # param3
        1,          # param4: relative
        0, 0, 0,    # params 5-7 unused
    )


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    master = connect(CONNECTION)
    print("\n=== Task 2: Hover and Yaw ===\n")

    # Step 1: arm + climb
    set_mode(master, 'GUIDED')
    arm_vehicle(master)
    takeoff(master, TARGET_ALT)

    # Step 2: hover briefly before rotating
    print(f"\nHovering {PRE_YAW_HOVER} s before yaw...")
    for i in range(PRE_YAW_HOVER, 0, -1):
        hdg = get_heading(master)
        print(f"  {i}s  |  Heading: {hdg}°")
        time.sleep(1)

    # Step 3: yaw 360° clockwise
    yaw_duration = int(YAW_DEGREES / YAW_RATE) + 4   # +4 s buffer
    initial_heading = get_heading(master)
    print(f"\nRotating {YAW_DEGREES}° CW at {YAW_RATE}°/s "
          f"(~{YAW_DEGREES / YAW_RATE:.0f} s)  |  Start heading: {initial_heading}°")

    send_yaw(master, YAW_DEGREES, YAW_RATE, clockwise=True)

    # Track cumulative heading change rather than a fixed timer
    total_rotated = 0.0
    prev_hdg      = initial_heading
    max_wait      = int(YAW_DEGREES / YAW_RATE) * 4   # generous 4× deadline
    elapsed       = 0

    while total_rotated < YAW_DEGREES * 0.95 and elapsed < max_wait:
        hdg = get_heading(master)
        alt = get_alt(master)

        # Compute clockwise delta (handles 359°→0° wrap)
        delta = (hdg - prev_hdg) % 360
        if delta > 180:   # CCW movement treated as 0 (noise)
            delta = 0
        total_rotated += delta
        prev_hdg = hdg

        print(f"  [{elapsed+1:2d}s]  Heading: {hdg:3d}°  "
              f"Rotated: {total_rotated:.0f}°/{YAW_DEGREES}°  Alt: {alt:.1f} m")
        time.sleep(1)
        elapsed += 1

    final_heading = get_heading(master)
    print(f"\nYaw complete.  Start: {initial_heading}°  →  End: {final_heading}°  "
          f"Total rotated: {total_rotated:.0f}°")

    # Step 4: land
    print("\nSwitching to LAND mode...")
    set_mode(master, 'LAND')
    print("Descending...")
    while True:
        alt = get_alt(master)
        print(f"  Alt: {alt:.1f} m")
        if alt < 0.2:
            break
        time.sleep(1)

    print("\nTask 2 complete – hover + 360° yaw + land done!")
    master.close()


if __name__ == '__main__':
    main()
