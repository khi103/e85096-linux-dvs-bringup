"""Compare one existing desktop session with an attended DC-only boot. No power operations."""
import json
import re
import subprocess

import acm
import desktop_evidence as desktop
import observe_ov
from profile_dtb import need
from sensor_report import classifications

WIRED_BOOT='52480823c121e3a8b604013b9aded909507ef41db85cb30dd39c5eaac3e931d3'


def wired_source(generation):
    # READY 112 → ARMED 113 → STARTING 114 → LIVE 115 → STOPPED 116.
    # Any later icon cycle in this boot adds STARTING, LIVE and STOPPED.
    need(type(generation) is int and 116<=generation<2**32-3 and
         (generation-116)%3==0,'wired stop generation')
    return 'power' if generation==116 else 'icon'


def windows():
    return '\n'.join(observe_ov.local_script().splitlines()[:6])+r'''
$target=Join-Path $d "Open-E850-Auto.ps1"
if(((Get-Item $target).Attributes -band [IO.FileAttributes]::ReparsePoint) -or
   (Get-FileHash $target).Hash -ne "5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10"){throw "auto"}
$view=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if($view.Count -ne 1 -or !$view[0].Responding){throw "viewer"}
$peer=@(Get-NetTCPConnection -State Established -OwningProcess $view[0].Id -RemoteAddress 127.0.0.1 -RemotePort 15990)
$listen=@(Get-NetTCPConnection -State Listen -LocalPort 15990)
if($peer.Count -ne 1 -or $listen.Count -ne 1 -or $listen[0].LocalAddress -ne "127.0.0.1"){throw "forward"}
$tunnel=Get-CimInstance Win32_Process -Filter ("ProcessId="+$listen[0].OwningProcess)
$client=Get-CimInstance Win32_Process -Filter ("ProcessId="+$view[0].Id)
$owner=Get-CimInstance Win32_Process -Filter ("ProcessId="+$tunnel.ParentProcessId)
$matched=($owner.Name -eq "powershell.exe" -and $owner.CommandLine -like ("*"+$target+"*") -and
  $owner.CommandLine -match '(?:^|\s)-AutoConnect(?:\s|$)' -and $client.ParentProcessId -eq $owner.ProcessId -and
  $tunnel.ExecutablePath -eq "$env:WINDIR\System32\OpenSSH\ssh.exe")
[pscustomobject]@{
    auto=[bool]$matched
    start=[string]$owner.CreationDate.ToUniversalTime().Ticks
    view=[string]$client.CreationDate.ToUniversalTime().Ticks
    tunnel=[string]$tunnel.CreationDate.ToUniversalTime().Ticks
    acm=[bool]([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
} | ConvertTo-Json -Compress
'''


def host(out,dc):
    script=windows()
    acm.save(out,'viewer.ps1',script.encode())
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                          capture_output=True,timeout=22)
    acm.save(out,'viewer.out',result.stdout)
    acm.save(out,'viewer.err',result.stderr)
    need(not result.returncode and not result.stderr,'viewer receipt')
    row=json.loads(result.stdout)
    ids=subprocess.check_output(['usbipd.exe','list'],timeout=12).split(b'Persisted:')[0]
    devices=re.findall(rb'(?mi)^\s*\d+-[\d.]+\s+([0-9a-f]{4}:[0-9a-f]{4})\s+',ids.lower())
    row.update(usb=devices.count(b'1d6b:0104'),uart=devices.count(b'0403:6001'))
    need(row['auto'] is True and row['acm'] is (not dc) and
         row['usb']==row['uart']==int(not dc),'check viewer launcher and cables')
    return row


LINK=desktop.DISPLAY.split('x=C.CDLL(')[0]+r'''
need(identity()==BOOT,'network boot')
routes=[line.split() for line in read('/proc/net/route').splitlines()[1:]]
default=[r[0] for r in routes if r[1]=='00000000' and r[7]=='00000000' and int(r[3],16)&1]
need(default==['wlan0'] and read('/sys/class/net/wlan0/carrier')=='1','wireless route')
udc=read('/sys/class/udc/13600000.dwc3/state')
'''

READ=LINK+r'''
need(udc==('not attached' if DC else 'configured'),'USB device state '+udc)
'''

