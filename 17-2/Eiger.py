"""
This module provides interfaces for an EPICS-driven Eiger 4M detector.
"""
import warnings
import time

import numpy as np

from bluesky.preprocessors import run_decorator
from bluesky.plan_stubs import mv
from bluesky.plan_stubs import trigger_and_read
from bluesky.plan_stubs import stage
from bluesky.plan_stubs import unstage
from bluesky.plan_stubs import sleep
from ophyd.areadetector.detectors import EigerDetector
from ophyd import Component as Cpt
from ophyd import EpicsSignal
from ophyd.areadetector.cam import CamBase
from ophyd.areadetector.plugins import HDF5Plugin
from ophyd.areadetector.trigger_mixins import SingleTrigger

class MyEigerCam(CamBase):
    acquire = Cpt(EpicsSignal, 'Acquire') 
    acquire_time = Cpt(EpicsSignal, 'AcquireTime')  
    acquire_period = Cpt(EpicsSignal, 'AcquirePeriod') 
    threshold_energy = Cpt(EpicsSignal, 'ThresholdEnergy')  
    threshold_energy_RBV = Cpt(EpicsSignal, 'ThresholdEnergy_RBV')  
    photon_energy = Cpt(EpicsSignal, 'PhotonEnergy')  
    num_images = Cpt(EpicsSignal, 'NumImages')  
    trigger_mode = Cpt(EpicsSignal, 'TriggerMode')  
    trigger_exposure = Cpt(EpicsSignal, 'TriggerExposure')  
    manual_trigger = Cpt(EpicsSignal, 'ManualTrigger')  
    num_triggers = Cpt(EpicsSignal, 'NumTriggers')  
    num_queued_arrays = Cpt(EpicsSignal, 'NumQueuedArrays')  
    wait_for_plugins = Cpt(EpicsSignal, 'WaitForPlugins')  
    acquire_busy = Cpt(EpicsSignal, 'AcquireBusy')  
    status_message = Cpt(EpicsSignal, 'StatusMessage_RBV')  
    detector_state = Cpt(EpicsSignal, 'DetectorState_RBV')  
    bit_depth_image = Cpt(EpicsSignal, 'BitDepthImage_RBV')  
    dead_time = Cpt(EpicsSignal, 'DeadTime_RBV')  
    count_cutoff = Cpt(EpicsSignal, 'CountCutoff_RBV')  
    num_images_counter = Cpt(EpicsSignal, 'NumImagesCounter_RBV')  
    array_counter = Cpt(EpicsSignal, 'ArrayCounter')  
    array_rate = Cpt(EpicsSignal, 'ArrayRate_RBV')  
    driver_version = Cpt(EpicsSignal, 'DriverVersion_RBV')  
    roi_mode = Cpt(EpicsSignal, 'ROIMode')  
    image_mode = Cpt(EpicsSignal, 'ImageMode')  
    SequenceId = Cpt(EpicsSignal, "SequenceId") 
    FWNamePattern = Cpt(EpicsSignal, "FWNamePattern")
    FWNImagesPerFile = Cpt(EpicsSignal, "FWNImagesPerFile")

    def variable_list(self, skip_lazy=True):
        print("Valid settings and current values:")
        valid_attrs = []

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=UserWarning)

            for attr in dir(self):
                try:
                    signal = getattr(self, attr)
                except Exception as outer_e:
                    if not skip_lazy:
                        print(f" - {attr}: <Error initializing: {outer_e}>")
                    continue

                if isinstance(signal, EpicsSignal):
                    try:
                        value = signal.get(timeout=1.0)
                    except Exception as e:
                        value = f"<Error reading: {e}>"

                    # Decode ASCII arrays to strings if possible
                    if isinstance(value, (list, np.ndarray)):
                        try:
                            value = ''.join(chr(int(v)) for v in value if 0 < int(v) < 128)
                        except Exception:
                            pass

                    print(f" - {attr}: {value}")
                    valid_attrs.append(attr)

        return valid_attrs

    def update_variables(self, **kwargs):
    """Update EPICS signal values for valid EpicsSignal attributes."""
        for key, value in kwargs.items():
            try:
               signal = getattr(self, key)
              if isinstance(signal, EpicsSignal):
                try:
                    signal.put(value)
                    print(f"Set {key} = {value}")
                except Exception as e:
                    print(f"Failed to set {key}: {e}")
            else:
                print(f"'{key}' is not an EpicsSignal; cannot set value.")
            except AttributeError:
                print(f"'{key}' is not a valid attribute of the camera.")
            except Exception as outer_e:
                print(f"Error accessing '{key}': {outer_e}")

