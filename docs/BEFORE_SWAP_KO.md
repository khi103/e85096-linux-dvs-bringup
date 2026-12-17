# OV5647을 연결한 채 DVS 교체 준비하기

**현재 판정은 교체 보류다.** OV5647으로 원격 접속을 확인했다. 아래 2~4단계를 실물에서 확인할 때까지 OV5647과 원래 리본을 유지한다. DVS가 이미 연결되어 있으면 기본 POWER 부팅을 시도하지 않는다.

## 1. 기존 시스템을 기준으로 잡기

1. 원래 OV5647과 케이블이 맞고 CN4가 잠긴 상태에서 시작한다. 이미 부팅된 보드는 재시작하지 않는다. 같은 보드에 두 대화나 터미널이 동시에 접속하지 않도록 한다.
2. Windows PC를 기존 유선망과 로그인 상태로 유지한다. J1 Micro USB는 Windows의 ACM 복구 콘솔이다. 별도 [J5 UART1](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=15)은 기존 1.8 V FTDI의 GND·TX·RX만 쓴다. VCC를 연결하지 않는다. UART 수신은 WSL에서 한 제어기만 담당한다. PuTTY와 Minicom을 따로 열지 않는다.
3. 카메라 앱과 파일 전송을 닫는다. 보드의 원격 Xfce 화면이 뜨면 온도, 부팅 상태, 저장소, 카메라 절전과 원격 접속 서비스를 확인한다. PC에서 장치가 보이는 것과 실제 복구 명령이 통하는 것은 별도로 확인한다.

기존 실습 PC의 WSL에서만 사용하는 읽기 전용 확인 명령이다. 첫 줄은 정적 검사, 둘째는 PC 상태, 셋째는 기존 SSH 설정으로 현재 OV5647 보드를 조회한다. 직렬 포트를 열거나 보드에 파일을 설치하지 않는다. 인증 정보는 저장소에 넣지 않는다.

```bash
cd ~/soc-project/e85096-linux-dvs-bringup
python3 -IB tools/observe_ov.py --check
python3 -IB tools/observe_ov.py --pc
python3 -IB tools/observe_ov.py --ov
```

마지막 행의 `OV_SNAPSHOT`에서 온도는 천분의 1°C 단위다. 이 PC는 `e850-access.service`가 SSH를 제공한다. 기본 `ssh.service`가 inactive일 수 있다. 종료 코드가 0이어도 아래의 교체 준비가 끝났다는 뜻으로 해석하지 않는다.

## 2. 원본과 복구 수단 보존

- [기준 파일 목록](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/boot-files.tsv)을 기준으로 Image, OV5647 DTB, 초기 RAM 파일의 전체 SHA-256을 확인한다. 이전 초기 RAM 복귀본도 별도로 확인한다. U-Boot 환경 두 사본과 GPT, boot 영역, 기본 서비스·네트워크·계정은 보존한다.
- FTDI 수신과 독점 사용, J1 복구 콘솔, 독립 SSH 관리 경로를 각각 검증한다. 정상 종료 확인 전에 전원 케이블을 빼지 않는다.
- 현재 [저장된 부팅 환경](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/platform/uboot-reference.txt)은 5초 후 OV5647로 진행한다. 이 시간에 키를 누르는 것만으로 교체를 허용하지 않는다.

이 PC에서 COM12의 기존 Linux 관리자 프롬프트가 유휴 상태일 때만 아래 검사를 사용한다. 별도 콘솔 창을 닫고 같은 부팅에서 생성한 SSH 결과 파일 경로를 `OV_SNAPSHOT`에 지정한다. 다른 부팅이나 대상이면 중단한다. 처음 두 단계의 실행 기록은 이력에 남겼다. 이미 확인된 부팅에서 같은 검사를 반복할 필요는 없다.

```bash
python3 -IB tools/check_board.py --check
python3 -IB tools/check_board.py --inspect "$OV_SNAPSHOT"
python3 -IB tools/check_board.py --inspect "$OV_SNAPSHOT" --integration
```

