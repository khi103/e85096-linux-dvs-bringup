"""Create a disclosure-limited chronology. Never copy arbitrary UART line content."""
import argparse
from pathlib import Path
import re
import stat
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'runtime')]
import baseline
import device_health
import hardware_trial
import uart_text

# Match a small collection of fixed events. Never pass through a free text field.
MARKERS=(
    (b'U-Boot 2026.01-dirty','U-Boot 2026.01-dirty'),
    (b'Starting kernel ...','Starting kernel ...'),
    (b'Linux version '+baseline.REL.encode(),'Linux version '+baseline.REL),
    (b'Kernel command line: ','Kernel command line SHA-256 '+device_health.OV_ARGS),
    (b'dwmmc_exynos 12100000.dwmmc0: Unexpected interrupt latency','dwmmc0 Unexpected interrupt latency'),
    (b'mmc0: new HS400 Enhanced strobe MMC card','mmc0 HS400 Enhanced strobe'),
    (b'EXT4-fs (mmcblk0p24): mounted filesystem without journal. Opts: noload','EXT4 mmcblk0p24 noload'),
    (b'EXT4-fs (mmcblk0p24): re-mounted. Opts:','EXT4 mmcblk0p24 re-mounted'),
    (b'E850_TMU_INIT COMPLETE read-only','E850_TMU_INIT COMPLETE read-only'),
    (b'E850_DVS_PROFILE sha256=','E850_DVS_PROFILE'),
    (b'E850_CAMERA_CORE_READY','E850_CAMERA_CORE_READY'),
    (b'E850_CAMERA_SENSOR_READY device_id=1','E850_CAMERA_SENSOR_READY device_id=1'),
    (b'sensor_module_probe(S5KRC1S)','S5KRC1S probe'),
    (b'E850_DVS_PORT_READY device_id=1 sensor=42','E850_DVS_PORT_READY device_id=1 sensor=42'),
    (b'sensor_module_probe(0)','sensor_module_probe(0)'),
    (b'E850_DVS_CIS_BOUND port=1 addr=10 no transfer','E850_DVS_CIS_BOUND port=1 addr=10 no transfer'),
)


def timeline(data):
    if not 1<=len(data)<=4000000:
        raise ValueError('capture size')
    hardware_trial.uart_proof(data)
    order=[token for token,_ in MARKERS[:4]]+[MARKERS[8][0]]
    if any(data.count(key)!=1 for key in order) or sorted(order,key=data.index)!=order:
        raise ValueError('incomplete or unordered boot markers')
    rows=data.splitlines()
    result=['# E850-96 UART 수신 기록','',
            'J5 FTDI에서 115200 8N1로 수신했다. 보드로 전송한 문자는 없다. '
            '원문은 비공개로 두고, 확인한 항목과 숫자만 뽑았다. '
            '시각은 커널 시작 이후 초 단위이며 전원 버튼을 누른 시각은 포함하지 않는다.','',
            f'- 수신량 {len(data):,}바이트, 줄 {len(rows):,}개, NUL 바이트 {data.count(bytes(1))}개',
            '- 원본 SHA-256 '+baseline.sha(data),'',
            '| 원본 줄 | 커널 시각(초) | 확인 항목 |','| --- | --- | --- |']
    for idx,row in enumerate(rows,1):
        m=re.match(rb'^\[ *([0-9]{1,7}\.[0-9]{6})\]',row)
        t=m[1].decode() if m else '—'
        for token,entry in MARKERS:
            if token in row:
                result.append(f'| {idx} | {t} | {entry} |')
        match=re.search(rb'E850_TMU_INIT zone=(LITTLE0|LITTLE1|G3D) [^\n]*?cached_temp=([0-9]+)',row)
        if match:
            result.append(f'| {idx} | {t} | {match[1].decode()} {int(match[2])}°C |')
    if baseline.sha(data)==uart_text.WIRE:
        result[2:2]=['[시간 순서대로 읽기 · 2,455줄](dvs-power-20261218.txt) · '
                     '[이어지는 실제 수신 확인](../REPORT_EVIDENCE_KO.md#촬영이-멈춘-뒤의-기동과-분석-대기열)','',
                     '첫 두 줄은 비어 있다. 3번째 줄이 U-Boot, 39번째 줄부터 커널 경과 시간이다. '
                     '원문에 섞인 NUL과 터미널 제어문자를 정리하고 이름, 네트워크 값, 프로세스 정보 등을 제외했다. '
                     '원본 1·1123·1124·1128·1129번째 줄에 NUL이 있었다. 사라진 문자를 추정해 채우지 않았다.','',
                     '이 기록의 끝인 47.143079초는 마지막으로 수신한 커널 시각이다. 당시 수신 도구가 '
                     'U-Boot를 감지하고 56초가 지나 저장을 끝냈다. 같은 부팅의 가동 64초에 Wi-Fi로 '
                     '실제 수신을 확인했다. 이 확인은 UART 기록에 이어 붙이지 않았다.','']
    return '\n'.join(result)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt',type=Path,help='private directory created by --listen-boot')
    parser.add_argument('sha256')
    args=parser.parse_args()
    print(receipt(args.receipt,args.sha256),end='')


def receipt(path,digest):
    folder=path.absolute()
    if (folder.parent!=HERE.parent/'evidence-private' or
        not re.fullmatch(r'run-listen-boot-[a-z0-9_]{8}',folder.name)):
        raise ValueError('unexpected receiver directory')
    err=folder/'receiver.err'
    if (err.resolve(strict=True)!=err or not stat.S_ISREG(err.lstat().st_mode)
            or err.stat().st_size!=0):
        raise ValueError('UART receiver reported an error')
    return timeline(baseline.check_file(folder/'serial.uart',digest))


if __name__=='__main__':
    main()
