# DVS 인계와 작업 순서

## 2026-12-17 23:02 KST · 합성 동작 후보 8종

- [학습과 재생](ANALYSIS_KO.md) 결과에는 합성 시험과 실제 입력의 경계를 표시했다. 새 가림·잡음 시험 160개 중 정답 126, 보류 32, 오분류 2. PC 합성 패킷 시험은 183묶음 192구간, 추론 56회다.
- 다음은 Xfce 표시, 보호 감시와 기존 카메라 서비스 분리, 보드에서의 재생 검증이다. 사용자 모듈이나 전원을 바꾸지 않았다.

## 2026-12-17 22:56 KST · 표시 연산 모의 검증

- [CPU와 GPU 연산 비교](ANALYSIS_KO.md) 6개 입력의 모의 결과가 일치했다. 로컬 소켓 전송과 실제 보드 GPU 시험은 남아 있다. 카메라·보드 변경은 없다.
- 포크에 학습 코드와 모델 구조는 있다. 배포 가능한 학습 완료 가중치는 찾지 못했다. 합성 시계열로 동작 후보를 학습하고 실제 사람 검증과 구별한다.

## 2026-12-17 22:49 KST · 실제 장치 경로 대조, 수신기 모의 시험

- 기존 OV5647 절전, LDO32 꺼짐과 보호 상태를 확인했다. [수신기 사전 시험](DRIVER_KO.md)과 [D09의 실제 이름](SCRIPT_ENGINEERING_KO.md)을 참고한다. 보드 구성은 변경하지 않았다.
- 활성화 전에는 수신 보호 제어기와 보드 재생을 시험해야 한다. 센서 전송과 전원 전환을 진행하지 않는다.

## 2026-12-17 22:42 KST · 연속 수신 후보와 해독 시험

- 새 [단안 수신 후보](DRIVER_KO.md)의 모듈 검사표 SHA-256은 `413872e883756fd92cf60c8a53d33b54946c0fa2581d0628e41fb6660e1e4e8c`다. 앞선 빌드를 대체한다. 큐·패킷 시험은 호스트 및 ARM64 에뮬레이션 결과다.
- OV5647 연결 상태를 유지한다. 다음은 실제 보드용 수신·표시, GPU 연산 비교와 동작 분석, 재생 검사 및 서비스 분리다. 전원 전환과 실물 시험은 아직 진행하지 않았다.

## 2026-12-17 22:27 KST · 드라이버 3개 호스트 빌드

- [구성·재빌드·모의 시험](DRIVER_KO.md)과 [실험 이력](EXPERIMENT_LOG.md)을 확인한다. 최종 빌드 검사표 SHA-256은 `76904ccf68eeaf66b2a94f4398324f4ec6914ca8fa5a833b3f6530ea4fb02310`이다. 기존 부팅 파일과 U-Boot는 그대로다.
- 개인 PC의 활성 후보는 별도 포트, DVS 전용 FIMC와 CIS 모듈이다. 전원·I²C 실패와 명령 순서의 모의 시험을 통과했다. 보드 배치, 드라이버 결합, 실물 전원·CSI 검증은 아직 진행하지 않았다. 사용자 안내는 OV5647 유지다.
- 다음 단계는 기존 OV 서비스 분리, 자동 기동과 원상 복귀, 이벤트 수신·검증, 보드에서의 재생과 CPU·GPU·동작 분류 시험이다. UART가 없어도 동작하는 경로를 우선한다.

## 2026-12-17 21:54 KST · 부팅 환경 보존 확인, 교체 보류

- 사용자의 최종 목표는 단안 DVS 교체 후 POWER 한 번으로 원격 화면, 이벤트, CPU·GPU 상태, 동작 분석까지 자동 시작하는 것이다. 기존 OV5647로 전원이 켜져 있다. 센서 교체, 정상 종료와 물리 전원 조작은 사용자만 한다.
- COM12 관리자 콘솔에서 부팅 지문 `0f6f0a74…`의 저장 환경과 파일 4개, 온도·주파수·전류 보호, 오류 로그, 대기 상태, Xfce와 서비스 구성을 읽었다. 부팅 파일·설정·모듈을 바꾸지 않았다. J5 부트로더 제어는 미검증이다.
- 비활성 DTB와 RAM용 보조 아카이브는 PC에서만 만들었다. 자동 기동은 U-Boot를 바꾸지 않고 별도 DVS DTB와 드라이버를 이용하는 방법을 검토 중이다. 원래 카메라가 기동하지 않는 상태와 복귀를 먼저 시험한다.
- 보드에 NumPy와 Tkinter가 있다. Mali 라이브러리 디렉터리는 0700이다. 검사한 두 경로에 동작 인식 모델이 없다. 실제 센서 측정과 모델 정확도는 아직 확인하지 않았다.

## 2026-12-17 21:18 KST · OV5647 복원 후 원격 접속 확인

