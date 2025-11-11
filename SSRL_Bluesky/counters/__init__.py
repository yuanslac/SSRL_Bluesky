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


class IntegratedAnalog(Device)
    """Device to integrate an analog input channel on a counter-timer card"""
    # Integration window [s] 
    integration_time = Cpt(Signal, value=1.0, kind='config')   

    # Sampling rate for integration [1/s]
    sample_rate = Cpt(Signal, value=1000, kind='config')  

    # Integrated result [V*s]
    integrated = Cpt(Signal, value=float('nan'))   

    # Min and max voltages [V]
    min_voltage = Cpt(Signal, value=0., kind='config')
    max_voltage = Cpt(Signal, value=10., kind='config')

    def __init__(self, device, channel, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # NOTE: this name setting was in the original class- what's the reasoning?
        self.integrated.name = self.name 
        self.device = device
        self.channel = channel
        self.task = None

    def stage(self):
        # TODO: is there any benefit to putting task initialization in stage()? 
        #       Or might this be better off in __init__()?
        try:
            v_min = float(self.min_voltage.get())
            v_max = float(self.max_voltage.get())
            rate = float(self.sample_rate.get())
            t_int = float(self.integration_time.get())
        except Exception as e:
            warnings.warn(f"[{self.name}] Error reading DAQ settings: {e}")
            return

        # TODO: Should we check for any existing self.task,
        #       and clean it up if necessary?
        # the nidaqmx.Task() instance will hold the config and values-
        # use task.read() to get the values
        self.task = nidaqmx.Task()
        self.task.ai_channels.add_ai_voltage_chan(
            '{}/{}'.format(self.device,self.channel),
            min_voltage=v_min,
            max_voltage=v_max
        )

        # calculate number of samples based on sample rate and integration time,
        # then set the sample clock accordingly
        samps_per_chan = rate*t_int
        self.task.timing.cfg_samp_clk_timing(
            rate=rate
            sample_mode=AcquisitionType.FINITE,
            samps_per_chan=samps_per_chan
        )

    def unstage(self):
        # if necessary, clean up the task
        if self.task is not None:
            if not self.task.is_task_done():
                self.task.stop() 
        self.task = None
 
    def trigger(self):
        status = DeviceStatus(self)
        # daq functionality is performed by running _acq() in a thread 
        def _acq():
            try:
                # if we are using a FINITE acquisition,
                # and we have specified the samps_per_chan task.timing.cfg_sampl_clk_timing(),
                # the number of samples can be set to nidaqmx.constants.READ_ALL_AVAILABLE,
                # and this should yield the correct sample count
                data = self.task.read(number_of_samples_per_channel=READ_ALL_AVAILABLE)
                # perform time-integration
                self.integrated.put(np.sum(data) * 1./self.sample_rate.get())
                status._finished(success=True)
            except nidaqmx.DaqError as e:
                print(f"NI-DAQmx DAQ Error: {e}")
                status._finished(success=False)
            except Exception as e:
                print(f"An unexpected error occurred: {e}")
                status._finished(success=False)
        threading.Thread(target=_acq, daemon=True).start()
        return status

    def read(self):
        try:
            # return document containing integrated value
            return OrderedDict([(
                self.name, 
                {
                    'value': self.integrated.get(),
                    'timestamp': time.time()
                }
            )]) 
        except Exception as e:
            # raise a warning, return a document containing NaN
            warnings.warn(f"[{self.name}] Error reading Device: {e}")
            return {
                self.name: {
                    'value': float('nan'),
                    'timestamp': time.time()
                }
            }

    def describe(self):
        return OrderedDict([(
            self.name, 
            {
                'dtype': 'float',
                'shape': [],
                'units': 'V·s',
                'source': f"{self.device}/{self.channel}"
            }
        )])

