from ...counters import IntegratedAnalog

def init_integrated_counters(integration_time=1.0):
    i0 = IntegratedAnalog('BL17-2:RIO1:GalilAi0_MON.VAL', name='i0')
    i1 = IntegratedAnalog('BL17-2:RIO1:GalilAi1_MON.VAL', name='i1')
    i2 = IntegratedAnalog('BL17-2:RIO1:GalilAi2_MON.VAL', name='i2')
    bs = IntegratedAnalog('BL17-2:RIO1:GalilAi3_MON.VAL', name='bs')

    for ctr in [i0, i1, i2, bs]:
        ctr.integration_time.put(integration_time)
        ctr.read_attrs = ['integrated']
        ctr.integrated.kind = 'hinted'

    return [i0, i1, i2, bs]

def set_count_time(counters,integration_time):
    """Set the integration time for a list of counters."""
    for ctr in counters:
        ctr.integration_time.put(integration_time)
    print(f"Count time: {integration_time} seconds")

