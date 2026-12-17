"""Run generated events on the unchanged OV boot from a private tmpfs directory."""
import json
import os
from pathlib import Path
import re
import sys
import threading

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
from device_health import boot_id, need
import pipeline
import selector


def main():
    need(os.getuid()==0 and sys.flags.isolated and sys.flags.dont_write_bytecode
         and sys.argv[1:]==[boot_id()] and HERE.parent==Path('/run')
         and re.fullmatch(r'e850-dvs-check-[0-9a-f]{16}',HERE.name),'trial context')
    os.umask(0o077)
    selector.safe(HERE,0o755)
    selector.safe(HERE/'private',0o700)
    policy=json.loads((HERE/'policy.json').read_bytes())
    need(set(policy)=={'notes','fault','benign'} and not list(HERE.glob('*.ko')),'OV policy')
    pipeline.replay(boot_id(),policy,HERE/'private',HERE/'samples.gz',threading.Event())


if __name__=='__main__':
    main()
