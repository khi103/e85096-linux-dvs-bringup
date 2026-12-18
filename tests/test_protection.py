"""No physical sensor, /dev/kmsg, power, systemd, or serial access."""
from io import BytesIO
import re
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import protection as p
from device_health import thermal

POLICY=dict(fault=r'SError|E850_CORE STOP',benign=r'\bdpm: run \[default\] at \[el1_serror\]\s*$')
GOOD=[
    'E850_DVS_POWER enabled=1',
    'E850_DVS_CIS op=0 state=1',
    'E850_DVS_CIS op=1 state=2',
    'E850_DVS_CIS op=2 state=3',
    '[@][0][G:SS1]bufs: 08, init : 1, asyn: 0, skip: 1, sync : 3',
    '[@][0][CSI1] settle(8192x128@30) = 12, speed(1600 Mbps), 2 lane, potf(0), otf_batch(1), hw_fcount(0)',
    '[@][0][CSI1][VC0] DMA format(2a) (size: 8192, 128)',
    'E850_DVS_CIS op=3 state=4',
    '[@][0][CSI1][VC0][F1] DMA off [8/0/0]',
    '[@][0][CSI1][VC0][F2] DMA on [7/1/0]',
    '[@][0][G:SS1][WRN]shot mismatch(8 != 7)',
    '[@][0][CSI1][VC0][F28] DMA off [0/0/0]',
    'E850_DVS_CIS op=4 state=5',
    'E850_DVS_POWER enabled=0',
]


def records(messages,order=True):
    stream=BytesIO()
    r=p.Records(POLICY,stream)
    r.last=11
    for seq,msg in enumerate(messages,12):
        if order and seq==23:
            r.draining=True
        row=f'6,{seq},10000,-;{msg}\n'.encode()
        r.accept(row)
    assert stream.getbuffer().nbytes==r.total
    return r


def rejects(fn,match):
    try:
        fn()
    except RuntimeError as e:
        assert match in str(e), (match,e)
    else:
        raise AssertionError('accepted '+match)


def handover():
    archive=[f'6,{n},200,-;checked\n'.encode() for n in range(3169,3561)]
    tail={3561:'[@][0][G:SS1][F984][ERR] NDONE(6, EF)',
          3586:'[@][1][V114][WRN]stream off : queued buffer is not empty(R0, P0, C7)',
          3592:'E850_DVS_POWER enabled=0',3596:'[@][0][SS1:V] is_ssx_video_close(0):0'}
    end=[f'6,{n},300,-;{tail.get(n,"other")}\n'.encode() for n in range(3561,3598)]
    def check(data):
        stream=iter(data)
        def pull():
            row=next(stream,None)
            if isinstance(row,BaseException):raise row
            if row is None:raise BlockingIOError()
            return row
        return p.match_tail(archive,3169,pull,re.compile('fatal'),re.compile('benign'))
    assert check([b'6,3168,199,-;old\n']+archive+end)==(3597,sum(map(len,end)))
    assert check([BrokenPipeError()]+archive+end)==(3597,sum(map(len,end)))
    rejects(lambda:check(archive+[BrokenPipeError()]+end),'rotation')
    rejects(lambda:check([BrokenPipeError()]*9+archive+end),'rotation')
    rejects(lambda:check([BrokenPipeError()]+archive[1:]+end),'gap')
    rejects(lambda:check(archive[1:]+end),'gap')
    rejects(lambda:check([archive[0].replace(b'checked',b'corrupt')]+archive[1:]+end),'overlap')
    rejects(lambda:check(archive+end[:22]),'no complete')
    rejects(lambda:check(archive+end[1:]),'gap')
    rejects(lambda:check(archive+[end[0].replace(b'984',b'985')]+end[1:]),'teardown')
    rejects(lambda:check(archive+end+[b'6,3598,400,-;NDONE(6, EF)\n']),'unreviewed')
    rejects(lambda:check(archive+end+[b'6,3598,400,-;CSIS_ERR_IRQ\n']),'protection')
    print('HANDOVER_MOCK_PASS overlap=392 rotation=1 negative=10')


