"""ARM64 userspace test of the image's generated event stream. No real devices."""
import gzip,sys,platform
import tkinter
assert tkinter.TkVersion==8.6
from pathlib import Path
from types import SimpleNamespace
app=Path(sys.argv[1]).resolve()/'opt/e850-dvs'
sys.path.insert(0,str(app))
import decoder, pipeline, motion, boot, device_health, selector, protection
assert platform.machine()=='aarch64' and sys.version_info[:2]==(3,11)
assert len(device_health.BOOT_FILES)==3 and len(selector.BLOCKED)==5
lib=decoder.native()
decoder.scrub_check(lib)
engine=pipeline.Engine(lib,SimpleNamespace(check=lambda:None),True)
shown=0
with gzip.open(app/'samples.gz','rb') as src:
    for _ in range(pipeline.REPLAY_TOTALS['buffers']):
        for record,pixels in engine.feed(src.read(decoder.DMA)):
            shown+=1
            assert len(pixels)==480*360 and record['us']==shown*60000
    assert not src.read(1)
result=engine.summary()
assert all(result['counters'][n]==v for n,v in pipeline.REPLAY_TOTALS.items())
assert engine.decoder.verified() and result['windows']==shown==192 and result['inferences']==56
assert set(motion.LABELS)<=set(engine.seen)
print("AARCH64_SYNTHETIC_OK",result['counters']['buffers'],shown,result['inferences'],len(motion.LABELS))
