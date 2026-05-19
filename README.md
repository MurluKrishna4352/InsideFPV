# ArduCopter SITL + Gazebo Harmonic Simulation

Software-In-The-Loop (SITL) simulation of an ArduCopter drone inside
**Gazebo Harmonic** (`gz sim`), controlled via Python + pymavlink.

---

## Simulation in Action

### GPS Lock + MAVProxy Console
![GPS Lock and pre-arm good](screenshots/mavproxy_gps_lock.png)

### Task 1 – Takeoff, Hover at 10 m, and Land
![Task 1 running with MAVProxy map](screenshots/task1_in_flight.png)

### Task 2 – Hover and Yaw 360° (during rotation)
![Task 2 yaw rotating](screenshots/task2_yaw_rotating.png)

### Task 2 – Yaw Complete and Landing
![Task 2 yaw complete and landing](screenshots/task2_yaw_complete.png)

### Task 3 – Circle Orbit at 15 m (CIRCLE mode active)
![Task 3 circle orbiting](screenshots/task3_circle_orbiting.png)

### Task 3 – Full Circle Complete + RTL and Landed
![Task 3 RTL complete](screenshots/task3_rtl_complete.png)

### Simulation Overview
![Simulation overview](screenshots/simulation_overview.png)

---

## Architecture

```
 ┌──────────────────┐  ArduPilotPlugin  ┌──────────────────────┐
 │  Gazebo Harmonic  │ ←─── JSON/UDP ──→ │  ArduCopter SITL      │
 │  (gz sim)         │                   │  (flight controller)  │
 │  iris_runway.sdf  │                   └──────────┬───────────┘
 └──────────────────┘                              │ MAVProxy
                                          ┌────────┴────────┐
                                          │  UDP :14550      │  ← QGC / scripts
                                          │  UDP :14551      │  ← secondary GCS
                                          └────────┬────────┘
                                                   │
                                       ┌───────────┴──────────┐
                                       │  Python task scripts  │
                                       │  (pymavlink)          │
                                       └──────────────────────┘
```

## Prerequisites

| Software | Notes |
|---|---|
| Ubuntu 22.04 (64-bit) | Recommended |
| Gazebo Harmonic | `gz sim` must be in PATH |
| ArduPilot (git) | `~/ardupilot` with SITL built |
| ardupilot_gazebo plugin | `~/ardupilot_gazebo` built |
| Python ≥ 3.8 + pymavlink | `pip3 install pymavlink` |

> **Note:** `dronekit` is **not** required. All scripts use `pymavlink` directly.

---

## 1 – Quick-Start (environment already set up)

```bash
# Make the launcher executable (one-time)
chmod +x launch_sitl.sh

# Start Gazebo + SITL in a tmux session
./launch_sitl.sh
```

Wait for the SITL console to print:
```
APM: EKF3 IMU0 is using GPS
```
(usually 15–30 s after startup), then run any task in a **new terminal**:

```bash
python3 tasks/task1_takeoff_land.py
python3 tasks/task2_hover_yaw.py
python3 tasks/task3_circle.py
```

---

## 2 – Manual Launch (without tmux)

**Terminal 1 – Gazebo Harmonic:**
```bash
export GZ_SIM_RESOURCE_PATH=~/ardupilot_gazebo/models:~/ardupilot_gazebo/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH=~/ardupilot_gazebo/build
gz sim -v4 -r iris_runway.sdf
```

**Terminal 2 – ArduCopter SITL** (after Gazebo shows the drone):
```bash
export PATH=$PATH:~/ardupilot/Tools/autotest
sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --console --map
```

**Terminal 3 – Task scripts** (after EKF GPS lock):
```bash
python3 tasks/task1_takeoff_land.py
```

tmux shortcuts (when using `launch_sitl.sh`):

| Key | Action |
|---|---|
| `tmux attach -t sitl` | attach to session |
| `Ctrl-B  0` | switch to Gazebo window |
| `Ctrl-B  1` | switch to SITL window |
| `Ctrl-B  D` | detach (sim keeps running) |