def main():
    handover()
    r=records(GOOD)
    warning='[@][WRN][CSIS1] start/end overlapped'
    def inject(msg=warning,priority=4,lines=GOOD[:10]):
        log=records(lines)
        log.accept(f'{priority},{log.last+1},20000,-;{msg}\n'.encode())
        return log
    combined=inject()
    assert combined.summary()['combined_irqs']==1 and warning.encode() in combined.output.getvalue()
    for msg in ('CSIS_ERR_CRC_XXX','[@][WRN][CSIS1] Lost end interrupt',
                '[@][WRN][CSIS1] Lost start interrupt','[@][0][G:SS1][F430][ERR] NDONE(4, EF)'):
        rejects(lambda:combined.accept(f'4,{combined.last+1},21000,-;{msg}\n'.encode()),'kernel stop')
    for msg in (warning+' extra',warning.replace('CSIS1','CSIS0'),warning+' CRC error'):
        rejects(lambda:inject(msg),'kernel stop')
    for lines in ([],GOOD[:9],GOOD):
        rejects(lambda:inject(lines=lines),'kernel stop')
    rejects(lambda:inject(priority=3),'kernel stop')
    assert r.power==[1,0] and r.transitions==[[i,i+1] for i in range(5)]
    assert r.format==1 and r.settle==12 and r.group and r.shot_gaps==1
    assert r.dma==[[2,'on'],[28,'off']]
    rejects(lambda:r.accept(b'6,27,10001,-;gap\n'),'kernel gap')
    rejects(lambda:r.accept(b'0,26,10001,-;unrecognized\n'),'kernel stop')
    rejects(lambda:records(GOOD,False),'premature')
    cases=[(1,'op=0','op=3','state order'),(4,'08','04','SS1 group'),(5,'1600','1500','PHY'),
           (6,'2a','2b','RAW8'),(6,'128','127','RAW8'),(9,'F2','F4','DMA start'),
           (9,'7/1/0','7/2/0','queue depth'),(8,'CSI1','CSI0','source'),(10,'SS1','SS2','shot'),
           (13,'enabled=0','enabled=1','rail')]
    for ix,a,b,expected in cases:
        copy=GOOD.copy()
        copy[ix]=copy[ix].replace(a,b)
        rejects(lambda:records(copy),expected)
    bad=('CSIS_ERR_CRC_XXX','CSIS line overflow','E850_DVS_STOP cis op=0',
         'wq_csis_dma is being delayed','SysMMU Page fault','NDONE(1, E0)',
         'SError: asynchronous','Unexpected interrupt latency','PMIC thermal 120C IRQ',
         'BUCK[3] OCP IRQ','Kernel driver I/O error','already DMA enabled',
         'GPU power on failed','E850_CORE STOP','EXT4-fs error','DTP detected','firmware panic')
    for msg in bad:
        rejects(lambda:records([msg]),'kernel stop')
    records(['dpm: run [default] at [el1_serror]'])
    busy=''.join(f'cpu{i} {10+i} 0 10 80 0 0 0 0 0 0\n' for i in range(8))
    v=p.cpu_times(busy)
    assert p.cpu_load(v,[(a+100,b+i*10) for i,(a,b) in enumerate(v)])==list(range(100,20,-10))
    assert p.cpu_load(v,v)==[None]*8
    rejects(lambda:p.cpu_times(busy.split('cpu7')[0]),'per-core')
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        for i,key in enumerate(('G3D','LITTLE0','LITTLE1')):
            z=root/('thermal_zone'+str(i))
            z.mkdir()
            (z/'mode').write_text('enabled')
            (z/'type').write_text(key+'_THERMAL')
            (z/'temp').write_text('75999')
        assert max(thermal(root).values())==75999
        for val in ('76000','77000','10000','0'):
            (z/'temp').write_text(val)
            rejects(lambda:thermal(root),'temperature STOP')
        (z/'temp').write_text('39000')
        (z/'mode').write_text('disabled')
        rejects(lambda:thermal(root),'temperature STOP')
        with patch.object(p,'MODULE',root), patch.object(p,'CIS',root/'cis'):
            for stage in range(6):
                p.CIS.write_text(f'{stage} 0 0000 {int(stage==4)}')
                assert p.cis()==stage
            for line in ('6 -5 3000 0','4 0 0000 0','0 0 1234 0'):
                p.CIS.write_text(line)
                rejects(p.cis,'CIS stop')
            base=root/'fimc_is/parameters'
            base.mkdir(parents=True)
            for key,v in p.PARAMETERS.items():
                q=base/('e850_csi_'+key)
                q.write_text(v)
                q.chmod(0o444)
            p.csi()
            q=base/'e850_csi_crc_count'
            q.chmod(0o644)
            rejects(p.csi,'CSI protection')
            q.write_text('1')
            q.chmod(0o444)
            rejects(p.csi,'crc_count')
    print('PROTECTION_FIXTURES_PASS transitions=14 malformed=10 kernel_faults=17 thermal_boundary=76000')


if __name__=='__main__':
    main()
