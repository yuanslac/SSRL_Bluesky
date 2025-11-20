from ophyd import EpicsMotor

from ...motors import StepperEpicsMotor

def init_motors(tolerance=.001):
    sx = EpicsMotor("BL172:MDrive:m1", "sx", labels={'motors', 'scan_motors'})
    th = StepperEpicsMotor('BL172:MDrive:m4', "th", labels={'motors', 'scan_motors'})
    sfpx = StepperEpicsMotor('BL172:SAX_MC2:MOTOR3', "sfpx", labels={'motors', 'scan_motors'})
    for m in [sx, sfpx, th]:
        m.tolerance = tolerance 
    return sx, sfpx, th

