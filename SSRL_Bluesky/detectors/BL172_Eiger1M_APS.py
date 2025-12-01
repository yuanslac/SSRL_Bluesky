# this version call the custom PvaPlugin

from ophyd import ADComponent, Staged, Device, Component as Cpt, Signal
from ophyd.status import DeviceStatus, wait as status_wait, SubscriptionStatus
from ophyd.areadetector import DetectorBase
from ophyd import Component
from ophyd import EpicsSignal

from apstools.utils import run_in_thread
from pathlib import Path
from time import time as ttime, sleep
import numpy as np
import matplotlib.pyplot as plt
from p4p.client.thread import Context
import traceback

from BL172_ad_mixins_APS import (
    EigerDetectorCam,
    TriggerBase,
    CodecPlugin,
    ImagePlugin,
    ROIPlugin,
    StatsPlugin,
    PolarHDF5Plugin,
    ProcessPlugin,
    TransformPlugin,
#    PvaPlugin,           #  not import PVA plugin from APS_ad_mixins
    ADTriggerStatus,
)

import traceback

_ctx = Context("pva")  # single shared context for all instances

class PvaPlugin(Device):
    """
    Bluesky-compatible device for fetching Eiger PVA NTNDArray images.
    """

    mean_intensity = Cpt(Signal, value=0.0, kind="hinted")

    def __init__(self, pvname, **kwargs):
        """
        Parameters
        ----------
        pvname : str
            Full PV name of the PVA image channel (usually ends with ":Image")
        """
        super().__init__(**kwargs)
        self.pvname = pvname
        self._image = None

    def get_image(self):
        """
        Fetch the latest PVA NTNDArray image and convert to NumPy array.
        """
        try:
            resp = _ctx.get(self.pvname)

            # Extract the pixel array from NTNDArray
            if hasattr(resp, "data"):
                img = np.array(resp.data, copy=False)
            elif isinstance(resp, dict) and "data" in resp:
                img = np.array(resp["data"].value, copy=False)
            else:
                raise RuntimeError(f"Cannot extract image from PVA object: {type(resp)}")

            return img
        except Exception as exc:
            print(f"[PvaPlugin] Error fetching image from {self.pvname}: {exc}")
            return None

    def get_image_wait(self, timeout=5.0, poll=0.1):
        """
        Wait until an image is available, or timeout.
        """
        t0 = ttime()
        while ttime() - t0 < timeout:
            img = self.get_image()
            if img is not None and img.size > 0:
                return img
            sleep(poll)
        return None

    def trigger(self):
        """
        Pseudo-read: fetch the latest PVA image, update mean_intensity.
        """
        status = DeviceStatus(self)
        try:
            img = self.get_image_wait(timeout=5.0, poll=0.1)
            if img is None:
                raise RuntimeError(f"No data received from {self.pvname}")
            if not hasattr(img, "shape"):
                raise RuntimeError(f"Invalid image object type: {type(img)}")

            self._image = img
            mean_val = float(np.mean(img))
            self.mean_intensity.put(mean_val)

            print(f"[PvaPlugin] Captured image from {self.pvname}, mean={mean_val:.2f}")
            status.set_finished()
        except Exception as exc:
            print(f"[PvaPlugin] ERROR while reading {self.pvname}: {exc}")
            traceback.print_exc()
            status.set_exception(exc)

        return status
    
    def read(self):
        """
        Return a dict for bluesky, exposing both mean intensity and image array.
        """
        doc = {
            f"{self.name}_mean_intensity": {
                "value": self.mean_intensity.get(),
                "timestamp": time.time(),
            }
        }

        if self._image is not None:
            doc[f"{self.name}_image"] = {
                "value": self._image,
                "timestamp": time.time(),
            }

        return doc

    def describe(self):
        desc = {
            f"{self.name}_mean_intensity": {
                "dtype": "number",
                "shape": [],
                "source": f"pva://{self.pvname}",
            }
        }

        desc[f"{self.name}_image"] = {
            "dtype": "array",
            "shape": [1065, 1030],
            "source": f"pva://{self.pvname}",
            "units": "counts",
        }

        return desc

    def read_image(self):
        """Return the last fetched NumPy image."""
        return self._image

    def plot_image(self, cmap="viridis", log_scale=False):
        """
        Plot the last fetched image.
        """
        import matplotlib.pyplot as plt

        img = self.read_image()
        if img is None:
            print("[PvaPlugin] No image to plot.")
            return

        plt.figure(figsize=(6, 6))
        img_plot = np.log1p(img) if log_scale else img
        plt.imshow(img_plot, cmap=cmap)
        plt.colorbar(label="Counts" + (" (log)" if log_scale else ""))
        plt.title(f"{self.name} PVA Image")
        plt.xlabel("Pixel X")
        plt.ylabel("Pixel Y")
        plt.show()

