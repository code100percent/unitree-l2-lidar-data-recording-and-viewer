"""Browse capture CSVs in an interactive 3D window."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.widgets import Button


def load_points(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if not {"x", "y", "z"} <= set(fields):
            raise ValueError("CSV needs x, y and z columns.")
        rows = [
            (float(row["x"]), float(row["y"]), float(row["z"]),
             float(row.get("intensity") or 0))
            for row in reader
        ]
    points = np.asarray(rows, dtype=float).reshape(-1, 4)
    return points[np.isfinite(points).all(axis=1)]


class Viewer:
    def __init__(self, paths, max_points):
        self.paths = paths
        self.index = 0
        self.max_points = max_points
        self.figure = plt.figure(figsize=(12, 8))
        self.figure.canvas.manager.set_window_title("LiDAR capture browser")
        self.axes = self.figure.add_subplot(111, projection="3d")
        self.figure.subplots_adjust(bottom=0.18, top=0.88)
        self.status = self.figure.text(0.5, 0.11, "", ha="center")
        self.previous = Button(self.figure.add_axes((0.3, 0.03, 0.18, 0.05)), "Previous")
        self.next = Button(self.figure.add_axes((0.52, 0.03, 0.18, 0.05)), "Next")
        self.previous.on_clicked(lambda event: self.move(-1))
        self.next.on_clicked(lambda event: self.move(1))
        self.figure.canvas.mpl_connect("key_press_event", self.key)
        self.show()

    def key(self, event):
        if event.key in ("right", "n"):
            self.move(1)
        elif event.key in ("left", "p"):
            self.move(-1)

    def move(self, step):
        self.index = min(max(self.index + step, 0), len(self.paths) - 1)
        self.show()

    def show(self):
        path = self.paths[self.index]
        self.axes.clear()
        self.figure.suptitle(
            f"{self.index + 1} / {len(self.paths)} — {path.parent.name}\n{path.name}"
        )
        try:
            points = load_points(path)
            total = len(points)
            if not total:
                raise ValueError("No finite points in this CSV.")
            if self.max_points and total > self.max_points:
                indices = np.linspace(0, total - 1, self.max_points, dtype=int)
                points = points[indices]
            self.axes.scatter(
                *points[:, :3].T, c=points[:, 3], cmap="turbo",
                s=1, linewidths=0, depthshade=False,
            )
            low = points[:, :3].min(axis=0)
            high = points[:, :3].max(axis=0)
            center = (low + high) / 2
            radius = max(float((high - low).max()) / 2, 0.01)
            self.axes.set_xlim(center[0] - radius, center[0] + radius)
            self.axes.set_ylim(center[1] - radius, center[1] + radius)
            self.axes.set_zlim(center[2] - radius, center[2] + radius)
            self.axes.set_box_aspect((1, 1, 1))
            self.status.set_text(
                f"{total:,} points · displaying {len(points):,} · intensity colors"
            )
        except (OSError, ValueError, TypeError) as error:
            self.status.set_text(str(error))
        self.axes.set_xlabel("X (m)")
        self.axes.set_ylabel("Y (m)")
        self.axes.set_zlabel("Z (m)")
        self.figure.canvas.draw_idle()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path,
                        default=Path(__file__).resolve().parent / "captures")
    parser.add_argument("--max-points", type=int, default=40000,
                        help="Maximum displayed points per file, or 0 for all.")
    args = parser.parse_args()
    if args.max_points < 0:
        parser.error("--max-points must be zero or positive.")
    paths = sorted(args.folder.expanduser().rglob("points.csv"))
    if not paths:
        paths = sorted(args.folder.expanduser().rglob("*.csv"))
    if not paths:
        parser.error(f"No CSV files found under {args.folder}")
    viewer = Viewer(paths, args.max_points)
    plt.show()


if __name__ == "__main__":
    main()
