"""
This module contains initialization scripts for beam line 17-2 hardware
"""
from Devices.Detectors.Counters import BeamlineCounters
from Devices.Detectors.Eiger import MyEigerDetector
from Devices.Motors.Stepper import StepperEpicsMotor
from ophyd import EpicsMotor

def init_BL172_counters(counters_prefix='BL17-2:'):

    # Instantiate and configure Counters and Photodiode
    beamline_counters = BeamlineCounters(prefix=counters_prefix, name='beamline_counters')

    print(f"Photodiode   ", beamline_counters.beamstop_pd.get())
    print(f"i0           ", beamline_counters.i0.get())
    print(f"i1           ", beamline_counters.i1.get())
    print(f"i2           ", beamline_counters.i2.get())

    print(f"Counters and Photodiode initialized successfully.")
    return beamline_counters 

def init_BL172_detectors(eiger_prefix='BL172:eiger4M:'):

    # Instantiate and configure Eiger detector
    eiger = MyEigerDetector(prefix=eiger_prefix, name='eiger')
    eiger.wait_for_connection(timeout=1)

    print(f"Eiger detector initialized successfully.")
    return eiger

def init_BL172_stepper(stepper_prefix='BL111:WAXS_1:MOTOR1'):

    # Connect to stpper motor
    stepper = StepperEpicsMotor(stepper_prefix, name='stepper')
    #zaber = EpicsMotor(zaber_prefix, name='zaber')

    # the PV 'direction_of_travel' seems to be
    # not implemented in customized controller developed by Dehong
    if 'direction_of_travel' in stepper.read_attrs:
        stepper.read_attrs.remove('direction_of_travel')

    print(f"Stepper motor initialized successfully.")
    return stepper

def init_BL172_beamstop(beamstop_prefix='BL172:Beamstop:m1'):

    # Connect to Beamstop
    beamstop = EpicsMotor(beamstop_prefix, name='beamstop')

    print(f"Beamstop motor initialized successfully.")
    return beamstop

def init_BL172_motor(motor_prefix='BL172:MDrive:m1'):

    # Connect to motor
    m1 = EpicsMotor(motor_prefix, name='m1')
    m1.wait_for_connection(timeout=1)

    print(f"MDriver motor m1 initialized successfully.")
    return m1