- [교체 전 점검표](BEFORE_SWAP_KO.md)가 첫 단계다. 현재 OV5647이 연결돼 있고 사용자가 기존 DC·J1·FTDI 구성으로 부팅했다. DVS를 전원 분리 상태에서 잠시 장착해 사진과 방향을 확인한 뒤 OV5647로 되돌렸다. DVS 전원 인가·이벤트 수신은 확인하지 않았다.
- 부팅 지문 앞 8자리 `0f6f0a74`. SSH 실접속, 서비스 10개, Windows 뷰어 1개와 COM12, USB configured, WSL FTDI 열거, 카메라 절전, 34~39°C를 확인했다. UART와 COM12는 아직 열지 않았다. 송수신 성공이나 다음 부팅 제어권 확보를 뜻하지 않는다. 측정 후 상태가 바뀔 수 있다.
- 사용자는 다음 날 모듈 교체 전에 가능한 준비를 마치길 원한다. OV5647을 유지한 채 모든 카메라 접근이 차단되는지, 특히 UART 무입력 시 동작을 먼저 확인한다. 정상 종료·전원 전환과 센서 교체는 사용자만 한다. 현장 복구가 필요한 상태를 남기지 않는다.
- GitHub의 [사용자 포크 e514a95b](https://github.com/khi103/e85096-dvs-bringup/tree/e514a95b4df96ef0d8406793fbfa10442339886a)는 로컬 참고용 main보다 46커밋 앞서 있다. 단안 실습을 대상으로 한다. 기존 보관 모듈은 그대로 적용하지 않는다.

## 2026-12-17 KST 시작점

- 현재 저장소는 `khi103/e85096-linux-dvs-bringup`, WSL 경로는 `~/soc-project/e85096-linux-dvs-bringup`이다. 이 프로젝트는 기존 포크와 별도 이력이다.
- OV5647 쪽 대화는 PC에서만 배포 자료를 조립한다. 이후 실제 보드 접근은 DVS 작업 쪽에서만 조율한다. 새 대화에서 실제 전원·연결과 다른 제어기의 포트 점유를 확인한다.
- [OV5647 기준 커밋 74bba0b](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/docs/HANDOFF_KO.md)의 U-Boot 2026.01-dirty와 Linux `5.10.157-debian-r3-g3b6b9ca51034-dirty`, Debian ARM64 및 원격 Xfce를 보존한다. POWER 후 일반 부팅·원격 화면까지 확인했다. 전원 종료 여부와 연결 센서는 그 이후 달라질 수 있다.
- 기존 보드의 [부팅 파일](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/boot-files.tsv), [모듈 77개](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/modules.tsv), [시스템 서비스](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/services.tsv), [부팅 환경](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/platform/uboot-reference.txt)을 대조한다. 활성 OV5647의 Image·DTB·초기 RAM 파일 해시 앞부분은 각각 `7d85aad0`, `30f86673`, `1517cafd`다. 이전 `b6609ba6` 복귀본을 보존한다.
- 개인 백업 `~/.local/share/e850-evidence/E850-96-Original.ext4`는 p24의 3 GiB 파일시스템이다. 계정과 키를 포함한다. 저장소에 추가하거나 신규 배포 입력으로 쓰지 않는다. U-Boot와 별도 저장 환경은 그 밖에 있다.

## 초기 계획과 이후 검증 범위

1. PC에서 실제 모듈 표기와 어댑터, 케이블의 핀 수와 접점 방향에 관한 자료를 확인한다. 기존 후보는 Samsung S5KRC1S를 가정한다. 실제로 같은 부품인지 미확인이다. 식별이 안 되면 모듈 앞뒤와 커넥터 표기 사진을 요청한다.
2. 기존 [호환 빌드](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/tools/boot-stabilization/e850-build-dvs-compatible.py)와 [별도 DVS 구성](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/tools/boot-stabilization/e850-prepare-dvs-profile.py)의 입력·해시·ABI를 읽는다. 기존 자료는 호스트용이다. 최신 ITMON·TMU·EMS·ACME·ISP 변경과 DVS 모듈, DT, 프로필의 호환성을 먼저 확인한다. 기존 경로의 비활성 `dvs.dtb` 및 XZ 두 개를 곧바로 적용하지 않는다.
3. DVS용 일회성 RAM 부팅과 복구 절차를 준비한다. OV5647용 서비스 및 아이콘이 DVS 부팅에 관여하지 않도록 그 부팅에서만 분리한다. SSH·ACM·FTDI와 기존 복구 경로를 유지한다. 기본 U-Boot 환경과 정상 OV5647 파일을 덮어쓰지 않는다.
4. 사용자가 정상 종료와 DC, USB, UART 등 외부 전원 완전 격리를 확인하고 부품과 방향을 확인한 뒤 센서를 교체한다. DVS가 연결된 상태로 OV5647 기본 부팅이 진행되지 않도록 첫 POWER 전에 준비한다.
5. 전원·클럭·리셋·DT·I²C와 센서 식별을 확인한 뒤 유한한 CSI 수집을 진행한다. 수신 데이터 크기, 순서, CRC·오버플로·드롭, 시간과 극성, 정지 장면과 움직임에 대한 이벤트 분포 차이, 스트림 종료와 버퍼 회수까지 확인한다. [기존 분석기](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/tools/boot-stabilization/e850-dvs-raw-evidence.py)의 mode0 RAW8 8192×127 가정은 전송 형식이다. 물리 센서 해상도나 수신 성공을 뜻하지 않는다.
6. 유한 수신과 정리 성공 후 연속 표시 앱과 별도 Xfce 아이콘을 검증한다. 종료와 재시작, 독립 POWER 및 복귀 절차를 실측한다. 무리한 재시도나 보호 해제 없이 실패 원인과 다음 작업을 기록한다.
