# OV5647을 연결한 채 DVS 교체 준비하기

## OV5647으로 준비할 때의 순서

2026-12-18 10:22 KST에 실습 보드의 1~3단계를 마쳤다. 이미 종료한 보드는 OV5647을 장착한 채 다시 켜지 않는다. [현재 상태](HANDOFF_KO.md)를 확인한다. **보드에 전원이 있는 동안 리본을 만지지 않는다.** 이 절차는 준비된 보드 한 대와 이전에 확인한 단안 모듈에만 적용한다.

1. Windows에서 원격 Xfce의 **DVS monitor**를 본다. 시계가 계속 바뀌고 상단에 `READY`, 가운데에 `Ready for shutdown`이 있는지 확인한다. 파일 작업을 저장한다. 다른 상태, 멈춘 화면, 경고창이 보이면 교체를 멈춘다.
2. DVS 창 안쪽 **Close**를 누른다. Xfce 바탕화면의 **Power Off**를 열고 **Power off the E850 board?** 창에서 **Power Off**를 클릭한다. Enter와 Esc는 취소다. Windows 뷰어의 X는 접속만 닫는다. 보드의 물리 버튼이나 셸의 종료·재부팅 명령으로 이 단계를 대체하지 않는다.
3. 오류가 없고 보드가 정상 종료를 마쳤는지 확인한다. 이미 연결된 UART로 담당자가 [정상 종료 기록](STARTUP_KO.md)을 확인할 수 있다. 필수 종료 표식은 `reboot: Power down`까지다. 그 뒤 전원 관리 코드의 경고·오류도 검토한다. 원격 화면 단절, 동작등 소등 또는 COM 포트 소실 하나만으로 판단하지 않는다. 종료 경고가 뜨거나 완료가 불분명하면 **DC를 유지하고** 원인을 확인한다. 전원을 강제로 끊지 않는다.
4. 종료 완료 뒤 DC, J1 USB, UART 어댑터 등 **모든 급전 경로를 분리**한다. 잔류 급전 가능성이 없어야 한다. OV5647과 원래 리본을 함께 보관한다. [아래의 모듈·접점 확인](#4-단안-dvs와-리본-확인)을 마치고 사용자 본인이 CN4에 DVS 리본을 일자로 끝까지 넣어 양쪽 잠금을 확인한다. 센서 쪽과 J4 배선은 유지한다.
5. 기존 유선 PC의 로그인, Wi-Fi와 원격 연결 대기 프로그램을 유지한다. UART와 J1 USB를 다시 연결할 필요가 없다. 결선 확인 후 기존 DC를 연결하고 보드에 **POWER**라고 표시된 기존 전원 버튼을 [3초 넘게 한 번 눌러](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=11) 기동한다. 부팅 중 키 입력이나 별도 앱 실행은 필요 없다.
6. 원격 화면의 `CHECKING`은 검사 중이다. `LIVE`가 되고 수신 묶음 수가 계속 증가하며 손을 천천히 움직일 때 극성 지도가 바뀌는지 확인한다. 창이 사라지거나 기동이 실패하면 재부팅, 전원 재인가, 케이블 변경 없이 현재 상태와 시간을 보존한다.

공식 매뉴얼의 [부품 표 6쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=6)과 [버튼 설명 11쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=11)에 적힌 전원 스위치 번호가 서로 다르다. 실물의 **POWER** 표시로 확인하고, 번호만으로 버튼을 고르지 않는다.

![교체 전 실습 보드의 Ready for shutdown 문구와 오른쪽 위 Close 버튼](evidence/dvs-ready-20261218.png)

실습 보드에서 00:16 KST에 수집한 앱 창이다. 00:17에 종료 서비스의 준비 응답을 받고 요청은 취소했다. 허가 기록은 임시 복사본으로만 시험했다. [원래 서비스와 부팅 파일 보존](STARTUP_KO.md)을 확인했다. 전원 투입부터 수정본의 전체 기동과 DVS 전기적 응답·이벤트 수신은 처음 교체한 뒤 확인한다.

---

이하 1~3절은 설치를 처음 준비할 때의 기준과 이번 시험 결과다. 준비된 보드에서 다시 실행하지 않는다.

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

- [x] UART 입력 없이 공통 부팅과 SSH·Xfce 복귀를 확인했다. OV5647 센서 모듈, ISP·RAW와 카메라 아이콘 서비스는 비활성이다.
- [x] 기존 부팅 파일을 사용하고 별도 DVS DTB를 포함한 포트 모듈, Pablo 코어와 CIS를 등록했다. 별도 RAM 부팅 후보는 PC에서만 검토했다. 등록 중 일찍 열린 장치의 오류를 대조하고 같은 부팅에서 남은 CIS만 등록했다.
- [x] TMU 3개, DVFS, 전류 보호, ITMON, 저장소, J1과 네트워크를 확인했다. 카메라 전원과 I²C 전송 없이 합성 화면·CPU·Mali·분류를 시험했다. 기존 OV 부팅에서 추가 설정을 회수하는 시험과 재설치를 완료했다.
- [x] 새 부팅에서 복구한 READY와 사용자 확인에 따른 정상 종료를 기록했다.
- [x] 사용자에게 전원 격리와 접점 확인을 안내했다. 10:25에 사용자가 단안 DVS 장착을 보고했다.
- [ ] 실제 기동 후 센서 수신과 정지를 확인한다. 교체 뒤 원래 OV5647로의 물리 복귀는 별도 작업이다.

어느 단계에서든 76°C 이상, 유효하지 않은 온도, 보호 상태 미확인, 충돌·저장소·센서·CSI 오류가 발생하면 종속 작업을 멈춘다. 강제 재부팅, 자동 재시도, 보호 완화로 통과시키지 않는다.

## 4. 단안 DVS와 리본 확인

본체는 [CN4 15핀과 CSI 2레인](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=9)을 쓴다. [회로도 12쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=12)의 하부 접점과 핀 1 표시를 기준으로 한다. J4의 배선을 옮기지 않는다.

이 실습의 22핀→15핀 리본은 보드 뒤에서 CAMERA CN4를 볼 때 넓은 끝의 검은 보강판이 보이는 방향이다. 좁은 끝은 교수님이 제공한 상태에서 검은 보강판이 렌즈 쪽이다. 색만 보고 다른 리본에 일반화하지 않는다. 핀 1, 3.3 V와 GND, 리셋과 제어선의 대응을 확인한다. 비스듬한 삽입, 들뜬 잠금부, 접점 손상이 있으면 전원을 인가하지 않는다.

## 5. 교체 후의 검증 범위

[실물 첫 실행 확인표](FIELD_KO.md)에 따라 `LIVE`와 실제 장면의 반응, 정리 결과를 구분한다.

프로그램은 전원·리셋과 제한된 I²C 응답을 확인한 뒤 유한 수신 검사를 거쳐 연속 수신으로 넘어간다. 정지·움직임 비교, 시간·극성·누락과 영상 확인을 마친 뒤 **Stop** 또는 **Ctrl+Q**를 한 번 사용한다. 스트림 정지와 버퍼 회수까지 판정해야 한다. ACK 하나, 드라이버 등록, 빈 버퍼 반환만으로 성공을 선언하지 않는다.
