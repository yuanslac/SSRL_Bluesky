import time
import threading
import pprint

import nidaqmx
from nidaqmx.system import System
from nidaqmx.constants import Edge
from nidaqmx.constants import Level 
from nidaqmx.constants import TimeUnits 
from nidaqmx.constants import AcquisitionType 
from nidaqmx.constants import TriggerType 


def test_co_pulse_gen(device, channel, terminal):
    with nidaqmx.Task() as task:
        co_chan = task.co_channels.add_co_pulse_chan_time(
            '{}/{}'.format(device,channel),
            units=TimeUnits.SECONDS,
            idle_state=Level.LOW,
            initial_delay=0.,
            low_time=0.5,
            high_time=1.
        )
        co_chan.co_pulse_term = '/{}/{}'.format(device,terminal)
        # the initial delay has to be at least 2./timebase
        #co_chan.co_pulse_time_initial_delay = 2./co_chan.co_ctr_timebase_rate
        # the low time has to be at least 2./timebase
        #co_chan.co_pulse_low_time = 2./co_chan.co_ctr_timebase_rate

        # Configure task timing to generate just one pulse
        task.timing.cfg_implicit_timing(
            sample_mode=AcquisitionType.FINITE,
            samps_per_chan=1
        )
        print('starting pulse generation...')
        task.start()
        print('waiting for task to be done...')
        task.wait_until_done(10.)
        print('task finished')
        task.stop()

def test_counting_own_pulses(): 
    # ctr0 input is pin 37 (PFI 8)
    # ctr1 input is pin 42 (PFI 3)
    # ctr2 input is pin 11 (PFI 0)
    # ctr3 input is pin 6 (PFI 5)
    counter_input_terminals = {
        'ctr0':'/Dev1/PFI8',
        'ctr1':'/Dev1/PFI3',
        'ctr2':'/Dev1/PFI0',
        'ctr3':'/Dev1/PFI5'
    }
    def _run_ci():
        with nidaqmx.Task() as task:
            ci_chan = task.ci_channels.add_ci_count_edges_chan(
                'Dev1/ctr1',
                edge=Edge.RISING,
                initial_count=0
            )
            #ci_chan.ci_count_edges_term = counter_terminals[ci_channel]
            #ci_chan.ci_count_edges_term = "100kHzTimebase" 
            #ci_chan.ci_count_edges_term = "/Dev1/PFI9" 
            ci_chan.ci_count_edges_term = "/Dev1/PFI14" 
            c_prev = 0
            t_init = time.time()
            task.start()
            while True:
                count = task.read()
                t_el = time.time() - t_init
                c_diff = count - c_prev
                print('elapsed time: {}, \tcount: {}, \tdiff: {}'.format(t_el,count,c_diff))
                c_prev = count
                time.sleep(1.)
    threading.Thread(target=_run_ci).start()
    # now run a counter output to generate pulses on the channel's input terminal 
    with nidaqmx.Task() as task2:
        co_chan = task2.co_channels.add_co_pulse_chan_time(
            'Dev1/ctr2',
            name_to_assign_to_channel='pulse_generator',
            units=TimeUnits.SECONDS,
            idle_state=Level.LOW,
            initial_delay=0.1, 
            low_time=0.1,
            high_time=0.2
        )
        #co_chan.co_pulse_term = counter_terminals[ci_channel] 
        co_chan.co_pulse_term = "/Dev1/PFI14"
        task2.timing.cfg_implicit_timing(
            sample_mode=AcquisitionType.CONTINUOUS,
            #sample_mode=AcquisitionType.FINITE,
            #samps_per_chan=1000
        )
        print('starting pulse generator task...')
        task2.start()
        task2.wait_until_done()
        task2.stop()

