import nidaqmx
from nidaqmx.system import System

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

def test_device():
    system = System.local()
    for dev in system.devices:
        print(f"Device: {dev.name}")
        result = dev.self_test_device()
        print("  Device test complete. Result: ", result)


