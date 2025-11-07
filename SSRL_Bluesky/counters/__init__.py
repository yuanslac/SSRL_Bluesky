import time
import threading

from ophyd import Device
from ophyd import Component as Cpt
from ophyd import Signal
from ophyd import EpicsSignalRO
from ophyd import DeviceStatus

class CTCCounter(Device)
    """Device representing a counting channel of a counter-timer card"""
    

class IntegratedAnalog(Device):
    """Device class for exposing the time-integral of a PV."""

    # This is the PV to be integrated
    val = Cpt(EpicsSignalRO, '')  # Analog input PV

    # Integration window [s] 
    integration_time = Cpt(Signal, value=1.0, kind='config')   

    # Sampling interval for integration [s]
    sample_dt = Cpt(Signal, value=0.01, kind='config')  

    # Integrated result
    integrated = Cpt(Signal, value=0.0)   

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.integrated.name = self.name 
        
    def trigger(self):
        status = DeviceStatus(self)

        # run this function in a thread to perform the integration
        def _acq():
            try:
                t_total = float(self.integration_time.get())
                dt = float(self.sample_dt.get())
            except Exception as e:
                print(f"[{self.name}] Error reading integration settings: {e}")
                status._finished(success=False)
                return

            start = time.time()
            acc = 0.0
            n_samples = 0

            try:
                # integrate readings until t_total seconds have gone by
                while time.time() - start < t_total:
                    try:
                        value = float(self.val.get())
                    except Exception as e:
                        print(f"[{self.name}] Failed to read PV: {e}")
                        value = 0.0  
                        # TODO: this should probably abort,
                        # or at least skip this reading, 
                        # rather than setting it to a fake reading of 0.,
                        # because a value of 0. could be meaningful
                        #status._finished(success=False)
                        #return
                    acc += value * dt
                    n_samples += 1
                    time.sleep(dt)
                # integration complete: put result in self.integrated
                self.integrated.put(acc)
                status._finished(success=True)
            except Exception as e:
                print(f"[{self.name}] Unexpected error during integration: {e}")
                status._finished(success=False)

        # launch _acq function to perform integration
        threading.Thread(target=_acq, daemon=True).start()
        return status

    def read(self):
        try:
            return {
                self.name: {
                    'value': self.integrated.get(),
                    'timestamp': time.time()
                }
            }
        except Exception as e:
            print(f"[{self.name}] Error reading integrated value: {e}")
            return {
                self.name: {
                    'value': float('nan'),
                    'timestamp': time.time()
                }
            }

    def describe(self):
        return {
            self.name: {
                'dtype': 'number',
                'shape': [],
                'units': 'V·s',
                'source': 'calculated'
            }
        }

