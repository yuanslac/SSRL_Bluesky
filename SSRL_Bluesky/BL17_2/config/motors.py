from ...motors import init_motor

sx = init_motor("BL172:MDrive:m1", "sx", labels={'motors', 'scan_motors'})
th = init_motor('BL172:MDrive:m4', "th", labels={'motors', 'scan_motors'}, motor_type='stepper')
sfpx = init_motor('BL172:SAX_MC2:MOTOR3', "sfpx", labels={'motors', 'scan_motors'}, motor_type='stepper')
motor_list = [sx, sfpx, th]

