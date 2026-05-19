#!/bin/bash
# Launch ArduCopter SITL + Gazebo Harmonic
# Uses: gz sim (Gazebo Harmonic) + sim_vehicle.py --model JSON

set -e

# ── Paths ─────────────────────────────────────────────────────────────────────
PLUGIN_DIR="$HOME/ardupilot_gazebo"
SIM_VEHICLE="$HOME/ardupilot/Tools/autotest/sim_vehicle.py"
WORLD="iris_runway.sdf"

# ── Environment ───────────────────────────────────────────────────────────────
export GZ_SIM_RESOURCE_PATH="$PLUGIN_DIR/models:$PLUGIN_DIR/worlds${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$PLUGIN_DIR/build${GZ_SIM_SYSTEM_PLUGIN_PATH:+:$GZ_SIM_SYSTEM_PLUGIN_PATH}"
export PATH="$HOME/ardupilot/Tools/autotest:$PATH"

# ── Sanity checks ─────────────────────────────────────────────────────────────
if ! command -v gz &>/dev/null; then
    echo "ERROR: 'gz' (Gazebo Harmonic) not found."
    echo "       Install: https://gazebosim.org/docs/harmonic/install"
    exit 1
fi

if [ ! -f "$SIM_VEHICLE" ]; then
    echo "ERROR: sim_vehicle.py not found at $SIM_VEHICLE"
    exit 1
fi

if [ ! -d "$PLUGIN_DIR/build" ] || [ ! -f "$PLUGIN_DIR/build/libArduPilotPlugin.so" ]; then
    echo "ERROR: ardupilot_gazebo plugin not built."
    echo "       Run: cd $PLUGIN_DIR && mkdir -p build && cd build && cmake .. && make"
    exit 1
fi

echo "============================================="
echo "  ArduCopter SITL + Gazebo Harmonic"
echo "============================================="
echo "  World  : $WORLD"
echo "  Plugin : $PLUGIN_DIR/build"
echo ""

# ── Launch in tmux ────────────────────────────────────────────────────────────
if command -v tmux &>/dev/null; then
    tmux kill-session -t sitl 2>/dev/null || true

    # Window 0 – Gazebo Harmonic
    tmux new-session -d -s sitl -n 'Gazebo' \
        "export GZ_SIM_RESOURCE_PATH='$PLUGIN_DIR/models:$PLUGIN_DIR/worlds'; \
         export GZ_SIM_SYSTEM_PLUGIN_PATH='$PLUGIN_DIR/build'; \
         echo '[Gazebo] Starting gz sim...'; \
         gz sim -v4 -r $WORLD; \
         exec bash"

    echo "Waiting 10 s for Gazebo to initialise..."
    sleep 10

    # Window 1 – ArduCopter SITL (MAVProxy outputs on UDP 14550/14551)
    tmux new-window -t sitl -n 'SITL' \
        "export PATH='$HOME/ardupilot/Tools/autotest:$PATH'; \
         echo '[SITL] Starting ArduCopter SITL (gazebo-iris, JSON model)...'; \
         $SIM_VEHICLE -v ArduCopter -f gazebo-iris --model JSON --wipe --console --map; \
         exec bash"

    echo ""
    echo "Simulation launched in tmux session 'sitl'."
    echo ""
    echo "  Attach    : tmux attach -t sitl"
    echo "  Gazebo    : Ctrl-B  0"
    echo "  SITL      : Ctrl-B  1"
    echo "  Detach    : Ctrl-B  D"
    echo ""
    echo "─────────────────────────────────────────"
    echo " Wait for SITL console message:"
    echo "   APM: EKF3 IMU0 is using GPS"
    echo " (~15–30 s after startup)"
    echo "─────────────────────────────────────────"
    echo ""
    echo "Then open a NEW terminal and run a task:"
    echo "  cd $(pwd)"
    echo "  python3 tasks/task1_takeoff_land.py"
    echo "  python3 tasks/task2_hover_yaw.py"
    echo "  python3 tasks/task3_circle.py"

# ── Fallback – manual instructions ───────────────────────────────────────────
else
    echo "tmux not found. Open three terminals manually:"
    echo ""
    echo "── Terminal 1 (Gazebo) ──────────────────────────────────────────────"
    echo "  export GZ_SIM_RESOURCE_PATH=$PLUGIN_DIR/models:$PLUGIN_DIR/worlds"
    echo "  export GZ_SIM_SYSTEM_PLUGIN_PATH=$PLUGIN_DIR/build"
    echo "  gz sim -v4 -r $WORLD"
    echo ""
    echo "── Terminal 2 (SITL – after Gazebo shows the drone) ─────────────────"
    echo "  export PATH=\$PATH:$HOME/ardupilot/Tools/autotest"
    echo "  $SIM_VEHICLE -v ArduCopter -f gazebo-iris --model JSON --wipe --console --map"
    echo ""
    echo "── Terminal 3 (task scripts – after EKF GPS lock) ───────────────────"
    echo "  cd $(pwd)"
    echo "  python3 tasks/task1_takeoff_land.py"
fi
