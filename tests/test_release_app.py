"""Archive verification on the host. No USB, serial, SSH or device writes."""
import argparse
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import release_app as app


def reject(call):
    try:
        call()
    except (OSError,ValueError):
        return
    raise AssertionError('unverified input accepted')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--delivery',type=Path)
    args=p.parse_args()
    pins=app.expected()
    assert set(pins)=={'install','replay'}
    assert len(set(x for row in pins.values() for x in row))==4
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        child=tmp/'child'
        child.mkdir()
        assert app.normalized(child/'..')==tmp
        link=tmp/'indirect'
        link.symlink_to(tmp,target_is_directory=True)
        reject(lambda:app.normalized(link))
        reject(lambda:app.normalized(link/'..'))
        (tmp/'events.so').symlink_to(tmp/'missing')
        reject(lambda:app.native(tmp))
        reject(lambda:app.verified(tmp/'missing'))
        archive=tmp/'test.zip'
        for row in (b'',b'PK\x03\x04',b'wrong'):
            archive.write_bytes(row)
            reject(lambda:app.verified(archive))
        if args.delivery:
            for kind,count in [('install',25),('replay',15)]:
                file=args.delivery/(kind+'.zip')
                entries=app.verified(file,kind)
                assert len(entries)==count
                assert set(app.bundle.COMMON).issubset(entries)
                assert ('boot.py' in entries)==(kind=='install')
                assert ('trial.py' in entries)==(kind=='replay')
                assert (any(k.endswith('.ko') for k in entries))==(kind=='install')
                assert app.bundle.archive(kind,entries)==(file.read_bytes(),pins[kind][1])
                reject(lambda:app.verified(file,'replay' if kind=='install' else 'install'))
                fake=tmp/kind
                fake.symlink_to(file.absolute())
                reject(lambda:app.verified(fake,kind))
                changed=bytearray(file.read_bytes())
                changed[-5]^=1
                archive.write_bytes(changed)
                reject(lambda:app.verified(archive,kind))
    print('APPLICATION_HOST_OK pinned=2 invalid=7 archives_checked='+str(2 if args.delivery else 0))


if __name__=='__main__':
    main()
