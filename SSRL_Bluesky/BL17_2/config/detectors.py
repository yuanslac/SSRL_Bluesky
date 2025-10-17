from ...detectors import MyEiger 

def init_BL172_detectors(eiger_prefix='BL172:eiger4M:'):
    # Instantiate and return Eiger detector
    eiger = MyEiger(prefix=eiger_prefix, name='eiger')
    eiger.wait_for_connection(timeout=1)
    print(f"Eiger detector initialized successfully.")
    return eiger

eiger = init_BL172_detectors()

