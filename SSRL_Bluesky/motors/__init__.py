from ophyd import EpicsMotor
from ophyd_devices.StepperMotor import StepperEpicsMotor

def init_motor(motor_prefix, motor_name, motor_type='mdrive', precision=4, tolerance=0.001, labels={'motors', 'scan_motors'}):
    # Connect to motor
    if motor_type == 'mdrive':
        motor = EpicsMotor(motor_prefix, name=motor_name, labels=labels)
    elif motor_type == 'stepper':
        motor = StepperEpicsMotor(motor_prefix, name=motor_name, labels=labels)
    # motor.wait_for_connection(timeout=1)
    print(f"Motor {motor_name} initialized successfully.")
    
    # motor.precision = precision
    motor.tolerance = tolerance
    
    return motor