READY=READ+r'''
need(not DC and read('/sys/module/is_cis_s5krc1s/parameters/dvs_status')=='0 0 0000 0' and
     read('/sys/module/fimc_is/parameters/e850_csi_crc_count')=='0','not a passive camera')
need(identity()==BOOT,'ready boot changed')
print(json.dumps(dict(route=default,usb=udc,uptime=int(float(read('/proc/uptime').split()[0])))))
'''

READ+=r'''
counts=json.loads(panel.control('counters'))
need(identity()==BOOT and counts['boot']==BOOT,'counter boot')
print(json.dumps(dict(counters=counts,route=default,usb=udc)))
'''

REFERENCE=LINK+r'''
speed=read('/sys/class/udc/13600000.dwc3/current_speed')
crc=read('/sys/module/fimc_is/parameters/e850_csi_crc_count')
need(crc=='0','CSI CRC')
counts=json.loads(panel.control('counters'))
need(identity()==BOOT and counts['boot']==BOOT and
     read('/sys/class/udc/13600000.dwc3/state')==udc,'counter boot or USB changed')
print(json.dumps(dict(counters=counts,route=default,usb=udc,speed=speed,crc=crc)))
'''


def validate(d,boot,release,generation,dc):
    need(d['route']==['wlan0'] and d['usb']==('not attached' if dc else 'configured'),'network or USB')
    if not dc and boot==WIRED_BOOT:
        return session(d['counters'],boot,release,generation,'STOPPED',wired_source(generation))
    return session(d['counters'],boot,release,generation,'LIVE' if dc else 'STOPPED',
                   'power' if dc else 'icon')


def current_session(data,boot,release):
    """Document a cable-free observation. It alone cannot establish how the board booted."""
    need(data['usb']=='not attached','USB still indicated')
    return wireless_counts(data,boot,release)


def wireless_counts(data,boot,release):
    s=data['counters']
    need(data['route']==['wlan0'] and
         type(s['generation']) is int and 97<=s['generation']<2**32 and
         s.get('view_us')==30000 and 'card' in s,'current wireless session')
    return session(s,boot,release,s['generation'],s['phase'],s['source'])


def next_power(before,boot,release):
    previous=before['counts']
    need(before['action']=='wifi-reference' and before['ok'] is True and before['crc']=='0' and
         before['usb'] in ('configured','suspended','not attached') and
         before['boot']==previous['boot']!=boot and before['release']==previous['release']==release
         and before['generation']==previous['generation'] and before['pc']['auto'] is True
         and before['pc']['usb']==before['pc']['uart']==0 and before['pc']['acm'] is False,
         'need an earlier wireless session')
    wireless_counts(dict(counters=previous,route=before['route']),before['boot'],release)
    # An active session must first stop. Then ARMED, STARTING and LIVE.
    return before['generation']+3+int(previous['phase']=='LIVE')


def session(s,boot,release,generation,phase,source):
    need(phase in ('LIVE','STOPPED') and source in ('power','icon'),'stream type')
    need(s['boot']==boot and s['release']==release and s['generation']==generation and
         s['phase']==phase and s['source']==source and
         s['start']==generation-(1 if phase=='LIVE' else 2),'wrong session')
    interval=s.get('view_us',60000)
    need(interval in (30000,60000) and 5000<=s['peak']<76000 and 0<s['gap']<800 and 0<=s['queue']<56 and
         s['rows']==s['buffers']*128 and s['buffers']>=16 and min(s['on'],s['off'])>0 and
         s['windows']==s['elapsed_us']//60000 and 0<s['shown']<=s['elapsed_us']//interval and
         s['preferred'] in ('CPU','Mali') and s['gpu']>=s['compared']>=7,'live counters')
    classifications(s)
    return s


def reconnected(before,after):
    need(before['auto'] is after['auto'] is True and before['start']==after['start'] and
         all(int(after[k])>int(before[k]) for k in ('view','tunnel')),'not the same automatic launcher')


def progress(before,after):
    need(all(before[k]==after[k] for k in ('boot','generation','release','source','start')) and
         all(before[k]<after[k] for k in ('buffers','elapsed_us','on','off','shown','compared')) and
         after['phase']==before['phase']=='LIVE','no fresh sensor and display proof')
