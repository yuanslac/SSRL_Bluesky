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
    initial_delay = Cpt(Signal, value=0.1, kind='config')   
    low_time = Cpt(Signal, value=0.1, kind='config')   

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
            
    def trigger(self):
        try:
            gtime = float(self.gating_time.get())
            lowtime = float(self.low_time.get())
            init_delay = float(self.initial_delay.get())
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
                        initial_delay=init_delay, 
                        low_time=lowtime,
                        high_time=gtime
                    )
                    co_chan.co_pulse_term = '/{}/{}'.format(self.device,self.terminal)

                    task.timing.cfg_implicit_timing(
                        sample_mode=AcquisitionType.FINITE,
                        samps_per_chan=1
                    )

                    # Wait until the counter tasks are running 
                    # before proceeding to generate the gate pulse.
                    with self.sync_condition:
                        for c in self.counters:
                            # Wait for c to set its ready_for_gate event.
                            # They will all start() their tasks, 
                            # with the pause trigger activated,
                            # before setting their ready_for_gate events.
                            while not c.ready_for_gate.is_set():
                                # After a counter sets ready_for_gate,
                                # it will notify self.sync_condition,
                                # so wait on that condition.
                                self.sync_condition.wait() 
                        # The counters will now all be waiting
                        # for the gate to set its pulse_ready event.
                        # set it and notify_all() so that they proceed 
                        # to wait for pulse_done.
                        # First, clear pulse_done, 
                        # so that they don't read their values
                        # until the pulse_done event has been set.
                        self.pulse_done.clear()
                        self.pulse_ready.set()
                        self.sync_condition.notify_all()

                    task.start()
                    # NOTE: wait_until_done() wasn't working for some reason,
                    # so we wait on co_chan.co_pulse_done,
                    # which seems to work but sometimes raises a warning.
                    #task.wait_until_done() 
                    pulse_finished = co_chan.co_pulse_done 
                    while not pulse_finished:
                        time.sleep(.01)
                        if co_chan.co_pulse_done:
                            pulse_finished = True

                    # tell the counters that the pulse is over: 
                    # they can now read their buffers and save the result
                    with self.sync_condition:
                        # clear the pulse_ready event,
                        # so that if a counter gets far ahead,
                        # it will still know to wait for the next gate pulse.
                        self.pulse_ready.clear()
                        self.pulse_done.set()
                        self.sync_condition.notify_all()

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
        self.read_attrs = ['counts']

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

                    # start the task now:   
                    # it needs to be ready to go when the gate pulse arrives.
                    # it will not actually count until the pause trigger releases. 
                    task.start()
                    # notify the gate that we are ready for the gate pulse:
                    # it won't do the pulse until all counter input tasks are running (and presumably paused)
                    with self.gate_device.sync_condition:
                        self.ready_for_gate.set()
                        # notify the gate_device.sync_condition
                        # so that it knows it can move on
                        self.gate_device.sync_condition.notify_all()
                        # If the synchronization is way off,
                        # this counter could get here while the gate device
                        # still has its pulse_done event set from the previous pulse.
                        # The pulse_ready event adds an additional synchronization
                        # to cover for this possibility.
                        while not self.gate_device.pulse_ready.is_set():
                            # The gate device will notify the sync condition
                            # when it is about to generate a pulse.
                            self.gate_device.sync_condition.wait()
                        # At this point the gate will no longer be waiting
                        # for the ready_for_gate event,
                        # so that can be safely cleared now.
                        # If the gate device gets ahead, 
                        # it will need to see that this counter 
                        # is not yet ready for the next pulse.
                        self.ready_for_gate.clear()

                    # wait for the gate to declare that its pulse is done:
                    # when it is done, it's time to read the counter
                    with self.gate_device.sync_condition:
                        while not self.gate_device.pulse_done.is_set():
                            # Before the gate device sets its pulse_done event,
                            # it will clear its pulse_ready event,
                            # so that this counter will know to 
                            # wait again before the next pulse.
                            self.gate_device.sync_condition.wait()

                    # read the counter and save the result 
                    total_counts = task.read()
                    self.counts.put(total_counts)

                    # We can now proceed without further synchronization.
                    # This counter will pause when it finds that the gate device
                    # has not set its pulse_ready event.
                    # The gate device will not set pulse_ready
                    # until it finds that the counter is ready_for_gate.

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