class TriggerTimeBL172(TriggerBase):
    """
    This trigger mixin class takes one acquisition per trigger.
    """

    _status_type = ADTriggerStatus

    def __init__(
        self, *args, image_name=None, min_period=0.0, delay=0.3, **kwargs
    ):
        super().__init__(*args, **kwargs)
        if image_name is None:
            image_name = "_".join([self.name, "image"])
        self._image_name = image_name
        self._acquisition_signal_pv = "cam.special_trigger_button"
        self._min_period = min_period
        self._delay = delay
        self._flysetup = False

    @property
    def acquisition_signal(self):
        return getattr(self, self._acquisition_signal_pv)

    @property
    def delay(self):
        return self._delay
    
    @delay.setter
    def delay(self, value):
        try:
            self._delay = float(value)
        except ValueError:
            raise ValueError("delay must be a number.")

    @property
    def min_period(self):
        return self._min_period

    @min_period.setter
    def min_period(self, value):
        try:
            self._min_period = float(value)
        except ValueError:
            raise ValueError("min_period must be a number.")
        
    def setup_manual_trigger(self):
     
        # Stage signals for manual trigger

        self.cam.stage_sigs["trigger_mode"] = "Continuous"
        self.cam.stage_sigs["manual_trigger"] = "Enable"
        self.cam.stage_sigs["num_images"] = 1         # images per trigger
        self.cam.stage_sigs["num_exposures"] = 1      # exposures per image
        self.cam.stage_sigs["num_triggers"] = int(1e2)  # total triggers in burst

    def setup_external_trigger(self, trigger_type="gate"):
        if trigger_type not in "gate rising_edge".split():
            raise ValueError(
                "trigger_type must be either 'gate' or 'rising_edge', but"
                f"{trigger_type} was entered."
            )

        if trigger_type == "rising_edge":
            self.cam.stage_sigs["trigger_mode"] = "External Enable"
            self.cam.stage_sigs["manual_trigger"] = "Disable"
            self.cam.stage_sigs["num_images"] = 1
            self.cam.stage_sigs["num_exposures"] = 1
            self.cam.stage_sigs["num_triggers"] = self.max_num_images

        elif trigger_type == "gate":
            self.cam.stage_sigs["num_triggers"] = 1
            self.cam.stage_sigs.move_to_end("num_triggers", last=False)
            self.cam.stage_sigs["trigger_mode"] = "External Gate"
            self.cam.stage_sigs["manual_trigger"] = "Disable"
            self.cam.stage_sigs["num_images"] = self.max_num_images
            self.cam.stage_sigs["num_exposures"] = 1

    def stage(self):
# temporarily disable flysetup.   # Y.H.
        self._flysetup = False
        if self._flysetup:
            self.setup_external_trigger()

        # Make sure that detector is not armed.
        self.cam.acquire.set(0).wait(timeout=10)
        super().stage()
        self.cam.acquire.set(1).wait(timeout=10)

    def unstage(self):
        super().unstage()
        self.cam.acquire.set(0).wait(timeout=10)

        def check_value(*, old_value, value, **kwargs):
            return value == "Ready" or value == "Acquisition aborted"

        status_wait(
            SubscriptionStatus(self.cam.status_message, check_value, timeout=10)
        )
        self._flysetup = False
        # self.setup_manual_trigger()

    def trigger(self):
        if self._staged != Staged.yes:
            raise RuntimeError(
                "This detector is not ready to trigger. "
                "Call the stage() method before triggering."
            )

        @run_in_thread
        def add_delay(status_obj, min_period, delay):
            count_time = self.cam.acquire_time.get()
            total_sleep = count_time if count_time > min_period else min_period
            total_sleep += delay
            sleep(total_sleep)
            status_obj.set_finished()

        self._status = self._status_type(self)
        self.acquisition_signal.put(1, wait=False)
        if self.hdf1.enable.get() in (True, 1, "on", "Enable"):
            self.generate_datum(self._image_name, ttime(), {})
        add_delay(self._status, self._min_period, self._delay)
        return self._status