class Eiger_SSRL(SingleTrigger, EigerDetector):
    cam = Cpt(MyEigerCam, 'cam1:')
    hdf1 = Cpt(HDF5Plugin, 'HDF1:')

def MyEigerDetector(prefix="BL172:eiger4M:", *, name="eiger") -> Eiger_SSRL :
    """Create a new Eiger_SSRL interface, set attributes, and return the device"""
    det = Eiger_SSRL(prefix, name=name)

    det.read_attrs = ["hdf1"]
    det.hdf1.read_attrs = []

    # Set directory where files will be saved
    det.hdf1.file_path.put("/data/eiger/")

    # Set file naming pattern (e.g., run number with zero-padded digits)
    det.hdf1.file_template.put("%s%s_%6.6d.h5")  # Usually "%s%s_%6.6d.h5"

    # Enable auto save and auto increment
    det.hdf1.auto_save.put(1)
    det.hdf1.auto_increment.put(1)

    det.configuration_attrs += ["cam.trigger_mode", "cam.num_images"]
    return det

# below this point: functions that operate the Eiger_SSRL class
# TODO: should these functions be class methods?
# TODO: should the type hints be "eiger: Eiger_SSRL"?

def get_eiger_config(eiger):
    print(f"\nname_pattern = {''.join(chr(c) for c in eiger.cam.FWNamePattern.get() if c != 0)}")
    print(f"data_directory = {eiger.hdf1.file_path.get()}")

    print(f"\nacquire_time = {eiger.cam.acquire_time.get()}")
    print(f"frame_time = {eiger.cam.acquire_period.get()}")

    print(f"\nimages = {eiger.cam.num_images.get()}")
    print(f"images_per_file = {eiger.cam.FWNImagesPerFile.get()}")

    print(f"\ntrigger = {eiger.cam.trigger_mode.get()}")
    print(f"ntriggers = {eiger.cam.num_triggers.get()}")

def eiger_set_fname(eiger, fname):
    eiger.cam.FWNamePattern.put(fname)
    return fname

def eiger_set_dir(eiger, dir_path):
    if dir_path is None:
        dir_path = eiger.hdf1.file_path.get()
    eiger.hdf1.file_path.put(dir_path)
    return dir_path

def eiger_set_frametime(eiger, frametime):
    eiger.cam.acquire_period.put(frametime)
    return frametime

def eiger_set_acqtime(eiger, acqtime):
    if acqtime is None or acqtime == 0:
        acqtime = eiger.cam.acquire_time.get()
    eiger.cam.acquire_time.put(acqtime)
    return acqtime

def eiger_set_nimages(eiger, nimages):
    if nimages is None or nimages == 0:
        nimages = eiger.cam.num_images.get()
    eiger.cam.num_images.put(nimages)
    return nimages

def eiger_set_nimages_per_file(eiger, nimages_per_file):
    if nimages_per_file is None or nimages_per_file == 0:
        nimages_per_file = 1000
    eiger.cam.FWNImagesPerFile.put(nimages_per_file)
    return nimages_per_file

def eiger_set_trigger_mode(eiger, trigger_mode):
    eiger.cam.trigger_mode.put(trigger_mode)
    return trigger_mode

def eiger_set_ntriggers(eiger, ntriggers):
    if ntriggers is None or ntriggers == 0:
        ntriggers = 1
    eiger.cam.num_triggers.put(ntriggers)
    return ntriggers