---

## 3 – Task Descriptions

### Task 1 – Takeoff and Land

```bash
python3 tasks/task1_takeoff_land.py
```

| Step | Action |
|---|---|
| 1 | Set GUIDED mode |
| 2 | Arm motors |
| 3 | Take off to **10 m** |
| 4 | Hover for **10 seconds** |
| 5 | LAND mode – descend and disarm |

### Task 2 – Hover and Yaw

```bash
python3 tasks/task2_hover_yaw.py
```

| Step | Action |
|---|---|
| 1 | Arm + take off to **10 m** |
| 2 | Hover **5 s** to stabilise |
| 3 | `MAV_CMD_CONDITION_YAW` – rotate **360° CW** at 30°/s (~12 s) |
| 4 | LAND |

### Task 3 – Circle Path and Return to Launch

```bash
python3 tasks/task3_circle.py
```

| Step | Action |
|---|---|
| 1 | Arm + take off to **15 m** |
| 2 | Set `CIRCLE_RADIUS = 1500 cm` (15 m), `CIRCLE_RATE = 20°/s` |
| 3 | CIRCLE mode – orbit one full revolution (~18 s) |
| 4 | RTL mode – auto-return to home and land |

---

## 4 – Configuration Reference

### Connection string

```python
CONNECTION = 'udp:127.0.0.1:14550'   # MAVProxy default output
```

All three scripts connect to UDP port 14550, which MAVProxy exposes
when `sim_vehicle.py` is run with `--map --console`.

### Tunable parameters (top of each script)

| Script | Variable | Default | Unit |
|---|---|---|---|
| task1 | `TARGET_ALT` | 10 | m |
| task1 | `HOVER_TIME` | 10 | s |
| task2 | `TARGET_ALT` | 10 | m |
| task2 | `YAW_DEGREES` | 360 | deg |
| task2 | `YAW_RATE` | 30 | deg/s |
| task3 | `TARGET_ALT` | 15 | m |
| task3 | `CIRCLE_RADIUS_M` | 15 | m |
| task3 | `CIRCLE_RATE` | 20 | deg/s |

---

## 5 – Troubleshooting

**`gz: command not found`**
Install Gazebo Harmonic: https://gazebosim.org/docs/harmonic/install

**Drone does not appear in Gazebo**
```bash
# Confirm plugin paths are set
echo $GZ_SIM_RESOURCE_PATH
echo $GZ_SIM_SYSTEM_PLUGIN_PATH
# Should include ~/ardupilot_gazebo/models and ~/ardupilot_gazebo/build
```

**`sim_vehicle.py: command not found`**
```bash
export PATH=$PATH:~/ardupilot/Tools/autotest
```

**Script hangs at "Connecting..."**
- Confirm SITL is running: `ps aux | grep arducopter`
- Confirm MAVProxy is active (SITL console should show it starting)
- Wait until you see `EKF3 IMU0 is using GPS` in the SITL console

**Drone won't arm / arming times out**
- Watch for `PreArm:` messages in the SITL console
- In the MAVProxy console: `arm throttle force` (overrides pre-arm, SITL only)

**`No module named pymavlink`**
```bash
pip3 install --user pymavlink
```

**Gazebo renders blank / crashes**
```bash
export LIBGL_ALWAYS_SOFTWARE=1   # software rendering fallback
gz sim -v4 -r iris_runway.sdf
```

---

## File Structure

```
ardupilot_sitl_project/
├── launch_sitl.sh             # start Gazebo Harmonic + SITL (tmux)
├── tasks/
│   ├── task1_takeoff_land.py  # Task 1 – arm, takeoff, hover, land
│   ├── task2_hover_yaw.py     # Task 2 – takeoff, hover, 360° yaw, land
│   └── task3_circle.py        # Task 3 – takeoff, circle, RTL
└── README.md
```
