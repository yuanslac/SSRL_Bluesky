# startup.py

from collections import defaultdict

from IPython import get_ipython

# Standard Bluesky imports
from bluesky import RunEngine
from bluesky.utils import short_uid
from bluesky.callbacks import LiveTable
from bluesky.callbacks import LivePlot
from bluesky.callbacks.broker import LiveImage
from bluesky.callbacks.best_effort import BestEffortCallback
from bluesky.magics import BlueskyMagics

from config.runengine import setup_runengine_with_databroker
from config.detectors import eiger

from plans.scan_functions import run_burst_scan
from plans.alignment import scan_monitor_vs_motor
from plans.alignment_modular import run_monitor_scan
from plans.alignment_modular import fit_data
from plans.alignment_modular import plot_fit
from plans.alignment_modular import move_to_statistic
from plans.alignment_modular import save_alignment_metadata

from utils.plot_tools import plot_multiple_signals
from utils.plot_tools import interactive_signal_plot
from utils.eiger_roi_gui import create_eiger_roi_gui
from utils.eiger_roi_gui import LiveRoiStatsPlot
from utils.eiger_funcs import get_eiger_config 

RE, catalog = setup_runengine_with_databroker()
bec = BestEffortCallback()
RE.subscribe(bec)

ipython = get_ipython()
ipython.register_magics(BlueskyMagics)

#BlueskyMagics.detectors = [eiger, counters]
BlueskyMagics.positioners = motor_list

get_eiger_config(eiger)

if ipython is not None:
    ipython_version = IPython.__version__
    major_version = int(ipython_version.split('.')[0])
    minor_version = int(ipython_version.split('.')[1])

    if major_version < 8 or (major_version == 8 and minor_version < 1):
        ipython.magic("load_ext autoreload")
        ipython.magic("autoreload 2")
        ipython.magic("matplotlib qt")
    else:
        ipython.run_line_magic(magic_name="load_ext", line="autoreload")
        ipython.run_line_magic(magic_name="autoreload", line="2")
        ipython.run_line_magic(magic_name="matplotlib", line="qt")
    print("\nAutoreload enabled.")
    from bluesky.utils import install_qt_kicker
else:
    print("\nAutoreload not enabled.")
