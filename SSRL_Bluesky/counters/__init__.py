import time
import threading
import warnings
from collections import OrderedDict

from ophyd import Device
from ophyd import Component as Cpt
from ophyd import Signal
from ophyd import EpicsSignalRO
from ophyd import DeviceStatus
import nidaqmx
from nidaqmx.constants import AcquisitionType
from nidaqmx.constants import READ_ALL_AVAILABLE
from nidaqmx.constants import Edge 
from nidaqmx.constants import CountDirection 
from nidaqmx.constants import TimeUnits 
from nidaqmx.constants import Level 
from nidaqmx.constants import Polarity 
from nidaqmx.constants import SampleTimingType
from nidaqmx.constants import UsageTypeCO 
from nidaqmx.constants import TriggerType 

class TimedGate(Device):
    """Device to generate a timed gating pulse to trigger other devices"""
    # Duration of gate pulse [s] 
    gating_time = Cpt(Signal, value=1.0, kind='config')   
    #timebase_freq = Cpt(Signal, value=100000., kind='config')   

    def __init__(self, device, channel, terminal, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.device = device
        self.channel = channel
        self.terminal = terminal
        self.task = None
        self.status = None
        self.counters = []
        self.sync_condition = threading.Condition()
        self.pulse_ready = threading.Event()
        self.pulse_done = threading.Event()

    def stage(self):
        super().stage()

    def unstage(self):
        super().unstage()
            
    #def _wait_for_counter_tasks(self,timeout=5.,interval=0.1):
    #    for c in self.counters:
    #        t0 = time.time()
    #        while not c._waiting_for_gate:
    #            t_el = time.time()-t0
    #            if t_el > timeout:
    #                raise RuntimeError('timed out waiting for counter tasks to be ready.')
    #            time.sleep(interval)

    def trigger(self):
        try:
            gtime = float(self.gating_time.get())
            #tbfreq = float(self.timebase_freq.get())
        except Exception as e:
            warnings.warn(f"[{self.name}] Error reading DAQ settings: {e}")
            return
        status = DeviceStatus(self)
        def _gen_pulse():
            try:
                with nidaqmx.Task() as task:
                    self.task = task
                    co_chan = task.co_channels.add_co_pulse_chan_time(
                        '{}/{}'.format(self.device,self.channel),
                        name_to_assign_to_channel=self.name,
                        units=TimeUnits.SECONDS,
                        idle_state=Level.LOW,
                        initial_delay=0.1, 
                        low_time=0.1,
                        high_time=gtime
                    )
                    co_chan.co_pulse_term = '/{}/{}'.format(self.device,self.terminal)
                    # timebase rate will be picked up from timebase source by default...
                    #co_chan.co_ctr_timebase_rate = tbfreq
                    # trying to set co_output_type raises Exception...
                    #co_chan.co_output_type = UsageTypeCO.PULSE_TIME
                    # trying to set co_output_state raises Exception...
                    #co_chan.co_output_state = Level.LOW
                    # idle state is set in the constructor aboev
                    #co_chan.co_idle_state = Level.LOW
                    #co_chan.co_pulse_time_units = TimeUnits.SECONDS 
                    # the initial delay has to be at least 2./timebase
                    #co_chan.co_pulse_time_initial_delay = 2./co_chan.co_ctr_timebase_rate
                    # initial delay is set in the constructor above
                    #co_chan.co_pulse_time_initial_delay = .1 
                    # the low time has to be at least 2./timebase
                    #co_chan.co_pulse_low_time = 2./co_chan.co_ctr_timebase_rate
                    # pulse low time is set in the constructor above
                    #co_chan.co_pulse_low_time = .1 

                    task.timing.cfg_implicit_timing(
                        sample_mode=AcquisitionType.FINITE,
                        samps_per_chan=1
                    )

                    # wait until the counter tasks are running before we set the gate
                    with self.sync_condition:
                        for c in self.counters:
                            while not c.ready_for_gate.is_set():
                                print('{} waiting on counter {}...'.format(self.name,c.name))
                                self.sync_condition.wait() 
                            print('{} sees counter {} is ready'.format(self.name,c.name))
                        print('{} ready to generate gate pulse - notifying counters'.format(self.name))
                        self.pulse_done.clear()
                        self.pulse_ready.set()
                        self.sync_condition.notify_all()

                    print('{} starting gate pulse task'.format(self.name))
                    task.start()
                    # NOTE: this wasn't working for some reason
                    #task.wait_until_done() 
                    pulse_finished = False
                    while not pulse_finished:
                        if co_chan.co_pulse_done:
                            pulse_finished = True
                    print('{} sees gate pulse finished'.format(self.name))


                    # tell the counters that the pulse is over: 
                    # they can now read their buffers and save the result
                    with self.sync_condition:
                        self.pulse_ready.clear()
                        self.pulse_done.set()
                        self.sync_condition.notify_all()

                    # wait for all counters to finish reading their buffers
                    # NOTE: this shouldn't really be necessary...
                    #with self.sync_condition:
                    #    for c in self.counters:
                    #        while not c.done_reading.is_set():
                    #            print('{} waiting for counter {} to finish reading...'.format(self.name,c.name))
                    #            self.sync_condition.wait()
                    #        print('{} sees counter {} done reading'.format(self.name,c.name))

                status.set_finished()
            except nidaqmx.DaqError as e:
                warnings.warn(f"NI-DAQmx DAQ Error: {e}")
                status.set_exception(e)
            except Exception as e:
                warnings.warn(f"An unexpected error occurred: {e}")
                status.set_exception(e)
        threading.Thread(target=_gen_pulse).start()
        return status

    def read(self):
        try:
            return OrderedDict()
        except Exception as e:
            warnings.warn(f"[{self.name}] Error reading Device: {e}")
            return OrderedDict() 

    def describe(self):
        return OrderedDict()


class GatedPulseEdgeCounter(Device):
    """Device to count pulses from a VFC during a trigger gate pulse"""

    # Result of count [counts] 
    counts = Cpt(Signal, value=float('nan'), kind='hinted')   

    def __init__(self, device, channel, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.counts.name = self.name 
        self.device = device
        self.channel = channel
        self.gate_device = None 
        self.ready_for_gate = threading.Event()
        #self.done_reading = threading.Event()

    def stage(self):
        super().stage()

    def unstage(self):
        super().unstage()
 
    def trigger(self):
        self.sync = threading.Event()
        if self.gate_device is None:
            raise RuntimeError('GatedPulseEdgeCounter requires gate_device to be set before triggering.')
        status = DeviceStatus(self)
        # daq functionality is performed by running _acq() in a thread 
        def _acq():
            try:
                with nidaqmx.Task() as task:
                    ci_chan = task.ci_channels.add_ci_count_edges_chan(
                        '{}/{}'.format(self.device,self.channel),
                        name_to_assign_to_channel=self.name,
                        edge=Edge.RISING,
                        initial_count=0, 
                        count_direction=CountDirection.COUNT_UP
                    )

                    # NOTE: the following does not work for some reason 
                    #ci_chan.ci_count_edges_gate_enable = True
                    # ... we use a pause trigger instead.
                    task.triggers.pause_trigger.dig_lvl_src = self.gate_device.terminal 
                    task.triggers.pause_trigger.dig_lvl_when = Level.LOW 
                    task.triggers.pause_trigger.trig_type = TriggerType.DIGITAL_LEVEL 

                    # start the task now: it needs to be ready to go when the gate pulse arrives.
                    # it should end up being paused until the gate ("pause trigger") pulse.
                    task.start()
                    # notify the gate that we are ready for the gate pulse:
                    # it won't do the pulse until all counter input tasks are running (and presumably paused)
                    with self.gate_device.sync_condition:
                        print('{} ready for gate - notifying gate device...'.format(self.name))
                        self.done_reading.clear()
                        self.ready_for_gate.set()
                        self.gate_device.sync_condition.notify_all()
                        while not self.gate_device.pulse_ready.is_set():
                            print('{} waiting for gate pulse to be ready...'.format(self.name))
                            self.gate_device.sync_condition.wait()
                        print('{} sees gate pulse is ready'.format(self.name))

                    # wait for the gate to declare that its pulse is done:
                    # when it is done, it's time to read the counter
                    with self.gate_device.sync_condition:
                        while not self.gate_device.pulse_done.is_set():
                            print('{} waiting for gate pulse to finish...'.format(self.name))
                            self.gate_device.sync_condition.wait()
                        self.ready_for_gate.clear()
                        print('{} sees gate pulse finished'.format(self.name))

                    # read the counter and save the result 
                    total_counts = task.read()
                    self.counts.put(total_counts)
                    # notify the gate that we are done reading-
                    # when all channels are done reading, the gate task should end. 
                    # NOTE: this shouldn't really be necessary.
                    #with self.gate_device.sync_condition:
                    #    self.done_reading.set()
                    #    self.gate_device.sync_condition.notify_all()
                    #self.ready_for_gate.clear()

                status.set_finished()
            except nidaqmx.DaqError as e:
                warnings.warn(f"NI-DAQmx DAQ Error: {e}")
                status.set_exception(e)
            except Exception as e:
                warnings.warn(f"An unexpected error occurred: {e}")
                status.set_exception(e)
        threading.Thread(target=_acq).start()
        return status

    def read(self):
        try:
            # return document containing integrated value
            return OrderedDict([(
                self.counts.name, 
                {
                    'value': self.counts.get(),
                    'timestamp': time.time()
                }
            )]) 
        except Exception as e:
            # raise a warning, return a document containing NaN
            warnings.warn(f"[{self.name}] Error reading Device: {e}")
            return OrderedDict([(
                self.counts.name, 
                {
                    'value': float('nan'),
                    'timestamp': time.time()
                }
            )]) 

    def describe(self):
        return OrderedDict([(
            self.counts.name, 
            {
                'dtype': 'number',
                'shape': [],
                'units': 'counts',
                'source': f"{self.device}/{self.channel}"
            }
        )])
 

class TimedPulseEdgeCounter(Device):
    """Device to count pulses from a VFC over a period of time"""
    # Duration of count [s] 
    counting_time = Cpt(Signal, value=1.0, kind='config')   
    # Result of count [counts] 
    counts = Cpt(Signal, value=float('nan'), kind='hinted')   

    def __init__(self, device, channel, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # NOTE: because counts is 'hinted', it is expected to appear in read() and describe(),
        #       which return dicts that are expected to contain self.counts.name as a key. 
        self.counts.name = self.name 
        self.device = device
        self.channel = channel

    def stage(self):
        super().stage()

    def unstage(self):
        super().unstage()
 
    def trigger(self):
        try:
            ctime = float(self.counting_time.get())
        except Exception as e:
            warnings.warn(f"[{self.name}] Error reading DAQ settings: {e}")
            return

        status = DeviceStatus(self)
        # daq functionality is performed by running _acq() in a thread 
        def _acq():
            try:
                with nidaqmx.Task() as task:
                    task.ci_channels.add_ci_count_edges_chan(
                        '{}/{}'.format(self.device,self.channel),
                        name_to_assign_to_channel=self.name,
                        edge=Edge.RISING,
                        initial_count=0, 
                        count_direction=CountDirection.COUNT_UP
                    )
                    # do some counting, then put the total counts in self.counts
                    task.start()
                    time.sleep(ctime)
                    #task.stop()
                    total_counts = task.read()
                    self.counts.put(total_counts)
                    status.set_finished()
            except nidaqmx.DaqError as e:
                warnings.warn(f"NI-DAQmx DAQ Error: {e}")
                status.set_exception(e)
            except Exception as e:
                warnings.warn(f"An unexpected error occurred: {e}")
                status.set_exception(e)
        threading.Thread(target=_acq).start()
        return status

    def read(self):
        try:
            # return document containing integrated value
            return OrderedDict([(
                self.counts.name, 
                {
                    'value': self.counts.get(),
                    'timestamp': time.time()
                }
            )]) 
        except Exception as e:
            # raise a warning, return a document containing NaN
            warnings.warn(f"[{self.name}] Error reading Device: {e}")
            return OrderedDict([(
                self.counts.name, 
                {
                    'value': float('nan'),
                    'timestamp': time.time()
                }
            )]) 

    def describe(self):
        return OrderedDict([(
            self.counts.name, 
            {
                'dtype': 'number',
                'shape': [],
                'units': 'counts',
                'source': f"{self.device}/{self.channel}"
            }
        )])


class IntegratedAnalog(Device):
    """Device to integrate an analog input channel on a counter-timer card"""
    # Integration window [s] 
    integration_time = Cpt(Signal, value=1.0, kind='config')   

    # Sampling rate for integration [1/s]
    sample_rate = Cpt(Signal, value=1000, kind='config')  

    # Min and max voltages [V]
    min_voltage = Cpt(Signal, value=0., kind='config')
    max_voltage = Cpt(Signal, value=10., kind='config')

    # Integrated result [V*s]
    integrated = Cpt(Signal, value=float('nan'), kind='hinted')   

    def __init__(self, device, channel, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # NOTE: because self.integrated is 'hinted', it is expect to appear in self.read() and self.describe(),
        #       which return dicts that should have self.integrated.name as a key 
        self.integrated.name = self.name 
        self.device = device
        self.channel = channel

    def stage(self):
        super().stage()

    def unstage(self):
        super().unstage()
 
    def trigger(self):
        try:
            v_min = float(self.min_voltage.get())
            v_max = float(self.max_voltage.get())
            rate = float(self.sample_rate.get())
            t_int = float(self.integration_time.get())
        except Exception as e:
            warnings.warn(f"[{self.name}] Error reading DAQ settings: {e}")
            return
        status = DeviceStatus(self)
        # daq functionality is performed by running _acq() in a thread 
        def _acq():
            try:
                with nidaqmx.Task() as task:
                    task.ai_channels.add_ai_voltage_chan(
                        '{}/{}'.format(self.device,self.channel),
                        min_val=v_min,
                        max_val=v_max
                    )

                    # calculate number of samples based on sample rate and integration time,
                    # then set the sample clock accordingly
                    samps_per_chan = int(rate*t_int)
                    task.timing.cfg_samp_clk_timing(
                        rate=rate,
                        sample_mode=AcquisitionType.FINITE,
                        samps_per_chan=samps_per_chan
                    )
                    # if we are using a FINITE acquisition,
                    # and we have specified the samps_per_chan task.timing.cfg_sampl_clk_timing(),
                    # the number of samples can be set to nidaqmx.constants.READ_ALL_AVAILABLE,
                    # and this should yield the correct sample count
                    data = task.read(number_of_samples_per_channel=READ_ALL_AVAILABLE)
                    # perform time-integration
                    self.integrated.put(np.sum(data) * 1./self.sample_rate.get())
                    status.set_finished()
            except nidaqmx.DaqError as e:
                warnings.warn(f"NI-DAQmx DAQ Error: {e}")
                status.set_exception(e)
            except Exception as e:
                warnings.warn(f"An unexpected error occurred: {e}")
                status.set_exception(e)
        threading.Thread(target=_acq).start()
        return status

    def read(self):
        try:
            # return document containing integrated value
            return OrderedDict([(
                self.integrated.name, 
                {
                    'value': self.integrated.get(),
                    'timestamp': time.time()
                }
            )]) 
        except Exception as e:
            # raise a warning, return a document containing NaN
            warnings.warn(f"[{self.name}] Error reading Device: {e}")
            return OrderedDict([( 
                self.name,
                {
                    'value': float('nan'),
                    'timestamp': time.time()
                }
            )]) 

    def describe(self):
        return OrderedDict([(
            self.integrated.name, 
            {
                'dtype': 'number',
                'shape': [],
                'units': 'V·s',
                'source': f"{self.device}/{self.channel}"
            }
        )])

