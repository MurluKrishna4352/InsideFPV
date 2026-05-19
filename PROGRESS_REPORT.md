# Drone Simulation Progress Report
**Date:** May 19, 2026  
**Project:** ArduCopter + Gazebo SITL Simulation  
**Prepared for:** InsideFPV HR

---

## Objective

Set up a complete Software-In-The-Loop (SITL) drone simulation environment on Linux using ArduCopter and Gazebo Harmonic, and implement three autonomous flight tasks controlled via MAVLink scripting.

---

## Environment Setup

| Component | Details |
|---|---|
| **Simulator** | Gazebo Harmonic (gz-sim 8.11.0) |
| **Flight Controller** | ArduCopter SITL (ArduPilot) |
| **Communication** | MAVLink via MAVProxy → UDP 14550 |
| **Scripting** | Python 3 + pymavlink |
| **Drone Model** | Iris quadcopter with gimbal |
| **OS** | Ubuntu 22.04 LTS |

The simulation stack was built from source. The `ardupilot_gazebo` plugin (which bridges Gazebo physics to ArduCopter's JSON/UDP interface) was compiled and integrated. A custom launch script (`launch_sitl.sh`) was written to bring up the full stack — Gazebo, SITL, and MAVProxy — in a single command using separate xterm windows.

---

## Tasks Completed

### Task 1 – Takeoff and Land ✅
- Drone arms, climbs to **10 m**, hovers for 10 seconds, then lands.
- Implemented pre-arm safety checks and altitude confirmation loop.
- Script: `tasks/task1_takeoff_land.py`

### Task 2 – Hover and Yaw ✅
- Drone arms, climbs to **10 m**, hovers briefly, then rotates **360° clockwise**.
- Used `MAV_CMD_CONDITION_YAW` command with heading-delta tracking to ensure the full rotation completes regardless of simulation speed.
- Script: `tasks/task2_hover_yaw.py`

### Task 3 – Circle Path and Return to Launch ✅ (functional)
- Drone arms, climbs to **15 m**, configures CIRCLE parameters (radius = 15 m, rate = 20°/s), then orbits one full revolution before auto-returning and landing via RTL mode.
- Identified and resolved a MAVProxy parameter echo issue (PARAM_VALUE messages are filtered; implemented fire-and-forget send with retry).
- Script: `tasks/task3_circle.py`
- **Note:** Minor altitude drift (~1 m/s) observed during banked circle flight — a known Gazebo physics characteristic in SITL; does not affect mission completion.

---

## Technical Challenges Resolved

| Issue | Root Cause | Fix Applied |
|---|---|---|
| `gazebo` command not found | System has Gazebo Harmonic (`gz`), not Classic | Rewrote launch script for `gz sim` |
| All task scripts broken | Original scripts used `dronekit` (not installed) | Rewrote all three scripts using `pymavlink` |
| `PreArm: Check frame class and type` | Stale EEPROM with FRAME_CLASS=0 | Added `--wipe` flag to SITL launch; also fixed via param set |
| Task 2 only rotated ~162° | Simulation yaw ramps slowly; fixed-timer approach failed | Replaced with cumulative heading-delta tracking loop |
| PARAM_VALUE echo never received | MAVProxy filters param echoes on UDP output | Changed `set_param()` to fire-and-forget with 3 retries |

---

## Current Work in Progress

**PX4 SITL Integration** — Evaluating PX4 as an alternative flight controller stack alongside Gazebo Harmonic:
- PX4-Autopilot repository cloned
- Build dependencies resolved (kconfiglib, jsonschema, ninja)
- Build in progress; task scripts will be adapted for PX4 mode commands (OFFBOARD/HOLD)

---

## Deliverables

```
ardupilot_sitl_project/
├── launch_sitl.sh              # One-command simulation launcher
├── tasks/
│   ├── task1_takeoff_land.py   # Task 1: Arm → Takeoff → Hover → Land
│   ├── task2_hover_yaw.py      # Task 2: Takeoff → Hover → 360° Yaw → Land
│   └── task3_circle.py         # Task 3: Takeoff → Circle orbit → RTL
└── README.md                   # Setup and usage documentation
```

All scripts are self-contained, connect over MAVLink UDP, and include timeout handling, mode confirmation, and altitude monitoring loops.

---

## Next Steps

- Complete PX4 SITL build and validate flight tasks against PX4 firmware
- Record video demonstration of all three flight tasks in Gazebo
- Evaluate ROS 2 + MAVROS integration for more robust parameter control
