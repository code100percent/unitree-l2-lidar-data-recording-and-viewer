#!/usr/bin/env bash
set -e

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /home/sehaj/dev/ros_learning/ws_mobile/install/setup.bash
if [[ ! -t 0 ]]; then
    echo "Run this launcher from an interactive terminal." >&2
    exit 1
fi
ros2 launch "$PWD/launch/launch.py" "$@" &
launch_pid=$!
trap 'kill -TERM "$launch_pid" 2>/dev/null || true; wait "$launch_pid" || true' EXIT
/usr/bin/python3 "$PWD/capture.py"