def eiger_set_image_mode(eiger, image_mode):
    eiger.cam.image_mode.put(image_mode)
    return image_mode

def set_int_trig(
    eiger: MyEigerDetector,
    fname: str,
    dir_path: str,
    acqtime: float,
    frametime: float,
    nimagesperfile: int,
    nimages: int,
    savemode: int = None
):
    # Set file name and data directory
    eiger.cam.stage_sigs["FWNamePattern"] = [ord(c) for c in fname] + [0]
    eiger.hdf1.stage_sigs["file_path"] = dir_path

    # Set acquisition parameters
    eiger.cam.stage_sigs["acquire_time"] = acqtime
    eiger.cam.stage_sigs["acquire_period"] = frametime
    eiger.cam.stage_sigs["num_images"] = nimages
    eiger.cam.stage_sigs["trigger_mode"] = 0  # Internal software trigger
    eiger.cam.stage_sigs["image_mode"] = 1  # Multiple
    eiger.cam.stage_sigs["num_triggers"] = 1
    eiger.cam.stage_sigs["array_callbacks"] = 1
    eiger.cam.stage_sigs["FWNImagesPerFile"] = nimagesperfile
    eiger.cam.stage_sigs["acquire"] = 1

    eiger.hdf1.stage_sigs["compression"] = "LZ4"
    eiger.hdf1.stage_sigs["file_write_mode"] = 1 # "Capture"
    eiger.hdf1.stage_sigs["file_template"] = "%s%s_%6.6d.h5"
    eiger.hdf1.stage_sigs["blocking_callbacks"] = "Yes"
    eiger.hdf1.stage_sigs["enable"] = 1
    eiger.hdf1.array_callbacks.put(1)
    eiger.hdf1.capture.put(1)
    eiger.hdf1.stage_sigs["file_name"] = fname
    eiger.hdf1.stage_sigs["num_capture"] = nimages  

# Set save mode
    if savemode is not None:
        eiger.hdf1.auto_save.put(savemode)


def set_ext_trig_burst(
    eiger: MyEigerDetector,
    fname: str,
    dir_path: str,
    acqtime: float,
    frametime: float,
    trigger_mode: str,
    burst_size: int,
    nimagesperfile: int,
    ntriggers: int,
    savemode: int = None
):
    # Set file name and data directory
    eiger.cam.stage_sigs["FWNamePattern"] = [ord(c) for c in fname] + [0]
    eiger.hdf1.stage_sigs["file_path"] = dir_path

    # Set acquisition parameters
    eiger.cam.stage_sigs["acquire_time"] = acqtime
    eiger.cam.stage_sigs["acquire_period"] = frametime
    nimages = burst_size * ntriggers
    eiger.cam.stage_sigs["num_images"] = nimages
    eiger.cam.stage_sigs["FWNImagesPerFile"] = nimagesperfile
    eiger.cam.stage_sigs["trigger_mode"] = 3 #  3 = Burst mode 
    eiger.cam.stage_sigs["image_mode"] = 1 # Multiple
    eiger.cam.stage_sigs["num_triggers"] = ntriggers

    eiger.hdf1.stage_sigs["compression"] = "LZ4"
    eiger.hdf1.stage_sigs["file_write_mode"] = "Capture"
    eiger.hdf1.stage_sigs["file_template"] = "%s%s_%6.6d.h5"
    eiger.hdf1.stage_sigs["blocking_callbacks"] = "Yes"
    eiger.hdf1.stage_sigs["num_capture"] = nimages
    eiger.hdf1.stage_sigs['capture'] = 1
    eiger.hdf1.stage_sigs["enable"] = 1
    eiger.hdf1.stage_sigs["array_callbacks"] = 1
    eiger.hdf1.stage_sigs["file_name"] = fname

    # Set save mode
    if savemode is not None:
        eiger.hdf1.auto_save.put(savemode)