class Eiger1M_BL172(TriggerTimeBL172, DetectorBase):

    _default_configuration_attrs = (
        "roi1",
        "roi2",
        "roi3",
        "roi4",
        "codec1",
        "codec2",
        "image",
        "pva1",      #  Added PVA plugin to configuration attributes
    )
    _default_read_attrs = (
        "cam",
        "hdf1",
        "stats1",
        "stats2",
        "stats3",
        "stats4",
        "stats5",
    )

    cam = ADComponent(EigerDetectorCam, "cam1:")
    codec1 = ADComponent(CodecPlugin, "Codec1:")
    codec2 = ADComponent(CodecPlugin, "Codec2:")
    proc = ADComponent(ProcessPlugin, "Proc1:")
    trans = ADComponent(TransformPlugin, "Trans1:")
    image = ADComponent(ImagePlugin, "image1:")
    pva1 = ADComponent(PvaPlugin, "Pva1:Image")   #  Added PVA Plugin
    hdf1 = ADComponent(PolarHDF5Plugin, "HDF1:")

    roi1 = ADComponent(ROIPlugin, "ROI1:")
    roi2 = ADComponent(ROIPlugin, "ROI2:")
    roi3 = ADComponent(ROIPlugin, "ROI3:")
    roi4 = ADComponent(ROIPlugin, "ROI4:")
    stats1 = ADComponent(StatsPlugin, "Stats1:", kind="normal")
    stats2 = ADComponent(StatsPlugin, "Stats2:", kind="normal")
    stats3 = ADComponent(StatsPlugin, "Stats3:", kind="normal")
    stats4 = ADComponent(StatsPlugin, "Stats4:", kind="normal")
    stats5 = ADComponent(StatsPlugin, "Stats5:", kind="normal")

    file_writer_enable = Component(EpicsSignal, "FWEnable")
    file_compression = Component(EpicsSignal, "FWCompression")
    num_images_per_file = Component(EpicsSignal, "FWNImagesPerFile")
    file_name_pattern = Component(EpicsSignal, "cam1:FWNamePattern")
    save_files = Component(EpicsSignal, "SaveFiles")

    def __init__(
        self,
        *args,
        default_folder="",
        hdf1_name_template="%s/%s_%6.6d",
        hdf1_file_extension="h5",
        max_num_images=20,  # 600000 is too large
        **kwargs,
    ):

        self.default_folder = default_folder
        self.hdf1_name_format = hdf1_name_template + "." + hdf1_file_extension
        self.max_num_images = max_num_images
        super().__init__(*args, **kwargs)

    # Make this compatible with other detectors
    @property
    def preset_monitor(self):
        return self.cam.acquire_time

    def align_on(self, time=0.1):
        """Start detector in alignment mode"""
        self.save_images_off()
        self.cam.manual_trigger.set("Disable").wait(timeout=10)
        self.cam.trigger_mode.set("Internal Series").wait(timeout=10) # VT
        self.cam.num_images.put(int(6e5))      # VT
        # self.cam.num_triggers.set(int(1e5)).wait(timeout=10)  # VT
        # self.cam.trigger_mode.set("Continuous").wait(timeout=10) # VT
        self.preset_monitor.set(time).wait(timeout=10)
        self.cam.acquire_period.set(time).wait(timeout=10)
        self.cam.acquire.set(1).wait(timeout=10)

#    def align_on(self, time=0.1):
#        """Start detector in alignment mode"""
#        self.save_images_off()
#        self.cam.manual_trigger.set("Disable").wait(timeout=10)
#        self.cam.num_triggers.set(int(1e2)).wait(timeout=10)   # Y.H. int(1e9) is too big
#        self.cam.trigger_mode.set("Continuous").wait(timeout=10) # APS uses Continuous
#     #    self.cam.trigger_mode.set("Internal Series").wait(timeout=10)  # Y.H.
#        self.preset_monitor.set(time).wait(timeout=10)
#        self.cam.acquire.set(1).wait(timeout=10)

    def align_off(self):
        self.cam.num_images.put(1)      # VT
        self.cam.acquire.set(0).wait(timeout=10)

    def save_images_on(self):
        self.hdf1.enable.set("Enable").wait(timeout=10)

    def save_images_off(self):
        self.hdf1.enable.set("Disable").wait(timeout=10)

    def auto_save_on(self):
        self.hdf1.autosave.put("on")

    def auto_save_off(self):
        self.hdf1.autosave.put("off")

    def default_settings(self):
        self.cam.num_triggers.put(1)
        self.cam.manual_trigger.put("Disable")
