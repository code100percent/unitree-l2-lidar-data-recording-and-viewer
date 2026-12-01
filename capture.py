"""Record ten-second Unitree point-cloud captures from an interactive terminal."""
import csv
import shutil
import subprocess
import sys
import termios
import time
import tty
from datetime import datetime
from pathlib import Path

import rclpy
import rosbag2_py as bag
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import serialize_message
from sensor_msgs.msg import PointCloud2
from sensor_msgs_py.point_cloud2 import read_points

TOPIC = "/unilidar/cloud"
SOUND = Path("/usr/share/sounds/freedesktop/stereo/bell.oga")


def beep():
    if SOUND.exists() and shutil.which("paplay"):
        return subprocess.Popen(["paplay", str(SOUND)], stderr=subprocess.DEVNULL)
    print("\a", end="", flush=True)


def record(node):
    root = Path("captures")
    root.mkdir(exist_ok=True)
    numbers = [
        int(path.name.split("_")[1])
        for path in root.glob("recording_*")
        if path.is_dir() and path.name.split("_")[1].isdigit()
    ]
    number = max(numbers, default=0) + 1
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder = root / f"recording_{number:04d}_{timestamp}"
    folder.mkdir()
    writer = bag.SequentialWriter()
    writer.open(bag.StorageOptions(uri=str(folder / "bag"), storage_id="mcap"),
                bag.ConverterOptions("", ""))
    writer.create_topic(bag.TopicMetadata(id=0, name=TOPIC,
                        type="sensor_msgs/msg/PointCloud2", serialization_format="cdr"))
    clouds = []
    deadline = None

    def receive(msg):
        if deadline is None or time.monotonic() >= deadline:
            return
        writer.write(TOPIC, serialize_message(msg), node.get_clock().now().nanoseconds)
        clouds.append(msg)

    sub = node.create_subscription(PointCloud2, TOPIC, receive, qos_profile_sensor_data)
    sounds = []
    try:
        print("Waiting for the lidar point-cloud publisher...", flush=True)
        while sub.get_publisher_count() == 0:
            rclpy.spin_once(node, timeout_sec=0.1)
        print("Recording starts in ten seconds...", flush=True)
        wait_until = time.monotonic() + 10
        while (remaining := wait_until - time.monotonic()) > 0:
            rclpy.spin_once(node, timeout_sec=min(remaining, 0.1))
        print("Recording for ten seconds...", flush=True)
        start = time.monotonic()
        deadline = start + 10
        for second in range(10):
            sound = beep()
            if sound:
                sounds.append(sound)
            tick = start + second + 1
            while (remaining := tick - time.monotonic()) > 0:
                rclpy.spin_once(node, timeout_sec=remaining)
    finally:
        node.destroy_subscription(sub)
        writer.close()
    print("Recording stopped. Saving CSV...", flush=True)
    with (folder / "points.csv").open("w", newline="") as stream:
        output = csv.writer(stream)
        fields = ["x", "y", "z", "intensity"]
        output.writerow(["stamp_sec", "stamp_nanosec", "frame_id", *fields])
        for msg in clouds:
            stamp = msg.header.stamp
            prefix = (stamp.sec, stamp.nanosec, msg.header.frame_id)
            points = read_points(msg, field_names=fields)
            output.writerows(prefix + tuple(row) for row in points)
    sound_results = [sound.wait() for sound in sounds]
    if any(sound_results):
        print("Audio playback failed. Check the system sound output.")
    print(f"Saved {len(clouds)} clouds to {folder.resolve()}", flush=True)


def main():
    rclpy.init()
    node = rclpy.create_node("lidar_capture")
    try:
        print("Waiting for RViz...", flush=True)
        while "rviz2" not in node.get_node_names():
            time.sleep(0.1)
        while True:
            record(node)
            print("Press s for another capture, or Ctrl+C to quit.", flush=True)
            settings = termios.tcgetattr(sys.stdin)
            try:
                tty.setcbreak(sys.stdin.fileno())
                while True:
                    key = sys.stdin.read(1)
                    if not key:
                        return
                    if key.lower() == "s":
                        break
            finally:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