def set_ext_trig_multi_scan(
    eiger: MyEigerDetector,
    fname: str,
    dir_path: str,
    acqtime: float,
    frametime: float,
    trigger_mode: str,
    images_per_point: int,
    nimagesperfile: int,
    npositions: int,
    savemode: int = None
):
    # Set file name and data directory
    eiger.cam.stage_sigs["FWNamePattern"] = [ord(c) for c in fname] + [0]
    eiger.hdf1.stage_sigs["file_path"] = dir_path

    # Set acquisition parameters
    eiger.cam.stage_sigs["acquire_time"] = acqtime
    eiger.cam.stage_sigs["acquire_period"] = frametime

    nimages = images_per_point * npositions
    eiger.cam.stage_sigs["num_images"] = nimages
    eiger.cam.stage_sigs["FWNImagesPerFile"] = nimagesperfile
    eiger.cam.stage_sigs["trigger_mode"] = 1 #  1 =  External trigger Enable
    eiger.cam.stage_sigs["image_mode"] = 2 # Continuous (accept multiple triggers)

    eiger.hdf1.stage_sigs["compression"] = "LZ4"
    eiger.hdf1.stage_sigs["file_write_mode"] = "Capture"
    eiger.hdf1.stage_sigs["file_template"] = "%s%s_%6.6d.h5"
    eiger.hdf1.stage_sigs["blocking_callbacks"] = "Yes"
    eiger.hdf1.stage_sigs["num_capture"] = nimages
    eiger.hdf1.stage_sigs['capture'] = 1
    eiger.hdf1.stage_sigs["enable"] = 1
    eiger.hdf1.stage_sigs["array_callbacks"] = 1
    eiger.hdf1.stage_sigs["file_name"] = fname

 
    # Set save mode
    if savemode is not None:
        eiger.hdf1.auto_save.put(savemode)

def ready_detector(
    eiger: MyEigerDetector,
    fname: str,
    dir_path: str,
    acqtime: float,
    frametime: float,
    nimages: int,
    trigger_mode: str,
    ntriggers: int,
    savemode: int = None,
):
    # Set file name and data directory
    eiger_set_fname(eiger, fname)
    eiger_set_dir(eiger, dir_path)

    # Set acquisition parameters
    eiger_set_acqtime(eiger, acqtime)
    eiger_set_frametime(eiger, frametime)
    eiger_set_nimages(eiger, nimages)
    eiger_set_trigger_mode(eiger, trigger_mode)
    eiger_set_ntriggers(eiger, ntriggers)

    # Set save mode
    if savemode is not None:
        eiger.hdf1.auto_save.put(savemode)
    get_eiger_config(eiger)

def eiger_arm(eiger):
    print("Arming Eiger detector...")
    eiger.cam.acquire.put(1, wait=True)
    print(f"Armed (Trigger Mode - {eiger.cam.trigger_mode.get()})")

def eiger_trigger(eiger, wait_for_input=False, wait_till_finished=True):
    acqtime = eiger.cam.acquire_time.get()
    nimages = eiger.cam.num_images.get()
    ntriggers = eiger.cam.num_triggers.get()

    if wait_for_input:
        input("Hit ENTER to trigger...")

    print(f"\nTriggering: {nimages} images, {acqtime:.3f}s/frame, {ntriggers} triggers")

    if eiger.cam.trigger_mode.get() == 1:
        print("External trigger ON")
    else:
        eiger.cam.trigger_mode.put(1)

    if wait_till_finished:
        total_time = acqtime * nimages + 1
        print(f"Waiting {total_time:.2f}s for acquisition to complete...")
        time.sleep(total_time)
        print("Acquisition finished.\n")

def eiger_disarm(eiger):
    print("Disarming Eiger detector ...")
    eiger.cam.acquire.put(0)

def eiger_transfer_last(eiger):
    print("Transferring last dataset...")
    time.sleep(2)
    print("Transfer complete.\n")

# High-Level Acquisition Plans
def arm_and_trigger(eiger, wait_for_input=False, wait_till_finished=True):
    eiger_arm(eiger)
    eiger_trigger(eiger, wait_for_input, wait_till_finished)
    eiger_disarm(eiger)
    eiger_transfer_last(eiger)