#        self.cam.trigger_mode.put("Internal Enable")     # APS use Internal Enable
        self.cam.trigger_mode.put("Internal Series")     # Y.H.
        self.cam.acquire.put(0)

        self.hdf1.file_template.put(self.hdf1_name_format)
        self.hdf1.file_path.put(str(self.default_folder))
        self.hdf1.num_capture.put(0)

        self.hdf1.stage_sigs.pop("enable", None)
        self.hdf1.stage_sigs["num_capture"] = 0
        self.hdf1.stage_sigs["capture"] = 1

        # self.setup_manual_trigger()
        self.save_images_off()
        self.plot_stats1()

        self.hdf1.warmup_signals = [
            (self.hdf1.enable, 1),
            (self.hdf1.parent.cam.array_callbacks, 1),
            (self.hdf1.parent.cam.image_mode, 0),
            (self.hdf1.parent.cam.trigger_mode, 1),
            (self.hdf1.parent.cam.acquire_time, 0.01),
            (self.hdf1.parent.cam.acquire, 1),
        ]
    def plot_all(self):
        self.plot_select([1, 2, 3, 4, 5])

    def plot_stats1(self):
        self.plot_select([1])

    def plot_stats2(self):
        self.plot_select([2])

    def plot_stats3(self):
        self.plot_select([3])

    def plot_stats4(self):
        self.plot_select([4])

    def plot_stats5(self):
        self.plot_select([5])

    def setup_images(
        self, base_path, name_template, file_number, flyscan=False
    ):

        self.hdf1.file_number.set(file_number).wait(timeout=10)
        self.hdf1.file_name.set(name_template).wait(timeout=10)
        # Make sure eiger will save image
        self.auto_save_on()
        # Changes the stage_sigs to the external trigger mode
        flyscan=False # Yuan always keep flysetup as False
        self._flysetup = flyscan  

#        base_path = str(base_path) + f"/{self.name}/". # APS style
        base_path = str(base_path) 
        self.hdf1.file_path.set(base_path).wait(timeout=10)

        _, full_path, relative_path = self.hdf1.make_write_read_paths(base_path)

        return Path(full_path), Path(relative_path)

    def plot_select(self, stats):
        """
        Selects which stats will be plotted. All are being read.

        This assumes that 5 stats are setup in Bluesky.

        PARAMETERS
        ----------
        stats : iterable of ints
            List with the stats numbers to be plotted.
        """

        for i in range(1, 5 + 1):
            getattr(self, f"stats{i}").total.kind = (
                "hinted" if i in stats else "normal"
            )

    @property
    def save_image_flag(self):
        _hdf1_auto = True if self.hdf1.autosave.get() == "on" else False
        _hdf1_on = True if self.hdf1.enable.get() == "Enable" else False
        return _hdf1_on or _hdf1_auto

    @property
    def label_option_map(self):
        return {f"Stats{i} Total": i for i in range(1, 5 + 1)}

    @property
    def plot_options(self):
        # Return all named scaler channels
        return list(self.label_option_map.keys())

    def select_plot(self, channels):
        chans = [self.label_option_map[i] for i in channels]
        self.plot_select(chans)


    # ----------------------------------------------------------------------
    #  New methods to access and plot image data via PVA plugin
    # ----------------------------------------------------------------------
    def read_pva_image(self):
        """Return the current image from the PVA plugin."""
        return self.pva1.read_image()

    def plot_pva_image(self, **kwargs):
        """Plot the current PVA image using the plugin’s built-in method."""
        return self.pva1.plot_image(**kwargs)

    def get_pva_image_stats(self):
        """
        Return basic statistics of the current PVA image:
        min, max, mean, sum
        """
        img = self.read_pva_image()
        if img is None:
            return None
        return {
            "min": np.min(img),
            "max": np.max(img),
            "mean": np.mean(img),
            "sum": np.sum(img),
        }

