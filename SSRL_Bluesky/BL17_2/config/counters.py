from ...counters import IntegratedAnalog
from ...counters import PulseEdgeCounter 

def init_pulse_counters(counting_time=1.0):
    i0 = PulseEdgeCounter('Dev1', 'ctr0', 'BL17-2:CTC1:ai0.VAL', name='i0')
    i1 = PulseEdgeCounter('Dev1', 'ctr1', 'BL17-2:CTC1:ai1.VAL', name='i1')
    i2 = PulseEdgeCounter('Dev1', 'ctr2', 'BL17-2:CTC1:ai2.VAL', name='i2')
    bs = PulseEdgeCounter('Dev1', 'ctr3', 'BL17-2:CTC1:ai3.VAL', name='bs')

    set_counting_params([i0,i1,i2,bs],counting_time)

    for ctr in [i0, i1, i2, bs]:
        # this tells the device what values to send back in response to a read()
        ctr.read_attrs = ['counts']
        # this ends up telling bluesky that this value should be plotted...?
        ctr.counts.kind = 'hinted'

    return [i0, i1, i2, bs]

def set_counting_params(counters,counting_time):
    """Set the counting time for a list of PulseEdgeCounter counters."""
    for ctr in counters:
        ctr.counting_time.put(counting_time)


def init_integrated_counters(integration_time=1.0,sample_rate=1000):
    i0 = IntegratedAnalog('Dev1', 'ai0', 'BL17-2:CTC1:ai0.VAL', name='i0')
    i1 = IntegratedAnalog('Dev1', 'ai1', 'BL17-2:CTC1:ai1.VAL', name='i1')
    i2 = IntegratedAnalog('Dev1', 'ai2', 'BL17-2:CTC1:ai2.VAL', name='i2')
    bs = IntegratedAnalog('Dev1', 'ai3', 'BL17-2:CTC1:ai3.VAL', name='bs')

    set_integration_params([i0,i1,i2,bs],integration_time,sample_rate)

    for ctr in [i0, i1, i2, bs]:
        # this tells the device what values to send back in response to a read()
        ctr.read_attrs = ['integrated']
        # this ends up telling bluesky that this value should be plotted...?
        ctr.integrated.kind = 'hinted'

    return [i0, i1, i2, bs]

def set_integration_params(counters,integration_time,sample_rate):
    """Set the integration time for a list of IntegratedAnalog counters."""
    for ctr in counters:
        ctr.integration_time.put(integration_time)
        ctr.sample_rate.put(sample_rate)

