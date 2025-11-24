import pathlib

from bluesky import RunEngine
from bluesky.callbacks.tiled_writer import TiledWriter
from bluesky.callbacks.best_effort import BestEffortCallback
from tiled.client import from_uri
from apstools.callbacks import NXWriter

def setup_runengine_with_callback():
    RE = RunEngine()
    bec = BestEffortCallback()
    RE.subscribe(bec)
    return RE

def subscribe_tiled_to_runengine(RE,tiled_uri,tiled_api_key):
    try:
        #catalog_client = from_uri("http://localhost:8000", api_key="3175584d66321e4c3baf04d6b15a0cac5c6a6047")
        catalog_client = from_uri(
            tiled_uri, 
            api_key=tiled_api_key
        )
        print("Connected to Tiled native catalog at {}".format(tiled_uri))
        tw = TiledWriter(catalog_client)
        RE.subscribe(tw)
        return catalog_client
    except Exception as e:
        raise RuntimeError("No working data catalog could be established. Tiled server must be running.") from e

def subscribe_nxwriter_to_runengine(RE,h5_path):
    h5_file = pathlib.Path(h5_path)
    nxwriter = NXWriter()
    RE.subscribe(nxwriter.receiver)
    nxwriter.file_name = str(h5_file)
    nxwriter.warn_on_missing_content = False
    return nxwriter

