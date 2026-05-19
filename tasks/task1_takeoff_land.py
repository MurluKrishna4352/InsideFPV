#!/usr/bin/env python3
"""
Task 1 – Takeoff and Land
  1. Arm the drone in GUIDED mode
  2. Take off to TARGET_ALT metres
  3. Hover for HOVER_TIME seconds
  4. Switch to LAND mode and descend
"""

from pymavlink import mavutil
import time

# ── Configuration ─────────────────────────────────────────────────────────────
# sim_vehicle.py (--map --console) exposes MAVProxy on UDP 14550
CONNECTION  = 'udp:127.0.0.1:14550'
TARGET_ALT  = 10   # metres
HOVER_TIME  = 10   # seconds
ARM_TIMEOUT = 90   # seconds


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
    print("Arming motors (waiting for pre-arm checks to pass)...")
    deadline = time.time() + ARM_TIMEOUT
    while time.time() < deadline:
        master.arducopter_arm()
        hb = master.recv_match(type='HEARTBEAT', blocking=True, timeout=3)
        if hb and (hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED):
            print("Motors armed!")
            return
        time.sleep(2)
    raise RuntimeError("Arming timed out – check SITL console for pre-arm failures")


def takeoff(master: mavutil.mavfile, altitude: float) -> None:
    print(f"Taking off to {altitude} m ...")
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
        0,           # confirmation
        0, 0, 0, 0,  # params 1-4 unused
        0, 0,        # lat/lon unused in GUIDED takeoff
        altitude,    # param7: altitude (m)
    )
    deadline = time.time() + 60
    while time.time() < deadline:
        msg = master.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=2)
        if msg:
            alt = msg.relative_alt / 1000.0  # mm → m
            print(f"  Altitude: {alt:.1f} m")
            if alt >= altitude * 0.95:
                print("Target altitude reached.")
                return
    raise RuntimeError("Takeoff timed out")


def get_alt(master: mavutil.mavfile) -> float:
    msg = master.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=3)
    return msg.relative_alt / 1000.0 if msg else 0.0


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    master = connect(CONNECTION)
    print("\n=== Task 1: Takeoff and Land ===\n")

    # Step 1: set GUIDED mode, arm
    set_mode(master, 'GUIDED')
    arm_vehicle(master)

    # Step 2: climb to target altitude
    takeoff(master, TARGET_ALT)

    # Step 3: hover
    print(f"\nHovering for {HOVER_TIME} seconds...")
    for remaining in range(HOVER_TIME, 0, -1):
        alt = get_alt(master)
        print(f"  {remaining:2d}s remaining  |  Alt: {alt:.1f} m")
        time.sleep(1)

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

    print("\nTask 1 complete – drone landed successfully!")
    master.close()


if __name__ == '__main__':
    main()
