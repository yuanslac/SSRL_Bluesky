import time
import threading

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
    velo = Cpt(EpicsSignal, '.VELO')      # motor velocity?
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

    direction_of_travel = Cpt(Signal, value='pos')   # faked
    motor_done_move = Cpt(Signal, value=1)          # faked .DMOV

#    def _move_changed(self, *args, **kwargs):
#        # Skip direction check entirely 
#        # (seems not implemented in customized controller developed by Dehong)
#        pass

    def move(self, position, wait=True, timeout=10, **kwargs):
        """Move stepper to a specified position.

        Parameters
        ----------
        position : float 
            Target motor position 
        wait : bool
            If True, this function will not exit until the move is complete or timeout
        timeout : float
            Seconds until this method exits, whether or not the move is completed-
            if not specified, a default 10-second timeout is applied.
        """
        # Remove unsupported kwarg from bluesky
        kwargs.pop('moved_cb', None)

        # Start move by setting the setpoint
        # user_setpoint is an attribute of parent class EpicsMotor
        self.user_setpoint.put(position, **kwargs)

        # Threadsafe Bluesky status object monitors the state of requested move
        status = Status()

        # Execute this function in a thread to perform the move
        def watch_position():
            start = time.time()
            # time out after 10 seconds if user tries to specify no timeout
            _timeout = float(timeout or 10.)

            while True:
                current = self.readback.get()
                # check position, set finished if within .01 units of setpoint
                # NOTE/TODO: should this be using self.tolerance?
                if abs(current - position) < 0.01:
                    status.set_finished()
                    break
                # check for timeout, set exception if so
                if time.time() - start > _timeout:
                    status.set_exception(TimeoutError(
                        f"Stepper failed to reach {position} in {timeout}s. RBV={current}"
                    ))
                    break
                # pause briefly before checking again
                time.sleep(0.1)

        # Start the control thread
        threading.Thread(target=watch_position, daemon=True).start()

        # Wait for the move or timeout
        if wait:
            status.wait(timeout=timeout)

        # status is returned so that it can be used 
        # to confirm the move or monitor the move in another function 
        return status

