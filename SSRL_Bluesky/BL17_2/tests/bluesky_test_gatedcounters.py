import time

from bluesky.plans import count

from SSRL_Bluesky.BL17_2.config.runengine import setup_runengine_with_callback
from SSRL_Bluesky.BL17_2.config.runengine import subscribe_nxwriter_to_runengine
from SSRL_Bluesky.BL17_2.config.counters import init_gated_counters
from SSRL_Bluesky.BL17_2.config.counters import set_gate_params

RE = setup_runengine_with_callback()

nx_filepath = '/home/b_ssrldaq/testdata/bluesky_test_gatedcounters_{}.h5'.format(int(time.time()))

nxwriter = subscribe_nxwriter_to_runengine(
    RE,
    nx_filepath
)

# initialize counters with a counting time of 1 second
g, i0, i1, i2 = init_gated_counters(gating_time=1.)
#import pdb; pdb.set_trace()
# set the count time to 2 seconds
set_gate_params(g,3.)

# run the counters
RE(count([g,i0,i1,i2], num=5, delay=1.))


