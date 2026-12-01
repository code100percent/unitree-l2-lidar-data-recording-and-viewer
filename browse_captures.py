"""Browse recording CSVs using Open3D. Run with .venv-viewer/bin/python."""
import argparse
import csv
from pathlib import Path

import numpy as np
import open3d as o3d
from open3d.visualization import gui, rendering


def load_cloud(path, max_points=0):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"x", "y", "z"} <= set(reader.fieldnames or []):
            raise ValueError("CSV needs x, y and z columns.")
        values = np.asarray([
            [float(row["x"]), float(row["y"]), float(row["z"]),
             float(row.get("intensity") or 0)]
            for row in reader
        ], dtype=float).reshape(-1, 4)
    values = values[np.isfinite(values).all(axis=1)]
    total = len(values)
    if total == 0:
        raise ValueError("No finite points in this CSV.")
    if max_points and total > max_points:
        values = values[np.linspace(0, total - 1, max_points, dtype=int)]
    intensity = values[:, 3]
    span = np.ptp(intensity)
    normalized = (intensity - intensity.min()) / span if span else np.zeros(len(values))
    # Blue through cyan and yellow to red.
    colors = np.clip(
        1.5 - np.abs(4 * normalized[:, None] - np.array([3, 2, 1])), 0, 1
    )
    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(values[:, :3])
    cloud.colors = o3d.utility.Vector3dVector(colors)
    return cloud, total


class Viewer:
    def __init__(self, paths, max_points):
        self.paths = paths
        self.max_points = max_points
        self.index = 0
        app = gui.Application.instance
        self.window = app.create_window("LiDAR capture browser — Open3D", 1280, 800)
        self.view = gui.SceneWidget()
        self.view.scene = rendering.Open3DScene(self.window.renderer)
        self.view.scene.set_background([0.12, 0.12, 0.12, 1])
        self.view.scene.show_axes(True)
        self.window.add_child(self.view)
        self.bar = gui.Horiz(10, gui.Margins(10, 5, 10, 5))
        self.previous = gui.Button("Previous")
        self.next = gui.Button("Next")
        self.fit = gui.Button("Fit view")
        self.label = gui.Label("")
        for widget in (self.previous, self.next, self.fit, self.label):
            self.bar.add_child(widget)
        self.window.add_child(self.bar)
        self.previous.set_on_clicked(lambda: self.move(-1))
        self.next.set_on_clicked(lambda: self.move(1))
        self.fit.set_on_clicked(self.fit_view)
        self.window.set_on_layout(self.layout)
        self.view.set_on_key(self.key)
        self.material = rendering.MaterialRecord()
        self.material.shader = "defaultUnlit"
        self.material.point_size = 2.0
        self.cloud = None
        self.show()

    def layout(self, context):
        rect = self.window.content_rect
        height = 45
        self.bar.frame = gui.Rect(rect.x, rect.y, rect.width, height)
        self.view.frame = gui.Rect(rect.x, rect.y + height, rect.width, rect.height - height)

    def key(self, event):
        if event.type == gui.KeyEvent.Type.DOWN:
            if event.key in (gui.KeyName.RIGHT, gui.KeyName.N):
                self.move(1)
                return gui.Widget.EventCallbackResult.HANDLED
            if event.key in (gui.KeyName.LEFT, gui.KeyName.P):
                self.move(-1)
                return gui.Widget.EventCallbackResult.HANDLED
        return gui.Widget.EventCallbackResult.IGNORED

    def move(self, step):
        index = min(max(self.index + step, 0), len(self.paths) - 1)
        if index != self.index:
            self.index = index
            self.show()

    def fit_view(self):
        if self.cloud is not None:
            bounds = self.cloud.get_axis_aligned_bounding_box()
            self.view.setup_camera(60, bounds, bounds.get_center())

    def show(self):
        path = self.paths[self.index]
        self.view.scene.clear_geometry()
        self.cloud = None
        try:
            self.cloud, total = load_cloud(path, self.max_points)
            self.view.scene.add_geometry("capture", self.cloud, self.material)
            self.fit_view()
            message = f"{total:,} points · showing {len(self.cloud.points):,}"
        except (OSError, ValueError, TypeError) as error:
            message = str(error)
        self.label.text = (
            f"{self.index + 1}/{len(self.paths)} · {path.parent.name} · {message}"
        )
        self.label.tooltip = str(path)
        self.previous.enabled = self.index > 0
        self.next.enabled = self.index < len(self.paths) - 1
        self.window.set_needs_layout()
        self.view.force_redraw()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path,
                        default=Path(__file__).resolve().parent / "captures")
    parser.add_argument("--max-points", type=int, default=0,
                        help="Maximum displayed points, or 0 for all (default).")
    args = parser.parse_args()
    if args.max_points < 0:
        parser.error("--max-points must be zero or positive.")
    folder = args.folder.expanduser()
    paths = sorted(folder.rglob("points.csv"))
    if not paths:
        paths = sorted(folder.rglob("*.csv"))
    if not paths:
        parser.error(f"No CSV files found under {folder}")
    gui.Application.instance.initialize()
    viewer = Viewer(paths, args.max_points)
    gui.Application.instance.run()


if __name__ == "__main__":
    main()
