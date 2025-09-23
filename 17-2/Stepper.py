"""
This module provides an interface for a stepper motor controlled by an EPICS IOC.
"""
import threading
import time

from ophyd import EpicsMotor
from ophyd import Component as Cpt
from ophyd import EpicsSignal
from ophyd import Signal
from ophyd.status import Status

class StepperEpicsMotor(EpicsMotor):
    pos = Cpt(EpicsSignal, '.VAL')        # target position
    readback = Cpt(EpicsSignal, '.RBV')   # actual position
    movn = Cpt(EpicsSignal, '.MOVN')      # is moving
    stopm = Cpt(EpicsSignal, '.STOP')     # stop motor
    velo = Cpt(EpicsSignal, '.VELO')
    dval = Cpt(EpicsSignal, '.DVAL')      # dial value
    accl = Cpt(EpicsSignal, '.ACCL')      # acceleration time
    dmov = Cpt(EpicsSignal, '.DMOV')      # done moving
    stat = Cpt(EpicsSignal, '.STAT')      # alarm status
    sevr = Cpt(EpicsSignal, '.SEVR')      # alarm severity
    rdbd = Cpt(EpicsSignal, '.RDBD')      # readback deadband
    hlm = Cpt(EpicsSignal, '.HLM')        # high limit
    llm = Cpt(EpicsSignal, '.LLM')        # low limit
    hls = Cpt(EpicsSignal, '.HLS')        # high limit switch
    lls = Cpt(EpicsSignal, '.LLS')        # low limit switch

    direction_of_travel = Cpt(Signal, value=None)   # faked
    motor_done_move = Cpt(Signal, value=1)          # faked .DMOV

    def move(self, position, wait=True, timeout=10, **kwargs):

        # Remove unsupported kwarg from bluesky
        kwargs.pop('moved_cb', None)
        # Set the target position as the user_setpoint 
        self.user_setpoint.put(position, **kwargs)

        # Define function to monitor position
        # and set status when finished or errored
        status = Status()
        def watch_position():
            start = time.time()
            _timeout = float(timeout or 10)
            while True:
                current = self.readback.get()
                if abs(current - position) < 0.01:
                    status.set_finished()
                    break
                if time.time() - start > _timeout:
                    msg = f"Stepper failed to reach {position}" \
                            + f" in {timeout}s, RBV={current}"
                    status.set_exception(TimeoutError(msg))
                    ))
                    break
                time.sleep(0.1)

        # start the move
        threading.Thread(target=watch_position, daemon=True).start()
        # wait until status indicates completion or error
        if wait:
            status.wait(timeout=timeout)

        return status

