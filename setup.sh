#!/bin/bash
# ArduCopter SITL + Gazebo Classic – Full Setup Script
# Tested on Ubuntu 20.04 and 22.04

set -e

ARDUPILOT_DIR="$HOME/ardupilot"
GAZEBO_PLUGIN_DIR="$HOME/ardupilot_gazebo"

echo "============================================="
echo " ArduCopter SITL + Gazebo Setup"
echo "============================================="

UBUNTU_VERSION=$(lsb_release -rs 2>/dev/null || echo "unknown")
echo "Detected Ubuntu $UBUNTU_VERSION"
echo ""

# ── 1. System packages ────────────────────────────────────────────────────────
echo "--- Installing system dependencies ---"
sudo apt-get update -qq
sudo apt-get install -y \
    git curl wget python3 python3-pip cmake pkg-config \
    build-essential tmux xterm lsb-release gnupg2 \
    libxml2-dev libxslt-dev python3-dev

# ── 2. Gazebo Classic 11 ──────────────────────────────────────────────────────
echo ""
echo "--- Installing Gazebo Classic 11 ---"
if ! command -v gazebo &>/dev/null; then
    if [ "$UBUNTU_VERSION" = "20.04" ]; then
        sudo apt-get install -y gazebo11 libgazebo11-dev
    elif [ "$UBUNTU_VERSION" = "22.04" ]; then
        # Gazebo Classic on 22.04 via OSRF repo
        sudo sh -c 'echo "deb http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
            > /etc/apt/sources.list.d/gazebo-stable.list'
        wget -q https://packages.osrfoundation.org/gazebo.key -O- | sudo apt-key add -
        sudo apt-get update -qq
        sudo apt-get install -y gazebo libgazebo-dev
    else
        echo "WARNING: Untested Ubuntu version. Attempting default Gazebo install."
        sudo apt-get install -y gazebo libgazebo-dev
    fi
else
    echo "Gazebo already installed: $(gazebo --version 2>&1 | head -1)"
fi

# ── 3. ArduPilot ──────────────────────────────────────────────────────────────
echo ""
echo "--- Cloning ArduPilot ---"
if [ ! -d "$ARDUPILOT_DIR" ]; then
    git clone --depth 1 https://github.com/ArduPilot/ardupilot.git "$ARDUPILOT_DIR"
    cd "$ARDUPILOT_DIR"
    git submodule update --init --recursive
else
    echo "ArduPilot already present at $ARDUPILOT_DIR"
    cd "$ARDUPILOT_DIR"
fi

echo ""
echo "--- Installing ArduPilot prerequisites (this may take a few minutes) ---"
Tools/environment_install/install-prereqs-ubuntu.sh -y
source ~/.profile 2>/dev/null || true

echo ""
echo "--- Building ArduCopter SITL ---"
./waf configure --board sitl
./waf copter -j"$(nproc)"

# ── 4. ardupilot_gazebo plugin ────────────────────────────────────────────────
echo ""
echo "--- Cloning ardupilot_gazebo plugin ---"
if [ ! -d "$GAZEBO_PLUGIN_DIR" ]; then
    git clone --depth 1 https://github.com/khancyr/ardupilot_gazebo.git "$GAZEBO_PLUGIN_DIR"
fi

echo "--- Building ardupilot_gazebo plugin ---"
cd "$GAZEBO_PLUGIN_DIR"
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j"$(nproc)"
sudo make install

# ── 5. Environment variables ──────────────────────────────────────────────────
echo ""
echo "--- Adding environment variables to ~/.bashrc ---"
if ! grep -q "ardupilot_gazebo" "$HOME/.bashrc" 2>/dev/null; then
    cat >> "$HOME/.bashrc" <<'ENVEOF'

# ── ArduPilot + Gazebo SITL ──────────────────────────────────────────────────
source /usr/share/gazebo/setup.sh 2>/dev/null || true
export GAZEBO_MODEL_PATH="$HOME/ardupilot_gazebo/models:${GAZEBO_MODEL_PATH}"
export GAZEBO_RESOURCE_PATH="$HOME/ardupilot_gazebo/worlds:${GAZEBO_RESOURCE_PATH}"
export PATH="$PATH:$HOME/ardupilot/Tools/autotest"
ENVEOF
    echo "Environment variables added."
else
    echo "Environment variables already present."
fi

# ── 6. Python packages ────────────────────────────────────────────────────────
echo ""
echo "--- Installing Python packages ---"
pip3 install --user dronekit pymavlink

# ── Done ──────────────────────────────────────────────────────────────────────
echo ""
echo "============================================="
echo " Setup Complete!"
echo "============================================="
echo ""
echo "Next steps:"
echo "  1.  source ~/.bashrc          (reload environment)"
echo "  2.  chmod +x launch_sitl.sh"
echo "  3.  ./launch_sitl.sh          (start Gazebo + SITL)"
echo "  4.  python3 tasks/task1_takeoff_land.py"
