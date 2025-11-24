import time

from bluesky.plans import count

from SSRL_Bluesky.BL17_2.config.runengine import setup_runengine_with_callback
from SSRL_Bluesky.BL17_2.config.runengine import subscribe_nxwriter_to_runengine
from SSRL_Bluesky.BL17_2.config.counters import init_timed_counters
from SSRL_Bluesky.BL17_2.config.counters import set_counting_params

# runengine setup
RE = setup_runengine_with_callback()

# NeXus output setup
nx_filepath = '/home/b_ssrldaq/testdata/bluesky_test_timedcounters_{}.h5'.format(int(time.time()))
nxwriter = subscribe_nxwriter_to_runengine(
    RE,
    nx_filepath
)

# initialize counters with a counting time of 1 second
counters = init_timed_counters(counting_time=1.)

# set the count time to 2 seconds
set_counting_params(counters,2.)

# run the counters
RE(count(counters, num=5, delay=0.))


