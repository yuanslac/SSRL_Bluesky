import pathlib

from matplotlib import pyplot as plt
from bluesky import RunEngine
from bluesky.callbacks import CallbackBase
from bluesky.callbacks.tiled_writer import TiledWriter
from bluesky.callbacks.best_effort import BestEffortCallback
from bluesky.callbacks.broker import LiveImage
from tiled.client import from_uri
from apstools.callbacks import NXWriter

def setup_runengine_with_callback():
    RE = RunEngine()
    bec = BestEffortCallback()
    RE.subscribe(bec)
    return RE

def subscribe_tiled_to_runengine(RE,tiled_uri,tiled_api_key):
    try:
        #catalog_client = from_uri("http://localhost:8000", api_key="3175584d66321e4c3baf04d6b15a0cac5c6a6047")
        catalog_client = from_uri(
            tiled_uri, 
            api_key=tiled_api_key
        )
        print("Connected to Tiled native catalog at {}".format(tiled_uri))
        tw = TiledWriter(catalog_client)
        RE.subscribe(tw)
        return catalog_client
    except Exception as e:
        raise RuntimeError("No working data catalog could be established. Tiled server must be running.") from e

def subscribe_nxwriter_to_runengine(RE,h5_path):
    h5_file = pathlib.Path(h5_path)
    nxwriter = NXWriter()
    RE.subscribe(nxwriter.receiver)
    nxwriter.file_name = str(h5_file)
    nxwriter.warn_on_missing_content = False
    return nxwriter

class LiveStatsPlot(CallbackBase):
    def __init__(self, y_field, x_field='motor', label="Live Stats"):
        self.xs, self.ys = [], []
        self.x_field = x_field
        self.y_field = y_field
        self.fig, self.ax = plt.subplots()
        self.line, = self.ax.plot([], [], 'o-')
        self.ax.set_title(label)
        self.ax.set_xlabel(x_field)
        self.ax.set_ylabel(y_field)
        plt.ion()
        plt.show()

    def event(self, doc):
        if self.x_field in doc['data'] and self.y_field in doc['data']:
            self.xs.append(doc['data'][self.x_field])
            self.ys.append(doc['data'][self.y_field])
            self.line.set_data(self.xs, self.ys)
            self.ax.relim()
            self.ax.autoscale_view()
            plt.pause(0.01)

class LiveStatsPlot2(CallbackBase):
    def __init__(self, y_field, x_field='motor', label="Live Stats"):
        self.xs = []
        self.ys = []
        self.x_field = x_field
        self.y_field = y_field
        self.fig, self.ax = plt.subplots()
        self.line, = self.ax.plot([], [], 'o-')
        self.ax.set_title(label)
        self.ax.set_xlabel(x_field)
        self.ax.set_ylabel(y_field)
        plt.ion()
        plt.show()

    def event(self, doc):
        if self.x_field in doc['data'] and self.y_field in doc['data']:
            self.xs.append(doc['data'][self.x_field])
            self.ys.append(doc['data'][self.y_field])
            self.line.set_data(self.xs, self.ys)
            self.ax.relim()
            self.ax.autoscale_view()

            # Calculate stats
            x = np.array(self.xs)
            y = np.array(self.ys)
            if len(x) >= 5:
                com = np.sum(x * y) / np.sum(y)
                peak_idx = np.argmax(y)
                peak_x = x[peak_idx]
                peak_y = y[peak_idx]

                # FWHM estimation
                half_max = peak_y / 2
                indices = np.where(y >= half_max)[0]
                if len(indices) >= 2:
                    fwhm = x[indices[-1]] - x[indices[0]]
                else:
                    fwhm = np.nan

                self.ax.set_title(
                    f"{self.y_field}: Peak={peak_y:.1f} @ {peak_x:.2f}, "
                    f"COM={com:.2f}, FWHM={fwhm:.2f}"
                )
            plt.pause(0.01)


def setup_live_callbacks(det):
    return [
        LiveImage(det.image, cmap="viridis"),
        LiveStatsPlot2(y_field=det.stats1.mean.name, x_field='motor', label='ROI Mean w/ Stats'),
    ]