첫 명령은 PC에서 송신 형식만 확인한다. 둘째는 보드의 TMU, 전류 보호, 커널 로그, 저장 환경과 복귀본을 읽고 셋째는 서비스·GPU·라이브러리와 I²C 장치 등록만 조회한다. I²C 전송이나 주소 스캔은 없다. `--logs`는 원인 분석 전용이다.

## 3. OV5647을 유지한 채 교체 상황 재현

- [ ] UART 입력이 전혀 없어도 OV5647과 DVS의 센서 드라이버, ISP·RAW 프로그램과 카메라 아이콘이 뜨지 않는다. 자동 모듈 적재와 initramfs의 예비 경로도 확인한다.
- [ ] 별도 RAM 부팅에서 DT와 실제 적재 모듈이 일치하고 카메라 접근이 없다. 기존 TMU 3개, DVFS, 전류 보호, ITMON, 저장소, USB와 네트워크가 정상이다.
- [ ] 같은 구성으로 SSH 및 원격 Xfce가 복귀하고 정상 종료와 원래 OV5647 복귀 방법을 검증했다. 정상 종료 후 전원 분리가 필요할 때만 사용자에게 요청한다.
- [ ] DVS 전용 DTB, 현재 커널과 맞는 드라이버, CRC·드롭 감시, 유한 수신과 종료, 저장한 데이터의 해석과 표시를 준비했다. 센서에서 아직 측정하지 않은 항목은 따로 남긴다.

어느 단계에서든 76°C 이상, 유효하지 않은 온도, 보호 상태 미확인, 충돌·저장소·센서·CSI 오류가 발생하면 종속 작업을 멈춘다. 강제 재부팅, 자동 재시도, 보호 완화로 통과시키지 않는다.

## 4. 단안 DVS와 리본 확인

본체는 [CN4 15핀과 CSI 2레인](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=9)을 쓴다. [회로도 12쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=12)의 하부 접점과 핀 1 표시를 기준으로 한다. J4의 배선을 옮기지 않는다.

이 실습의 22핀→15핀 리본은 보드 뒤에서 CAMERA CN4를 볼 때 넓은 끝의 검은 보강판이 보이는 방향이다. 좁은 끝은 교수님이 제공한 상태에서 검은 보강판이 렌즈 쪽이다. 색만 보고 다른 리본에 일반화하지 않는다. 핀 1, 3.3 V와 GND, 리셋과 제어선의 대응을 확인한다. 비스듬한 삽입, 들뜬 잠금부, 접점 손상이 있으면 전원을 인가하지 않는다.

## 5. 교체 가능 판정 이후의 사용자 동작

1. 작업을 저장하고 정상 종료한다. 전원 종료 증거를 확인한다. 원격 화면이 닫히거나 COM 포트가 사라졌다는 사실만으로 판단하지 않는다.
2. DC, J1 USB, UART와 기타 급전 경로를 모두 분리하고 잔류 급전 가능성이 없음을 확인한다. 전원이 있는 동안 FPC를 만지지 않는다.
3. 사용자만 CN4에서 OV5647과 원래 리본을 함께 분리하여 보관한다. 확인한 DVS 리본을 수평으로 끝까지 넣고 양쪽 잠금을 확인한다. 센서 쪽 결선은 이유 없이 바꾸지 않는다.
4. 검증한 부팅 경로와 수신기가 준비되었다는 안내 후에만 다시 연결하고 POWER를 누른다. 재부팅·전원 재인가를 반복하지 않는다.

교체 후에는 전원·리셋과 제한된 I²C 응답을 먼저 확인한다. 이어서 유한 수신, 정지·움직임 비교, 시간·극성·누락, 스트림 정지와 버퍼 회수를 판정한다. 통과한 뒤 실시간 표시와 재시작을 검증한다. ACK 하나, 드라이버 등록, 빈 버퍼 반환만으로 성공을 선언하지 않는다.