def eiger_acquire(eiger, fname, dir_path, acqtime, frametime, nimages, trigger_mode, ntriggers, savemode, wait_for_input=False):
    ready_detector(
        eiger,
        fname,
        dir_path,
        acqtime,
        frametime,
        nimages,
        trigger_mode,
        ntriggers,
        savemode
    )
    arm_and_trigger(eiger, wait_for_input)

def estart(eiger, cnt_time: float = 0.5):
    print("Starting continuous acquisition (streaming)...")

    # Save current values 
    saved_config = {
        'acqtime': eiger.cam.acquire_time.get(),
        'nimages': eiger.cam.num_images.get(),
        'trigger_mode': eiger.cam.trigger_mode.get(),
        'ntriggers': eiger.cam.num_triggers.get(),
    }

    # Disable saving (if applicable)
    if hasattr(eiger, 'savemode'):
        eiger.hdf1.auto_save.put(0)
          _eiger_wait_ready()

    # Set new values
    eiger_set_acqtime(eiger, cnt_time)
    eiger_set_nimages(eiger, 100)
    eiger_set_trigger_mode(eiger, 0)
    eiger_set_ntriggers(eiger, 1)

    eiger_arm(eiger)
    eiger_trigger(eiger, wait_for_input=False, wait_till_finished=True)

    return saved_config  # For use in estop

def estop(eiger, saved_config=None):
    print("Stopping streaming acquisition...")
    eiger_disarm(eiger)

    # Restore previous settings if available
    if saved_config:
        eiger_set_acqtime(eiger, saved_config.get('acqtime', 0.1))
        eiger_set_nimages(eiger, 1)
        eiger_set_trigger_mode(eiger, saved_config.get('trigger_mode', 0))
        eiger_set_ntriggers(eiger, saved_config.get('ntriggers', 1))

    get_eiger_config(eiger)

def eigerburst_ext(
    eiger: MyEigerDetector,
    fname: str,
    dir_path: str,
    acqtime: float,
    frametime: float,
    delay: float,
    nimages: int,
    trigger_mode: str,
    ntriggers: int,
    savemode: int
):
    ready_detector(
        eiger,
        fname,
        dir_path,
        acqtime,
        frametime,
        nimages,
        trigger_mode,
        ntriggers,
        savemode
    )

    time.sleep(1)
    eiger_arm(eiger)
    time.sleep(4)

    # Simulated delay generator trigger
    print(f"Setting delay generator delay to {delay:.5f} s")

    input("Press ENTER to trigger...")

    # Simulate motor move and shutter open
    print("Trigger ON")
    time.sleep(nimages * frametime + 2)

    eiger_disarm(eiger)
    time.sleep(2)
    eiger_transfer_last(eiger)

# Below this point: RunEngine-ready plans for orchestration of the Eiger.

@run_decorator()
def ext_trig_burst(det, burst_size, ntriggers=1):
    """
    Configure Eiger for a burst scan using external triggers at one fixed position.
    """

    total_images = burst_size * ntriggers

    # Stage detector
    yield from stage(det)

    # Wait for all external triggers to arrive
    print(f"Waiting for {ntriggers} external triggers...")
    yield from sleep(0.1)  # give time for triggers to arrive

    # Bluesky must still trigger+read once to complete the run
    yield from trigger_and_read([det])

    # Unstage detector (closes HDF5 file, etc.)
    yield from unstage(det)

@run_decorator()
def ext_trig_multi_scan(det, motor, positions, images_per_point=1):
    """
    Scan over positions, collecting multiple images per position
    using external triggering (one TTL pulse per image).
    """
    
    total_images = len(positions) * images_per_point

    yield from stage(det)
  
    image_counter = 0

    for pos in positions:
        yield from mv(motor, pos)

        for i in range(images_per_point):
            print(f"Waiting for trigger {i+1}/{images_per_point} at position {pos}")
            yield from sleep(0.01)  # Let hardware settle
            yield from trigger_and_read([det])
            image_counter += 1

    yield from unstage(det)

    print(f"Total images captured: {image_counter}")