def test_ci_with_gate():
    def _run_timebase_counter():
        with nidaqmx.Task() as task:
            ci_chan = task.ci_channels.add_ci_count_edges_chan(
                "Dev1/ctr1", 
                edge=Edge.RISING,
                initial_count=0
            )
            ci_chan.ci_count_edges_term = "/Dev1/100kHzTimebase" 
            task.triggers.pause_trigger.dig_lvl_src = "/Dev1/PFI14" 
            task.triggers.pause_trigger.dig_lvl_when = Level.LOW 
            task.triggers.pause_trigger.trig_type = TriggerType.DIGITAL_LEVEL 
            t_el = 0.
            c_prev = 0
            t_init = time.time()
            task.start()
            while True:
                count = task.read()
                #c_acc += count
                t_el = time.time() - t_init
                #print('elapsed time: {}, \tcount: {}'.format(t_el,c_acc))
                print('elapsed time: {}, \ttimebase count: {}, \tdiff: {}'.format(t_el,count,count-c_prev))
                c_prev = count
                time.sleep(2.)
    print('starting timebase counter...')
    threading.Thread(target=_run_timebase_counter).start()

    def _run_gate_counter():
        with nidaqmx.Task() as task2:
            ci_chan = task2.ci_channels.add_ci_count_edges_chan(
                "Dev1/ctr2", 
                edge=Edge.RISING,
                initial_count=0
            )
            ci_chan.ci_count_edges_term = "/Dev1/PFI14" 
            t_el = 0.
            c_prev = 0
            t_init = time.time()
            task2.start()
            while True:
                count = task2.read()
                #c_acc += count
                t_el = time.time() - t_init
                #print('elapsed time: {}, \tcount: {}'.format(t_el,c_acc))
                print('elapsed time: {}, \tgate count: {}, \tdiff: {}'.format(t_el,count,count-c_prev))
                c_prev = count
                time.sleep(2.)
    time.sleep(5.)
    print('starting gate counter...')
    threading.Thread(target=_run_gate_counter).start()

    #        co_chan = task2.co_channels.add_co_pulse_chan_time(
    #            "Dev1/ctr2",
    #            name_to_assign_to_channel='pulse_generator',
    #            units=TimeUnits.SECONDS,
    #            idle_state=Level.LOW,
    #            initial_delay=0.1, 
    #            low_time=0.1,
    #            high_time=0.2
    #        )
    #        #co_chan.co_pulse_term = counter_terminals[ci_channel] 
    #        co_chan.co_pulse_term = "/Dev1/PFI14"
    #        task2.timing.cfg_implicit_timing(
    #            sample_mode=AcquisitionType.CONTINUOUS,
    #            #sample_mode=AcquisitionType.FINITE,
    #            #samps_per_chan=1000
    #        )
    #        task2.start()
    #time.sleep(5.)
    #print('starting pulse generator task...')
    #threading.Thread(target=_run_pulse_gen).start()

    # now set up a gating task on the same terminal
    with nidaqmx.Task() as task3:
        gate_chan = task3.co_channels.add_co_pulse_chan_time(
            "Dev1/ctr0", 
            name_to_assign_to_channel='gate',
            units=TimeUnits.SECONDS,
            idle_state=Level.LOW,
            initial_delay=1., 
            low_time=4.,
            high_time=4.
        )
        gate_chan.co_pulse_term = "/Dev1/PFI14" 
        task3.timing.cfg_implicit_timing(
            sample_mode=AcquisitionType.FINITE,
            samps_per_chan=2
        )
        time.sleep(5.)
        print('starting gate task...')
        task3.start()
        gates_finished = False
        while not gates_finished:
            if gate_chan.co_pulse_done:
                gates_finished = True
        print('detected gate pulses finished, stopping gate task')
        task3.stop()

def test_ci_channel(device, channel, read_interval=2.):
    with nidaqmx.Task() as task:
        task.ci_channels.add_ci_count_edges_chan(
            f"{device}/{channel}",
            edge=Edge.RISING,
            initial_count=0
        )
        task.start()
        print('Counting on {}/{}. Ctrl-C to stop.'.format(device,channel))
        t_el = 0.
        c_acc = 0
        t_init = time.time()
        while True:
            count = task.read()
            c_acc += count
            t_el = time.time() - t_init
            print('elapsed time: {}, \tcount: {}'.format(t_el,c_acc))
            time.sleep(read_interval)
        
def reset_devices():
    system = System.local()
    for dev in system.devices:
        print('Resetting {}'.format(dev))
        dev.reset_device() 

def show_device_channels():
    system = System.local()
    for dev in system.devices:
        print(f"Device: {dev.name}")
        #print("  All channels:", list(dev.physical_channel_collection.channel_names))
        print("  Counter Input channels:", list(dev.ci_physical_chans.channel_names))
        print("  Counter Output channels:", list(dev.co_physical_chans.channel_names))
        print("  Analog Input channels:", list(dev.ai_physical_chans.channel_names))
        print("  Analog Output channels:", list(dev.ao_physical_chans.channel_names))
        print("  Digital Input lines:", list(dev.di_lines.channel_names))
        print("  Digital Input ports:", list(dev.di_ports.channel_names))
        print("  Digital Output lines:", list(dev.do_lines.channel_names))
        print("  Digital Output ports:", list(dev.do_ports.channel_names))

def show_device_terminals():
    system = System.local()
    for dev in system.devices:
        print(f"Device: {dev.name}")
        print("  Terminal names:")
        pprint.pprint(list(dev.terminals))

def test_devices():
    system = System.local()
    for dev in system.devices:
        print(f"Device: {dev.name}")
        result = dev.self_test_device()
        print("  Device test complete. Result: ", result)


