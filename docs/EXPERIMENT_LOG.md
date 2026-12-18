# DVS 실험 이력

실험 당시의 판단과 중단 이유를 발생 순서대로 보존한다. 최근 상태는 [인계 첫 항목](HANDOFF_KO.md), 교체 절차는 [사용자 안내](BEFORE_SWAP_KO.md), 시험 환경별 결과는 [검증 보고서](REPORT_EVIDENCE_KO.md)에서 확인한다.

## 2026-12-17 KST · 독립 저장소 초기화

- 이전 프로젝트의 [74bba0b](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/docs/HANDOFF_KO.md)는 사용자가 POWER로 기본 Debian과 PC 원격 화면을 확인한 출발점이다. 새 저장소에는 별도 작업 이력을 사용한다.
- 과거 [별도 구성 준비](https://github.com/khi103/e85096-linux-camera-bringup/commit/49da16f) 및 [호환 후보 빌드](https://github.com/khi103/e85096-linux-camera-bringup/commit/1cb4b35)는 호스트 결과다. 실물에 연결한 DVS 센서, 이벤트와 화면은 아직 확인하지 않았다.
- 새 저장소의 초기 변경은 문서와 비공개 자료 제외 규칙에 한정했다. 보드 명령, 펌웨어 설치, 센서 교체는 수행하지 않았다.

## 2026-12-17 KST · D01 교체 전 기준과 OV5647 복원

목표는 단안 DVS 교체 후 사용자의 POWER 한 번으로 원격 화면에 이벤트를 표시하는 것이다. 첫 판정은 [교체 보류](BEFORE_SWAP_KO.md)다. 사용자가 먼저 전원 분리 상태에서 교체했다가 OV5647로 복원했다. 장착 사진만으로 DVS 부팅 성공을 판정하지 않는다. 이후의 준비는 반드시 OV5647을 유지한 채 진행한다.

### 사진과 결선

사용자 촬영 원본은 PC의 E850-DVS-Photos에서 바이트 그대로 `evidence-private/20261217-swap`에 배타 생성하고 다시 읽어 SHA-256을 대조했다. EXIF 시각은 카메라 표기 그대로이며 시간대는 명시되지 않았다. 사진에 보이는 보드 쪽 플러그만으로 외부 전원 상태를 판단할 수 없다. 전체 급전 분리는 사용자 설명에 따른다. 위치·식별 정보가 포함된 원본은 배포하지 않는다.

| 시각 | 용도와 관찰 | 바이트 | SHA-256 |
| --- | --- | ---: | --- |
| 20:47:18 | CN4 최초 상태, 금속면 노출 | 4132259 | d46f9def4908d74c07684e6d7b2f2da508e947a3267a57422f26233fdb52a363 |
| 20:49:26 | 단안 모듈과 리본 전체 형상, 칩 표시는 판독 불가 | 3787431 | fbe3ecc2d1c017332c0822dad322b0d38b02b2fa714d5786785fb40fee8cd915 |
| 20:54:06 | 교수님이 제공한 모듈 쪽 J1, 삼각 표시와 리본 방향 | 3846000 | 2f4a3ade5c76897a2fd311f551f1d0448133cac21ea809054f1c92169e0ae9bc |
| 21:04:39 | 조정 후 윗면, 렌즈 쪽 보강판 확인. 가려진 CN4 뒷면의 검은 면과 평행 정렬은 사용자가 별도 확인 | 3686242 | 950ed8e6780393c0eab5d2fd8752faa0ea9b214bc4a35888ae5ec6927729afe2 |

실습 HTML의 DVS 드라이버 자료 6·7·27·28쪽과 Exynos850 자료 18~20쪽을 구분했다. SHA-256은 각각 `d5ab0d614879e88f5e3eb56bf5006b0607064af792d90330717bff0789d52043`, `490daabc15dd0f8dd79a2d1acb854df02c1b46ad728d9c5a4b6f18f761501aff`이다. J4 설명과 CN4 핀 수는 [공식 9쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=9) 및 [회로도 12쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=12)을 우선했다. 포크의 22→15 안내 HTML SHA-256은 `f10bea708580d9e6300eecb71ed9e8b6207db3cd4d45a08afc7aca3d02ea567b`이다.

### 실측과 검사기 수정

사용자가 OV5647을 복원하고 기본 부팅했다. WSL에서 공유된 FTDI 0403:6001만 연결했다. COM12는 Windows에 유지했다. 기존 접속기의 ACL과 해시를 확인하고 고정된 SSH 호스트 키로 일반 계정에서 `python3 -IB tools/observe_ov.py --ov`를 실행했다. 포트 점유, 카메라 스트림, 설치, 환경 저장, 재시작은 없었다. 아래 시각은 WSL 기록을 KST로 변환했다. 각 원문은 `evidence-private/ov-check-*`에만 있다.

| 시각 | 검사기 SHA-256 | 보드에서 실행한 코드 SHA-256 | 결과 SHA-256 |
| --- | --- | --- | --- |
| 21:17:27 | c6fd7bdf7233f3fd791564923081cac1d1723d4734569d9c1f93f634adbffa81 | aad6723438bf08d2ab90ab9d4853cbf33e7be3119a8d9a8f4cd0536f601916f2 | stderr f80b3eea86277dabebbae480e5fb86c0ddf485c4b85e455ed49c90d72fd50e66 |
| 21:17:43 | 75d565f57dd2fc597a07c4a3933d2293741a7b6f630249b375e8667e270270ba | 5b96f383cc528edb43eeed4170669623d46f3aba1716a8f8dd7e0817de8527c9 | stdout 1f532e87eeff4ef1fcf0128e67ba4e9eb01fc6317016a598ba7147fde58a09d4 |
| 21:18:23 | 7cb7a14f7ea49708ef462f59436af44ef3dd87e756e98b2b6f67b384f4976ef8 | ba28dff0652bf5ac173f5899dece3321d4fab3dd345e657d9585c086922f03f7 | stdout 6be734932cc8dd985c36c99c270ad44b5672ab027d49ee320ee6aac2f30f251c |

최초 `RuntimeError: service`를 항목별로 분해했다. `ssh.service`가 inactive였다. 이 구성의 실제 제공자는 `e850-access.service`이다. 원본 해시 `90ae3f4ecae74691424ffc2c62978da9ebe81fc608898a39f817855c7f05a95e`와 sshd 경로를 검사하도록 수정했다. [D01](SCRIPT_ENGINEERING_KO.md) 참조. 공통 PowerShell 검사 SHA-256은 `2275451f4370b7cbd4c9a1e738d4dca5f4e1ce8cedbabca6f370e34db7ae7a67`이다.

부팅 지문 `0f6f0a74…`, 76~116초, 34~39°C, 온도 영역 3개 enabled, CPU 0~7, schedutil 정책 2개 각 12개 주파수, p24 오류 0, boot1 force_ro 1, 카메라 절전 2개, Wi-Fi 연결, SSH 실접속, 서비스 10개 active, 시스템 running, 실패 0, ACM configured, Windows 뷰어 1개. FTDI와 COM12 송수신·관리자 복구, DVS 준비 완료 여부는 이 측정으로 판정하지 않는다.

### PC 후보 대조

로컬 `ff875bb8`에서 사용자 GitHub 포크 `e514a95b`로 46커밋·45파일이 바뀌었다. 강의의 직접 원격 주소는 GitHub 연결·Git에서 조회되지 않았다. 사용자 포크에서 해당 병합을 읽고 Git blob을 검증했다. 최신 자료의 PLL 00/8B/B0과 128행 디코딩을 기존 00/75/00 후보에 섞지 않는다. 다른 보드의 24시간 시험을 여기서 재현한 것으로 간주하지 않는다.

- PC 전용 `tools/baseline.py` SHA-256 `312b6c1ac43b3218cd97c5b88b6c88abf884c989a92955da98c812d06e4ca8ff`. 고정 입력 74bba0b의 해시는 코드에 기록했다. 최초판 `d65d9571cef7826bfed58cdc37715529710dae57db86de8f3d8dfa5848f66c75`의 잘못된 빈 softdep 가정을 고쳐 FIMC import 309개·export 52개, CIS import 24개를 대조했다.
- `tools/profile_dtb.py` SHA-256 `c0ef5d7ecb91ff588267b29e4d7cbe60fdf3cee2e3a0bcebf0ebb22655280484`. 보드 DT `30f86673…`에 과거 `1110b15a…`의 센서 부분을 이식했다. 검토본 `c56e2903462b28a42641c3ee4548266f51ddcf417070323154619a708783e948`, 카메라 비활성본 `0fd917ca8d42bae4844468b65a6b761c49aa46319d464b9923e814daadc5dfc8`. 장치 적용 전이다.

## 2026-12-17 21:39~21:54 KST · J1과 저장 환경 대조

같은 OV5647 부팅에서 SSH 일반 계정으로 읽을 수 없는 항목을 J1 COM12의 기존 root 프롬프트로 조회했다. 모든 전송은 `tools/check_board.py --inspect`와 SSH 지문 파일을 사용했다. 포트 독점 확인, 프로세스별 임시 변수와 명령 종료 코드, 대상 프로그램 해시를 확인했다. 원본은 비공개다. 위치·사용자명·키와 환경 원문은 배포하지 않는다.

| KST | 단계 | 송신 대상 코드 SHA-256 | 표준 출력 SHA-256 |
| --- | --- | --- | --- |
| 21:39:49 | 첫 중단 | 608f48f74ba6128cac126c9c37b1404a4d9844a3e9dc1d3e1a056d422e161034 | d4d3613edfe35bc467bcdaa2fd054bda319bae53c4ed9d72bddf3658496e5a5d |
| 21:41:19 | 순번 2191 중단 | 9e63f998193c800479b7e8d2e73ca323892d381a6139e7ffa6ed9d25aed3f73d | 35eb4b38ea0bc644d279f66f78b8a0942581b9b7384353287ab4bac07b7759fe |
| 21:41:59 | 원인 조회 | 583ece1d1fb8627ae4dba390a80ac2809837e69eb0fa4d0b9872b2b315c37487 | 95abfee1b80d70cafab2c9df3eade06acea455adb6b48ad1884d782ed4399012 |
| 21:43:16 | 보호·복귀 대조 | d8eb90551b161535a0a7bdf471c5a959128baa9727d125842043afd89dd6ace8 | 34a8544aaef6817f91ebd99a31e1f377c12cc889534176359c5d2ebdcf703efd |
| 21:53:32 | 서비스와 사용자 공간 | 1deec60e64d19c3a7f2ddb161fcfe0f96252b3c67fee3a8477f55601fd66f5e8 | 2166cbe1ddeacbeed2427849b4ef2e539961d4330788f218bdff9c3c84edd21b |

1. 첫 검사기 3개(acm·check_board·device_health)의 SHA-256은 `73935c59cdc5d8f9e50195aec224ba8021893efb819ce0b28fd91e96a8c18108`, `3447f19c6d511c0e733b6ad36bc885cc6429cfb87d00c8d1855a02f089602763`, `66a29a3a8cb4970661d160095c8c5dd49b20217499c4b2ba48e4c302c8c9c31a`다. PowerShell 진행률 CLIXML `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2`와 이전 커널 기록을 읽던 중 발생한 EPIPE를 분리했다.
2. 두 번째는 아래 acm과 검사기 `420ee4dbdc1c7dd56d1e24afa8e15dc922e921355a9610be5f45e8af1bc8a049`, 보호 코드 `d1fe1960ef52d397d283f254bbe426b17335290e621085402b1de2131033efbe`를 사용했다. 레벨 0을 확인한 뒤 종속 작업을 중단했다. 진단용 조회와 기존 WLAN 코드로 부팅 당시 APM 진행 메시지 75건, 검토 필요 0건을 확인했다. [D03~05](SCRIPT_ENGINEERING_KO.md)를 적용했다.
3. 21:43 검사기는 `81af57152bdf6e63853250813ef9a86ed0d5aa98c5e5d8c9061948903807abb5`였다. 시작 로그 2,025행 `a20b99c1f08ac937452250ddaab84d4701b78dd9d390f7bdf7912ae749913787`과 현재 링을 대조해 0~2549, 218,810바이트를 확인했다. PMIC OCP 5+1, OI 5, 온도 2개 인터럽트는 전부 0건, 초기화 표지 4종 확인. 40~45°C, CPU 정책 0·4에서 2,002·546 MHz. eMMC boot1 앞 128 KiB `01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e`, 기존 파일 3개와 복귀본도 일치했다. 결과 SHA-256 `68901c65252d0afd101afc45fc21980ee6a9b3d31e8a8fb9891b90f7b50ba1b7`.
4. 21:53 결과 `f7d3a4c9f53449f5f3f14f549a3463d73349872fb3680f4816804202e9c15ed3`. 40~44°C, 카메라 두 장치 suspended, GPU 클럭·활용 표시 0, 서비스 11개 파일 확인. i2c-7 default 핀 구성, 7-0036 등록과 7-0010 미등록은 sysfs만 조회했다. Tkinter·NumPy는 있고 ONNX Runtime은 확인되지 않았다. 라이브러리 디렉터리 권한은 0700이다. 환경 저장·장치 스캔·스트림·재부팅은 없었다.

### PC에서만 시험한 카메라 제외 구성

`tools/assembly.py` 초기 `5d747bc0df35d11cc5b75b1eafbf5434f05173b91fd7b5db56aa2c27c8657762`의 상대 경로 처리를 고쳤다. 74bba0b의 초기 RAM 파일과 고정된 템플릿에서 19개 공통 모듈을 남기고 카메라 전용 로더를 제거한 부가 아카이브를 생성했다. 별도 비활성 DTB는 `0fd917ca…`다. ARM64 BusyBox를 QEMU에서 사용해 애플릿 목록, 셸 문법, 바이너리 비교와 체크섬을 검증했다. 호스트 systemd 생성기에서 차단 10개를 확인했다. 결과 22,069바이트 SHA-256 `a0615cd8c82bf58acdad6015efdc2846ced53c1af14c6d0fd8061979299c5128`, 검사표 `6ba6e3e1d6ecdd03c25324e84675dd566ab667e73a3ba971443f8d5df80a6d3a`. 이 후보는 실제 부팅, 마운트와 종료 검증 전이다. `python3 -IB tests/test_guard.py` 모의 회귀 9건 통과.

| 파일 | SHA-256 |
| --- | --- |
| `tools/acm.py` | `96ef77d959d2b6996476e433ec3d0190e36e038c0b06db62440784b1b644c050` |
| `tools/check_board.py` | `76aae38614d37dcf5ad4c81431f37cee3865b7c2c569d8f8a0e9e0d420fdb675` |
| `tools/device_health.py` | `5d25940ce476826ca8b7ae6d619b217bd5ff3a1d5c2a311e8a1a5a679779ee28` |
| `tools/assembly.py` | `4086a8cb08fccdc34546d0b1a7638f64442b07e4d749482a740e69c2c7514518` |
| `tools/baseline.py` | `e52b1ab81b8d5d925dd6f958e0294bf2261470e518fe6c7d685a23a520075f28` |
| `tools/isolated_guard.py` | `8dbe4fc9d868a2d49650c35566b8928b6cda545192638f795ddbc01d3407ee9c` |
| `tools/ram_profile.py` | `4eaa22e88554d81061c1c00d1e43f24716ae764a03d3b1883da25a23ecbaeb4b` |
| `tools/isolated-platform.service` | `2c79c194653cbb580bd127ddb4bb9ec45365e2537ac099b964e8499d4648b8d2` |
| `tools/ram-stage.sh.in` | `aea5d1978f56ae25d9b4bfc1059d1a25866f9cb97098393c3bb84ee6dff45553` |
| `tests/test_guard.py` | `aaab39b8aefce4ea183dd3dc099ff1fe3eee97149ef4bb1304f5af778b31b1df` |

## 2026-12-17 22:11~22:27 KST · 전용 포트와 Pablo, CIS

WSL에서 [드라이버 후보](DRIVER_KO.md)를 조립했다. 이 구간에는 보드 접근이 없었다. 기존 부팅 DTB와 환경을 보존하려고 사설 DTB를 분리하고, 등록 시점을 전원·리셋과 분리했다. OV 기본 드라이버의 대체 로더와 무입력 부팅은 별도로 시험해야 한다.

- 초기 DT 생성기 `f60a60fcd714f34e8468479b673aaf6b0283c970f1c6372643b584accf2da03e`는 단위 주소와 GPIO 숫자 참조 경고로 멈췄다. 중간판 `4ff8aa5014b6334f2ce8bd9fbf464a168624faccf611d71b7afcc0c3048625aa`은 문자열 형식 오류를 냈다. [D06](SCRIPT_ENGINEERING_KO.md) 참조. 초기 빌더 `e7e0e17544a4a34553967f52d2af4aab78879174e86cf5b820b81f440948e0b9`의 62자리 전사 오류도 대조로 잡았다. 원본 Module.symvers의 64자리를 다시 확인했다. 22:14 포트 단독 빌드 결과 `cbd1ad65ef7e0ef0663297c6626d0720ca996a279f1c97054c2b7169d9f5d290`.
- 포크 e514a95b의 검토용 CIS SHA-256 `4a98f2dfa67305e54347fdf069f7e4f720e076434834fe2862ba4b013b8a406d`, 설정표 `70188f285db1dd93e261297774367ff6e032ef14127bc10d20ed2c2ec05f55d2`. 레지스터 표만 비공개 빌드 입력으로 사용했다. 센서 초기 상태와 PLL 근거는 [참고 보드의 11.17 및 11.46~49](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L1413-L1430)에 있다.
- 22:20 초기 전체 빌더 `3c51986fcb1dae4307e962addaaafca67f5624e956f6f17aec2155fc389d7567`, 변환기 `ef5d5c0780d63e24c6ad4e2f61c6de84680c9fd98b9d53004ce2e7e50845bbb0`. 표준 오류 `db98a2d2ab67aab08df84cf60c5b99d5fcfe56361b8a66e631613c316bc686b0`의 미사용 RGB 함수 3개와 LME·YPP 5개를 생성 코드에서 확인했다. 절대 경로만 제거한 전체 진단 `e426ca5e4edee5ba9d9aae47091cb9c9666829ca407494fefe8fb94ce09388c1`을 허용했다. 원본 출력은 유지한다.
- 22:23 빌더 `0934d3d436563d464be0a5b4547722c8243cefc44921eac136632b4cc2b96417`, 변환기 `ca205c09b0beaaa3f3def545466d585a01b29e8f304eb0f6f2a6797d3c353fdf`가 모듈 검사에서 중단했다. 후보 `36b1b310d6ac30fb32da2bc0be0956bf590444a250933fafa649cf7dc273a494`는 전원 소유권 수정 후 import가 310개에서 306개가 됐다. 강제 전원 해제·전압 재설정 등의 5개 심볼 제거와 GPIO 방향 설정 1개 추가를 대조했다. 변경된 전체 심볼 이름·CRC 목록의 해시와 현재 GKI 헤더를 고정했다.
- 22:25 새 빌드 성공. 입력 목록 `d656404ee5e35c4d809c36be5917a746ca0f4cb73ce985714d6fa5d2d14d210a`, 변환본 목록 `c96ab74e1bc5c136f8f3260d60304cbecae0190cb960bdb54000e39c6589687a`, Pablo 표준 출력 `f711850e428638fb751c3fa4451cb786b4ad6a8406009d9f41a6b9c0ae031ce9`, 진단 `87a234b9610f9d5020017bbef2059e89f05d27e119b6f16a009ba9bc0deda088`. 포트·FIMC·CIS import 25·306·20개, FIMC export 52개와 의존성 일치. DTB 재컴파일 진단 0건. VRESOL 오류를 다시 검사하며 CRC 보존 우회·버스 임의 쓰기·속도 변경은 허용하지 않는다.
- C 모의 시험은 첫 전송 하네스 `fcfad14c48c65ffc6aef1600ceaa16acbf2dd993baf9751e61886ddc1954c54d`에 빠진 표준 불리언 헤더를 추가한 뒤 PC UBSan과 AArch64 QEMU에서 정상 40단계·통신 오류 106건·순서 3건, 전원 정상 1건·고장 10건·충돌 3건을 통과했다. 보드 적재는 미실시다.

| 소스와 비공개 산출물 식별자 | SHA-256 |
| --- | --- |
| `tools/baseline.py` | `3a35502d8fbad6ff78eb55f140873045e2657dc728e776684ef1b5bf4b41b43f` |
| `tools/ports_dtb.py` | `4d0b42cf29a366d8a5b5f3a7ddcd015de2beaa80267c42d022beb6a350edc9a7` |
| `tools/build_driver.py` | `9387b0ff1a366558e33d24682775f345548bc243edc53cea1e0f290d3abd4c55` |
| `tools/build_pablo.py` | `d6356352e18a0bd423aa6a2a367b3e2e3fa9bd7b33cb57895cfcd5c4d939d30d` |
| `tools/driver/e850-dvs-ports.c` | `9e1d6a02b6b1f298fa4c201d01aa7e0e4bd9943f50644500edc82df9b351c129` |
| `tools/driver/e850-dvs-profile.h` | `0305d51f73f0e45fd7c75d3c4d26ecff633dd860f0403d50e181e6832bede158` |
| `tools/driver/dvs-power.h` | `66958c833e11ab5e8d31397948b5b5d1cec26150723ab3ebe01c48f284c9ca23` |
| `tools/driver/dvs-transfer.h` | `e5a350748698baec8d9f765e00dcb1a67689cef4dd96dcabeaa4a21b151cb2c0` |
| `tools/driver/is-cis-s5krc1s.c` | `a0bee1fb806ac68cc95e765b857e42962d0e62763e5c9058f049417e812e87d4` |
| `tests/power.c` | `391363f743d1a2b13d161f3b7c89a88ab63395c335fb59d21081ce4669aa6ee6` |
| `tests/transfer.c` | `e549c3accf92dd23aa9090de27f8d2ea9a8dc22e3991bea7f3cf2b10bcb5d396` |
| `build/exercises/transfer` | `d365fa8cb069facbeaec5a63b8c44d51e4e8db8f00ecb1db4ebb361a38250953` |
| `build/exercises/arm-transfer` | `efbc7701cd02031e81a1169ee5c63e982522abd8e461798621c55a8775a00809` |
| `build/exercises/power` | `ce4885faac99250702546185e11d6aeb53f94e9c3f50cca37696e9a42a840799` |
| `build/exercises/arm-power` | `da477e65debd99d48b0665e48c5b00b2f67a21b819fa74c961d7aa494eba376d` |
| `build/driver-49rkcz2t/ports.dtb` | `3367578bdbf5843861af19d22320011261f5dc3e2b25265cde857d8c26110a99` |
| `build/driver-49rkcz2t/e850-dvs-ports.ko` | `d7f7e8140ea045c62a85d31ccb32c5d0458b1f218eb55b53bdb57f381685078d` |
| `build/driver-49rkcz2t/fimc-is.ko` | `a68e4ab2e0c560adbf35faf1c09e54b7ac2c320167f62a15ba65990b5b8fe625` |
| `build/driver-49rkcz2t/is-cis-s5krc1s.ko` | `d2207d649c17af4eb02e3b792bc507b69d2babe20998b4f68583d52d840b2d1b` |
| `build/driver-49rkcz2t/modules.json` | `76904ccf68eeaf66b2a94f4398324f4ec6914ca8fa5a833b3f6530ea4fb02310` |

## 2026-12-17 22:42 KST · 연속 수신 후보와 이벤트 해독 모의 시험

- 원인은 OV5647 한 번에 한 버퍼 방식에서 동작 중인 DMA가 끝날 때까지 다음 요청을 연기하는 점이다. DVS 연속 입력에서 스캔이 빠질 수 있다. [D07·D08](SCRIPT_ENGINEERING_KO.md)과 [재현 명령](DRIVER_KO.md)을 적용했다. 원본 트리와 보드에는 손대지 않았다.
- PC ASan·UBSan, ARM64 정적 빌드와 QEMU에서 같은 결과다. 256개 완료 순서 패턴, 총 262,144쌍, 잘못된 상태·주소 12개를 확인했다. 실제 IRQ 부하는 미측정이다.
- 정상 해독 512행, 2,560이벤트, 시계 순환 1회. 오류 14가지, 미동기화 시작, 60 ms 경계 3개, 동일 위치 잡음 제거와 그룹 경계를 확인했다. 검출한 60 ms 구간마다 필터 통과 이벤트의 증가량과 극성별 격자 합을 비교했다.
- 직전과 같은 원본 구성에서 모듈을 다시 빌드했다. 3개 import 25·306·20개, export 52개, 소유자·CRC 모두 일치했다. 검토된 미사용 RGB 보조 함수 8개만 진단됐다. 실제 DMA 성공 판정은 보류한다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/build_pablo.py` | `3ae8c8328981d18d7d830f8d631f8480317fe7152e7720334d1d89c267acb9be` |
| `tools/driver/dvs-queue.h` | `4e7a7914a1efb7d0203201136a10324cf787ea745c1552e6f52b8f617570f75f` |
| `tools/runtime/events.h` | `f76fd37de5d0816d71bdd4eb4a1fe5fb15b4ddb90a8ef93ecd0fd4cc19c49c5e` |
| `tools/runtime/events.c` | `c84e76b08a81685b881867313889931618db5a576285f4e8aa31ecf0d9012ed3` |
| `tests/queue.c` | `8a328473ebdfe36df2ba37e2a76667a3c43b0c5c966fe3df3417d88253007c5d` |
| `tests/parser.c` | `fa4cdc6efc7774af1625c8734ce1ebf11939564ffabc30f336238c47a858bfde` |
| `build/exercises/queue` | `ee955128c7a317646a906b9de3923c3e7c756ed46d75f61888b02c7efdce1bc8` |
| `build/exercises/parser` | `273c62ad3148cb83e29e5559d5604856aabb5ea381897131c8ff518b2b4a6031` |
| `build/exercises/arm-queue` | `657e249adfa78dc826f1c1f894e1710191640e56ca71a5973a7879fb714a4e56` |
| `build/exercises/arm-parser` | `cbfa2afd80a18edb5b1411bf101b880d2223168837ac811a5c2afe629d3bc848` |
| `build/driver-l_8953dn/inputs.json` | `d656404ee5e35c4d809c36be5917a746ca0f4cb73ce985714d6fa5d2d14d210a` |
| `build/driver-l_8953dn/sources.json` | `3ee91ba2fcaf396a7022a967c3d1253dcc5dd931187d9097ab908451ea32ca4d` |
| `build/driver-l_8953dn/e850-dvs-ports.ko` | `f4eca2ae06a8a4512e1a84cd8897461948d7cae07c75d1665042de00c403d291` |
| `build/driver-l_8953dn/fimc-is.ko` | `f843495d6b6c4fdc992c4f487eb05001a851b59768b873e0185a06db46f5041d` |
| `build/driver-l_8953dn/is-cis-s5krc1s.ko` | `c2085bb351df07f74e0c38421e831270b242a986e0204475587930de04833043` |
| `build/driver-l_8953dn/modules.json` | `413872e883756fd92cf60c8a53d33b54946c0fa2581d0628e41fb6660e1e4e8c` |
| `build/driver-l_8953dn/pablo.err` | `f614e7896ca11e0bf4ef74ecce0239a59678561561090416c10128b8fc10e35a` |

## 2026-12-17 22:43~22:49 KST · OV 대기 상태 실측과 DVS 수신기 모의 시험

- 기존 부팅 `0f6f0a74…`에서 COM12로 읽기 전용 점검을 수행했다. 첫 온도 39~45°C, 마지막 40~42°C, 커널 순번 0~2850 연속, 초기 보호 표식 4개, 전류·온도 IRQ 증가 0. 양쪽 플랫폼 장치는 suspended, LDO32는 3300000 µV 설정·disabled·사용자 0. 7-0036은 OV, 7-0010은 커널에 등록되지 않았다. 버스 전송과 센서 접근은 없었다.
- [D09](SCRIPT_ENGINEERING_KO.md)의 실제 VC0 이름, 카메라 전원, DMA 힙과 Xfce 자원을 확인했다. 첫 점검의 DT 코어 경로는 플랫폼명과 혼동해 부재가 나왔다. 고정한 DT에 맞게 점검기를 수정했다. 수정 경로는 호스트 검증만 했다. 실행 당시 전송한 소스와 결과물은 비공개로 보존했다.
- [수신기 모의 검사](DRIVER_KO.md)는 19쌍 후 종료 요청, 잔여 7쌍 포함 26쌍 회수, 프레임 번호 순환과 오류 15개가 예상한 원인으로 끝났다. 1 MiB 경계 뒤 257개 위치와 인자 오류 4개는 PC ASan·UBSan 및 ARM64 QEMU에서 검출했다. 실제 DMA와 캐시 동기화는 아직 시험하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/check_board.py` | `399dd8640fa1abcc02e12c3ead3a424a75a4ed72e76d4d81044b00281667883b` |
| `tools/runtime/capture.py` | `22d83fa77ae05a7cf2e3dc09023dbfba7aedd1966319c7177cf1d4625d14c10f` |
| `tools/runtime/planes.c` | `0b661e8db70b733342aedf7bbec79752f20658ad2f10304024c04e3aa52f7ccc` |
| `tests/test_capture.py` | `5c68f587c06f8e0c145393a723025050d4e15176ef9b4573b869409dfe1db42d` |
| `tests/planes.c` | `b91400442598e008fc6a04a5c6fde516f42c6ecbc02f3cec9f0adbd31cbfd2c9` |
| `build/exercises/planes` | `8485126e8577b49f1224d7ce873f0523775ef973edd50d0a3afe15579b94af14` |
| `build/exercises/arm-planes` | `254f3bbd56a7c7c57310e393c19162b5375ee6f60cf34c230faf4cdaf5efc2e8` |
| `evidence-private/ov-wiring-si337fkd/target.py` | `836678663f9986e249576561944870876e9300ea3b8b8bb3842416cc7316e29a` |
| `evidence-private/ov-wiring-si337fkd/request.json` | `ba94506a943600a749dde30619849b83be1d6312fc476ef6b8c18e6222363e4a` |
| `evidence-private/ov-wiring-si337fkd/stdout` | `68da48088691e2fa759f1c9b41d88086a3ecb23d868cf9ba6fc8d14404baba9b` |
| `evidence-private/ov-wiring-si337fkd/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/ov-wiring-si337fkd/result.json` | `eaf8edc2910b8c372d977aff1ac41684986ef1d9af31ef5d8b9152c202c95e3a` |

## 2026-12-17 22:50~22:56 KST · OpenCL 처리기 모의 검증

- [연산과 측정 구분](ANALYSIS_KO.md), [D10](SCRIPT_ENGINEERING_KO.md)을 적용했다. 로컬 강의 자료 `E850_ARM_GPU_Lecture_16x9.pdf` SHA-256 `cf5613f2eb6ead07eca629553bf0d479f50572700885c504b730d41dfc7b854d` 3·8·12·17쪽, 기존 보드의 Mali 계산 시험과 Khronos 인터페이스를 대조했다.
- clang AArch64 OpenCL 1.2 문법 진단 0건. 호스트 모의 API를 통해 같은 커널 소스를 스칼라 C로 실행했다. 입력 6개, 출력 3,110,400바이트의 SHA-256은 `200ec5ced1dd15afbe13abe0e94431a66d6b4d5a1b38d881058cdb7d85cddf78`이다. 두 선택 분기, 오류 6개, 해제 후 핸들 0을 확인했다. ARM64 해독기 라이브러리 버전 의존성은 GLIBC_2.17이다.
- 제한 환경에서 호스트 소켓 sendall이 EPERM으로 거부됐다. 메모리 조각 전달만 통과했다. Unix 소켓 시험은 보드 접근 단계에 포함한다. 실물 Mali 처리와 속도·점유율은 아직 측정하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/runtime/decoder.py` | `933af166a6b5d4ed921d26bf40b8fd7339d44044af3616d3d0d90f11695ade90` |
| `tools/runtime/events.cl` | `83c9bb3c4a89d563f1fdc560fc1c0d2e84245b6c00f0cd6ac6352368f4177839` |
| `tools/runtime/gpu.py` | `009bf206ffa880bb1bd912d50c97231947a414ec2c652386ac2308fd6895ba7d` |
| `tests/opencl.c` | `84ae3d3357e0273006bcdfbea64453c503bcfa3c156b57c9999fef1c370c5874` |
| `tests/test_gpu.py` | `cc5558417ba81e9abd977eb982e5b6f25544b5dfb2ad843cb4c8c4448e13d4d5` |
| `build/exercises/arm.so` | `ff2ff2f45598ede93525d0b158c7c80fe84a8843ed2bdd6f691eadf36a4b29a9` |
| `build/exercises/host.so` | `e7bf31303d6f4ba1a04fb1b260fd7d6194b3d37f29d00ac976069cdc535510f0` |
| `build/exercises/mock.so` | `5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760` |

## 2026-12-17 22:57~23:02 KST · 단안 합성 동작 학습과 독립 입력 검사

- [학습 및 판정 방법](ANALYSIS_KO.md)과 D11을 적용했다. 첫 모델은 생성 규칙이 같은 기본 시험을 384/384 맞혔지만 가림·배경 변화 시드 10410에서는 정답 25, 보류 133, 오분류 2였다. 1차 평가가 일반화 성능을 과장했다. 잡음과 부분 가림, 속도 및 위상 변화를 훈련에 포함하고 배경 문턱과 시계열 평활화를 보강했다.
- 최종 입력 시드 82341, 1,536개 중 추적 가능한 1,442개를 학습했다. 별도 시드 19119의 합성 384개에서 정답 382, 보류 2. 조정에 쓴 시드 10410의 160개는 정답 120, 보류 39, 오류 1. 새 시드 348905의 160개는 정답 126, 보류 32, 오류 2. 마지막 오류는 급격한 하강과 눕기 각 1회 혼동이다. 실물 정확도·낙상 판정의 근거로 삼지 않는다.
- PC에서 합성 패킷 183묶음 23,424행, ON 474,932개, OFF 474,772개, 이웃 통과 869,665개, 60 ms 구간 192개, 추론 56회, 8개 후보 모두 3회 연속 일치 규칙을 통과했다. 시계 순환 1회, 모든 스캔 간격 494 µs다. 별도 패킷 2종도 확인했다. 정지 16구간, 분산 20구간, 중복 시각과 추적 경계 검사, ARM64 QEMU·PC 메모리 검사 통과. 실제 보드 재생은 남아 있다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/scene.py` | `7b74c031b21bea9f5771b307296201f31bee69e244c92f7758107e04c1f0e89f` |
| `tools/train_motion.py` | `29fed370ce4ab3eddf6654605cd79b71e405d71ddfdab0a5811160157379a1ad` |
| `tools/runtime/track.c` | `464b64e44c9814e3a46b46ff344548a1e360964f8b2b6bed1c971c54751d8fe5` |
| `tools/runtime/motion.py` | `e89c1c959c6d7ee680633f0ff6cedf9c1817eebdc7a642c40fec25c2415933e2` |
| `tools/runtime/motion.json` | `204455106cb59d3a916557ac521c1e9e215cee827031f0205f84190c361e1199` |
| `tests/track.c` | `bd0c416728573e038a53aa554a7e627a76235d1e935328d2c842542f44aa0e2d` |
| `tests/test_motion.py` | `6b9a121b4d56993e89c93d6f2de56296fecca4d3a42fe44460f01e75b2182fe7` |
| `build/exercises/arm.so` | `bd12184ade527a46da5870bef6304ac4895bafa44c75ea0a3bf085cdc4fdc5a4` |
| `build/exercises/host.so` | `5089208935261323b985ebcfc72e0654fdd667dda7401faa27f0761a1d17cb79` |
| `build/exercises/track` | `c6c05de5b133c34e4bb87f682dc475a927419b9355783380883dda770028340a` |
| `build/exercises/arm-track` | `f1e7c7ef48eadbc0404902de117502128eb2c67d87be1faefafea6e9bb105a22` |
| `build/learning-1/motion.json` | `0f5b4f3e1cc56888d826dedb46178968986855077977b5df99d372db0a125980` |
| `build/learning-1/evaluation.json` | `e23e7f2a6460c152e47f52e8078f7d65994b5957ee41eb03cc6bfba678ca2b63` |
| `build/learning-2/evaluation.json` | `cdec5caf8ec3b3a764ec5ae82ec34e0b7ae9eeb35d70c98192ad1c020527b9d1` |
| `build/learning-2/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |

## 2026-12-17 23:03~23:13 KST · 연속 보호와 표시 통합 모의 시험

- [수신·표시와 보호 경계](ANALYSIS_KO.md)와 D12를 적용했다. 실제 배치 전 PC에서 완전한 입력 경로를 확인했다. 처음에는 시험기에서 상대 경로를 파일 지문 함수에 넘겨 중단했다. 호출부를 절대 경로로 고치고 링크 검사는 유지했다.
- 정상 상태 전이 14개, 잘못된 전이 10개와 커널 오류 17개, 온도 75999 허용·76000부터 중단, 비활성·비정상 센서, CRC 카운터 증가와 쓰기 가능 상태를 구분했다. 수신 종료 전이 추가 후 버퍼 회수·15개 오류 회귀 시험도 통과했다.
- PC 모의 실행으로 합성 183묶음, 192구간, 동작 추론 56회, 표시 비교용 지문 8개, 연산 비교 18회. 실물 판정 모의 경로는 16번째 쌍에서 조건 충족, 이후 순번 1개 누락을 검출했다. Python 3.11 문법 검사 통과. Tk·X11 실제 화면, Mali, 보드 배치와 전원 전환은 여전히 미검증이다.

| 항목 | SHA-256 |
| --- | --- |
| `tests/test_capture.py` | `ac092b2ba98a5aac532cd5e83fdde3ca8f9fd4cc53467bb17dd34bfcf7444944` |
| `tests/test_protection.py` | `59a26916d05ee3e81c4a9cb7a5c20b43babe62821192eefac27e7d20971a78a2` |
| `tests/test_pipeline.py` | `e1cf20e89b40e4f11499c54152c5cbc3ed58b3c0bf2249955e0e5201847a9ed6` |
| `tools/runtime/capture.py` | `8fb5a5b60acf23bad610093848ad66ceb677feae19468743d8b62c32e2ad8646` |
| `tools/runtime/panel.py` | `c7c6ce447111bb481f5dea698a0e784bb6325fd83fa4b5dd8a45f1957fcfb32a` |
| `tools/runtime/pipeline.py` | `7bd8bf27aadad8ae9d04ae08ef2eb37f07cd5ad660e257258b62e7e45a1852b8` |
| `tools/runtime/protection.py` | `c2a8fa2564d66f90953bb3bc16d111333f6fdceeafddf57441cd6a84b7905b17` |
| `build/learning-2/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |

## 2026-12-17 23:30 KST · 실물 읽기 전용 점검과 자동 기동 준비

- 2c7e9e8 이후 동일한 OV5647 부팅에서 COM12로 23:18 보호 검사와 23:24 서비스 배치 검사를 실행했다. 입력은 `ov-check-90nmghfo/stdout`이다. 실제 온도 39~46°C, 7회 표본 8.468~14.805 ms, 8코어, CPU 주파수 정책 2개, GPU 유휴, LDO32 비활성, PMIC·센서 오류와 카메라 소유자 없음. 로그 순번 0~3024, 0~3058과 보호 지표 4개를 확인했다. DT 주소와 플랫폼 장치명은 다르다.
- 서비스 원본 17개 모두 일치. 기존 Wi-Fi 추가 설정 1개를 보존한다. 플랫폼 서비스는 원본 마운트로 0600, 초기화 기록 두 파일은 0644다. 대기 중인 서비스 작업과 로그인 세션은 0개다. USB 복구 콘솔 자동 로그인 설정과 SSH, 실행 가능 tmpfs를 확인했다. 부팅·서비스·전원 변경은 없다.
- [자동 시작 구성](STARTUP_KO.md)에서 검증된 공통 모듈 19개, DVS 모듈 3개와 전용 DTB를 분리했다. 호스트 조립기에 드라이버 검사표 `413872e8…`와 아래 ARM64·합성 파일을 입력했다. 임시 폴더 상태 전이 10종, 마지막 적용 직전 중단, 지문 오염과 설정 추가, 기존 부팅에 한정한 회수, PC systemd 255 파서 검사 통과. 보호 이벤트 전이 14개와 오류 주입 10+17건, 76°C 차단 회귀 통과. 보드 설치, 재생과 재기동, 실물 검증은 별도 단계다.
- 조립기 호출 시 셸의 경로 변수 누락으로 입력을 찾지 못한 1회가 있다. 사전 정의한 경로를 복구한 뒤 새 폴더에서 조립했다. 등록된 모듈을 다시 적재하거나 재부팅하는 재시도는 하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/check_board.py` | `3dda9df4729b6efc918455a2cb74defcf7070cc53314977722f221e827befc39` |
| `tools/bundle.py` | `461d6e8bc573d0ebe29106af65f9e32669fb8e9a1562517d623133e84dd5e70f` |
| `tools/runtime/boot.py` | `89794d804fc605281725e7a3d6bb342c3f66502894558f179250c4edf3732c5e` |
| `tools/runtime/installer.py` | `0b0536b884db50b209d3633232eff160e939e4d92c4e684eab4942aafebad8ac` |
| `tools/runtime/selector.py` | `01c9160c996d8721936d922aa401f1de947eae79737a8656927971d208612670` |
| `tools/runtime/trial.py` | `5fa0719d43db2eb1ba063030165ab72a5bdbd74c0fcaa3dfa6ba774854b1e65a` |
| `tools/runtime/protection.py` | `e23960a37edb043f404f97aca82eab4d06fc220002c3b23ab3046db9e73e6aa3` |
| `tools/runtime/e850-dvs.service` | `d020fffeb82444122d3719708c6533dbbc435de59b5afd3f84d602593dafa348` |
| `tests/test_selector.py` | `e5eb2d248a606f02564f680f4faf217e46c8f79d386d9abf6c0551598862a7fa` |
| `build/exercises/arm.so` | `bd12184ade527a46da5870bef6304ac4895bafa44c75ea0a3bf085cdc4fdc5a4` |
| `build/learning-2/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |
| `build/delivery-jux_508q/install.zip` | `8a8d044e7797e144ca1aec6d59743bdf7d3bdfe239dcf47c3df9b9d9b530e478` |
| `build/delivery-jux_508q/replay.zip` | `6efc023694e62313b3e9899701c7acbac6f9347bdeaab6e90aaff723e0278a7c` |
| `build/delivery-jux_508q/receipts.json` | `f017812b7beb14052f346896563fbce57741751bcf9f6bbba1b156aef4f5a286` |
| `evidence-private/ov-check-90nmghfo/stdout` | `6be734932cc8dd985c36c99c270ad44b5672ab027d49ee320ee6aac2f30f251c` |
| `evidence-private/ov-guard-jwxcqix1/target.py` | `5ac09152daee5b44798fa5db903a76e89b465086f73d5ce4552e52c45bc2413f` |
| `evidence-private/ov-guard-jwxcqix1/result.json` | `985564fba8874a34fafa58c01df0a8eaa36f8d2b50e2c152d72294d6f4a27b87` |
| `evidence-private/ov-guard-jwxcqix1/stdout` | `9e9b16faa8c18e3ea4b22d6563aa78045caa45b4f953180d37f7f5ef84b16557` |
| `evidence-private/ov-layout-t_v63_rr/target.py` | `17adf6531acefc0d2059072c611d50a690a8db0a436fa3067b039763e8a1befc` |
| `evidence-private/ov-layout-t_v63_rr/result.json` | `05f06c780c63cec9c5305ae7a3f1aa09bc78bf11354557c620e2e7ce6db56113` |
| `evidence-private/ov-layout-t_v63_rr/stdout` | `37e36506e7c5cf949fd25b6d55ce991012a2ffa85329aa40e2fb89b5fc76c663` |
| `build/learning-2/stress.out` | `e2ee354253e5f6760c43c67da8139bbc85f4106d5c4c1d5baf6bc01d991368a9` |

## 2026-12-17 23:38 KST · PC 전송 검증과 과거 UART 기록 대조

- d79f9f5의 묶음 두 개를 대상으로 `tools/rollout.py --check`와 `tests/test_rollout.py`를 실행했다. 실제 보드에는 접속하지 않았다. SSH 인자 복원 2건, COM12 프로그램 7종(각 20~24줄, 최대 739바이트), Python 3.11 구문 통과. 고정 허용 명령을 분리했다.
- 압축 파일 2종의 호스트 임시 추출과 권한·경로·내용 변조 거절, 잘못된 UART 8건과 합성 증거 오류 10건 중단 통과. 기존 OV5647의 249578바이트 원본과 230850바이트 보존본에서 저장 부팅 인수와 세 온도 센서 표본을 확인했다. 부팅 문구가 2회이고 명령줄이 없는 2291바이트 사례, 부팅 인수가 다른 121989바이트 사례는 거절했다. USB 복구·J5 실시간 수신과 실제 재기동 시험은 구분한다.
- 과거 원본 SHA-256은 순서대로 `9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7`, `d8b7483300ce8b4e18909f57e28cba75bcaafd4bae3af3323cdc07a69e7bbde8`, `8f8e2c17ce9fb41d2c0acb87540188f7bbdb726f7b26581656e00593a28e6f6d`, `cf9224f33b9723b129b1ae6f220a6c341b189eca51950259e9e526193bdde207`이다. 원본은 이전 프로젝트의 사용자 보관소에 유지한다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/staging.py` | `852c234f58249b7ab830b6f1fee16506ed4f6f9e3fe67ab273395fe7557f86bf` |
| `tools/rollout.py` | `0713e60c759a8cea2a6ddd08745156ab775aed286c7b72e263b8f1519ef4ce48` |
| `tools/hardware_trial.py` | `484186b5c79e32b085883c6608b4169d18e25b51b73320121d51a4bb11548735` |
| `tools/uart_receive.py` | `8a9b59e64aebab3467bf923d35bde05cbb66e62d7c491d721cb906d1d91baba7` |
| `tests/test_rollout.py` | `379a20c1bde6e0be2c0ad425bb0e2a306715a772abf146f4fda03d7316385b27` |
| `build/exercises/host.so` | `5089208935261323b985ebcfc72e0654fdd667dda7401faa27f0761a1d17cb79` |
| `build/exercises/mock.so` | `5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760` |
| `build/delivery-jux_508q/replay.zip` | `6efc023694e62313b3e9899701c7acbac6f9347bdeaab6e90aaff723e0278a7c` |
| `build/delivery-jux_508q/install.zip` | `8a8d044e7797e144ca1aec6d59743bdf7d3bdfe239dcf47c3df9b9d9b530e478` |

## 2026-12-17 23:45 KST · 보드 재생 1차와 X11 계정의 import 수정

- f11fe68에서 호스트 Unix 소켓으로 OpenCL 모의 연산 6회와 오류 6종을 통과했다. 전송 크기 761099바이트. OV5647 유지, 임시 실행, 보호 감시 15회, 최고 48°C, 최대 간격 110.13 ms, GPU 최대 377000 kHz. 열·전류·센서 오류와 전원·CSI 전이는 없다. 실제 GPU 보정 6쌍을 통과한 뒤 화면 준비에서 중단했다. 실행 전용 폴더에서는 Python이 파일명을 열거하지 못했다.
- 최초 예외를 확인하기 위해 1982바이트 전체를 관리자 콘솔로 읽고 SHA-256 `34053470c6ad3915f341aecb517da07fa22135eded43e5f25ee9ad96a5bfbb0c`과 대조했다. 최초 예외는 panel.py가 device_health 모듈을 찾지 못한 것이다. 뒤의 IPC 종료는 정리 결과다. 보호 검사와 진단 결과를 분리했다.
- 실제 설치와 같은 0755 폴더로 수정하고 공개 코드 파일 3개, 비공개 파일 0600, 증거 디렉터리 0700을 확인했다. PC에서 열거 권한이 없을 때의 import 실패와 있을 때의 성공을 재현했다. IPC 메시지에 프로그램을 명시하고 앞으로 최초 오류도 함께 수집한다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `5c9b0e02d4562758fb365aacdbfcb004663c696ca45d3fa7f2a3e992e13b874f` |
| `tools/staging.py` | `8b480225435f053c9393f5365090ae517304bcea060f249696789dc9ea5cf348` |
| `tools/check_board.py` | `0e65afa19542f1bd1c812de78c1aea65c2470b141a6cc13d2d616e7e99ddc156` |
| `tools/runtime/trial.py` | `6e7befee10ce3feea8d1f00ceb57260ebac8a11c7ad4b903796f530e5a727114` |
| `tools/runtime/panel.py` | `98cc479872df2f1e754a58162bd654bd688755f6dafb945ae1a2b848f9b9c226` |
| `tools/runtime/gpu.py` | `4f83ec6b5d03acbace362f81826db47af88e2a500e1cde45d3e6cf1b16b846fc` |
| `tests/test_rollout.py` | `c69ca6e8426e2c1703680f0ac3f1ecc39dcc2de1b7b8fbce81cedba4c6e419a4` |
| `evidence-private/run-replay-oyqsskza/socket.out` | `fa7070668d81485a80c94966fef951e264a5db453f431fd797711aeb3f2405c2` |
| `evidence-private/run-replay-oyqsskza/send.py` | `07746cc5b5bbf533d80f8cfce06bd1f8fbb8a7042fc49f2ad913a4daf647b6b2` |
| `evidence-private/run-replay-oyqsskza/send.out` | `8332f4e96d3ffed80762e2e9f59efe47786984566675536ae668889d458f4ed3` |
| `evidence-private/dvs-replay-5ussuja_/target.py` | `6c79a933a1ae4fb58c555f07238af981f55bbfb22dd79715461ac1ae39315eca` |
| `evidence-private/dvs-replay-5ussuja_/result.json` | `a88d998db15cd801041d4becad354cf77ad2f60d25ff8a08c60c4bbb79097768` |
| `evidence-private/ov-diagnostic-sy21w3ga/target.py` | `a571adec49c2e7662a789d5758f4086fde8ce74086950cf1bc42b06a2207bf4d` |
| `evidence-private/ov-diagnostic-sy21w3ga/result.json` | `021fd6ccb3d407593ba45589b72f919c7091316283cc6a152c7c98c337bd1d14` |
| `build/delivery-8zl_751t/replay.zip` | `42bb44563048a94615b98cb0fed5b18c7e1ad14b5b52eecfa36b3649459b9e9e` |
| `build/delivery-8zl_751t/install.zip` | `6c3691a8260c0ddede8cd36ab8f8effcbe1af9bceb210c45f7af14d36cfc16f5` |

## 2026-12-17 23:49 KST · E850 실기 합성 화면·GPU·J5와 설치 회수 확인

- 8d05996, 동일 OV5647 부팅에서 재생 761141바이트와 설치 묶음 3287046바이트를 각각 대조했다. PC IPC 변경 후 실제 소켓 테스트도 통과. [보드 표시 증거](ANALYSIS_KO.md)는 앱이 작성한 합성 캔버스 41694바이트다. PNG는 IHDR·IDAT·IEND 3개 구역과 CRC, 크기를 확인했다. 개인 원본이나 장치 덤프는 포함하지 않았다.
- 23:46 보호 126회, 최대 간격 126.08 ms, 최고 48°C, 949704이벤트를 11.558초에 재생. 183묶음, 192구간, 56번의 합성 동작 추론. CPU와 실제 Mali-G52 결과 18쌍과 X11 표시 8번 모두 일치했다. GPU 최대 377 MHz, 사용률 표본은 전부 0%. GPU 커널 1468566 ns와 전송 포함 7487893 ns, CPU 3654984 ns. 전송 포함 측정으로 CPU를 기본 표시기로 선택했다. 최대 해독 7989 µs. 카메라 전원 및 CSI 동작 없음.
- 23:47 J5는 읽기 전용으로 점유했다. 커널 사용자 메시지의 고유 표식 1개를 411바이트 수신에서 확인했고 종료 후 포트를 해제했다. 부트로더에 송신하지 않았다.
- 23:47~23:49 보드에 별도 서비스 추가 → 기존 OV5647 설정으로 회수 → 최종 배치. 원본 17개와 보호 파일, 기존 서비스 상태와 PID, 무적재 사전 검사, systemd 문법과 설정 재읽기, 저장 환경과 파일 4개를 대조했다. 회수했던 추가물은 `.e850-dvs-9eb953ddeca5d3e5` 경로들에 보존했다. 일반 OS의 제어 프로그램이다. 전원 조작, 부팅 파일·GPT 변경과 모듈 교체는 없었다. `NPU_NOT_OBSERVED`는 원래 검사기의 USB 장치 탐색 결과다. Mali 연산에는 영향이 없다.
- 설치·회수·최종 배치의 최고 온도는 모두 50°C. 보호 표본은 95, 34, 93회. 다음 차례는 무전송 등록을 위한 감독하의 정상 재시작이다. 현재 선택은 TRIAL, 최종 파일 표 SHA-256 `9eb953ddeca5d3e5f537a3db949f5f34ccefbdca826700fb27a35ec8c257a43c`.

| 항목 | SHA-256 |
| --- | --- |
| `docs/evidence/dvs-replay-20261217.png` | `6013a83693c3c438dceaa78c0f834bc82a981037fbd88e6b819c9beb6a7d6ffb` |
| `evidence-private/run-replay-_d3y0xim/socket.out` | `fa7070668d81485a80c94966fef951e264a5db453f431fd797711aeb3f2405c2` |
| `evidence-private/run-replay-_d3y0xim/send.py` | `eb56ea7e9edd99f05f09c059e39bf370e3ae482108bbc310756b70be6c74260f` |
| `evidence-private/run-replay-_d3y0xim/frame.py` | `b85c454a97ae20f2f48cbc73b3eea99d9061baaf7f181da2157d8808f3255f46` |
| `evidence-private/run-replay-_d3y0xim/success.json` | `81c14d67f7b8aa82718b3a0d02c45fcf0a9590a3240e738cd2b435724009765b` |
| `evidence-private/run-rx-u7ljxyyx/serial.uart` | `df417b8e6c95a696cfdfa514344d55ced32981057928c5d22f14299ba5aba96d` |
| `evidence-private/dvs-replay-7t0mwza6/target.py` | `4cf5059eefe5d1c9dcb2f748a26cf0134181a9afb0ec69be230c138414ef2808` |
| `evidence-private/dvs-replay-7t0mwza6/result.json` | `be52090aadfaffc3615b656dea78786b1f6658f8e85a47c927f7c5fdee772bd4` |
| `evidence-private/dvs-rx-1oas15uo/target.py` | `83394ef36c701bece7149c47410a0cfed3a9f415c8cb1bdef7b2da0f2f328249` |
| `evidence-private/dvs-rx-1oas15uo/result.json` | `f523f685693374f4eb15d28c6349100f4887f0b7611836da8596ab7b3661e0bc` |
| `evidence-private/dvs-prepare-vjqe0m09/target.py` | `f17664f5dace39c2246c3217ec56caa59a2a285339a27f9bf29cc75fc4987e69` |
| `evidence-private/dvs-prepare-vjqe0m09/result.json` | `a497ae634869cce477bd330021a53b7938d3c959bf2e53c8b5a10a2f1c7f6baa` |
| `evidence-private/dvs-withdraw-nw7a1pxu/target.py` | `43c551e48b549f77568448e6cb3ddcc142be7269e99bd8fbdcf18216e77126cf` |
| `evidence-private/dvs-withdraw-nw7a1pxu/result.json` | `db754ebbf37a8668062275e7f271466a9d55f26750ef76b67ed0a2fece6c0c2a` |
| `evidence-private/dvs-prepare-s23a4tlb/target.py` | `9e16158db507b7185051bf89a238f50c34b111155286a6db51dabfb8ebb736ab` |
| `evidence-private/dvs-prepare-s23a4tlb/result.json` | `7382c7af07ba65684be22ef446de686987f3d9e868dd13fdd04da6c15d0f8555` |
| `build/delivery-8zl_751t/replay.zip` | `42bb44563048a94615b98cb0fed5b18c7e1ad14b5b52eecfa36b3649459b9e9e` |
| `build/delivery-8zl_751t/install.zip` | `6c3691a8260c0ddede8cd36ab8f8effcbe1af9bceb210c45f7af14d36cfc16f5` |

## 2026-12-17 23:55 KST · 정상 연습 부팅과 영상 노드 준비 전 접근 진단

- b740f99에서 FTDI를 수신 전용으로 열고, 전환 전 보호·서비스·설치·복구·무점유 및 승인 응답을 확인한 뒤 Linux 정상 재시작 1회를 요청했다. 전원 종료나 UART 키 입력은 없다. 251406바이트 UART에 저장된 U-Boot와 같은 커널 인수, 실제 TMU 3개와 완료가 있었다. 새 부팅 지문 앞 8자 b0a48e4d. SSH, 무선, Xfce, Windows 뷰어 1개, COM12로 관리가 돌아왔다.
- 43.783초에 별도 DTB 확인, 46.305초 코어와 46.516초 센서 준비, 46.658초 포트 등록을 관찰했다. 46.448초의 커널 기록 2386에서 보호 제어기가 중단했다. LDO32 disabled, 사용자 0, OV5647 드라이버 없음. 포트·FIMC만 적재했고 CIS를 부르지 않았다. 추가 부팅이나 전송을 하지 않는다.
- `is-resourcemgr.c` 1625~1639에서 코어 준비 전과 IS_SENSOR_PROBE 이전 접근을 -EAGAIN으로 돌려보낸다. `is-video-ssvc0.c` 147~150의 메시지에 VC0와 fail이 모두 있어 실제 수신 실패 조건과 겹쳤다. `is-device-sensor_v2.c` 2005~2006에서 완료 비트를 공개한다. UART상 v4l_id의 코어 23개와 SS1 계열 5개 모두 해당 준비 전이다. 서비스 종료 시 insmod가 진행 중이었다는 원본도 있어서 현재 상태와 전체 커널 이력·UART를 따로 대조하는 읽기 전용 검사를 만들었다.
- PC에서 보존한 UART와 전송 형식 23줄 최대 739바이트를 대조했다. 실기 대조 전에는 센서 보호를 변경하지 않는다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `810fbb33edbbfd431cb3a39db20c8757228c2f25e89f0de89ae52131ea071751` |
| `tools/registration.py` | `7e82a2abd40005498cebd1348837f7252d35bfad4847c9b2fbfa6b37afc1f62f` |
| `tools/hardware_trial.py` | `484186b5c79e32b085883c6608b4169d18e25b51b73320121d51a4bb11548735` |
| `evidence-private/run-rehearse-682_5q8v/before.py` | `595ed09d9d7301ab95df3ba6944b8b3685dae16f06ca050870ac9a15ebb20934` |
| `evidence-private/run-rehearse-682_5q8v/reboot.ps1` | `370a0d75d97e77872270383551f9453421977d84ea72e6fdc3ca4adaa4813551` |
| `evidence-private/run-rehearse-682_5q8v/out` | `9ccec6589afddcb4f003e257d2b9b0c0efd60127a05c3d8a9585d3dbc0bcb0b2` |
| `evidence-private/run-rehearse-682_5q8v/serial.uart` | `a0516744e5f379592438147e83561ceeda07e8e0aa42bbd9e7bde5d5d4e3590e` |
| `evidence-private/run-rehearse-682_5q8v/success.json` | `cb8e42586998b6e1311aa6229083e2d24abd15f2512e1ff0bdf6ffb65df54ffa` |
| `evidence-private/dvs-status-e19_p_5q/target.py` | `9959747a09400403e8e6053a01f664f38a3620b8c83088f054a96847f0263f9e` |
| `evidence-private/dvs-status-e19_p_5q/result.json` | `8940cc9afc6f20da2b80c7c70ad27fb22db309e45c750cca51c14cd738678fc5` |
| `build/driver-l_8953dn/drivers/media/platform/exynos/camera/is-resourcemgr.c` | `dbef67d542ee109ac6be4294cb4e05d9d1367bdbe25957b8718625a458a9490d` |
| `build/driver-l_8953dn/drivers/media/platform/exynos/camera/is-video-ssvc0.c` | `afdcc656309a08215d9312aeb206e2cb2d37facfc9a36be5a36bdc9418be7992` |
| `build/driver-l_8953dn/drivers/media/platform/exynos/camera/is-device-sensor_v2.c` | `979a37782a7df43a43ac56f8ee97c3a04a3d3361402dd2715df53c26840ef2a5` |

## 2026-12-18 00:01 KST · 등록 이력의 실기 대조와 한정 수정 시험

- dc46fbc의 읽기 검사에서 원본 커널 기록 0~2443, 보호 지표 4개와 UART 원본을 대조했다. 최초 검사기에서 보존한 2084~2386의 22981바이트가 모두 일치했다. 포트와 FIMC 두 모듈의 지문·live 상태, 코어·센서·포트 바인딩, 미결합 7-0010, LDO32 비활성, CSI 보호를 확인했다. 초기 구간 보호 27회 최고 51°C, 대조 직후 최고 42°C.
- 기록 순번 2084가 전용 DTB, 2366이 코어 준비, 2386이 VC0 준비 전 -11, 2393이 센서 준비, 2410이 포트 완료다. 조회 28건의 순서와 내용 SHA-256 `0e7d36c1ee43b83b36a7913879d1ad13caa6fe7efdee8392a14ce11dff12c64e`가 UART와 일치했다. CIS 시도, 사용자에 의한 센서 사용과 전원 제어가 없었다.
- 해당 버전의 준비 전 호출 위치·단계·반환값·개수만 분류한다. 실제 UART 원문을 PC에서 재생해 23+5를 확인했다. 경계 오류 17종과 이력 오염 4종을 차단했다. 호출 대역에서 남은 모듈 1개만 선택했다. 보호·전원 상태 전이와 PC 디렉터리 교환, systemd 설정과 전이 11종 검사를 통과했다.
- 실기 반영 후보는 boot, panel, protection, selector 네 Python 파일과 그 지문만 변경했다. 원본 21개·로드 모듈·다른 입력을 그대로 확인한다. 같은 부팅에서 과거 증거를 먼저 보존해 원자적으로 교환한 뒤 승인을 한 번 소비한다. 67줄의 수정 명령과 23줄의 확인 명령을 PC에서 정적으로 검사했다.

| 항목 | SHA-256 |
| --- | --- |
| `evidence-private/dvs-review-tyzxq_fz/target.py` | `2c73c3e2f1e19519338c0ef763bb9f977846a08d4615326e65a67c26dd0fa043` |
| `evidence-private/dvs-review-tyzxq_fz/result.json` | `a5fd0764021cf17d7f056ad75c116b59ce8674edab48436c2b9c8635349b6c99` |
| `tools/registration.py` | `50ad2d30036e73911be043d8130f718678bb883944053e787e8d1df00e9acd32` |
| `tools/rollout.py` | `69a5220a925a4153a03516160d411f93cb41bb354cbc8dbbf46408013065bccc` |
| `tools/hardware_trial.py` | `2198ae89f4996e41e8a7474cfa37654f136105356608f3488acd0437bb88fd6b` |
| `tools/runtime/boot.py` | `cee79dec885e6178d0158fc91827680776c413ec2c04e26c4e62802edf683e4f` |
| `tools/runtime/selector.py` | `e9cc8b1aef0f611edfc76bbd4545c2fc0a9944e92b664e851c8aebca786f9842` |
| `tools/runtime/panel.py` | `0459c38ead182d7986c6c59937bed936d750e07229ff5c823464b481340266c6` |
| `tools/runtime/protection.py` | `25e295f04f9b1e58c78f2a3366a6c2191999d566f098681a25af378cbbd9a32d` |
| `tests/test_registration.py` | `bcebfbfb9dd4f29a292c4ddab943083d2983f3e847cc4539ec90b31eac5a64ce` |
| `tests/test_selector.py` | `171451275040d9eea97438e347c9108ff7f1a9e0ad8e649a0446f84017de9c47` |
| `build/delivery-1j1g4ohf/replay.zip` | `75ea8e9c20f84232cf49319759f37c82cbbf41372e98d4d27d88f263f8d827d7` |
| `build/delivery-1j1g4ohf/install.zip` | `b93298269f017d25d34c4c96b262522219100eab7f5843ad2895baf31da248ac` |
| `build/delivery-1j1g4ohf/receipts.json` | `62447f277bafbcfcd0b8dd51961f8f15595b07c6c3bb1256fb6bf3b64b3c32db` |

## 2026-12-18 00:03 KST · 등록 이력의 커널 링 재정렬

- 0f9afc0의 동일 부팅 사전 대조에서 EPIPE로 중단했다. 별도 읽기 진단에서 장치 두 개는 정상이고 기존 파일들과 FAILED 상태가 그대로임을 확인했다. 첫 번째 기록 결합은 0~2484에 성공했으나 그 직후 원본을 두 번째로 단독 판독하면서 EPIPE를 받았다. 교환과 모듈 시작 전이다.
- 등록 확인과 서비스의 이력 재구성 모두 D04의 검증된 join_records를 사용하도록 통일했다. 부팅 저장본의 지문, 마지막 구간 중첩과 같은 원문을 확인하고 그 이후에는 EPIPE·누락을 거부한다. 실제 UART 기반 PC 재생 중 초기 EPIPE를 추가하고 중첩 뒤 EPIPE를 포함한 손상 이력 5건을 거부했다. 68줄 정적 송신 검사 통과.

| 항목 | SHA-256 |
| --- | --- |
| `tools/registration.py` | `3003adbc0c7839a92fc636e4e3426a1261b76c14d189e84cecf46b3823e494e2` |
| `tools/rollout.py` | `f6b2a64a0b67ba1d9fd2ba26a4ce28138d83834e5f3fce7d26404e0b94cfe05d` |
| `tools/runtime/protection.py` | `a3662a7953d93384d57aa26269eab973462e8ef2d23d1724ee924d7834cbe28f` |
| `tests/test_registration.py` | `4dd5b629558fb5caaf53de301215a3c5493ec89d35fc9f10886b137e6199af17` |
| `evidence-private/dvs-correction-pven1ui0/target.py` | `043952843b2b2e5f3566b5342b061cc6ddc4172850abedba94c6193cad57d957` |
| `evidence-private/dvs-correction-pven1ui0/result.json` | `f1288da95685d6b4b6edf903e9512f4d63fb97cd7c5c6abe8ff5ce5ec8624ecf` |
| `evidence-private/dvs-review-ldgizrkb/target.py` | `ddda895fd2c2ecf77681e9425b8781be56e1e9828ec0fe222ff893077f063039` |
| `evidence-private/dvs-review-ldgizrkb/result.json` | `bfac90c3401bf77ae00d1dd2eda3ff245ff65db5e9026c85d2df52923aab77fa` |
| `build/delivery-00h93lst/install.zip` | `9fa9bdbcc182a2ae8bfbeaa8eeee99077e38e6ca213e68a5459a43579158355b` |
| `build/delivery-00h93lst/replay.zip` | `2ccaaabf785e930a972dc38d4f2381c95afa0c4044f3034b42f453c185b775f4` |

## 2026-12-18 00:05 KST · 프로그램 교환과 새 상태 확인의 프로세스 분리

- bb3f3d8에서 보존 기록과 실제 로그가 순번 442부터 중첩했고 2508까지 검증했다. 네 파일을 변경한 묶음과 이전 묶음의 원자적 교환 성공 후 이전 Python 모듈이 새 REVIEWED 단계를 읽지 못했다. 실기 확인 결과 같은 b0a48e4d에서 전이 3, 포트와 FIMC만 적재, 전원 꺼짐, 센서 사용자 0이다. 기존 서비스 실패 상태도 보존됐다. 교환을 반복하지 않는다.
- 교환은 새 상태 JSON 원문의 읽기 대조까지만 수행한다. 시작은 새 프로세스에서 현재 표와 보존한 전체 표, 직전 선택과 네 로그, 현재 모듈과 실제 무점유를 확인하는 경로로 분리했다. PC에서는 두 단계의 작업 범위와 26줄의 별도 시작 프로그램을 검사했다. 조회 결과에도 실제 선택 파일에 기록된 지문과 호스트 기대값을 구분한다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/registration.py` | `6557433fb0b911b7a25c648b94fb4a025ead2cfe61e4c96de37794645151b34f` |
| `tools/rollout.py` | `ff93e9c074875a360e53233c7f175db5ba6c8478733c83a65f9ab8bfc85407e0` |
| `tools/hardware_trial.py` | `2fdf188375990e7b2629019ef8059ee906b9375dfb7f331e6aef1f69c6ce7627` |
| `tests/test_registration.py` | `27f7dbe9942eddf570658772476a446b15653f87e73d8301cbfeb70ada4ab453` |
| `evidence-private/dvs-correction-xkg5l4m4/target.py` | `13e2bea2d605cb01e65ecada6885bd7acea65c37f53a3b9a394f7eea0f9656c4` |
| `evidence-private/dvs-correction-xkg5l4m4/result.json` | `1bc017a7c39f3fa2ef2c2d5f346fc95adb4948a0e7d971a6b9d4612adf2d9177` |
| `evidence-private/dvs-status-4va0vznm/target.py` | `b082041541731181da6de4360550d7e8be455cac02e505c4a106f1aaadcc1fc3` |
| `evidence-private/dvs-status-4va0vznm/result.json` | `e09b06eafa4d60bcb41e16b1f84177a943857d7c0906fba0520597e580142dbc` |

## 2026-12-18 00:05~00:06 KST · 실기 무전송 등록·두 번째 합성 재생 통과와 READY

- 이 저장소 75b89aa의 별도 프로세스에서 같은 부팅 b0a48e4d, 교환 전후 묶음과 증거, 순번 0~2526과 442부터의 중첩을 대조했다. 첫 등록의 코어 준비 전 23건과 센서 준비 전 5건의 -EAGAIN을 보존했다. 포트와 코어는 재적재하지 않았다. 누락된 CIS 한 개를 등록해 순번 2527에 7-0010, port=1, no transfer를 확인했다.
- REVIEWED 3 → TESTING 4 → TESTED 5 → READY 6. 원래 7-0036은 미결합, CIS 0, 센서 전원 LDO32 꺼짐, 사용자 0. 센서 전송·DMA·전원 상태 전이 모두 0회. 대기 신호와 원격 화면, 복구 콘솔, 기존 부팅 3개 파일 및 복귀본과 저장 환경 대조 통과. 최종 온도 G3D 37°C, LITTLE0 39°C, LITTLE1 38°C.
- 두 번째 [실기 재생](ANALYSIS_KO.md)은 합성 이벤트 949704개, 183묶음, 192구간, 추론 56회, X11 비교 8회로 11.557초였다. CPU 198회, GPU 18회·바이트 비교 18회 일치. 보호 표본 135개, 최대 간격 135.59 ms, 최고 45°C. GPU 표본 최고 7%·377 MHz. 커널 보존 38312바이트 SHA-256 `503587f3e6075c86845ff1ba7297eab9db1c3ebba8106b40cb85fb4f78e793d6`, 상태 JSON `92cd26c2ec4d2dc174b2b220d06008c09638e8cc9f07e2fd8b848e91cb1851fa`, 재생 화면 `af3c44201c5abeccbf44680194159a4f12b1687ed69417a14a597409df45f995`.
- 정상 재시작 한 번 이후 같은 부팅에서 수정과 대조를 끝냈다. 추가 재시작과 종료, 센서 접근은 하지 않았다. 전원을 끈 뒤부터의 수정본 전체 기동과 실물 장면은 사용자 교체 후에만 확인할 수 있다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/runtime/boot.py` | `cee79dec885e6178d0158fc91827680776c413ec2c04e26c4e62802edf683e4f` |
| `tools/runtime/selector.py` | `e9cc8b1aef0f611edfc76bbd4545c2fc0a9944e92b664e851c8aebca786f9842` |
| `tools/runtime/protection.py` | `a3662a7953d93384d57aa26269eab973462e8ef2d23d1724ee924d7834cbe28f` |
| `tools/runtime/panel.py` | `0459c38ead182d7986c6c59937bed936d750e07229ff5c823464b481340266c6` |
| `build/delivery-00h93lst/install.zip` | `9fa9bdbcc182a2ae8bfbeaa8eeee99077e38e6ca213e68a5459a43579158355b` |
| `evidence-private/dvs-continued-yprfm2if/target.py` | `520fe8c9523c0cb9af33e96e98614548669b21b93ca116287176d9746e8dd4c9` |
| `evidence-private/dvs-continued-yprfm2if/result.json` | `b6a4dc574103b8809523ef87cc511f30fc2640ac1e357a986e9240b2b6b1d46a` |
| `evidence-private/dvs-status-s0r8gtj8/target.py` | `b499d77ee6bd95d14f7794a1c42f761e2ccbd2ad3ea346ba1ebb9c3dd563ed65` |
| `evidence-private/dvs-status-s0r8gtj8/result.json` | `e4768db04176201026c8e2e1b094f5a9653eae427a654f22c1ce72497dc09545` |
| `evidence-private/dvs-confirm-7ih8nk4l/target.py` | `f27b7bcd9c9c62b4e9310a1a4bb7ce794a7e5ecabafa0c08c34806c7d80ef2e9` |
| `evidence-private/dvs-confirm-7ih8nk4l/result.json` | `14d5060d7d8c5ace267aefd4b3c0e6e736ec3e3addad2c0bd4e2faab00cfcd3d` |
| `evidence-private/run-continue-review-xeahh8i_/success.json` | `68d3b5fb27da3762a8f60ac3cfeede0d8cc05efd6b165a2fea8936ed4b28ef90` |
| `evidence-private/run-confirm-go1j9c_9/success.json` | `97232e1e24be6469542bde63b05ff8076ee8b9230e0ca83d8aa2597384e5cdac` |

## 2026-12-18 00:14~00:16 KST · 대기 화면과 종료 절차 검사용 PC 프로그램

- 대기 중 종료 버튼을 실제로 누를 수 없으므로 X11 앱 영역 조회, 임시 상태 전이, 실제 소켓 준비 후 취소를 분리했다. 두 상태 검사에서 같은 부팅, READY, 보호와 무점유, 원래 21항목, 종료 서비스 제한과 대기 신호를 확인한다. 임시 상태 전이에는 실제 경로를 읽기 전용으로 지정했다. 점검용 소켓은 CHECK 한 줄만 송신하며 토큰은 보드에서 폐기한다.
- PC 전용 검사에서 Python 3.11 구문과 두 전송 경로 23줄·최장 739바이트를 확인했다. 모의 응답 7건, 임시 전이와 PNG 5건 통과. 잘못된 PNG를 거부하는 예외는 호스트의 ValueError이므로 검증기의 예외 판별을 바로잡았다. 아직 실제 확인창이나 종료를 실행하지 않았다.
- 기존 이력 중 같은 SHA-256 행 뒤에 삽입되어 역순이던 23:03~00:05 항목은 시간순으로 복원하고 모든 원문 행이 같은지 대조했다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/desktop_evidence.py` | `61ea4c0c84cb0c24f7ed38fffd8172fef6d19932b37852b735207c7e90c33e35` |
| `tools/rollout.py` | `cc3e1a132a621fda1b135e3532023798d7db7861e611ad759797c23c385682b9` |
| `tests/test_desktop.py` | `d99e104502303b96dd67d9c294cff17a6f4d1e181a1581820eb16c1d72a57686` |

## 2026-12-18 00:16~00:20 KST · 보드 대기 창·종료 사전 검사와 참고 스캔 조건 대조

- 513457d에서 기존 SSH 계정과 X11로 [대기 창](evidence/dvs-ready-20261218.png)을 00:16:38 KST에 확인했다. Windows 뷰어 1개, 터미널 0개, 서비스 9개 active, 부팅 b0a48e4d, CIS 0, 두 장치 suspended. PowerOff.desktop 소유자·모드·해시 일치, OV 아이콘 없음. 766×500 앱 캔버스만 읽었다. 좌상단 제목 일부가 검게 수집됐지만 READY, Close, 종료 안내와 센서 비활성 문구를 확인했다. IHDR·IDAT·IEND와 CRC, 화면을 확인하고 다른 화면·인증 자료 없이 동일 파일을 게시했다. 이 실물 사진 없는 화면은 종료 위치를 설명하는 용도다.
- 00:16~00:17 COM12에서 실제 보호와 대기 신호, 종료 서비스 환경을 확인했다. 임시 /tmp 선택만 ARMED로 옮기는 모의 콜백에서 PRIVATE_STATE_OK를 받았다. 실제 /var/lib/e850-dvs 경로는 이 시험 프로세스에서 읽기 전용이었다. 이후 별도 검사에서 실제 e850 계정으로 종료 소켓의 준비 응답을 받고 송신을 닫았다. 응답 토큰은 보드에만 있었고 처리 건수는 1 증가했다. CHECK_CANCELLED, 종료 예약 없음. 실제 선택 파일의 전후 SHA-256은 `0ae144c8a646f36b4f191d40feb539f7d2ec6f07bbc875d40ab6ebc2a6611148`, READY 6 유지. 최종 온도 39·42·41°C. 사용자의 확인 버튼과 실제 전원 종료는 아직 실행하지 않았다.
- 교수님 쪽 변경이 병합된 포크 e514a95b의 실행기·실험 이력과 실제 빌드 입력을 대조했다. 마진이 각각 17과 2다. 설정표가 지정한 2를 그대로 두므로 약 494 µs를 예상한다. 별도 수신기 설정 1600 Mbps, PLL 00/8B/B0와 128행 해독은 참고 이력과 공통이다. 스캔 속도와 24시간 가동 기록은 다른 환경에서 나온 값이다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `cc3e1a132a621fda1b135e3532023798d7db7861e611ad759797c23c385682b9` |
| `tools/desktop_evidence.py` | `61ea4c0c84cb0c24f7ed38fffd8172fef6d19932b37852b735207c7e90c33e35` |
| `evidence-private/run-panel-_dft853k/panel.py` | `ce1e772537206d0cc992e8e1f13e1cead8a30596c4d5de80a9d61078b5308869` |
| `evidence-private/run-panel-_dft853k/success.json` | `0d985cbc1e6d6b0f9dcbe9abe4f78206a291b4cc195aa5978972b391dbdab881` |
| `docs/evidence/dvs-ready-20261218.png` | `470a2df0288957cf7db8de7cc8be780d4cc20cfe39c817287d615f9c47d19ecd` |
| `evidence-private/dvs-power-dry-vdrznciz/target.py` | `93c8615dff2a2943d4427fa51535f47b097f52d5a4c3291b5ad6417b5560521a` |
| `evidence-private/dvs-power-dry-vdrznciz/result.json` | `df7b2a9ef5504ae4d0bc3a8dfb8f3e53931370418e1840ab6ebbb13068142aab` |
| `evidence-private/dvs-power-check-sg34tmvg/target.py` | `e1bc18b65732a737f2c54df0d25f98d455d9c1729e82df8bb25c5c65c1123430` |
| `evidence-private/dvs-power-check-sg34tmvg/result.json` | `dc3180f7d2cce2464a771b2bcf0d97047c64f69d0eea884f99876b4f9cef47d4` |
| `evidence-private/run-power-dry-7xqyl9v7/success.json` | `efcd5466bdaa1f7d0c73ba78e2760fa09ccc17c7e3af30c963b13eb4126fe945` |
| `evidence-private/run-power-check-i75rahie/success.json` | `76e0ee8f5d07ecf72ddaf647918ba28a4df99f7525f75a4c9b588dbd778e6a13` |
| `private/fork-e514a95b/tools/board/dvslive.sh` | `6d1fc9ad16d6c14fe2733689f23fb164b1fa1290fcfc3b744e4f071403396b90` |
| `private/fork-e514a95b/docs/E85096-LINUX510-BOOT.md` | `c3733fcfb25146782bbde37988442a5cace87044ac021381eb996b8bced04983` |
| `build/driver-l_8953dn/drivers/media/platform/exynos/camera/sensor/module_framework/cis/is-cis-s5krc1s-setA.h` | `70188f285db1dd93e261297774367ff6e032ef14127bc10d20ed2c2ec05f55d2` |

## 2026-12-18 00:21~00:24 KST · 센서별 원격 확인 도구와 실물 확인표

- 실물 사용 시 J1과 UART를 연결하지 않아도 상태를 확인하도록 세 단계를 분리했다. 사용자 계정의 SSH와 기존 뷰어만 사용한다. 상주 서비스에 변경은 없다. 소유·모듈 지문, CIS 단계, 전원 레일, DVFS, 3개 온도와 보호 IRQ, 읽기 전용 CSI 상태를 확인한다. 실시간 장면을 읽지 않고 모드·시계·묶음 수 세 위치만 비교한다. 카메라 장치 메타데이터는 열지 않고 stat과 sysfs로 확인한다.
- PC 검증은 준비·수신·종료 세 단계와 공개한 앱 그림 두 장으로 진행했다. 시계와 숫자에 작은 글자의 가장자리 픽셀이 많아 단일 색상 개수만으로는 대기 문구가 보이는지 판정할 수 없었다. 색상 채널별 최소 밝기를 적용하고 합성 모드 거부를 확인했다. 테스트에서 공통 선언을 제외한 단독 실행이 Path 미정의로 실패해 실제 공통 선언과 함께 검사하도록 수정했다.
- 세 프로그램 Python 3.11 구문 확인, PC 모의 상태 3개·표시 2개와 온도·CRC·과거 부팅·표시 정지 등 오류 46개 통과. 기존 제어기의 직렬 포트 요구는 유지하고 새 SSH 전용 동작에만 PC의 ACM 부재를 허용했다. 실물 입력·동작 검증은 아직 없다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/desktop_evidence.py` | `7e3db6b6fa401555c5f86288d7709b322be5ece2812175be3f107a5cbd13e19d` |
| `tools/field_check.py` | `5576578ef38e279689d0e359a925be2ff1d57c9bb33622e1f40759efab3cd050` |
| `tools/rollout.py` | `ab3bb290a17e8f8d39745b0449dedc0071e89bad4d00774e2de0b2edc5a3c6c4` |
| `tests/test_field.py` | `1f03735d614c7b39d6da8b9042603bfe89dde55a98bb46d13cf4e1d1a8f605c5` |
| `docs/evidence/dvs-ready-20261218.png` | `470a2df0288957cf7db8de7cc8be780d4cc20cfe39c817287d615f9c47d19ecd` |
| `docs/evidence/dvs-replay-20261217.png` | `6013a83693c3c438dceaa78c0f834bc82a981037fbd88e6b819c9beb6a7d6ffb` |

## 2026-12-18 00:25~00:29 KST · SSH 전용 실기 대기 관측과 종료 수신기 회귀 시험

- 0e1b505에서 00:25 KST에 SSH만으로 실기 대기를 관측했다. 직렬 포트는 두 개 모두 연결되어 있었고 열지 않았다. 부팅 b0a48e4d, 2083초, DVS 드라이버 3개와 8코어, 보호 IRQ·주파수, LDO32 비활성, CIS 0, CSI CRC 누적 0 확인. 2.380초간 시계 3종과 대기 문구 1종, 최고 43°C, GPU 휴식. 대기 중 CRC 0은 수신 품질 측정에 해당하지 않는다. SS1 81:23과 VC0 81:24가 루트 소유 0660, DMA 힙 두 개와 CAM 10:114가 0600이었다. CAM의 interactive 정책과 670000 요청값을 읽기만 했다.
- 교체 직전에만 사용할 J5 수신 전용 판정을 추가했다. 과거 정상 종료 원본을 적용했을 때 동기화가 두 번 있어 단일 행 검사가 중단됐다. 두 지점을 모두 요구했고, 마지막 잘린 타임스탬프 뒤에 마커를 덧붙여도 중복 본문을 잡도록 했다. PC 모의 원본과 과거 실기 정상 원본 두 개를 수용하고 오류 변형 66개, 제한 시간 초과와 이번 연습 재부팅의 UART 자료를 거부했다. 기존 종료 원본 SHA-256 `16a6547bd120fad02ba73dcc94afc7a6036c912fb158b68f93cd530c6ce8560a`. 이번 보드에 종료 요청 또는 종료 대기용 직렬 연결을 하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `7c17e7afc7648e601645206b949462f8c8c1b1ef027e3dc76d0bcdb9eafab155` |
| `tools/shutdown_observer.py` | `4fd2e50c6f7f2e13374aa5305eaa9d052cd87ba7ecc86f84a15b78a82cd43e49` |
| `tools/uart_receive.py` | `8a9b59e64aebab3467bf923d35bde05cbb66e62d7c491d721cb906d1d91baba7` |
| `tools/field_check.py` | `5576578ef38e279689d0e359a925be2ff1d57c9bb33622e1f40759efab3cd050` |
| `tests/test_shutdown_observer.py` | `01f46f218f23dda521b495d1359a5db4f92726f1913b934f1470dbc3f43919e3` |
| `evidence-private/run-view-ready-vxc30yy_/view.py` | `dd6da5e97f644636dabab757aed152d0c4a3bdc8ecf0d8e4f9e0bde866308235` |
| `evidence-private/run-view-ready-vxc30yy_/view.out` | `b377a597978d39cb38aab37b24b46031bcd09880761b7a0d8ac02c94fc518100` |
| `evidence-private/run-view-ready-vxc30yy_/success.json` | `ce6cecf6306beb3b237b21bf2bb535612826d533866bcdea74ee41e041211d53` |
| `evidence-private/run-rehearse-682_5q8v/serial.uart` | `a0516744e5f379592438147e83561ceeda07e8e0aa42bbd9e7bde5d5d4e3590e` |

## 2026-12-18 00:30~00:36 KST · PC 모의 부팅부터 수신·정지까지 연결하고 상세 결과 검증

- [PC 통합 시험](STARTUP_KO.md)의 입력은 00:06 설치 지문, 합성 재생 묶음, 호스트 디코더와 OpenCL 대역이다. 셸·장치·카메라·전원 전환과 실제 보호 계측을 모의 응답으로 대체했다. 최초 대역에 os.path가 빠졌고, 무허가 차단 시 생성되지 않는 감시 객체의 목록을 참조한 부분을 수정했다. 실제 운용 코드는 바꾸지 않았다.
- ARMED 7에서 모의 새 부팅 후 STARTING 8 → LIVE 9 → STOPPED 10. 세 모듈 순서와 설치 파일 해시, 양쪽 8개 대기열, 16번째 쌍의 판정과 183쌍 회수를 확인했다. 합성 23424행, 949704이벤트, 192구간과 56회 추론. 정지 요청 전 184구간 표시, 대체 0, 정지와 회수 중 나머지 8구간도 분석했다. GPU 대역 비교 18회. 실제 CPU·Mali 측정값은 00:06 기록에 있다.
- 무허가, 센서 지문, CRC, 128번째 행, 첫 VC0 순번 오류 5종을 주입했다. 무허가 때는 모듈 적재 0, 나머지는 FAILED와 정리 기록을 확인했다. 통계 수신에는 [별도 판정](FIELD_KO.md)을 적용했다. 모의 LIVE와 STOPPED를 각각 압축 전송·복원해 대조했고 잘못된 이력, 온도, 시각, 종료와 해시 등 70건을 거부했다. COM12 생성 형식은 22줄·최장 739바이트다. 같은 부팅에 대한 진입을 송신 전에 차단했다.
- 이 결과는 PC 대역 시험이다. 숫자와 출력은 콘솔에서 확인했고 사본과 생성 보고서는 시험용 임시 폴더로 제한했다. 현재 보드에서 추가 적재·수신·종료를 하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `9e1abfb10aeeaa7f7ac68ba3120d642e707cc71445ec9c3fb4d93de5bb76dff3` |
| `tools/sensor_report.py` | `3a80e49b2dad709799464bfa3771d89afde0ac2db79d5f66e7a8ab7d85905e09` |
| `tests/test_acquisition.py` | `9c1a6bf7d777fbb88c8d8773047c507bd39ae9641cb269bc613ea81df7ae8def` |
| `tests/test_capture.py` | `ac092b2ba98a5aac532cd5e83fdde3ca8f9fd4cc53467bb17dd34bfcf7444944` |
| `tests/test_pipeline.py` | `e1cf20e89b40e4f11499c54152c5cbc3ed58b3c0bf2249955e0e5201847a9ed6` |
| `tests/test_protection.py` | `59a26916d05ee3e81c4a9cb7a5c20b43babe62821192eefac27e7d20971a78a2` |
| `tests/test_selector.py` | `171451275040d9eea97438e347c9108ff7f1a9e0ad8e649a0446f84017de9c47` |
| `tools/runtime/boot.py` | `cee79dec885e6178d0158fc91827680776c413ec2c04e26c4e62802edf683e4f` |
| `tools/runtime/capture.py` | `8fb5a5b60acf23bad610093848ad66ceb677feae19468743d8b62c32e2ad8646` |
| `tools/runtime/pipeline.py` | `7bd8bf27aadad8ae9d04ae08ef2eb37f07cd5ad660e257258b62e7e45a1852b8` |
| `tools/runtime/protection.py` | `a3662a7953d93384d57aa26269eab973462e8ef2d23d1724ee924d7834cbe28f` |
| `tools/runtime/selector.py` | `e9cc8b1aef0f611edfc76bbd4545c2fc0a9944e92b664e851c8aebca786f9842` |
| `build/delivery-00h93lst/install.zip` | `9fa9bdbcc182a2ae8bfbeaa8eeee99077e38e6ca213e68a5459a43579158355b` |
| `build/exercises/host.so` | `5089208935261323b985ebcfc72e0654fdd667dda7401faa27f0761a1d17cb79` |
| `build/exercises/mock.so` | `5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760` |
| `build/learning-2/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |

## 2026-12-18 00:39~00:44 KST · GitHub 검증 보고서와 과거 빌드·기록 대조

- [검증 보고서](REPORT_EVIDENCE_KO.md)에 실제 기동과 보호 확인, 실기 합성 재생, PC 대역과 실물 미검증 항목을 구분해 모았다. [검사기](../tests/test_evidence.py)는 Git에 기록한 경로와 비공개 원본의 경계를 확인한다. 보드와 직렬 포트에는 접근하지 않는다.
- 이 항목 직전의 경로·SHA-256 표 261행에서 중복을 뺀 226쌍 중 저장소 현재 파일 70쌍, 과거 Git 원본 36쌍, PC에 보존한 비공개 원본 118쌍을 확인했다. 나머지 2쌍은 추적기가 들어가기 전의 라이브러리가 같은 출력 경로에서 갱신된 경우다. 487e4b8의 events.c·events.h·planes.c를 별도 경로에 꺼내 당시 명령으로 GCC 및 AArch64 GCC 13.3.0을 사용해 다시 빌드했다. 원래 두 개와 바이트 지문이 일치했다. 현재 사용 중인 라이브러리는 바꾸지 않았다.
- 보고서 추가 시점의 Markdown 13개 문서 내부 링크 142건, 설치 26파일·재생 16파일의 목록과 내용, 12월 17일 비공개 사진 4장의 크기와 SHA-256을 대조했다. 임시 입력으로 경로 이탈·형식·해시·링크·추적 범위·사진 불일치 13건을 각각 거부했다. 표 집계는 이후 항목으로 늘어난다. 외부 서버의 URL 및 본문의 모든 서술을 기계 검증한 결과로 사용하지 않는다.

| 항목 | SHA-256 |
| --- | --- |
| `tests/test_evidence.py` | `e2abccd2467502cd26428b10fb2ed99422ee27fd3b6abe8a28970081ea38dc97` |
| `docs/REPORT_EVIDENCE_KO.md` | `3e48a1424717c77059781d5d6b68b6275d122c0ef719bc339b4da2f0be0d90ea` |
| `build/trace-487e4b8-mTiZ247s/build/exercises/host.so` | `e7bf31303d6f4ba1a04fb1b260fd7d6194b3d37f29d00ac976069cdc535510f0` |
| `build/trace-487e4b8-mTiZ247s/build/exercises/arm.so` | `ff2ff2f45598ede93525d0b158c7c80fe84a8843ed2bdd6f691eadf36a4b29a9` |
| `build/delivery-00h93lst/receipts.json` | `4304f827ed41cd3793d3ef42f541e404a392eecb6af39c92d9e4f46740c49e00` |

## 2026-12-18 00:44~00:48 KST · 스캔 경계와 128번째 행, ARM64 설치 라이브러리의 독립 대조

- [포크 11.46의 128번째 행 진단](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L3015-L3018)과 [패킷 형식](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/tools/linux510/dvsview.c#L393-L450)을 대조했다. 기존 재생은 각 행의 시작에 스캔 하나가 있었다. [새 시험](DRIVER_KO.md#스캔이-행과-묶음-경계를-넘는-경우)은 행 길이와 스캔 길이를 독립적으로 정하고, 밀리초가 달라질 때만 REF를 넣었다. 이전 데이터가 없으면 시각이나 열을 추정하지 않는다.
- 고정 시드 314159, 271828의 합성 입력 SHA-256 `1d4d3eff35f855b6ae02d0cb2867f3cdc11410e7e178b2b934837ea4aec60075`. 18 MiB, 2,304행, 780,609단어. ON 532,808개, OFF 629,619개, 이웃 검증 303,923개다. 128번째 행의 SUB 14개, 이전 묶음의 열을 이어 쓴 시작 8회. 시각 2,268개, 종료 2,267개로 최종 스캔 중간에서 끝났다. 시각 순환 1회, 간격 247~741 µs. PC에서 거짓 시각·종류와 246·742 µs 오류 4건 각각의 위치 및 오류 유지도 확인했다.
- PC에서는 C 해독기의 결과와 Python의 픽셀별 기준값을 대조했다. 이어 설치본 events.so와 같은 ARM64 라이브러리를 QEMU에서 동적 연결했다. 합성 입력과 기준값을 순서대로 넣은 자료 SHA-256 `10ce312fa7b90c26801c7eb19a344f2ea02b4a444874828aed9c1aa23d4d4429`. 60 ms 구간 18개, 각 묶음 말미의 미완성 지도와 격자, 계수값이 일치했다. 보드 접속, 실제 수신과 설치 변경은 없었다.

| 항목 | SHA-256 |
| --- | --- |
| `tests/test_stream.py` | `4b4ed01aaeaf1b7e3785e634c9da6e3e6785744791db47defdcd67b64cc6fff1` |
| `tests/stream.c` | `3ba59610fee4eca6dcc8ed000dd60f6fd0c6530304aeefb057a4ae5724ff697a` |
| `tools/runtime/events.c` | `c84e76b08a81685b881867313889931618db5a576285f4e8aa31ecf0d9012ed3` |
| `tools/runtime/events.h` | `f76fd37de5d0816d71bdd4eb4a1fe5fb15b4ddb90a8ef93ecd0fd4cc19c49c5e` |
| `tools/runtime/decoder.py` | `933af166a6b5d4ed921d26bf40b8fd7339d44044af3616d3d0d90f11695ade90` |
| `build/exercises/host.so` | `5089208935261323b985ebcfc72e0654fdd667dda7401faa27f0761a1d17cb79` |
| `build/exercises/arm.so` | `bd12184ade527a46da5870bef6304ac4895bafa44c75ea0a3bf085cdc4fdc5a4` |
| `build/stream-KHpgqQtR/trace.txt` | `c505f7666dd524a0fe1082c0655e5d5ce82fd92f1bd79a6245ee49d0b5e7077a` |
| `build/aarch64-stream-aqQjp0lw/trial.txt` | `ed3c767b4c4ee3c4c65e6ff46dbf5f46d86a9bbab2d3d513b7c6d76220df7e07` |
| `private/fork-e514a95b/tools/linux510/dvsview.c` | `92a829bed733d5d345caf3050252a5a23aecd243ee8b3b24441c13e1bea7eaf3` |
| `docs/REPORT_EVIDENCE_KO.md` | `6377f994122f199480f2a050a4b3b2bc7e8c11b4bf767c01b92b360fb7f0ea3c` |

## 2026-12-18 00:49~00:52 KST · 뷰어 없는 DC 운용 진단과 대기 시간 비교의 PC 시험

- [현장 원격 검사](FIELD_KO.md#화면이-뜨지-않을-때)에는 전용 뷰어 프로세스가 없는 경우와 J1·J5 미연결을 분리해 처리하는 경로가 필요했다. SSH 일반 계정에서 정해진 서비스의 상태와 종료 코드, 부팅, 전원 레일 및 기존 CSI·CIS 상태만 한 번 확인하도록 했다. `--diagnose`에는 화면 접근과 기동·재시작 동작이 없고 성공 수신증을 발급하지 않는다. 처음 기록한 센서·CRC 오류는 마지막 보호 검사에서 실패해도 출력 원문에 남는다.
- `--standby-span`은 00:25 실제 대기 표본의 해시를 고정하고 같은 부팅·프로세스의 시작 시각·장치·절전·상태 표시를 비교한다. 모의 3,700초 차이에서 서비스 경과와 두 관측 간격이 각각 3,703초·3,696초로 계산됐다. 장시간 실기 결과는 별도 시점에 측정한다.
- `python3 -IB tests/test_diagnosis.py`에서 합성 장치와 표시 자료, SSH와 systemctl 대역을 사용했다. 연결 없는 PC, 실패한 서비스와 등록 전 단계, CIS 오류와 CRC 오류 보존을 확인했고 잘못된 상태·시각 등 21건을 거부했다. SSH 원격 프로그램의 읽기 함수와 인자도 확인했다. 보드에는 접속하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `2a175b98061a94c73e6ff150a08f11a4d8d1e0b9b37f51865e61dec413d678cc` |
| `tools/field_check.py` | `49ecd576537ab0bf38ca564d253e892afed4238652c2e1a0944053f15677e9f3` |
| `tools/staging.py` | `8b480225435f053c9393f5365090ae517304bcea060f249696789dc9ea5cf348` |
| `tests/test_diagnosis.py` | `73e7d782eec722b4b7426297b6854f26b03c7cf517b424771ee1cedb8c3a9663` |
| `tests/test_field.py` | `1f03735d614c7b39d6da8b9042603bfe89dde55a98bb46d13cf4e1d1a8f605c5` |
| `build/diagnosis-tJl2MAtn/out.txt` | `b85ae6b25b6b6a901795334367e343326e47152ebbf9f016a57950237e040d41` |
| `evidence-private/run-view-ready-vxc30yy_/view.out` | `b377a597978d39cb38aab37b24b46031bcd09880761b7a0d8ac02c94fc518100` |

## 2026-12-18 00:52~01:02 KST · Windows 자동 복귀 기록, 초기 등록 327행을 포함한 새 부팅 모의 시험과 독립 재빌드

- [저장소의 Windows 자동 실행기](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/tools/desktop/Open-E850.ps1#L277-L324)와 설치본 SHA-256 `5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10` 일치. 뷰어 SHA-256 `58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9`. 전날 연습 부팅의 세션 단절 23:50:23, 새 세션 23:51:25, 안정 기록 23:52:26 KST를 확인했다. 00:56에 시간과 프로그램 검증용 원문을 PC에 비공개로 보존했다. 서비스 6개 원본을 대조하고 DVS 앱의 필수 서비스·시작 코드에 J1·J5 접속 조건이 없음을 확인했다. 이때 실제 보드에는 두 케이블 모두 연결돼 있었다.
- [기동 전환 통합](STARTUP_KO.md)에서 대기 창 Close 처리 함수 두 번에 닫기 신호 한 번, 닫힌 뒤 대기 신호와 임시 사본의 READY 6 → ARMED 7을 확인했다. 전원을 조작하는 함수는 호출 기록 대역으로 바꿨다. 새 부팅에서 검토용 우회 단계 없이 공통 서비스 검사 13건, 무선 링크 0·0·1, 모듈 셋의 최초 등록과 수신·정지를 연결했다. 초기 등록 당시 실제 UART 문구 327행을 원래 순서로 넣었다. 초기 조회 23+5행만 그 단계에서 허용했다. 시각과 순번·레벨은 모의 값이고 실제 센서 입력은 없다.
- 모의 LIVE는 16쌍, STOPPED는 183쌍이었다. 두 임시 결과의 해시를 출력에 보존했다. 별도로 기존 카메라 서비스, Wi-Fi 비활성, 기존 모듈, 다른 드라이버 결합, 무선 대기 초과, PMIC와 TMU 모의 오류 7건에서 시작 전 중단했다. 새 환경에서 누락되기 쉬운 출력 폴더를 문서에 추가하고 차단 시험은 시스템의 임시 폴더만 사용하게 했다.
- [비공개 입력 없는 PC 재현](START_HERE_KO.md)에서 해당 시점의 Git 인덱스 91개 파일만 추출했다. Git 원본·기존 빌드·사진·설치 묶음에 기대지 않고 Python 3.12.3, GCC 두 종류 13.3.0으로 라이브러리 3개를 빌드했다. 합성 학습 1,442개, 기본 평가 정답 382·보류 2, 재생 183묶음과 추론 56회. 라이브러리 3개, 모델, 합성 입력과 평가 JSON 6파일 모두 기존 결과와 일치했다. 설정표와 외부 커널 트리가 필요한 드라이버 재빌드는 이 범위에 포함하지 않았다.

| 항목 | SHA-256 |
| --- | --- |
| `tests/test_power_cycle.py` | `316c3a48817ad9f30d48098faae969f3ea0c110e439a2f3ebded7ab30565bde5` |
| `tests/test_acquisition.py` | `8f68538dc17dadad2d2fcb79c41a5651a14307db79eec0c46cd8b44247fad799` |
| `tests/test_registration.py` | `27f7dbe9942eddf570658772476a446b15653f87e73d8301cbfeb70ada4ab453` |
| `tests/test_selector.py` | `171451275040d9eea97438e347c9108ff7f1a9e0ad8e649a0446f84017de9c47` |
| `tools/runtime/boot.py` | `cee79dec885e6178d0158fc91827680776c413ec2c04e26c4e62802edf683e4f` |
| `tools/runtime/panel.py` | `0459c38ead182d7986c6c59937bed936d750e07229ff5c823464b481340266c6` |
| `tools/runtime/protection.py` | `a3662a7953d93384d57aa26269eab973462e8ef2d23d1724ee924d7834cbe28f` |
| `tools/runtime/selector.py` | `e9cc8b1aef0f611edfc76bbd4545c2fc0a9944e92b664e851c8aebca786f9842` |
| `tools/train_motion.py` | `29fed370ce4ab3eddf6654605cd79b71e405d71ddfdab0a5811160157379a1ad` |
| `tools/scene.py` | `7b74c031b21bea9f5771b307296201f31bee69e244c92f7758107e04c1f0e89f` |
| `evidence-private/reconnect-e4gg8iy9/connection.log` | `603b5456ae7359c777044fad8436c3de1a092d4b3173b69a079aad4e556ae1ec` |
| `evidence-private/reconnect-e4gg8iy9/observed.json` | `528ef8ba5895258f0572731f0ef46b296a446ac7449a60f824b4417a6d3d386b` |
| `evidence-private/run-rehearse-682_5q8v/serial.uart` | `a0516744e5f379592438147e83561ceeda07e8e0aa42bbd9e7bde5d5d4e3590e` |
| `build/delivery-00h93lst/install.zip` | `9fa9bdbcc182a2ae8bfbeaa8eeee99077e38e6ca213e68a5459a43579158355b` |
| `build/cold-mvH6adfb/trace.txt` | `fe4c37312682e3f2f11385b895b3e6c90c9daa9066505c3d52eed1d12d77aba6` |
| `build/cold-stop-GnmAsjqY/trace.txt` | `e661504deb60805a0248c75c5adbfb58ef33c3bebf870378867da26e94336459` |
| `build/export-FKNOW9O3/tracked.sha256` | `2daed99c1f00c8b67167d3e9355d4b430ba5d10d478073d0bc840131746bdd22` |
| `build/export-FKNOW9O3/trace.txt` | `99f93361d673664fb9159e7a911bcd119e441a70b958f9d52717bf088c014f7d` |
| `build/export-FKNOW9O3/project/build/exercises/host.so` | `5089208935261323b985ebcfc72e0654fdd667dda7401faa27f0761a1d17cb79` |
| `build/export-FKNOW9O3/project/build/exercises/arm.so` | `bd12184ade527a46da5870bef6304ac4895bafa44c75ea0a3bf085cdc4fdc5a4` |
| `build/export-FKNOW9O3/project/build/exercises/mock.so` | `5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760` |
| `build/export-FKNOW9O3/project/build/my-training/motion.json` | `204455106cb59d3a916557ac521c1e9e215cee827031f0205f84190c361e1199` |
| `build/export-FKNOW9O3/project/build/my-training/evaluation.json` | `cdec5caf8ec3b3a764ec5ae82ec34e0b7ae9eeb35d70c98192ad1c020527b9d1` |
| `build/export-FKNOW9O3/project/build/my-training/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |
| `docs/REPORT_EVIDENCE_KO.md` | `3dbad19c72a77abdd8602eeb431191ccc1b0686ea1993c2a6bba34bfe4907f75` |

## 2026-12-18 01:03~01:07 KST · 기동 대기 한 시간 실측, 전원 버튼 표기 정정과 원격 일치 확인

- `b20b3cb`의 `python3 -IB tools/rollout.py --standby-span`으로 01:06:40 KST에 SSH 관측을 완료했다. 00:06:34 READY 확인으로부터 3,606초가 경과했다. 00:25의 화면 관측 이후 보드 단조 시계 기준 2,477초가 지났다. 같은 부팅 b0a48e4d와 서비스 PID 1658, 시작 시각 908517429 µs 일치. 서비스 경과 3,658초, 재시작 0, 원격 뷰어 한 개, 셸 콘솔 점유 프로그램 0개였다.
- DVS 모듈 세 개 유지, 저전력 센서·코어, LDO32 비활성·사용자 0, CIS 0과 CSI CRC 0이다. 서비스와 네트워크 검사 통과. 화면 2.365초 동안 시계 지문 3종과 같은 대기 문구를 확인했다. 이번 표본 최고 44°C, 최종 G3D 37°C, LITTLE0 39°C, LITTLE1 38°C. 관측 사이 모든 순간의 최고 온도를 측정한 값은 아니다. SSH만 사용했고 전원과 센서, 배선과 설치본은 그대로 두었다.
- 전원 버튼의 번호를 [공식 표 6쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=6)과 [11쪽 본문](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=11)이 다르게 썼다. 11쪽의 번호를 사용했던 [교체 안내](BEFORE_SWAP_KO.md)를 고쳤다. 사용자가 기존에 확인해 쓴 실물 POWER 표기를 우선하고, POWER 기동 시 누르는 시간은 11쪽의 3초 초과를 적용한다.
- GitHub에서 사용자 DVS 저장소의 비공개 설정과 기본 main, 읽기·쓰기 권한을 확인했다. b20b3cb 기준 문서·코드 등 12개와 인용한 포크 원본 5개의 Git 객체 지문을 대조했다. 포크의 비교 대상은 ff875bb8에서 e514a95b까지 46커밋이다. 이 프로젝트 26개 커밋이 참조하는 파일 객체 241개 중 금지한 원본 경로·형식 및 대표적인 토큰과 개인키 패턴의 일치는 0건이다. 검사는 알려진 패턴만 다룬다.

| 항목 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `2a175b98061a94c73e6ff150a08f11a4d8d1e0b9b37f51865e61dec413d678cc` |
| `tools/field_check.py` | `49ecd576537ab0bf38ca564d253e892afed4238652c2e1a0944053f15677e9f3` |
| `evidence-private/run-view-ready-vxc30yy_/view.out` | `b377a597978d39cb38aab37b24b46031bcd09880761b7a0d8ac02c94fc518100` |
| `evidence-private/run-standby-span-ug3isxpt/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-standby-span-ug3isxpt/identity.out` | `d455f66ed043df263eb1e37de5edf4cd107e640ccc09a64690e5efd41341e1ac` |
| `evidence-private/run-standby-span-ug3isxpt/diagnostic.py` | `7ffa9236a7a56c650b19cc512841d13ed8b41263b489df602f02169462c8f076` |
| `evidence-private/run-standby-span-ug3isxpt/diagnostic.out` | `f76f7dba9ab45ab2dcbd8d711859eb892ddf09786c1c7916626a1cd5c0b41668` |
| `evidence-private/run-standby-span-ug3isxpt/view.py` | `dd6da5e97f644636dabab757aed152d0c4a3bdc8ecf0d8e4f9e0bde866308235` |
| `evidence-private/run-standby-span-ug3isxpt/view.out` | `c90cd01c0b1a020688159c396b93ecaf40596d6971df4cc28d40d02ccd38cbab` |
| `evidence-private/run-standby-span-ug3isxpt/success.json` | `943dd811821ec33fae086d9b64799554737f830c638575aef806efda9c257276` |
| `docs/BEFORE_SWAP_KO.md` | `95738959969f64f58c602e4545f52e65e3eddec979cb69544aaa90331eb57ccf` |
| `docs/REPORT_EVIDENCE_KO.md` | `3684cb6eb4511320e17ed4515795e51ac188d7e63b54df00c70242ef4dbfe571` |

## 2026-12-18 10:04~10:07 KST · 종료 전 원격 연결 확인

- 기존 뷰어 기록은 01:26:58 KST SSH 종료 코드 255, 01:27:00 뷰어 단절이다. 사용자 종료가 없었고 10:04에 뷰어 0, SSH 연결 시간 초과, USB COM12와 FTDI 연결을 확인했다. 종료 수신기는 아직 포트를 열지 않았다.
- `--offline-status`는 기존 부팅에 한정해 USB로 보호와 대기 상태, 네트워크를 읽는다. 호스트 `--check`는 가상 부팅에서 21행, 최장 739바이트, 대상 코드 SHA-256 `61dc0ce786a19d5974cec9d98fc3d002a244e7274ded3b1ab774d5e627fd528d`. 실패 모의에서 SSH 호출과 성공 증거 생성이 없었다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `000d6a7cdb0e15df47826dec00a32611f07d6e76de6e0f63984244976ce8c23d` |
| `evidence-private/run-observe-off-nl1cbmue/revision` | `9d5d0c120ea16ddf6ae4e5d41ab746972bc9b521e1309089f232a960bb26c568` |
| `evidence-private/run-diagnose-wanesmdb/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-wanesmdb/identity.err` | `44883fa47da4ab3d887ff33a1e4d8f4c3233544b6814f2f53d4c77f7a5e977d6` |

## 2026-12-18 10:07~10:10 KST · COM12 무응답과 UART 수신 전용 진단

- 43e7881의 USB 진단 1회에서 Windows 장치 수만 반환되고 명령별 응답이 하나도 없었다. 전송 시간 초과 후 재전송하지 않았다. 센서, 서비스와 보호 상태는 미확인이다.
- 별도 `--listen-only`는 기존 독점 J5 읽기 전용 코드로 10초만 수신하며 전원 승인과 성공 기록을 만들지 않는다. 원문은 비공개다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `ed1ecce7e70e967699893bec3632213c67a9a568e7e4a969cd3496bf5ee8142f` |
| `tools/uart_receive.py` | `8a9b59e64aebab3467bf923d35bde05cbb66e62d7c491d721cb906d1d91baba7` |
| `evidence-private/dvs-offline-7e0jymf9/err.partial` | `3e2f777239e8875796a6a61feebd144090ede865f96db1df16a9bbcefd597d90` |
| `evidence-private/dvs-offline-7e0jymf9/out.partial` | `5dafae60c0b37fece8b404c423334843404a203138ebbdef2a9b04c38d18934a` |
| `evidence-private/dvs-offline-7e0jymf9/request.json` | `250c7badd2f4acf931b04662a27d924359e817ea6102484851e7410fe8859d5f` |
| `evidence-private/dvs-offline-7e0jymf9/start-ns` | `9dc9426f93aeef037d7055190990e6acba76c0dd5888dc563f8100e62ff3c3aa` |
| `evidence-private/dvs-offline-7e0jymf9/target.py` | `e5bc109e1bd3829f03dd8b78d43af2effa451e1201e133dee9d50d5d9e06b652` |
| `evidence-private/dvs-offline-7e0jymf9/transport.ps1` | `b8eaf4d96c5bd37b3421b5dd04b7300c11687578816676bc4dc901cb5c1f041c` |

## 2026-12-18 10:10~10:15 KST · 보드 응답 소실과 현장 복구 준비

- PC VPN 정상, 등록 보드는 오프라인. COM12 마지막 등록은 전날 23:50:40 KST, 현재 응답 없음. 현장 LED 소등, POWER 단타 무반응. J5 수신 두 건은 2바이트와 0바이트로 종료 증거가 없다.
- 사용자 조작을 위해 기존 UART 부팅 판정기를 수신 전용 경로에 연결했다. 이전 부팅 원본으로 판정기 통과. 보드로 보내는 동작은 없다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `dfa9cc6891471b0564b811fd0d5b4802c42062df9a4e78db3af552769ffc4f4a` |
| `evidence-private/run-listen-only-gmka87a3/serial.uart` | `fb0cb7fdcb04f366c6c6d6ace09ea91405874e817a421144a25b7d720da1ee8c` |
| `evidence-private/run-listen-only-x_tq5rec/serial.uart` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-rehearse-682_5q8v/serial.uart` | `a0516744e5f379592438147e83561ceeda07e8e0aa42bbd9e7bde5d5d4e3590e` |

## 2026-12-18 10:16~10:17 KST · 사용자 현장 조작 후 기존 부팅 확인

- 원격·USB 무응답 및 정상 종료 불가, 미저장 자료 손실과 파일시스템 손상 위험을 안내했다. 사용자가 복구 진행을 지시하고 RESET을 한 번 눌렀다고 보고했다. J5 수신 전용으로 기존 부팅 인수, TMU 3구역, p24 저널 복구 완료와 ACM 시작을 확인했다. 전체 저장소 무결성을 뜻하지 않는다.
- 새 부팅에서만 직전 커널 기록 2 MiB를 읽고 길이와 SHA-256을 확인하는 진단을 추가했다. 호스트 가상 지문으로 생성한 코드의 SHA-256은 `918a7a031ee1872feb8f80fecdb2d638e59c2c1a49f4d5f2ef4034760142dbff`다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `d6d3ec0e4c20660f09f4f12328e37b6da43781d7ee9c23eff3ab8c823806b462` |
| `evidence-private/run-listen-boot-d4jr1qph/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-listen-boot-d4jr1qph/revision` | `7fda8bbee3e9adfb5126a0a1ebd387bc31e983aff6b06ba200fb3b07e312f9e1` |
| `evidence-private/run-listen-boot-d4jr1qph/serial.uart` | `d6a5510db096e3d774786e27abc199621d7e050f83eff4b3bd057460ba6f2452` |

## 2026-12-18 10:17~10:20 KST · 직전 WLBT 장애 확인 및 현장 재검사 준비

- 직전 DSS SEQ 2에서 5765초에 WLBT CR4 → PERI 읽기와 쓰기 DECERR, ITMON err_decerr의 s2d 처리와 WDT 부재 패닉을 확인했다. [생성 소스](https://github.com/khi103/e85096-linux-dvs-bringup/blob/main/tools/recovery.py)의 대조 입력은 비공개다. 원인은 아직 미확정이다. 기동 후 보호를 재검사하고 센서 무전원 상태만 다룬다.
- UART와 DSS 지문, 직전 READY 및 실제 HOLD를 대조해서 지난 부팅을 기준으로 수동 TRIAL만 재발행한다. 현재 부팅에서 TESTING 9, TESTED 10이 검증된 경우에만 READY 11을 별도 확인한다. 호스트에서 5개 변조를 거부했다. 프로필과 서비스 파일을 수정하지 않는다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `fc6102c72fda3413cd761401b7137e407d5ebf4073e7d326c64727102717944c` |
| `tools/hardware_trial.py` | `b962a6c2fc621710bf0f817b7e9666f4c53085c5acf5d96664e28f28960d6b4c` |
| `tools/recovery.py` | `93a207a3294c69942518bc1c780d1489effb37defa24f3a436b55dfb709da578` |
| `evidence-private/run-history-ppj98j_w/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-history-ppj98j_w/identity.out` | `5f0792112e1594d41f885082d19f114dffbcbc085e930dd469277fe73f0d90e5` |
| `evidence-private/run-history-ppj98j_w/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-history-ppj98j_w/last.kmsg` | `517663dd3b6634f167d18805d71e2033d0f6d36d8c915a72c1dd94fb2cb4d788` |
| `evidence-private/run-history-ppj98j_w/previous.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-history-ppj98j_w/previous.out` | `1ea82c592bd329d11ea6a0cc9c74c48dc1f46d69067e322e3c4fcd40bca0d317` |
| `evidence-private/run-history-ppj98j_w/previous.py` | `8b1687eb61f186442144b5b9d239e45b88a13829fe9a2452831b7d6ed2ee20cd` |
| `evidence-private/run-history-ppj98j_w/revision` | `20a8f767cf6099412e402ae4b82c7dfc04d7b0e52235cf3e8670ec59fc4fde72` |
| `evidence-private/run-status-bett7sf3/success.json` | `dc14680073fe67f299138c57a785b7f6ce179792a48ad4e0940a69a303ffb72b` |
| `evidence-private/dvs-status-ryhadyhj/target.py` | `cd5561550960d60a0f5fd87a6c4d575fa565e3a200f388f772904033711b0aec` |
| `evidence-private/dvs-status-ryhadyhj/result.json` | `5151b11673e846f696a91db7a9d911726c8aa6917694f4bbd6d2e26d120defd2` |

## 2026-12-18 10:20~10:24 KST · 새 부팅의 READY와 사용자 종료 확인

- cd05193의 복구 시험은 새 부팅에서 커널 순번 0~2121과 보호 표식 4개 확인 후 장치를 등록했다. 10:21의 TESTED 10 및 READY 11, 합성 화면 192개, 분류 56회, GPU 비교 18회, 최고 48°C, CIS 0, 센서 전원·전송·DMA 이력 없음. 장치 등록 전 선행 조회 23+5건을 확인했다. 인증 소켓 CHECK 취소와 격리된 상태 복사본 검사 통과. 10:22 표시 시계 변화 3개, CRC 0.
- 7개 종료 표식과 이후 출력을 분리했다. 387.903초 전체 파일시스템 해제 후 388.235초 Power down, 보조 CPU 3이 DSS 문맥을 남기던 389.351초에 SMP 정지 시간 초과, 이어 ACPM으로 전원 키를 읽는 경로에서 set_task_cpu 경고가 있다. 마지막 줄은 잘렸다. 커널의 논리 종료를 확인했으며 전기적 차단 완료는 로그만으로 판단하지 않는다. 저장소 I/O·카메라 전송 실패를 나타내는 경로는 아니다.
- 대응 소스는 arch/arm64/kernel/smp.c 1046~1071행(2e7b6c068ecb83c2efc950b7ef3d652bcda07b28fb87e55ab36181c87b796054), kernel/sched/core.c 2195행(6d63340a039889b6e32b92cfed41de32efe4ab72847743bd1b1569d6106feeb8), drivers/soc/samsung/exynos-reboot.c 82~109행(ad86713711baf863e5460e44641614944490e701a1a0c1e67cdf100706647870)이다. 직전 패닉은 drivers/soc/samsung/debug/debug-snapshot-utils.c 1165행(c823d784b7fc9fe3db400343c44945dc3d88ece3cd7739fd8746756e62b04c87)에 대응한다.
- 새 READY 세대에 맞춘 실물 보고서 판정을 추가했다. 호스트 모의 시험에서 정상 경로 1개, 기동 이상 5개와 잘못된 보고서 74개가 예상대로 판정됐다. 보드에 설치한 파일은 변경하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `cb4fc3f58ee53c12d613361b8ea146a8b967ae2604dfe2c948c4d8c7c23b60a5` |
| `tools/sensor_report.py` | `595de7ad3145a0f20a4e2e7540bbe3f875acb1c676ee4b4c25ca9dfafe53685b` |
| `tests/test_acquisition.py` | `1fcdfbe6c944c1077e8dd7ea292cb4874d4cdcdfb951fd072fa6672e556f5e2c` |
| `evidence-private/dvs-recover-yrzfrt_k/target.py` | `7fadde2634b67d2eda1e39cf2148c2191d1b7de4d2dcf419d5e725b10eefb3b8` |
| `evidence-private/dvs-recover-yrzfrt_k/result.json` | `eca3ec551ef5351c629ef3636d6af320a296f4ef4334443492153b5ed1e22b56` |
| `evidence-private/dvs-confirm-2z00lnp0/target.py` | `4a7ab72ff6cc14d0fc6722605982dec09b764bc21fef157976de170b7f912d81` |
| `evidence-private/dvs-confirm-2z00lnp0/result.json` | `157c9143d3a38ea7b1b67d033d2a96d113d8d669c5cb669961c0684a5ec6491d` |
| `evidence-private/dvs-power-check-a0d_v0j_/target.py` | `f03dac892b9a0640b4394a616252b376d96052af25ac6690d020c76988192369` |
| `evidence-private/dvs-power-check-a0d_v0j_/result.json` | `a0d582069273508b14c6634d0709750ee3832cd5fc606f3d1237a42a9526425a` |
| `evidence-private/dvs-power-dry-q0ju_38u/target.py` | `42aef04e890dcf54a0ba419632c83ae9cb9c0474878b18c77cc370803ac34329` |
| `evidence-private/dvs-power-dry-q0ju_38u/result.json` | `40e0ba0efafa2339e5a9264effa29c1a25b452a1865d580be91b91ffa723c74b` |
| `evidence-private/run-recover-passive-g97iazfg/success.json` | `6585c27f14a74699f33b9c9f196fd952a96fc8117a6962ff51082ba35c590f52` |
| `evidence-private/run-confirm-vnm1ifxw/success.json` | `27fc4745a40bd357537b7ebea21e220c1c124fc2dec46c21badebf12ae4de407` |
| `evidence-private/run-power-check-8wh0ju27/success.json` | `edd96411e222fb866414a0262d880f2499c1da7d5c628dbb4aa022b303f97f5a` |
| `evidence-private/run-power-dry-lrio2fjd/success.json` | `b8a0b5cd6cc5e09453f4a4b66a5001297f7b114a6468b3210d9ace6e481c55b7` |
| `evidence-private/run-view-ready-f5m8cs91/success.json` | `bc27cc716d10bb238baff61634468724cd32e71f5d40fa76b7c22811aafa2ce6` |
| `evidence-private/run-observe-off-a4q9koa3/success.json` | `e5ad9ad6bbd0bf3aefc41101f2a4c267158428eb27cdef29ea30f4ffa5663e02` |
| `evidence-private/run-view-ready-f5m8cs91/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-ready-f5m8cs91/view.out` | `8279e5e255a9c223c3f32b99e576549e9121edad397738630fec84ab21f4ab46` |
| `evidence-private/run-view-ready-f5m8cs91/view.py` | `1b51ffc9bb65ccaeb8717555f52d6e000da1bd0c5991cf2b406488fdf1bcfe65` |
| `evidence-private/run-observe-off-a4q9koa3/serial.uart` | `be31f04232fe2259fca024641ed6749ab9523ffb371e8580bd464d8c0bd18f01` |

## 2026-12-18 10:25 KST · 사용자 단안 DVS 장착 보고

- 12월 17일 실물 자료와 CN4 회로도 기준으로 넓은 쪽의 보강판이 보드 뒤에서 보이는 방향, 평행 삽입과 잠금을 안내했다. 센서 쪽과 J4는 유지한다. 센서 입력이 없는 연습과 현장 기동을 구분했다. 전원 안내 시각은 10:25 KST이다.

| 파일 | SHA-256 |
| --- | --- |
| `README.md` | `4dd246f3f8ef0108111df2526a498ebfd6ca02b4b8f90be1f102f9bb47716637` |
| `docs/REPORT_EVIDENCE_KO.md` | `f920a9c0f9064aa758adf7539f9278704dafc19a0960df498285a491391df860` |
| `docs/BEFORE_SWAP_KO.md` | `21d62c521994fa8e009faa99bb708886678b7e1c0c3ad67da79783fe77f23a25` |

## 2026-12-18 10:27~10:28 KST · 센서 교체 후 첫 원격 연결 중단

- Windows 연결기는 10:27:42에 바탕화면 준비 조회 시간 초과로 멈췄다. 로그인 자체는 됐으나 복합 검사에서 원인을 구분하지 못했다. J5 10초 표본은 0바이트다. 원래 판정은 유지하며 동일 계정의 읽기 전용 진단으로 온도, 부팅 인수 지문, 저장장치 오류 수, 커널 상태값과 서비스 상태를 나눠 수집한다. 진단 자체는 허가를 생성하지 않는다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `d1f7d3817f7dd9b9e8ab6cb11eb040cbff4f13f60b47fa423e19d5653c41fd6c` |
| `evidence-private/run-diagnose-3v86qzpc/identity.err` | `dbad604a4817ea8eadee7b0ba6eb94c46cf5b86b07d61389222e2bbb3c0ae1ee` |
| `evidence-private/run-diagnose-3v86qzpc/identity.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-3v86qzpc/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-listen-only-kj1fp6tt/serial.uart` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

## 2026-12-18 10:29~10:30 KST · 실물 CIS 전송 시작과 초기 정지 장애

- 부팅 파일 인수 일치, ext4 오류 0. 48.796초 전송 시작, F1 DMA off, DQBUF -11, F2 DMA on, 48.828초 센서 정지 순서다. 버퍼가 남은 상태에서 is_group_stop 지연, NDONE과 videobuf2-core.c:1956 경고로 커널 상태가 12288에서 12800으로 달라졌다. 서비스 running은 정상 수신 증거가 아니다. 같은 부팅에서 서비스 대기 위치와 전원 유지를 읽는 진단을 추가했다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-fault-log-45opc682/fault.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-fault-log-45opc682/fault.out` | `9bdf8de5ff2ec3dca9abb003cd9d69444d9a5233b0e1cc78a7dea285319e2d5a` |
| `evidence-private/run-fault-log-45opc682/fault.py` | `f9af07db9c49c04672a067b31da4ec05328e4e2ca2032e6c432b7a34f6154aa1` |
| `tools/recovery.py` | `9c7805f25f2086d33348e279084e71942ebf7f0f4715b6fab206cd7468e9d88e` |
| `tools/rollout.py` | `8ef9552489d1d6df0632eeba6088f5f700fe2dfba07ca028de37ca6fc51eb487` |

## 2026-12-18 10:30~10:33 KST · VC0 대기 오류 재현과 정상 재시작 1회 준비

- 마지막 저장 순번 2478에서 is_ssxvc0_video_dqbuf의 -11에 일반 VC0 오류 패턴이 일치함을 원본으로 재현했다. 첫 EAGAIN은 정상적인 비차단 대기였다. 이후 is_sensor_close → is_devicemgr_close → is_group_close → is_group_task_stop → kthread_stop에서 종료가 진행되지 않았다.
- 현재 장애의 부팅과 중단 위치, 전송 정지, 보호와 원본 저장 상태 및 다음 HOLD를 확인하고 파일시스템을 동기화한 때에만 사용자 승인에 따른 표준 재시작 요청을 한 번 보낸다. 강제 옵션과 자동 반복은 없다. 정적 22행 검사와 기존 경고 한 건을 대조했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `618ed8749e3d51217f27b8bd543e55464055a052a51fb77aed3d171e9a12a39c` |
| `tools/recovery.py` | `892f76df49fa05cf9c177081c2d0c58faf2fa167fac8fb04cb4c7b23327e003c` |
| `evidence-private/dvs-blocked-z30kk86x/target.py` | `960504938ea50317828cb15393acd18c751de4499b8e184dac8fde1e16cd5ec1` |
| `evidence-private/dvs-blocked-z30kk86x/result.json` | `c8cabc45e36fe214d71be9e915ebb67428aab29df829955b894b09c748107ddf` |

## 2026-12-18 10:33~10:40 KST · 정상 재시작 후 새 부팅과 HOLD 확인

- 직전 시작 오류로 PID 1183이 장시간 정지했다. `--orderly`는 1회만 전송했다. UART 220초 범위에서 systemd 종료 대기까지 확인하고 수신을 종료했다. U-Boot 전문과 최종 종료 방식은 이 기록으로 확정하지 않는다. 이후 `--status`는 다른 부팅 지문, 정상 프로필과 비활성 센서, 서비스 HOLD 14를 확인했다. PC 뷰어가 0개여서 기존 자동 실행기의 SHA와 단일 실행 잠금을 확인한 뒤 복구하는 `--resume-viewer`를 추가했다. 보드 측 재시작을 반복하지 않는다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `0c2022bdff654e5d856ad25a0874308f26102396a158bb9c0715807172294789` |
| `tools/recovery.py` | `892f76df49fa05cf9c177081c2d0c58faf2fa167fac8fb04cb4c7b23327e003c` |
| `evidence-private/run-orderly-zzar5vos/before.py` | `fa6bcdac00d246b65fa6d62f1e47a7cd2819def3e7745bfb5a38219fafed105f` |
| `evidence-private/run-orderly-zzar5vos/commands.json` | `b592e1bd1c8d77e7e9818b3e9d49704f2ad5c4d5ec1ecbf2b374fb2bd3bce1a5` |
| `evidence-private/run-orderly-zzar5vos/err` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/run-orderly-zzar5vos/out` | `64143c1e192786d4dc4074ffb941603a263d30f8efac0c4fbb95e9da211c6ddd` |
| `evidence-private/run-orderly-zzar5vos/reboot.ps1` | `0e9d740d746ae5c122e2ebd95aec6e49a87e7c072acfebb5d8abf3233d2f03d6` |
| `evidence-private/run-orderly-zzar5vos/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-orderly-zzar5vos/revision` | `6438d9090789a6b7f524627d4fd2dc5d0fc2fd5e04d39433bee58dd347540ad8` |
| `evidence-private/run-orderly-zzar5vos/serial.uart` | `f2e53f9cf8d25af47a441180aed28daed68fb48d03c90e2d44f93b2da3b8ef4d` |
| `evidence-private/run-status-_vxgxb0w/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-status-_vxgxb0w/identity.out` | `ff4a4965c3ef922d47485d1c5e16c6a722d6f9f7abefcc82035649b832e27267` |
| `evidence-private/run-status-_vxgxb0w/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-status-_vxgxb0w/outcome.json` | `6db3931b64b0ed2398e6400611c7a946ec704b9c75b5d18f02e45ce9bc9d35dd` |
| `evidence-private/run-status-_vxgxb0w/revision` | `6438d9090789a6b7f524627d4fd2dc5d0fc2fd5e04d39433bee58dd347540ad8` |
| `evidence-private/run-status-_vxgxb0w/success.json` | `c6eaf0453d48918f6d7763b7935005491fe89fac4e6513d9cdc91614c890c937` |
| `evidence-private/dvs-status-hrkfc8t9/result.json` | `5fd1adffe6866bd9fd379a05365a4634cba15a2475d904afc3226b75b91c891c` |

## 2026-12-18 10:41~10:48 KST · PC 연결 복구와 비차단 대기·중단 처리 교정

- `--resume-viewer`에서 기존 실행기의 단일 실행 잠금과 파일을 확인하고 뷰어 1개를 관찰했다. `--history`는 미발행 코드 검사에서 멈춰 원격 명령은 실행되지 않았다.
- 첫 전송 때 VC0의 -11 대기 로그가 실제 감시 중단으로 이어졌다. SS1과 동일하게 O_NONBLOCK에서만 대기 로그를 내지 않는다. 원본 poll은 이미 EPOLLERR를 구분한다. 프런트가 정지한 단독 SS1에서 기존 강제 정리 함수의 CSI 및 DMA 소유권 검사를 유지하고, 프레임 반환 전에 취소를 설정했다. 커널 오류 감시 규칙과 DVFS·TMU·PMIC·CRC 보호는 바꾸지 않았다.
- 큐 256순서 262144쌍과 비차단 오류 구분, ARM64 모듈 3개 ABI·CRC와 DTB 일치, 이전에 검토한 미사용 RGB 보조 함수 경고 8개 일치. 새 패키지에서 바뀐 6개 파일은 모듈 3개와 정책 지문, 부팅 서비스와 선택기다. 모의 선택·회수·전송·화면·실물 보고서 오류 주입과 제어기 정적 검사를 통과했다. 실제 배치 전 단계다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/build_pablo.py` | `86629e889bb0164c2a6071ed7639b675c65adb6473939cf82b270d198243ab2b` |
| `tools/driver/dvs-queue.h` | `959f8cc658c0f8e2755a9170845c7d67a0fe608fe5c258091ca11b31d0f801b5` |
| `tools/bundle.py` | `6d27790681c60e7430ccfa5c45b526220c5d6d4e86c7c52e47e025a070ca0b22` |
| `tools/field_repair.py` | `8cbc9839f66a10025994aaea9811f03b5136b871f45c0b687cdd8886722f899b` |
| `tools/rollout.py` | `b40bf829b04d0f10191e628585587d564c45fbfac44bf6cbac1787f8c698d387` |
| `tools/hardware_trial.py` | `7db3f252a4e9af09945bccd13eaacc5c2f9052bf0186730288cf8c4f82c3052e` |
| `tools/runtime/boot.py` | `0bf5b437c5e78aa4dcdf170f311fc38cc2ba35a4ea8d7a3b1e24a504c5cc3c90` |
| `tools/runtime/selector.py` | `2acb22ed45bfa0c35089e52414c0361a6fd783babb0d5aef16d36bcd6e1375a5` |
| `tools/sensor_report.py` | `cc11b7427da173796371ca1432cc1d1b4f6a08866011652a51ca7adfe00309bd` |
| `tests/queue.c` | `a198ba028d9c503a75d121735f8a09fffb4538e75ddf4d19e537b8b1c879442a` |
| `tests/test_selector.py` | `76d85df2246f58ac282f5f3376c619da9a69c95ff0aacedf1551d72ce3cc5245` |
| `build/driver-6js411ip/inputs.json` | `d656404ee5e35c4d809c36be5917a746ca0f4cb73ce985714d6fa5d2d14d210a` |
| `build/driver-6js411ip/modules.json` | `feb0e73dfd8586ca43abc7e3e6f1fb5f64f5240640bc65d470472a5024ba2e8e` |
| `build/driver-6js411ip/sources.json` | `58551ce00889c1a331da4bd646f570e5e5379ff007c3e0e735124a9138a199c8` |
| `build/driver-6js411ip/e850-dvs-ports.ko` | `ddda6b37841b042ec2d60195ca7df9455b800c8f81ccc4fe5a8502b6e321bbd1` |
| `build/driver-6js411ip/fimc-is.ko` | `c21790689e8f68325376f8d903fffdd70a8e21cf418a921d67ffc8b2f9b7cafe` |
| `build/driver-6js411ip/is-cis-s5krc1s.ko` | `cf1b63c4b3d41ea3c84f7bc456a3908a156e22c47e42290651b059cb26d1f99d` |
| `build/driver-6js411ip/ports.dtb` | `3367578bdbf5843861af19d22320011261f5dc3e2b25265cde857d8c26110a99` |
| `build/driver-6js411ip/pablo.err` | `308a832d944c168aa507227303d5c1911d1493f430171dfc8a62589a7a809f5d` |
| `build/delivery-2jehlf5d/install.zip` | `33f02b6a528678845d60456cd5342488e3d9ede7a74a804143aa981ab8ea57c7` |
| `build/delivery-2jehlf5d/receipts.json` | `9d8eb7b49f2ba5a6bee68b2b052744b7457635950c0eaef26ccb6b6b82b8203c` |
| `build/delivery-2jehlf5d/replay.zip` | `3017041d8f2dc584cd85a1bd9219dfa80941f5a97f1f1cfde4e842225054348c` |
| `evidence-private/run-resume-viewer-yde95wd5/err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-resume-viewer-yde95wd5/out` | `4e0e12521ea6dba09e65b80058fe1ee5db41e088d97cc9ecea7e85539607c7a5` |
| `evidence-private/run-resume-viewer-yde95wd5/resume.ps1` | `cb136167f889b69d89af28200d5041b218aa463432a987b8e37c315dc1f0d1d3` |
| `evidence-private/run-resume-viewer-yde95wd5/revision` | `27661a4a082f31933b09145c7a6df485dbd50bf8c8cf928adfb016be644dbd83` |

## 2026-12-18 10:48~10:52 KST · 장착 상태에서 첫 실물 이벤트와 F143 중단

- `--field-prepare`가 이전 설치본과 원본 21개를 확인하고 교환하여 TESTED 17에 도달했다. `--confirm`에서 READY 18, 모의 192 창과 56회 추론, Mali-G52와 CPU 대조 18회, 최대 50°C. `--field-start`에서 실제 CIS 4, LIVE 20과 측정 온도 43~47°C를 확인했다.
- `--sensor-report`를 수집하기 전 서비스가 중단됐다. F2 DMA on부터 F143 off까지 약 9.19초. 2588번 off 당시 큐 1/0/6. 2593번은 종료 과정의 잔류 버퍼 경고로 최초 예외를 확정할 수 없다. F144의 NDONE 처리 뒤 SS1과 VC0의 닫기 0, 전원 해제, CRC 0, taint 12288. 이전 종료 교착은 재발하지 않았다. 최초 예외와 최종 유효 통계를 보존하는 읽기 전용 `--field-audit`를 추가했다. 연속 수신과 동작 인식은 아직 미확정이다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/field_repair.py` | `53191e5af6a7ca9b8d15abc567bf5d0c74814f33b3885ebf18345138d6f7fb7f` |
| `tools/rollout.py` | `462a7c310215a3ab322eed225c1673c3ea094a7e35810e4b97768908bb7ce00e` |
| `evidence-private/run-field-prepare-v3e94s61/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-field-prepare-v3e94s61/identity.out` | `125a826e92f5338cfde73003e405b925c91394b202929c752e8edfddea6b277f` |
| `evidence-private/run-field-prepare-v3e94s61/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-field-prepare-v3e94s61/outcome.json` | `209dd347cf49bf6107f4a89e8b0459d5f19140d1e08e781db0e122ab1b52cbaf` |
| `evidence-private/run-field-prepare-v3e94s61/revision` | `290acac290f18de0399c1c2913cbcf9e692ce632f88bcaa347a4b14c9ba2327e` |
| `evidence-private/run-field-prepare-v3e94s61/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-field-prepare-v3e94s61/send.out` | `36b649a95aa7e5cc7c7b4f57e046cf8bcd03a5086db995fa4c9329f16a0d83e7` |
| `evidence-private/run-field-prepare-v3e94s61/send.py` | `83a1b9b66303b113f1ceedb6d9ee052f2302e4b03307eeb50e1b275637c6d59e` |
| `evidence-private/run-field-prepare-v3e94s61/success.json` | `ce9689d49322cb68425aafc071e38355ec9dc0d59a60d7deecef8549bc212c37` |
| `evidence-private/dvs-field-prepare-9l4zmtbb/result.json` | `b3670b6d190ef5a4d58d014806f9109ce7f408928636ff6378ced64cea3ae203` |
| `evidence-private/dvs-field-prepare-9l4zmtbb/target.py` | `3deca6a63c472cef3a57a66de9436c98cf06a4c1e4614858f63e0e58e3f3f004` |
| `evidence-private/run-confirm-9jstdbor/success.json` | `b0718c902015abbec99dbca454cdb432bf84a8dfd91d5d988ce78ea885e3c375` |
| `evidence-private/dvs-confirm-_pp0l2ax/target.py` | `7cc91d48f3709321ee42edafe567407694da8e70f99c21f0aa0ab0575554c0b3` |
| `evidence-private/run-field-start-pxh0e_1y/success.json` | `ea23c376e7a22a7613988a2235043d75ad826cf1849ba78d74bf0d445114fd62` |
| `evidence-private/dvs-field-start-4h_628l2/target.py` | `1b9b7446f617985132e62e6a80d17f8b3bf492b4b962b1eb531fb6b5c5906950` |
| `evidence-private/run-sensor-report-m_1di1ff/identity.out` | `5d41dcf364ab70a4185725f58be4ca1069aef049752f8613658db27552017eda` |
| `evidence-private/run-fault-log-vtayrkbw/fault.out` | `6d3bc95873e18ad8ec0f36f758cee7f69ff653cf8635e99a7f0e1eef98ca98d6` |
| `evidence-private/dvs-status-z123ee0n/result.json` | `c8089e067f79cfe7ac566c5c214c1c78d7b1c1eb357b7f1a0abe0aefb8d5811f` |

## 2026-12-18 10:53~10:59 KST · 고밀도 입력에서 수신과 분석 분리

- 실제 원인 기록은 `premature or duplicate DMA off`다. 2593번 경고는 이후 정리 기록이다. F143의 완료 6개와 첫 구간 해석 시간으로 처리 지연을 의심했다. 실제 16개는 시계 493~494µs, 유효 이벤트 3268759개, 분류 추론은 0회다. 이 통계로 지속 성능이나 동작 정확도를 확정하지 않는다.
- 캡처 소유자는 동기화와 범위 검사 완료 후 복사한 1MiB 불변 데이터만 최대 32개 순서대로 넘긴다. 분석 누락·순서 변경·포화는 실패로 취급한다. 표시만 최신 창을 사용한다. 최초 예외와 종료 예외를 함께 보존한다. 검토한 FAILED 21에서 모듈과 DTB 변경 없이 보존 원본을 대조하고 REVIEWED 22, TESTING 23, TESTED 24, READY 25 이후에만 별도 구동 가능하다. 재등록·재부팅·자동 재시도는 없다.
- 기존 배포와 소스 불일치 거부를 확인하고 새 패키지를 만들었다. 0초 간격으로 183MiB를 보내던 모의 센서는 의도한 포화 보호를 동작시켰다. 포화 시험을 분리하고 모의 센서를 10ms 간격으로 동작시켜 183쌍, 다섯 실패와 잘못된 보고서 74개 검사를 통과했다. 전송 대기열은 PC에서 8388608단어 합성 시험과 선택기·보호 시험을 통과했다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/dvs-field-audit-qb4lekfc/target.py` | `f71f824cea5c3738aaef0696ba3deb946ae160ebc01719764753e1218079e227` |
| `evidence-private/dvs-field-audit-qb4lekfc/result.json` | `1d5eb6cf263e4a685585bbbb1a05cb2e90247ea410812289c96e4e570336693c` |
| `tests/test_acquisition.py` | `ba90015eb2749d8a248ee47635b942dc9cffe28925c18741c191dc732176594f` |
| `tools/field_repair.py` | `4f6d7c4c2f2dda4522de2db89c96046da8715ce70ae3d9beeb6f142991437790` |
| `tools/hardware_trial.py` | `db9380c42bfeec5fe8a2e746aa9aae79d626cdff8be64a2ab68ef7b99504708f` |
| `tools/rollout.py` | `fa202366396cfd833660d0ce3967f8ec4869928f48d9ca083311724d363fea65` |
| `tools/runtime/boot.py` | `2101f194518a2a104f594fcf90b4141247270452a5c81e4aed6d7fe00ea3cc73` |
| `tools/runtime/pipeline.py` | `245231b924b6cb1789c169ac7f895bcb3ee8b742ea7d77031a9b0260300ba513` |
| `tools/runtime/protection.py` | `3a4041dea9b0ca5e729af0b55f8553b8581754cbbc279ff1e0f382436f77cb5a` |
| `tools/runtime/selector.py` | `add7c093451bfa13b1bcce3f658c67c364e02d85bf33a032a6a1fc7cacdd6256` |
| `tools/sensor_report.py` | `2f16f4f248b4c7144f27375202c09ae3411b09a7bc2f8a8bb7b7a190b3e409f0` |
| `build/delivery-ado7u1fp/install.zip` | `375cee24097beb7f9558a2bd6ce9fda7751e4c97d8b9b5cc55be116b0da33232` |
| `build/delivery-ado7u1fp/receipts.json` | `899134d6069c1213da809da48110a6a2f5591e1fa3c7833deb4449c4dbdb7574` |
| `build/delivery-ado7u1fp/replay.zip` | `e41a1fa694c1d8c82031901eaa7ec7abc607b401459f5a2ad278234a3edbb1d6` |
| `build/field-analysis-2.log` | `cf8540fe2fc3dde335d76fcd5c19fee30b4cee2b8011be97789282954c6f85d0` |
| `build/field-analysis-3.log` | `082a2e26a68bb31a34508eb2782c61121cd60b064797aadab7081f47b9777b53` |
| `build/field-analysis.log` | `e1e3066c6774d899ed39e131d6e936ba171e98449e89e3ce17dd1acf266e17c0` |

## 2026-12-18 11:00~11:03 KST · 고밀도 시험과 첫 화면 실측, 두 번째 정지

- 새 대기열은 무전원 검증과 READY 25를 통과했다. 실물 단독 구동으로 LIVE 27. `--view-live` 표본 2.41초간 시계 표시 3종과 카운터 5종 확인. 장면은 수집하지 않았다. 보고서 취득 중 FAILED로 전이했으므로 성공 수신으로 확정하지 않는다. 마지막 저장분에서 202개 버퍼와 25856행, 172창과 표시 167회, 최고 58°C, 분류 추론 0회다.
- 앞선 완료 버퍼 6개 정체와 달리 정지 때 SS1의 완료 수는 0이고 요청 5개, 처리 2개였다. 보조 경고 2752, 2753은 사용자 공간의 종료 요청 뒤다. 원본을 보존하고 해당 서비스 실행의 앞부분 예외와 대기 통계까지 확인하는 진단을 추가했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/field_repair.py` | `42c96401e813b146ab1182f4a2c72aa4bf80b317e4e85db8ae120b1822f29ffe` |
| `evidence-private/dvs-queue-test-3faqdghn/target.py` | `4cc28dfd060828a5f6bed70b8aedb499e23c591f0241c205cdd0492bbfcb4995` |
| `evidence-private/dvs-queue-test-3faqdghn/result.json` | `af733c28500869246c45c5eabaa81fd7ddf78ecd773d5901804a3df83c5b333d` |
| `evidence-private/run-confirm-kaao4yfz/success.json` | `87c1a21b98607ce6cea66dd69484a3829ad326fb08009727177b8b633d4c5bf6` |
| `evidence-private/dvs-queue-start-8nbz7wx3/target.py` | `b36dc7ce2a7258a738643c691c360c12a71a0460fb7096ad9cfe508163e03e05` |
| `evidence-private/run-queue-start-n03kcn4z/success.json` | `78299edb99814d73937b973bb32f69705b527840a83ed38d454b5eb78b5f1f8c` |
| `evidence-private/run-view-live-krtx6sgy/view.out` | `507a0c9331c768d282967480ba4dec46be748d8d102f4c07b2bc0728d636c2d4` |
| `evidence-private/run-view-live-krtx6sgy/success.json` | `9eeaca9a5fd547cceee80deb43b4e59984cdce7c2de8fe47569468ac2564f06c` |
| `evidence-private/dvs-report-n3vktm3w/result.json` | `37b2397a68aaad76d5fa3d588d589318036e4ec698540f04c12fa53bed6ce432` |
| `evidence-private/run-fault-log-q_j1rt25/fault.out` | `1301cd951c0f88bdbf75af70ae5e09d2717542c921005236c322ba4e2760128b` |
| `evidence-private/dvs-field-audit-zisa8w6g/result.json` | `c4ef439655c0ca47f2f649ccc8df93e29503b61ec62255a95771add14185e904` |
| `evidence-private/dvs-status-9chv7wsi/result.json` | `007f7babcc8c8a9d87670f3a43a6dd3fc01647faa1452b2c65d5009cba059d2b` |

## 2026-12-18 11:04~11:09 KST · 실물 지연 분석과 네 구역 병렬 해석

- 이번 실행만 분리한 기록에서도 정리 전 원래 예외 문구는 보존되지 않았다. 완료 버퍼가 쌓인 앞선 실패와 달리 이번에는 분석 지연이 0.95초에 이르렀다. 960열을 240열씩 나누고 인접 경계 1열은 이력만 유지한다. 각 구역에서 동일하게 스캔과 행·프레임 순서를 확인하고 소유 열의 이벤트만 합산한다. 실제 수신 스레드와 화면 스레드를 유지했다. 최대 64개를 넘으면 수신 자료를 버리지 않고 중단한다. 기존 드라이버, 장치 구성과 보호 코드는 그대로다.
- 합성 이벤트 1162427개를 PC에서 독립 기준과 기존 단일 해석, 새 병렬 해석으로 대조했다. ARM64 에뮬레이터는 같은 자료의 단일 해석을 검사했다. 호스트 임시 파일의 시간 불일치로 만료 시험이 다른 조건까지 가린 것을 확인하여 모의 시계를 해당 파일 기준으로 고정했다. 실제 보드의 보고서 만료 검사는 그대로다. 183개 회수와 74건의 오류 주입, 모의 전원 주기와 선택기 시험을 통과했다. 이전 라이브러리 두 개를 별도 보존했다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/dvs-field-audit-1hr7gkgu/result.json` | `b76168339e7fb03b85b2712155e8fde93f9e219fdad7091a7ec8231aec200806` |
| `evidence-private/dvs-field-audit-1hr7gkgu/target.py` | `64497cf64ee2029d78dff6d02acd57cff11a9841bc8571ea70cfc321689edcb2` |
| `tools/runtime/boot.py` | `3862525fdcc1471cd10e89d7336675eb3da24a3c336ebac7e1673ed38eb1860a` |
| `tools/runtime/decoder.py` | `03a60c54f09ad9f7cfd7a581f14ec0c357a764c141b2b3deb9f10f62bb189878` |
| `tools/runtime/events.c` | `7c2646dfcccc34c7bb1baec7608eb4a48fa0ec9bd234d398dbd7df7d270a17fa` |
| `tools/runtime/events.h` | `314e268c050bea4c8be1854898f351eee1c389b2d61142f1548149a8236f7274` |
| `tools/runtime/pipeline.py` | `36e20f105f676e19c6f21bbfa38ad0e76556b927efe5a30232bd5d81e25b74b9` |
| `tools/runtime/selector.py` | `a735f326d04d5ca6881902d15ba57e1c3a0ed65bea3556ac10b600ccc9106659` |
| `tools/rollout.py` | `667817c7b68fc64372057804d5a9d79c0bbc3df292095c4f5648cc86067e8188` |
| `tools/field_repair.py` | `dfda3287c919acaa99e6767fd057ef4ea7f5e73dc82ca535f7f12aa1d534f860` |
| `tools/hardware_trial.py` | `13d1ada197d2e152e99415ee7135805b6f1914301db95c308c2644859885f3df` |
| `tools/sensor_report.py` | `50a9bbf22063609b273761126f6e56a2731203e261d5d4a81da74b8706f33745` |
| `tools/bundle.py` | `e4c12ade0f56e0507575fc89b75b7b0847ea63a4befc2cb19ae9bcb4fbec463a` |
| `tests/test_acquisition.py` | `10ebeff68a6260a1f9b5fae6b60be3bf7a45615d32a612ae49b83703c3b7fe46` |
| `tests/test_stream.py` | `50752aede256ebc88bfca8116f6549a6cd0143d258ae2d76d93b072347178eaf` |
| `tests/test_evidence.py` | `8aba94c64273e5070aa49faf12d2c2d1542bbd1e10badbbbd0289c8b691db86f` |
| `build/exercises/arm.so` | `4305fcefdfb0fbd67441cff8b3aed904a59f1e2c3bcf05db7e68ef7782598379` |
| `build/exercises/host.so` | `c0396bdf14f2089a2d214412f8f214420dc59d5e592ca89068c4282f2a1832dd` |
| `build/trace-367f54a-before-bands/build/exercises/arm.so` | `bd12184ade527a46da5870bef6304ac4895bafa44c75ea0a3bf085cdc4fdc5a4` |
| `build/trace-367f54a-before-bands/build/exercises/host.so` | `5089208935261323b985ebcfc72e0654fdd667dda7401faa27f0761a1d17cb79` |
| `build/delivery-lchdplhh/install.zip` | `c3f881919a1b27cd73795a4910b9cc0e94b663160db8ad837b554a932beb0935` |
| `build/delivery-lchdplhh/receipts.json` | `7942a13b965dd260417c2734590a195dce8699c4d36e8b9197aeb05ab95cb061` |
| `build/delivery-lchdplhh/replay.zip` | `bb852b3c0da34926efabfb12ca89a4fda3bd9f1dd8231c1346adbd144c74eb33` |
| `build/bands-acq.log` | `31c64129ecd378e7858bad51a76f9f4192520819479eda335b75596a22543b3e` |
| `build/bands-test_acquisition.log` | `746c11e0594eb8e10d1a39fdd4ca20dbdb07a908283fd5c916726ba89511847a` |
| `build/bands-test_power_cycle.log` | `0651d83fb8095e18d3ed8441ce68f21b60d905f1056a49dc133f24a060d7a9bf` |

## 2026-12-18 11:10~11:15 KST · 단안 실물 3,651쌍 연속 처리와 사용자 Stop 확인

- 앞선 대기 지연을 줄이기 위해 116340f의 병렬 처리기를 동일 부팅에서 배치했다. 기존 모듈과 부팅 경로는 그대로 유지했다. 센서 전원 차단 상태에서 합성 고밀도 8,388,608단어 1.059초, FIFO 최대 1개와 CPU·Mali 대조를 확인한 뒤 수동으로 단 한 번 실물 입력을 시작했다.
- 178.550040초 동안 SS1·VC0 3,651쌍, 467,328행, 밝아짐 619,552,259개, 어두워짐 613,664,416개, 공간·시간 이웃을 만족한 455,587,989개. 평균 초당 6,906,841개, 20.448쌍, 스캔 간격 493.737µs. FIFO 최대 14/64개, 최대 대기 220,756µs. 60ms 분석 2,975창 중 화면 2,913회, 표시 최신화로 49건 생략, 종료 시점 등 나머지 13건 미표시. CPU 2,919건, Mali 189건 모두 CPU와 일치했다. 29회 추론은 전부 불확실로 분류했다. 실제 동작 정확도는 입증되지 않았다.
- 사용자가 화면에서 Stop을 눌렀다. 최종 상태와 커널 기록에서 모든 쌍 회수, 온도 최고 70°C, 보호 최대 간격 158.08ms, CRC·IRQ 오류 0과 shot 경고 1건을 구분했다. 이후 CIS 5, 전원 꺼짐과 정지 화면의 최고 48°C를 확인했다. 화면 수치는 전용 직사각형만 읽었고 실물 영상은 저장하지 않았다. 사용자가 보고한 화면의 잡음 원인은 이 누적치만으로 확정할 수 없다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/dvs-bands-test-ru5zm_b1/target.py` | `4d4f72287b29ca74ea6124dbe2557fea907f9da460ef10f920fb4ce53b992117` |
| `evidence-private/dvs-bands-test-ru5zm_b1/result.json` | `0f7be66ad5a48d7a0ebbe191600aec7f0f38d168d83cb0295d58af738e4ce136` |
| `evidence-private/run-bands-test-f0v11kug/success.json` | `5147a0de5ccdfaf4fe72f29187cdb6fb0b0c1a15138561c319ac637e60265fd7` |
| `evidence-private/run-confirm-sf2trf3c/success.json` | `b9719be2a5d856050a95a54cde011bea71da75871d2299b2a30d97d74ab667a2` |
| `evidence-private/run-bands-start-torjhip_/success.json` | `53755707fa5debaf20e107cc1866b20227c1a6f030f624e501847fb244fa65da` |
| `evidence-private/dvs-bands-start-7smjrufm/target.py` | `e1b619c12756fe31790cca1b27bb622718cc6a493033e982d601f6b896309d71` |
| `evidence-private/run-view-live-rzlq6b_x/success.json` | `966eac1c184c420b05c8698131dba63e16fb8be8bdc9652cf802636265ba547e` |
| `evidence-private/run-view-live-rzlq6b_x/view.out` | `313d0ef45abec3c59ef7fddd20e097bd8b9129f8482c1c2a29aaf43be2121f2e` |
| `evidence-private/run-view-live-ahllwoz7/success.json` | `b516095b32f1fc9eb9d19cf7d544985c2a7a68f55ca204da7e66a72f5f7768fb` |
| `evidence-private/run-view-live-ahllwoz7/view.out` | `358c3506e9e5e3d25d088570920a17a9727c2a101ee8a5ef255188364fa508f1` |
| `evidence-private/run-sensor-report-3x_uwphv/success.json` | `ee4a9a3e528c515b1219982df745c1674879b109b6dc9e1ba7d7255c6dac6f25` |
| `evidence-private/run-sensor-report-3x_uwphv/status.json` | `cc2e9409a25cd0f1cb0014e844aedccaee6c1bce50984e82fdb7b5bf9fb2592b` |
| `evidence-private/run-sensor-report-spimdn01/success.json` | `42a178de037c4194c67f66cf4467f08f347ef4da7c375b8fed28e7cce60b2b24` |
| `evidence-private/run-sensor-report-spimdn01/status.json` | `942f00501745b48b0dedd1aea3772bc4f15ebafd541576a0a8db2265dbe2d895` |
| `evidence-private/run-sensor-report-kyq3oqql/success.json` | `90c4ce61f7693771345c94dd36c05270e0e251e18a3e539fbe785d7aa94e43a6` |
| `evidence-private/run-sensor-report-kyq3oqql/status.json` | `aa08a61afa1f16478f039b1631ebda743999f9b746240e1abb6d1eadec88105c` |
| `evidence-private/run-sensor-report-5f2z4ses/success.json` | `f9024dd80df58e043fc8e021981388ad9de405b428dcafef8911cf40c3c216ac` |
| `evidence-private/run-sensor-report-5f2z4ses/status.json` | `67eba2156ac106f233c683498ac537bf3c8782b4f65d871f255579b3c1fa355e` |
| `evidence-private/run-sensor-report-zd2v6kx6/success.json` | `a4501d00e293148ba0ad860f175c7b179234be3870a0d1eeb107756ef5b5a971` |
| `evidence-private/run-sensor-report-zd2v6kx6/status.json` | `79939a7599167e210312dceabc3789bdab0e73ecb063777b4408cd19c6ece4a9` |
| `evidence-private/dvs-report-zt4ig6en/target.py` | `310c01207b120c771444b35ea09bcc12956477d13e6d2480f1181fcc81212713` |
| `evidence-private/dvs-report-zt4ig6en/result.json` | `d9696425601cb8d532b81a737f2ca95a74482eb314e40a044ebd5993c3407668` |
| `evidence-private/run-view-stopped-y6q_a_a6/success.json` | `9163b993eca6f2389d1f5fbfdf1d10bea0eb7fea0065eabab33d572492d4003d` |

## 2026-12-18 11:18~11:37 KST · 수동 재개와 초점 보기의 PC 검증

- 기존 방식은 Stop 이후 같은 부팅에서 시작할 경로가 없었다. UID 1000의 DVS On-Off 실행만 처리하는 로컬 소켓과 일회성 상태 검사를 추가했다. 오류, 오래된 요청, 이전 부팅의 허가는 거부한다. 기존 커널 기록 순번은 이어 받고 각 촬영의 기록은 분리한다. OV 원본과 드라이버에는 변경이 없다.
- 기존 60ms 표시가 지나치게 조밀하다는 사용자 관찰로 두 가지 보기를 추가했다. 같은 합성 18창에서 표시 점 수 Raw 793580, Clean 28938, Focus 14624. 분석 격자, 시각, 전체 이벤트와 두 극성 누적값은 동일했다. ARM64 QEMU 기존 경계 시험도 통과했다. 물리적 잡음의 원인과 초점은 이 비교로 판단하지 않는다.
- PC 모의로 수동 일회 시작, 정지, 금지 상태 6종, 오래된 요청, 로그 보존, 흑백 변환, 소켓 응답 순서를 확인했다. 183쌍 가상 기동과 정지, 오류 5종, 보고서 거부 74건, 전원 모의, 현장 관찰과 설치 경계를 확인했다. 소켓 모의 시험은 호스트 샌드박스가 로컬 sendall을 막아 승인된 PC 환경에서 실행했다. 새 수신증 검사에 기존 시험 입력이 들어오면 누락 필드를 명시적으로 거부하도록 고쳤다. 아직 보드 동작을 뜻하지 않는다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/runtime/boot.py` | `bb54f1b863e225e5c61d8cf54bd660dcb9be67811977788d8aa955b842e69626` |
| `tools/runtime/protection.py` | `534ff6d008b0287082eba6b6e9f5a7b4f35c9f6d068fe1ca50f81a76e1a81606` |
| `tools/runtime/selector.py` | `b085b59c5acd3a7ef79855b6adf628205528e7f812078be8e5ee977d39fd5f9a` |
| `tools/runtime/panel.py` | `4ef3d5c099dd6616c32900a82de1b53f99159beb4be67882394c8d094c62eaf1` |
| `tools/runtime/pipeline.py` | `82e539934b5f55f69cf3f5335a1e9eced191d2dda944c9f8758a9c2e02f50509` |
| `tools/runtime/events.c` | `f86a8a17bb72ed85d457fae49a515c49a0144090d99c05984daeb195a3ac08fc` |
| `tools/runtime/events.h` | `9ce5f9f25ac54db9dcd4d1afee096e05b5a8523d7229a55a75016603ce78fae3` |
| `tools/runtime/decoder.py` | `ce657e14c1c36f6de58fead573cd6e5f6fbb77b3c12b03e4dbeb9c2b6a623ca4` |
| `tools/field_repair.py` | `f1ad990ded4d361e05e80568eef6058ea18529f84fc7d6391a8b392bab3a33be` |
| `tools/sensor_report.py` | `0fa4c48b82d0e382469d7c8cad8755f198f38199493c427983a6d5ca4fb29f16` |
| `tools/rollout.py` | `6f95818bdb01900ac33e8521e6507caaf126769d90a8e1b54226002fa6284908` |
| `tools/bundle.py` | `249b2c1d15c734a28440f12b9adbcb80e802d26957dc22fe96814faa5b6c9e16` |
| `tests/test_acquisition.py` | `a6819679d00c20f83cb86313770dcd6dd21c1610a91b52f5b3ba8543cc73293b` |
| `tests/test_icon.py` | `48d50169316563eade437737721865aa7e17b3ad0ecf96dde5572737a948a196` |
| `tests/test_stream.py` | `048f2ff698a1d450dcb39fd27251910bc1361c191b518dee2ce75d8fc8edbbb2` |
| `tests/test_evidence.py` | `2d32734c09045294702f3f5c97394c79de28a6633b1a48b2c328dc0dde61ac42` |
| `build/trace-116340f-before-ui/build/exercises/arm.so` | `4305fcefdfb0fbd67441cff8b3aed904a59f1e2c3bcf05db7e68ef7782598379` |
| `build/trace-116340f-before-ui/build/exercises/host.so` | `c0396bdf14f2089a2d214412f8f214420dc59d5e592ca89068c4282f2a1832dd` |
| `build/exercises/arm.so` | `80655847c485432ccba8a3d6b362f532d256b969dfa9e921dc8f9f32e7ffdcd6` |
| `build/exercises/host.so` | `e11636bfe1bbcd4b96158fa4cad9c7e78bceecb94fdff19c9e103107dae826d1` |
| `build/delivery-7mtu66ae/install.zip` | `c403a43b64fee067cab965ea3645ec8a6df336ba66191191db12872620d2f4d4` |
| `build/delivery-7mtu66ae/receipts.json` | `375aa1b6da40addc7665f80a8b7fff45a32466cfbe32e7ec7d8ad58efc7a5a1b` |
| `build/delivery-7mtu66ae/replay.zip` | `4aaff9850393f8e32894341a56c143a93a15fcbe0784de64ced3beebb3fc73d2` |
| `build/icon-test_acquisition.log` | `ec0b492bae1eafc4dd519a8bf190f406fbf701c1e139e5567eb3a2437ffe5cfc` |
| `build/icon-test_power_cycle.log` | `3febac5e6ef564e3eaa7970359df64ef90bda4f729fb59fe331f1ac889796977` |
| `build/icon-test_stream.log` | `a7ba36a24596b50196c79e1f0bfe505b74b1f580e2963607262360dfb0c109ad` |
| `build/icon-field-ok.log` | `203e36a0065edb0ed2269540a5cc046bb8644cb17a7e50dc46c5925a8d73945c` |
| `build/icon-field.log` | `932c01faa1755bb2a5a39ecf3bab6361dbf6b99a6fcc684eaa14734e14d2eb07` |
| `build/icon-selector.log` | `752cfe16dab9c6ca6fd33dd3952bd0e0681e1e194d05d97dd10354492136e849` |
| `build/icon-check.log` | `5b4573b45ef8ac90977f459e05cb9e096099cbb9d10db6e910f6c068c5dbff0c` |

## 2026-12-18 11:37~11:50 KST · 아이콘 대기 성공 후 모니터 경계 중단과 교정

- 0343776 배치 직후 사용자 화면에 Control unavailable이 나타났다. 서비스 최초 오류는 frequency or utilization range였다. 당시 세부 값은 저장되지 않아 정확한 원인은 미확정이다. 드라이버 gpexbe_utilization.c SHA-256 121a74850b28dbe7e84c88a02684e4f356d880c578c9bd1590538e0836a9e7a2와 gpex_dvfs_sysfs.c SHA-256 74bc6cb0cc2324fef0de616931b4094e44a0067a41ccc805ff2b1668003fe888에서 측정 구간이 없는 경우의 -1을 확인했다. 해당 값은 미측정으로 분리하고 다른 경계는 유지했다. 76°C와 주파수·사용률 오류 시험을 통과했다.
- 기존 아이콘과 정확히 일치하는 파일만 DVS로 표시 이름을 바꾼다. 새 제어기는 이전 실패에서 센서 접근이 없었는지 검증한 뒤 이전 앱을 보존하고 3개 파일만 갱신한다. 시작 전 X11과 CPU·Mali 대조를 센서 전원 차단 상태에서 검증한다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-install-icon-zc3244ao/success.json` | `3abe4b45c883a43b31ebcfefb6536bae7bf250d5f667b029b2ed8a80102e7092` |
| `evidence-private/dvs-install-icon-3xfohq4b/target.py` | `6339e736ef183532e77b11f67b5bc78e0afc6948049eb805dbd95eba081deb8a` |
| `evidence-private/dvs-install-icon-3xfohq4b/result.json` | `c00386ac662142b499575731dbed15a1a43d482a03ffaceb126ec7dc31a3ab86` |
| `evidence-private/run-icon-status-jzvfe4bh/success.json` | `ee8de1cc48d4ae07e30c65e6b20173be34527fbedffef24deeedbd98a48779c4` |
| `evidence-private/run-icon-on-6hbrc3li/control.err` | `cbbb6d4d822c723f455343aead31278cbba7b79239df1a88827d20028acd8765` |
| `evidence-private/run-icon-on-6hbrc3li/control.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-on-6hbrc3li/control.py` | `391b59beb6d52e651d74e6d2b3370967645866c4567179b75a84a1226cbafce0` |
| `evidence-private/run-diagnose-vi5mtw_y/diagnostic.out` | `e303e4949173e3ab1e08263eed2b53294e74f5b7a28d3b8197c153148b80de9b` |
| `evidence-private/run-fault-log-ro_2_znx/fault.out` | `a537401d17ecec6beff36775f15741014ad9796cfd1fabc6bf0ac1cd340e4f5c` |
| `evidence-private/dvs-status-4wd0446q/result.json` | `2daf68c38357bf698256bb5af5a9b6548830ab8587feb75e3c06c0ae2115e5be` |
| `evidence-private/run-status-wg1d_vr3/success.json` | `b8aa2b56762e86ac77db3403f562b7b8c32516ed3557d4e45d64d2911c549e2d` |
| `tools/field_repair.py` | `f96e311c92bed8d1e4fd2facd24b68db09d004b9d496395b265b89eaf178eec8` |
| `tools/rollout.py` | `0b37e587409da70560643e13326a55f8c349a91dbf2c81a9da846138f3302955` |
| `tools/field_check.py` | `1cf9c5d4be03760ea63f606e9b26861386aa40c556e69ffc97216dda223620da` |
| `tools/runtime/boot.py` | `8c263f868c75c8e34a649ab408f657ff0a019c6e5a92a3f16e29cad5100d7144` |
| `tools/runtime/panel.py` | `64e08854cf9b3b26c3011aae734b4b689bf2953fccfd039159c5eed6eac4e80e` |
| `tools/runtime/protection.py` | `a6cbf8c54424d393d766fd3631e052fa29d8a552e5574e7dd63c727d007d3011` |
| `tools/sensor_report.py` | `d0f5fae0b3aefac5e9d56d00f693c6a6629ee8729f5cfe6268c6f33b8d4796bc` |
| `tests/test_icon.py` | `8c74ff23a0e1bff3301d6443e7f7f2bef2cc92b20be6893c5b7b101afad63894` |
| `build/repair-icon-check.log` | `3075d4a3f61309b6a3e292a96761faaf2f4ba7fa9979228f2a583d89bb6c925d` |
| `build/repair-icon-field.log` | `203e36a0065edb0ed2269540a5cc046bb8644cb17a7e50dc46c5925a8d73945c` |
| `build/repair-icon-meter.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `build/repair-icon-protection.log` | `6042765f7680a682563079bb3a63800b37273ec847af0548d7ee99a46a8c1217` |
| `build/delivery-dzticrxu/install.zip` | `2ee07928c95356f45d3bb465d5f30e1a4e55617c8a110f4c4651160118bf5c7a` |
| `build/delivery-dzticrxu/receipts.json` | `5f671b4bb7fc98da8598fd19316b007e061b013c5fc6446224b01d3db17cba8d` |
| `build/delivery-dzticrxu/replay.zip` | `a13d6b3f0ef59545359c238b82028f070bcd7a38f800754eb8a4ce6fc997619b` |
| `build/desktop-audit-0343776.log` | `6da81619d8eb092e6931fcdb0c9e4d988ff04ac2371242c3fc04299a3deb21d5` |

## 2026-12-18 11:51~11:55 KST · DVS 아이콘 경로에서 실물 수동 정지·재개 성공

- 실패 중 센서 전원·CIS·DMA 기록이 없었다. 부팅 192e7f50에서 등록한 기존 모듈을 유지하고 b3fe79f의 앱만 교환했다. CPU와 GPU 대조 6쌍과 센서 절전 상태의 미리보기를 확인했다. 배치 직후 아이콘 SHA-256 ec6ac35fa4a890e37b5e4d23430e45b1d2eb6527d04b6916d3bf95e3ca7a0eb2. 첫 실행 92.398637초 동안 891쌍, 114048행, ON 85343900개와 OFF 72412751개, 1539창 분석, 1476회 표시, Mali 대조 99회 일치. CRC 0건, shot 경고 1건, 최고 52°C, 최장 감시 간격 162.37ms. Clean 보기의 표시 생략 50건과 정지 중 미표시를 구분했다. 새로 연 뒤 LIVE 44, 16.375055초까지 159쌍, CRC 0건, 화면 수 갱신 5회.
- 실제 조작은 Xfce 계정으로 동작하는 동일 클라이언트의 명시적 on/off였다. 사용자의 다른 창 또는 실물 영상에 접근하지 않고 합성 점 3개만으로 미리보기 전환을 점검할 수 있도록 숨은 Tk 검사기를 추가했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `b8f8aab26dfc0e314a2bfea69584e2fdf3ba95f138a854e036a830a4a6eb6713` |
| `build/dvs-icon-display-check.log` | `710b4e9fafe62eb13001dc6791b88bc15b7f56f05887532ffc05ecd5b1447cee` |
| `evidence-private/dvs-repair-icon-97d21abc/target.py` | `9685586c0f160981bdcaefc2047b2cf2326e6f5f8d56a04bc65854f03f73187b` |
| `evidence-private/dvs-repair-icon-97d21abc/result.json` | `c0fa0de0f88f7a5dd14f3518049d17f27bacafa98965bd035706c20c01b61b94` |
| `evidence-private/run-repair-icon-93dgv_4h/success.json` | `23a3fb7a2e8fdccfd5aef9db312e13d52417c1ddca7a9629f66daa876ec8bb32` |
| `evidence-private/run-icon-status-bf1poec7/success.json` | `c3c4224001b51ab1d97e4d11fa092ad8f98e67eedb9119869489db90c861682a` |
| `evidence-private/run-icon-on-s1g9ml2z/success.json` | `cb062738b9b6de5d26074f5827cb95cbefd7635683dee656d7fa5dec8088988b` |
| `evidence-private/run-view-live-4mox1bu2/success.json` | `0341687089153c0c59fc4d16b0ef1ce8b242fbced98ffc1dd05f166845e90787` |
| `evidence-private/run-sensor-report-cr002b_7/success.json` | `13e8227c4c1d6d3ba607508a9f8e9fffdc710653b7b5d171ef23083e691676f0` |
| `evidence-private/run-sensor-report-gwhpqjxb/success.json` | `9e1ba2869d6bf11e2e20107e6eb6939f10a2f0f63ca25efe079cad616a219c20` |
| `evidence-private/run-icon-off-903sevia/success.json` | `233a9a503f8db1a06bfad35bba1f594bb9ced38be45715bf224c5fc711d8868e` |
| `evidence-private/run-view-stopped-0qdl7g5m/success.json` | `4ffc7d9732c9c55430c53d69db32778356652ea681b9f77634d248b30fb03d83` |
| `evidence-private/run-sensor-report-bu1ebaoc/success.json` | `5dfbcae67d39b08d55b79a1168cb30c4667f1d1d3625d93886bf637851792171` |
| `evidence-private/run-icon-on-yhqz5gm1/success.json` | `9b97104cc78913e7f36c6598bc04d132802541164d86f83dc6d92cf5d44869e9` |
| `evidence-private/run-view-live-bgqpq9tq/success.json` | `2fe0b122ea21c2f485edf87d87ae6524e26a233b8a305c1abc4bd8663c4139e7` |
| `evidence-private/run-sensor-report-un826nl8/success.json` | `b396c8bbb644a7a2e7fb59f150edec4d44e50e3dd2c65db58c7f6d59ccf13355` |
| `evidence-private/run-sensor-report-cr002b_7/status.json` | `10475e42bd58ef778b5b1a0714dedca9d1a1ac885ca148cc4f5bab8c0ff5f622` |
| `evidence-private/run-sensor-report-gwhpqjxb/status.json` | `f0fbd3f9b41d9574d0b2dad8469e869d9b16b6c0050caadc4570106788d810e8` |
| `evidence-private/run-sensor-report-bu1ebaoc/status.json` | `45ac594e97c0da40ecf24ee39ccd3be06cf259da1f0fe212ff1f38c61bfedf0c` |
| `evidence-private/run-sensor-report-un826nl8/status.json` | `14f4223d5b596bcf9a77eb3ffdbd0a48bd0dd32f78b4bddc4a8762e1c2f4e672` |
| `evidence-private/dvs-report-lml7v2tu/target.py` | `5066bc1e7352aa2719974bc0fce2f57419b731a52824927181b38670bce92919` |
| `evidence-private/dvs-report-lml7v2tu/result.json` | `f0519ea30323d386ffb64051cf743eeff99274fac82403d60cc3061915cea5c9` |
| `evidence-private/run-icon-on-s1g9ml2z/control.py` | `4443f46cc74043f313a3b93e2d725befbd4995c8032299eab8dd3a75a8a3c98c` |
| `evidence-private/run-icon-off-903sevia/control.py` | `883de67e0647b8a3b8623394c60049f98510b6e245c80e1045b896e3ee87525b` |

## 2026-12-18 11:56~11:59 KST · 재개 후 5분 이상 실물 수신과 보드 내 확대 검사

- 0925fd8 제어기가 Xfce 사용자로 별도의 숨은 Tk 창을 만들고 기존 설치본의 보기 3종을 호출했다. 합성 입력으로 청록·주황 극성과 중앙 240×180의 양 끝과 내부 시험점 3개가 480×360의 흰색 12픽셀로 보이는지 확인했다. 실물 화면 녹화 및 타 창 조작은 없었다. 자체 작성한 36쌍 방사형 눈금과 평행선 SVG를 rsvg-convert로 PDF 변환했다. pdfinfo로 A4 한 장, pdftoppm으로 배치와 무늬를 확인했다. 실제 출력 크기는 하단 50mm 기준선으로 확인한다.
- 같은 실물 재개에서 334.754479초 시점까지 3,239쌍, 414,592행, ON 312335987, OFF 261175992, 이웃 지지 15350717개, 5,579창 중 5,374회 표시. 큐 최대 1/64개, 지연 최대 4380µs, 감시 간격 최대 165.56ms, 최고 55°C, CRC 0, shot 경고 1건, CPU·GPU 대조 342회 일치. Quiet 5578창과 Tracking 1창이며 실제 추론은 0건이다. 미측정 GPU 표본도 0건으로 이전 오류 발생 당시의 값은 복원되지 않았다. 배치본으로 새 부팅 모의, 패키지와 서비스 선택 검사도 통과했다. 현장에서 전원을 바꾸지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `docs/dvs-focus.svg` | `948feea00d27464cbb28235d47759781250d26cf544f69c8907cbf7ca93a5760` |
| `docs/dvs-focus.pdf` | `5b1dd6c96306b7c5f33d45e0d8fd28f6bb159a0844919c1f9557acf34994a430` |
| `build/focus-preview.png` | `b5515e61c071e9dbd581c7b29c1271bac56246b0170f23c48c44fc9943275731` |
| `build/desktop-current-power_cycle.log` | `650df3fcbe4f11078bf7c0c62181b19477b3c202ff2117cb5cc987c02366eabc` |
| `build/desktop-current-rollout.log` | `4147ce149ee1fb7633e6d9c45a8e7c38472303ca8960be17e9b5da8897ac7ba9` |
| `build/desktop-current-selector.log` | `752cfe16dab9c6ca6fd33dd3952bd0e0681e1e194d05d97dd10354492136e849` |
| `evidence-private/run-icon-preview-pq541goz/control.py` | `c39b4fb9317831eb2729385cd6b93453d21c8206bfbe4c23e93f79f4ec88e54e` |
| `evidence-private/run-icon-preview-pq541goz/success.json` | `a7bae519ba8123ce6db5ef7dd7e197b6eacebe622eef641ceab1055239a17b2f` |
| `evidence-private/dvs-report-_qn1txtl/result.json` | `02a5711fb28e497da868c3946da41a4e53f771e2a60aefdda0d8921fc83a8a7e` |
| `evidence-private/run-sensor-report-n2j0qej9/status.json` | `8de6e195772e63f81ce467fa3d9591913883ccd9e2e0df8c32242a9e1036186d` |
| `evidence-private/run-sensor-report-n2j0qej9/success.json` | `243ec915820f58f6daba636767b4ddaa96cfb03057cb4d122fe9de9bf1fd5177` |
| `evidence-private/run-sensor-report-771oq_nw/status.json` | `bfb46b6157541c7a7058aff17532e37d0f838baf24c5333b5c84bd69579f2003` |
| `evidence-private/run-sensor-report-771oq_nw/success.json` | `5f78a64ca6edf4dee81f70b34e3f2cef0597bcd0db5b493f0601283827c10ac0` |
| `evidence-private/dvs-report-z0oja79w/target.py` | `5066bc1e7352aa2719974bc0fce2f57419b731a52824927181b38670bce92919` |
| `evidence-private/dvs-report-z0oja79w/result.json` | `d537a96c87d191a201c69687857358c08c730c9b7ed3e29891cded6e6fcb92ed` |

## 2026-12-18 12:12~12:13 KST · 사용자 보고 후 실물 앱 중단 분리

- 사용자가 앱만 갑자기 종료됐다고 알렸다. 107050f의 진단에서 커널 순번 3556 센서 정지 요청, 3557 센서 단계 5, 3559 대기 버퍼 잔류와 3560 NDONE을 확인했다. 종료 정리 과정의 오류가 최초 예외를 가릴 수 있으므로 직전 정상 종료 이후의 서비스 저널을 따로 수집한다. 여러 번 수동 실행한 경우의 stopped 세대별 보호 기록도 검증한다. 실물에 쓴 명령은 읽기 전용이었다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-diagnose-ozfpurap/diagnostic.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-ozfpurap/diagnostic.out` | `c54f878d8d85c8941b721f262be7136babf8adf8994e9af1e0c66a1d9ba0c811` |
| `evidence-private/run-diagnose-ozfpurap/diagnostic.py` | `68444a4583c2996cd5fb236b4c4355e48f98162dd051df5f531b7d3fba13c49d` |
| `evidence-private/run-fault-log-d1yumf6j/fault.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-fault-log-d1yumf6j/fault.out` | `11d6aa84b262531ddd9df3ef48ad1099bbf89e0e777121e3ed9f7b2343cada51` |
| `evidence-private/run-fault-log-d1yumf6j/fault.py` | `f9af07db9c49c04672a067b31da4ec05328e4e2ca2032e6c432b7a34f6154aa1` |
| `evidence-private/run-status-36068o9d/success.json` | `e1324016231127b7c54c6482a80bbbe65c479cbe9ff0710130a5928c5df98236` |
| `evidence-private/dvs-status-993k2106/target.py` | `0edb0115aeebde0a48fe4d21995d44f8d9fa4660eecf126edf1dbeb9e0989e8a` |
| `evidence-private/dvs-status-993k2106/result.json` | `b1221c0c4837a824ecd2f467f5a9a77c0a5e2a2a510fcce99670069fcc3b796a` |
| `tools/field_repair.py` | `99b319191073199c793aa1877da01a7ae7c585eb3c21b9dc47b437bf60922cd1` |
| `build/status51-check.log` | `3ad91203034e554244bafa0b9eb6188b83eab10b50e7768bbe66434e3601797c` |

## 2026-12-18 12:13~12:23 KST · 앱 종료 증거와 방향·구역·극성 모의 검사

- 192e7f50에서 기존 수동 정지 42·45·48의 891, 10,437, 368쌍과 최종 LIVE 50의 71.793302초 808쌍을 확인했다. ON 83,357,469건, OFF 73,276,942건, 1,196구간 중 여러 지점 782, 조용함 412, 단일 추적 2였다. 화면 표시 1,167회, 대기열 최대 1, 누적 최고 68°C다. 정상 정지 완료 전 앱이 종료됐다.
- 직전 정상 표본 이후의 최초 예외는 복원하지 못했다. 커널 3556~3558은 센서 정지, 3559~3560은 남은 버퍼와 NDONE이다. 온도 초과·수신부 과부하 등은 확정할 수 없다. 원본 14개의 해시, 이전 기록과 센서 정지를 확인한 뒤에만 동일 부팅에서 대기 서비스로 교체한다. 이전 프로그램·실패 기록을 남기며 모듈 재적재는 없다.
- PC에서 합성 격자 네 방향, 아홉 구역, 극성 경계 6종과 방향 반전·대각선·추적 소실을 점검했다. 183쌍 모의 수신, 고장 5종, 잘못된 보고 74종, 기동 모의, 제어와 만료 통계 검사 통과. 실제 사진과 실물 분류 정답은 쓰지 않았다. 배치 전이다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/dvs-field-audit-4__zonxr/target.py` | `6563728db7ad11c42eb82a87895f4ba293c65fba1685f5b576ccea8991afdb41` |
| `evidence-private/dvs-field-audit-4__zonxr/result.json` | `29e2cb689e6d9f59b9bcf15f1cbd0b35102b45104eaa185feccb89836ff61c7f` |
| `evidence-private/run-field-audit-00lmgyjx/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-field-audit-00lmgyjx/identity.out` | `8f43ef9adf9a92f7e4be6b97bc542ac7255ad5c0bf61b01cdff73f6d67019f81` |
| `evidence-private/run-field-audit-00lmgyjx/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-field-audit-00lmgyjx/revision` | `c8d8c44ada128f934ca9a4cb4dc5f4ef920a469e796996b5a97c5c74c3f1ed97` |
| `tools/field_repair.py` | `f21cfe916031a4558bef93a65b8d97ca4d8ebf35f2a172f8a9e8aa0729116795` |
| `tools/rollout.py` | `0da782b33e3070f9fb570096e65cc82066aa020b63af15f2d24aa616783b10e7` |
| `tools/runtime/boot.py` | `6ae4b784eb35b7078bf05b4bf39c3eaa025c16e878a5256d25c6aa411cdcc06c` |
| `tools/runtime/capture.py` | `e2e6c7e3b7c1ea02629081d6c50eb56a5d42539833357c899a35a6cdc2dff779` |
| `tools/runtime/motion.py` | `bf3a0908fe36c4b6d11322fe4d9b3fff58e3401cc95122000817db784c24abe1` |
| `tools/runtime/panel.py` | `d5f876863ea7051bae1e95185c60590dbb8207f28781e85a1e1d5e783e3df12b` |
| `tools/runtime/pipeline.py` | `c73c49d78f7d1d6a91bad114358525ef16fd26a1ce6563e1d886c5b7bb630e8b` |
| `tools/runtime/protection.py` | `19eeebb44fa1ba3b1c4328995c398cb48e0f9ba60ac2364229ab49ab67f9d7fe` |
| `tools/sensor_report.py` | `4387638d9f34d7836d76761b163e3978eb25852e3e058068a2afba675334eba2` |
| `tests/test_acquisition.py` | `c40356117f61b6d348e8d7949a7b748ebe431df50e17d9baef19b4ba61bb9e25` |
| `tests/test_icon.py` | `9002a8edfe1057ff22b5000638ed78e433326649f35c04135ac3b6ba734c63b7` |
| `tests/test_motion.py` | `438aed787bd55d604f6a3927405d04ccdc0b2f01b3c86671fd3a6b4dfa39fd40` |
| `build/r52-boundary.log` | `cab99d8dfe05cb6c8065cb34b3baa188fa2dfb4147b7330472568a96218be967` |
| `build/r52-check.log` | `7044fdbc7c495413339a350b736a0bfff13a028607c2e0231f5b3a2da0de3a95` |
| `build/r52-direction.log` | `1f19ea48af41524d7c6e9de41004a0567c9f8f76f54119261f6a5dbdf722906e` |
| `build/r52-mock.log` | `ac2507e271e3fca475664be0e467404bb6f1a12b679f4c9018f199223ae54493` |
| `build/r52-power.log` | `393fbaf2d9ccb06739f4f62151b05af292cb122be41db5309dcf29773675594b` |
| `build/delivery-53150inw/install.zip` | `3ef81cc9459b74ff6d16d4b5a5c4caec14bedd757412b110366fbdd3f5546b00` |
| `build/delivery-53150inw/receipts.json` | `32772628747cd4adf69a5d5d4f763b6aeb78992d23f24ad36df5ba25c796234b` |
| `build/delivery-53150inw/replay.zip` | `c222e1cfd4e311d89292e98e7b993b3199b847524ff20f5b132717ee44f69180` |

## 2026-12-18 12:23~12:26 KST · 장시간 가동 중 초기 기록과 현재 링의 겹침 만료

- 최초 송신은 보드 임시 영역에서 멈췄다. 기존 14파일과 전원 정지 이력, CPU·GPU 상태 검사는 통과했다. 이전 수신 증거 STOPPED 42의 SHA와 0~3168 검사 결과, 3169~3560의 원문 392개, 종료 후 3561·3586·3592·3596을 각각 대조한다. 커널에서 순번이 이어지지 않으면 교환하지 않는다.
- 합성 392행 검사 및 7개 거부 사례, 보호·등록 시험, 새 패키지의 수신 및 전원 모의 시험과 대상 코드 정적 검사 통과. 전원·센서 변경은 없었다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-repair-stream-va9tpxw8/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-repair-stream-va9tpxw8/identity.out` | `c802bcf44973db57d51c4f0d528bd875e8d68731385eaae1f6993f9e8596fee5` |
| `evidence-private/run-repair-stream-va9tpxw8/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-repair-stream-va9tpxw8/outcome.json` | `8ab783c24f528629b54ecb093689202b5e12b9f5d9217ab02fa5b635179ebdca` |
| `evidence-private/run-repair-stream-va9tpxw8/revision` | `6c87dcd7393aab2628afba99f7e157ae935360586b11034daf16b321a85a34b0` |
| `evidence-private/run-repair-stream-va9tpxw8/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-repair-stream-va9tpxw8/send.out` | `be1ca01a80264391344477e4a71235661e947dd387bc613557ffdc3767559965` |
| `evidence-private/run-repair-stream-va9tpxw8/send.py` | `fc6d99b9eaef58b118f1598822f4ba4264469466cd707433349bfd23f6b7d6ce` |
| `evidence-private/dvs-repair-stream-0kv4ke3e/target.py` | `1aaed856f35edad3284326db138ea3b9f34aa08fec6a74ff09bf61af557cb28d` |
| `evidence-private/dvs-repair-stream-0kv4ke3e/result.json` | `482ddc5bd721d04361e078902cbacbee5eaa49760f6e5646fe2ea2b7bc767f62` |
| `evidence-private/run-sensor-report-bu1ebaoc/status.json` | `45ac594e97c0da40ecf24ee39ccd3be06cf259da1f0fe212ff1f38c61bfedf0c` |
| `tools/runtime/boot.py` | `022a4c7eea48c061c68f0cb00a979323961ec06406878793f18132108c117f49` |
| `tools/runtime/protection.py` | `34c747910ddf347edfa39936ac0316d80bbd3c4261ad51c4a93f53974cbae0aa` |
| `tools/field_repair.py` | `a63e5fdae30c82dbb39be1d6c7d2e9a057fe90743c311ee2e2c429138a5d93f8` |
| `tools/rollout.py` | `0600dca0d4bf1b765e19c930e17be9d64d317d690566dc8474b9923a4b51ab90` |
| `tests/test_protection.py` | `ca9d041299398ca7882a942bf5449f092947b3b11ea7375f5fd757d32ae9a592` |
| `build/r52b-guards.log` | `a190bbffd31ab0782c81139f1c085b90d1ac592b49bc46685feeb55347bfb4ed` |
| `build/r52b-mock.log` | `0993364db022a85be55f9ba3d7f2ad2e9c76f38aa0b774b4c61b0b20e69a41c6` |
| `build/r52b-power.log` | `02de8cc246ade3d2e844a6e73382d99c8c920999f88f7688cb8eb518f4528f27` |
| `build/delivery-2h16a940/install.zip` | `29a3cd4e96f127ee20c3fc7530597e38b7ceb1090391ec163c956003c331bb09` |
| `build/delivery-2h16a940/receipts.json` | `47c93e3ff3bb14489dd371b2a1b69053a5fc6190a89e2032af1b7a92e878873d` |
| `build/delivery-2h16a940/replay.zip` | `141b9919c734fe45c2e6c0f97212c01e5751bb7c26a3c10fe917637aa67a66d3` |

## 2026-12-18 12:27 KST · 보관 구간 직전의 초기 EPIPE 검사

- 마지막 설치 전 검사에서 커널 로그 읽기의 BrokenPipeError가 발생했다. 이전 원본 대조를 시작한 뒤의 EPIPE와 공백은 실패한다. 대조 전에는 이미 검증된 구간에서만 순번 증가와 8회 상한을 유지하고 3169부터 3560까지 모두 대조한다. 초기 EPIPE 허용 1종, 중간 EPIPE·상한 초과·첫 행 누락 포함 거부 10종, 정적 전송 검사와 기존 보호 시험을 통과했다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-repair-stream-tkklai6n/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-repair-stream-tkklai6n/identity.out` | `7fe221483f8d1eb112d12936f02730698cf4a3d432d771c1639197bef24c2faa` |
| `evidence-private/run-repair-stream-tkklai6n/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-repair-stream-tkklai6n/outcome.json` | `98a9ddfd9b9496f14ba9ada7bb9d44e311446a3ad86a6fc3cb2ea75d7ee8de7f` |
| `evidence-private/run-repair-stream-tkklai6n/revision` | `8185bc79b11ff529e3fcbb3569db27e4880c6a9f62607c7b2d79289d1407a5bb` |
| `evidence-private/run-repair-stream-tkklai6n/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-repair-stream-tkklai6n/send.out` | `1bb326f3026144f6de3583ab8615707cc96f93dc4176389fbf582134466982e2` |
| `evidence-private/run-repair-stream-tkklai6n/send.py` | `0ef4d98c40cadd78e2088f0b7a79ef96b476f4d5f28bbbc8a73cce96d6790346` |
| `evidence-private/dvs-repair-stream-mn0d3bc4/target.py` | `0fe44495d290d051ace41f9084019e17e6f4496b31660df2db2cd073976f4d56` |
| `evidence-private/dvs-repair-stream-mn0d3bc4/result.json` | `084c51bb8528048d51b527378c1ebb5865f3277c3582f06f1f98174067fcf5a2` |
| `tools/runtime/protection.py` | `24fee1f31ff6ed3193b6223cb7c4022341c765a899c3164e267dfd3e1cc199c6` |
| `tools/rollout.py` | `ad37463c0223388567c13512af36819d694b295333dc0c1f9b0df636b2d0bbee` |
| `tests/test_protection.py` | `59597309629d1381cd2cd9426837bf44ad02a788b811657731ea78054fb895eb` |
| `build/delivery-cqx3zvjn/install.zip` | `21a0350199a2aa81666d13fe1a1381ecb15139c46a8de0b5efd78380806b1e9f` |
| `build/delivery-cqx3zvjn/receipts.json` | `dc49b73cce119e244ace1ed98cabfe773292d60b51708ad7af0472e343186abf` |
| `build/delivery-cqx3zvjn/replay.zip` | `61cb69ec2496dc17883937c157d4b8b89040b3cc28350d806b7dc39357f4bf93` |
| `build/r52c-guards.log` | `b0b20d7a83f32b82632d7b9b5a4bbb4df298235403122d21c1ddeb065c5fce6f` |

## 2026-12-18 12:28~12:30 KST · 실제 앱 복구와 초기 분류 결과, 전원 단독 시험 준비

- 이전 기록 14개를 보존해 교환하고 0~3705 검증 및 보호 표식 4개를 확인했다. 동일 센서·모듈·부팅이다. 무전송 상태의 4개 구역 병렬 처리에서 8,388,608단어, 1.059초, 대기열 최대 1, CPU·GPU 교정 6쌍을 확인했다. 숨은 X11 합성 창에서 오른쪽 이동·금색 구역·OFF 우세와 확대를 확인했다.
- 실제 시작 53, LIVE 54의 16.303463초에 ON 15,114,759건, OFF 13,657,179건과 271개 분석 구간을 확인했다. 혼합 269, OFF 우세 2, 단일 구역 1회, 네 방향 확정은 없었다. 화면 258회, CPU 우선, Mali 대조 23회 일치, CRC 0, 최고 49°C. 최초 종료 원인은 미확정이다.
- USB·UART 제거 전후에 Windows 자동 연결기와 SSH 터널·뷰어 생성 시각, wlan0 기본 경로, USB 장치 상태와 앱 집계를 대조하는 읽기 전용 절차를 준비했다. PC 모의 시험 19개 거부 사례를 확인했다. DC 단독 실측은 아직 진행 전이다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-repair-stream-kb9023a2/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-repair-stream-kb9023a2/identity.out` | `291e03ee54378c05a42db25aebeb0d9317025d048842eb5f4d183ffb08d31077` |
| `evidence-private/run-repair-stream-kb9023a2/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-repair-stream-kb9023a2/outcome.json` | `c83f1c9966ff8496d79510a521959fc4bf62296d712a6e8ea128a2b94c74bd09` |
| `evidence-private/run-repair-stream-kb9023a2/revision` | `f68cf80fa2c40e8dd31b32f40ef88e329f0a78f65a72b87430c320b1f3bf4e1f` |
| `evidence-private/run-repair-stream-kb9023a2/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-repair-stream-kb9023a2/send.out` | `d401768513db4f1c1b964d5f81a764efbe391be8e5861e687e196bb9550738be` |
| `evidence-private/run-repair-stream-kb9023a2/send.py` | `f05cd7450d3d72746e2d2b8016221870541b69d288eecbf72110bf1d43f99fbb` |
| `evidence-private/run-repair-stream-kb9023a2/success.json` | `5b07e254e9a6a5ecf8ed76aa6d941f8023289bd418957e1ac146d340c63a783b` |
| `evidence-private/dvs-repair-stream-kxf27tmb/result.json` | `18fea8ba9c09a60f8e81408a129195447a9107dec97c15aa68bdb3c8c2b1e456` |
| `evidence-private/dvs-repair-stream-kxf27tmb/target.py` | `601d91a156add74c8b837c2a1589d269e883f3f73f2a56ed3c821517e2053f4e` |
| `evidence-private/run-icon-preview-zlnv36hv/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-preview-zlnv36hv/control.out` | `ebb5fdaa5199fd04e202f1ae839a56d91aedb2f5525ed4e375e86e367fe8cbf8` |
| `evidence-private/run-icon-preview-zlnv36hv/control.py` | `13d525d97d15aa4e183d0b59c5c46b740c79d1b5c5433a8161d39f3e6a349c8e` |
| `evidence-private/run-icon-preview-zlnv36hv/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-preview-zlnv36hv/identity.out` | `27071a0cc8d05e5e16fe57c6cc792034ac63455b56fd7fbfbbc48988c0932c57` |
| `evidence-private/run-icon-preview-zlnv36hv/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-preview-zlnv36hv/revision` | `f68cf80fa2c40e8dd31b32f40ef88e329f0a78f65a72b87430c320b1f3bf4e1f` |
| `evidence-private/run-icon-preview-zlnv36hv/success.json` | `e6a4f4813a13d3d0031e41e3852a68d22e37d72a860fedf571a094790c780265` |
| `evidence-private/run-icon-on-lt6sz2p4/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-on-lt6sz2p4/control.out` | `34da4814d311cacd897ebedb6c597b5619bb38cbc698f1a9ed68a2bc9c8c88b3` |
| `evidence-private/run-icon-on-lt6sz2p4/control.py` | `bd006ce1ae2907ffd46efc36b9c4c579883747e4cc3c89fe30e17723af8e5bac` |
| `evidence-private/run-icon-on-lt6sz2p4/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-on-lt6sz2p4/identity.out` | `a64ffa3460a9fe330dee16a610d84564af045053368d3d33d93ab9da45857240` |
| `evidence-private/run-icon-on-lt6sz2p4/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-on-lt6sz2p4/revision` | `f68cf80fa2c40e8dd31b32f40ef88e329f0a78f65a72b87430c320b1f3bf4e1f` |
| `evidence-private/run-icon-on-lt6sz2p4/success.json` | `2b568dbca0d598087f5255fb945b004d7f725e1b4dd24e8299d10df212d7914b` |
| `evidence-private/run-view-live-82mrout3/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-82mrout3/identity.out` | `e2d3fdc8d152db0ea0ec88d0e9152c74aad179ea47b4b1530007b3c6badb5816` |
| `evidence-private/run-view-live-82mrout3/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-82mrout3/revision` | `f68cf80fa2c40e8dd31b32f40ef88e329f0a78f65a72b87430c320b1f3bf4e1f` |
| `evidence-private/run-view-live-82mrout3/success.json` | `c213298edde4185d03b726c154d8af296a2c3cc097563b2aa3ad1c4e77beb68e` |
| `evidence-private/run-view-live-82mrout3/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-82mrout3/view.out` | `dc2fd64c5b238c9ee509dfdaf1f840df8190397ce583c2b609d4b925e0e46c5d` |
| `evidence-private/run-view-live-82mrout3/view.py` | `42890cd6742db7522be920d9dd01cfcf052baecf1806b178708c93130366e34f` |
| `evidence-private/run-sensor-report-8lpyu2a4/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-sensor-report-8lpyu2a4/identity.out` | `4ed5204bb2cbc0545c6a03c926c003e10b23f3c07d0e192b27e8cef5e5e401a8` |
| `evidence-private/run-sensor-report-8lpyu2a4/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-sensor-report-8lpyu2a4/revision` | `f68cf80fa2c40e8dd31b32f40ef88e329f0a78f65a72b87430c320b1f3bf4e1f` |
| `evidence-private/run-sensor-report-8lpyu2a4/status.json` | `bdcb1a50a8f8af54e378f8e69d80a338642077b229fb5bd1f9c19c64be869589` |
| `evidence-private/run-sensor-report-8lpyu2a4/success.json` | `eb1075536071b92df68b708d1b6314f148a73a417ee1a25bd637b0b5a6d45cc6` |
| `evidence-private/dvs-report-2t610uew/target.py` | `c3f7752cbd5824c766c85a0c55f11e24ec4bfb67b7141d4537a5628fc047fba7` |
| `evidence-private/dvs-report-2t610uew/result.json` | `b17ebf3af0eb86d1c668893c588b9ee26aa1a4ce938b0cfbbbf8f0fb61e0bdb1` |
| `tools/dc_check.py` | `616c4946ced4a639cb21aaf806494e8ad8f320aa1b0044ecc09facfbdd2a10a0` |
| `tools/rollout.py` | `4f15098b072bc5dfeebbdd0bc4dbf146824493be089dda3519b18e28053574cc` |
| `tests/test_dc.py` | `08082e25fdb1aed3b753e34f85b208b87966c970a951fe558888ea3c0952b582` |
| `build/dc-host.log` | `76e410260f22f3cade8f58fb3991d53a42a10bbdbb6fbb7bf5d907cd5a9a73bf` |
| `build/dc-check-static.log` | `726104345d7f9144d6e5311c6ed5c7fb445b7102b9a604e926307f0233e13f88` |

## 2026-12-18 12:30~12:32 KST · 926쌍 정상 회수와 USB·Wi-Fi 통계 일치

- 동일 부팅의 아이콘 경로에서 정지한 뒤 926쌍·118,528행, ON 88,797,389건, OFF 75,539,611건, 표시 1,523회, CPU 선호와 Mali 대조 102회 일치를 검증했다. DMA 2부터 928까지, CIS 4→5, 전원 1→0, CRC 0, 최고 52°C다. 최종 1,592개 구간의 방향은 단일 추적 대기 1회와 미추적 1,591회다. 실물 방향 정답은 검증하지 않았다.
- 기존 Windows 로그인 세션의 자동 연결기와 여기에서 시작한 뷰어와 SSH 터널 각 1개, J1과 J5 연결, wlan0 단독 기본 경로, USB configured를 확인했다. 동일 부팅의 직렬 결과와 Wi-Fi 집계가 일치했다. 이 결과는 DC 단독 기동의 증거와 구분한다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-icon-off-i4dmai4c/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-off-i4dmai4c/control.out` | `a4642dbc129ab0c6fb55ad54245c2ce12562dca33edc4bdc3710545a59877949` |
| `evidence-private/run-icon-off-i4dmai4c/control.py` | `3d51bd59db34bdb61e1115f9466936e5f6385d5afc25e0c1351daccb16f4530d` |
| `evidence-private/run-icon-off-i4dmai4c/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-off-i4dmai4c/identity.out` | `783e02daf37b34a7aca5b1f90ef58df3495f0628de2461a6ee4903cebd58bc84` |
| `evidence-private/run-icon-off-i4dmai4c/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-off-i4dmai4c/revision` | `9204d70162278e510517a6692c9ded7bc640841e172e3eb99e3c9435edbfe190` |
| `evidence-private/run-icon-off-i4dmai4c/success.json` | `eedf1f357c79c7f39e177dbab1e6861018a5642d7ab9bc7909cf5d6b6e977ff9` |
| `evidence-private/run-view-stopped-7ift2z54/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-7ift2z54/identity.out` | `2ad2ba0fdaacd568291087a9fb20dbb534d9cc5f066fea6dfdc8734427563bb1` |
| `evidence-private/run-view-stopped-7ift2z54/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-7ift2z54/revision` | `9204d70162278e510517a6692c9ded7bc640841e172e3eb99e3c9435edbfe190` |
| `evidence-private/run-view-stopped-7ift2z54/success.json` | `88971e34be8ddcfd0d62a4fdd83bc27d7d5b49061a2b0005a20016da88e4449f` |
| `evidence-private/run-view-stopped-7ift2z54/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-7ift2z54/view.out` | `c4ca6e1f6dc32a22dd25cb0961c1ffc54306c5e6212c6724f2b8a6fb96ee0f58` |
| `evidence-private/run-view-stopped-7ift2z54/view.py` | `ef575d52727cf9529e56781ddb5d44ea6fa1a2a349410e7b7b46be0977da4f98` |
| `evidence-private/run-sensor-report-3r53yyg3/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-sensor-report-3r53yyg3/identity.out` | `5302dc541f34236afd0765dc2b32c8e4ee3e9aa78db72ccc6a557b57389630c6` |
| `evidence-private/run-sensor-report-3r53yyg3/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-sensor-report-3r53yyg3/revision` | `9204d70162278e510517a6692c9ded7bc640841e172e3eb99e3c9435edbfe190` |
| `evidence-private/run-sensor-report-3r53yyg3/status.json` | `8d599acd10ea0bab66206beb5988f1818a2d9911f2796444317cfe395f690861` |
| `evidence-private/run-sensor-report-3r53yyg3/success.json` | `c25df4158b5694326dfd430a511dbf4baa312898d2be20799f6f5510999a4963` |
| `evidence-private/run-dc-preflight-xqakniob/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-preflight-xqakniob/identity.out` | `fbc17737961a4fe96386393c51e656ba9656e56f491b80f0c7b1361c2a43bc8c` |
| `evidence-private/run-dc-preflight-xqakniob/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-dc-preflight-xqakniob/revision` | `9204d70162278e510517a6692c9ded7bc640841e172e3eb99e3c9435edbfe190` |
| `evidence-private/run-dc-preflight-xqakniob/success.json` | `c054de8e63a14f1e8c138ee30806e0dfe63ac6a14097367af893337107cc9da0` |
| `evidence-private/run-dc-preflight-xqakniob/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-preflight-xqakniob/viewer.out` | `8d852a74e925279c2a3eda38cca3c19b718714b63a4323d4d217d50b65d6bd86` |
| `evidence-private/run-dc-preflight-xqakniob/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-dc-preflight-xqakniob/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-preflight-xqakniob/wifi.out` | `09a5a8cd356c8eccea65dd58282bc2dea612412cf3dff99d4ba6d705c75b1dd3` |
| `evidence-private/run-dc-preflight-xqakniob/wifi.py` | `433602ab7626674c6959554bcb850bf24b17735d0f052fd9024a42ff81cef248` |
| `evidence-private/dvs-report-o61j6wjg/result.json` | `927ee76e2fbf7a11c7c758c0be67b675f66f1c12242847d0c5f82fcb2f003204` |
| `evidence-private/dvs-report-o61j6wjg/target.py` | `c3f7752cbd5824c766c85a0c55f11e24ec4bfb67b7141d4537a5628fc047fba7` |
| `docs/ANALYSIS_KO.md` | `0c32b56c501938f1e5ec1670772ca2b1953a12507936307e4b27241b31700aaa` |
| `docs/FIELD_KO.md` | `f152212d173cc3694db23deea3f9b282333ff89bd502b6752c27cad962bce892` |
| `docs/REPORT_EVIDENCE_KO.md` | `157df71a7ffdffb7d52a6116fc2ca5653b12b6c0f00a42d15d2c6fa0ec6de262` |
| `docs/STARTUP_KO.md` | `41a46428222ded025dc8ba1dadeebe36d9da46dec20388cad21c050cbc2ac89c` |
| `README.md` | `d5c0b0ef4998f6f08bc96ba764a444d4ac75f8d2b365b1e5f846a4e0cf2a8f7c` |

## 2026-12-18 12:33 KST · 합성 패킷에서 네 방향과 두 극성 대조

- 64×64픽셀 영역의 위치를 60ms마다 좌우 12픽셀 또는 상하 16픽셀씩 바꾸고 아홉 구간마다 극성을 전환했다. 4분할 해독과 시각 순환 1회를 거쳤다. 방향별 처음 세 구간과 정지 구간을 제외하고 4×15구간의 방향, 4×18구간의 극성이 모두 일치했다. 테스트에서만 입력 생성기를 교체했고 실제 영상·인물·정답을 사용하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tests/test_motion.py` | `a4a5c71025b0cc803cc31202855526bd5950d473859c5fd7311b22c55df0ed7d` |
| `tools/scene.py` | `7b74c031b21bea9f5771b307296201f31bee69e244c92f7758107e04c1f0e89f` |
| `tools/runtime/decoder.py` | `ce657e14c1c36f6de58fead573cd6e5f6fbb77b3c12b03e4dbeb9c2b6a623ca4` |
| `tools/runtime/motion.py` | `bf3a0908fe36c4b6d11322fe4d9b3fff58e3401cc95122000817db784c24abe1` |
| `tools/runtime/events.c` | `f86a8a17bb72ed85d457fae49a515c49a0144090d99c05984daeb195a3ac08fc` |
| `tools/runtime/track.c` | `464b64e44c9814e3a46b46ff344548a1e360964f8b2b6bed1c971c54751d8fe5` |
| `build/exercises/host.so` | `e11636bfe1bbcd4b96158fa4cad9c7e78bceecb94fdff19c9e103107dae826d1` |
| `build/r52c-packet-directions.log` | `c816926b0deb01ebfe514c26f191cb36fd74856c2a81300fc57b5d17d9f1fc85` |
| `docs/ANALYSIS_KO.md` | `778ead28731bdd483c67722f59b9c2f9d8bf55b70fecaf2d8ff2c4b43afc72cb` |

## 2026-12-18 12:30~12:34 KST · 사용자 종료 신호 수신 종료와 현재 상태

- 종료 신호를 받기 위해 기존 USB·UART와 PC 자동 연결기를 유지했다. 수신 전용 210초 한도에서 UART 2,095바이트가 남았다. 무선망 진행 메시지만 있었고 종료 순서와 오류 표식은 없었다. 종료 명령을 보내거나 케이블을 바꾸지 않았다. 종료 수신증도 발행하지 않았다.
- 수신기 종료 뒤 기존 Wi-Fi 세션으로 동일 부팅, 가동 6,980초, DVS 서비스 active와 STOPPED 55를 확인했다. 다음 전환은 사용자 조작과 정상 종료 기록이 필요하다. 모의 기동이나 사전 검사를 DC 단독 기동 성공으로 기록하지 않는다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-observe-off-u9vgfr5v/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-u9vgfr5v/control.out` | `a4642dbc129ab0c6fb55ad54245c2ce12562dca33edc4bdc3710545a59877949` |
| `evidence-private/run-observe-off-u9vgfr5v/control.py` | `d5e9c4da734b641b9402c25b8b651f0021f0206d277182cd5b69dc63b95c403a` |
| `evidence-private/run-observe-off-u9vgfr5v/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-u9vgfr5v/identity.out` | `9375269a0afff1f761969c5337570b84202eb2e4275a3d52a57871076be911f0` |
| `evidence-private/run-observe-off-u9vgfr5v/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-observe-off-u9vgfr5v/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-u9vgfr5v/revision` | `9204d70162278e510517a6692c9ded7bc640841e172e3eb99e3c9435edbfe190` |
| `evidence-private/run-observe-off-u9vgfr5v/serial.uart` | `3e67573a3d101ace6cdf1d4279920976bcb140453f648ff85cbb4814b6744b60` |
| `evidence-private/run-icon-status-abzl0lif/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-abzl0lif/control.out` | `a4642dbc129ab0c6fb55ad54245c2ce12562dca33edc4bdc3710545a59877949` |
| `evidence-private/run-icon-status-abzl0lif/control.py` | `d5e9c4da734b641b9402c25b8b651f0021f0206d277182cd5b69dc63b95c403a` |
| `evidence-private/run-icon-status-abzl0lif/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-abzl0lif/identity.out` | `98d1a21f108617e0caeface5af81901dc987f61866ea037c97d33c31420fd630` |
| `evidence-private/run-icon-status-abzl0lif/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-status-abzl0lif/revision` | `19a2d00b420c8434ab9c87fef43cd9095e216ae4ba0974a26a07a679556d8829` |
| `evidence-private/run-icon-status-abzl0lif/success.json` | `1b2d3a714ab2be06779b5b2aa9ee727a28937ae5f8e218f91ed4c19612f51ecd` |
| `tools/shutdown_observer.py` | `4fd2e50c6f7f2e13374aa5305eaa9d052cd87ba7ecc86f84a15b78a82cd43e49` |
| `tools/uart_receive.py` | `8a9b59e64aebab3467bf923d35bde05cbb66e62d7c491d721cb906d1d91baba7` |

## 2026-12-18 13:13~13:15 KST · 정지 후 무선 송신 지연과 제어 서비스 종료

- 기존 종료 관찰은 SSH에서 커널 상태가 12288에서 12800으로 바뀌어 수신 전에 중단됐다. 읽기 전용 기록에서 6723.78초에 센서 전원 차단, 7705.03초에 wlan0 대기열 8 경고와 dev_watchdog 호출, 8121.02초까지 송신 시간 초과 79개를 확인했다. 진단 시 온도 최고 40°C, 보호 모듈 누락 없음, WLAN과 원격 Xfce는 연결된 상태였다. 관찰용 제어기는 이전 정지 보고와 커널 경고 원인, 실패 상태, 실측 보호와 전원·사용자 세션을 대조한다. 부팅 허가와 종료 명령을 발행하지 않는다. 정적 생성 검사만 완료했다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-observe-off-ryffpx6d/identity.err` | `dbad604a4817ea8eadee7b0ba6eb94c46cf5b86b07d61389222e2bbb3c0ae1ee` |
| `evidence-private/run-observe-off-ryffpx6d/identity.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-ryffpx6d/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-observe-off-ryffpx6d/revision` | `af6a96caf7179780955a25a507f31f020956db7758c8a7f6a05ef692750659ce` |
| `evidence-private/run-fault-log-o8grwkar/fault.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-fault-log-o8grwkar/fault.out` | `a3005effcb52e22fa92c07b9c2f05d6c2ce4d71e60883cb690d2ba2c123022f4` |
| `evidence-private/run-fault-log-o8grwkar/fault.py` | `f9af07db9c49c04672a067b31da4ec05328e4e2ca2032e6c432b7a34f6154aa1` |
| `evidence-private/run-fault-log-o8grwkar/revision` | `af6a96caf7179780955a25a507f31f020956db7758c8a7f6a05ef692750659ce` |
| `tools/rollout.py` | `87f282db9245b29826dfefdfc385acc61ec785b80219ac17591cb480f22e249c` |
| `tools/recovery.py` | `286838d76cc937d8cbd7ce5e626c6364e80e4e1414f8159ed35e06381db0d468` |
| `build/wlan56-off-static.log` | `62e469182196f10d2a7596c814a72e746dbd587dc437777431cb185d4c29e0d6` |

## 2026-12-18 13:15~13:18 KST · 사용자 정상 종료, 복구 부팅과 무선 접속 확인

- 저장된 최초 예외는 STOPPED의 watchdog kernel stop at 3927이며 발생 시각은 7705.229초다. 같은 시점의 wlan0 송신 대기열 경고와 일치한다. 센서 정지와 보호·소유권 대조 뒤 사용자 종료를 받았다. UART 24,928바이트에서 동기화부터 Power down까지 7개 필수 표식을 확인했다. 보드 전원은 사용자가 조작했다.
- 새 부팅 원문 201,279바이트에서 원래 U-Boot와 인수, TMU 3개와 보호 완료를 확인했다. 자동 뷰어 1개와 SSH, 기존 서비스, 카메라 비활성, 온도 37~43°C를 확인했다. 이전 기록 장치 2MiB는 보관했으며 이 자료에서 직전 무선 경고의 원문은 찾지 못했다. 기존 SSH 원본과 실패 기록을 근거로 사용했다. HOLD 57에서 58~60의 무전송 검사와 61 확인 경로를 정적으로 검증했다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/dvs-wifi-off-f630_ktd/target.py` | `433c643fc6b985025933f06f9eb17259cafe8883ebbe816238e95877ed4152a0` |
| `evidence-private/dvs-wifi-off-f630_ktd/result.json` | `6c7ed952b461dc7cdb3440458072564810f3d976301d476d209cc22169667192` |
| `evidence-private/run-wifi-off-28y7x2ep/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-wifi-off-28y7x2ep/revision` | `69821730e44bf04d6c0d13443e7ac6da1189ec5e0c3591c1770f442780dbd5b7` |
| `evidence-private/run-wifi-off-28y7x2ep/serial.uart` | `18c95bc5f96e23be208ccfea007baa45d3106f290a1a1bfbbedbc2f2e0a1fbeb` |
| `evidence-private/run-wifi-off-28y7x2ep/success.json` | `409d24e4899a7018b0b664b14a1df0846746afc775d688e2b65e826da921e95f` |
| `evidence-private/run-listen-boot-jr9zmcsx/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-listen-boot-jr9zmcsx/revision` | `69821730e44bf04d6c0d13443e7ac6da1189ec5e0c3591c1770f442780dbd5b7` |
| `evidence-private/run-listen-boot-jr9zmcsx/serial.uart` | `5b6412c2d4d456026b27883108509b8e7ad3b02ec9d88582597605259a69d29d` |
| `evidence-private/run-status-yfwt1wb2/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-status-yfwt1wb2/identity.out` | `b4171314677f5543bfa950bb944f1686ab1c53ed387d150b1854243a29652222` |
| `evidence-private/run-status-yfwt1wb2/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-status-yfwt1wb2/outcome.json` | `0dc2943738c7b2a8bee7742a60883fa55ab399fc187d7bf46e9e9a7f23ee7c5b` |
| `evidence-private/run-status-yfwt1wb2/revision` | `69821730e44bf04d6c0d13443e7ac6da1189ec5e0c3591c1770f442780dbd5b7` |
| `evidence-private/run-status-yfwt1wb2/success.json` | `8c3729c156a07f4c05ba95ea46c13fd0b1526f413593bd3a19fd543850105173` |
| `evidence-private/run-history-pplzgq4d/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-history-pplzgq4d/identity.out` | `f3378d050c7915eeca5c8cb7569967daef1726f4f0c1f37ef8d4dd2a808caa71` |
| `evidence-private/run-history-pplzgq4d/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-history-pplzgq4d/last.kmsg` | `5647f05ec18958947d32874eeb788fa396a05d0bab7c1b71f112ceb7e9b31eee` |
| `evidence-private/run-history-pplzgq4d/previous.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-history-pplzgq4d/previous.out` | `2abe67f804fabad855adeac30fed1d8c0d91177c06b88f330efc3220dd98acf0` |
| `evidence-private/run-history-pplzgq4d/previous.py` | `0a163b8ff4be1c9e150d94e3f2615638ac43fb96d27c4c325749bb4dd008d07c` |
| `evidence-private/run-history-pplzgq4d/revision` | `69821730e44bf04d6c0d13443e7ac6da1189ec5e0c3591c1770f442780dbd5b7` |
| `evidence-private/dvs-status-z99i1lv2/target.py` | `800ea3df81b8d776f7a2b7ab0078d87c1a18db6125055a35cb8cf37f25ff50d1` |
| `evidence-private/dvs-status-z99i1lv2/result.json` | `9e5e33932899a40ec566752c3a713708d26ee62b6aa1d9652aa3d304f409c692` |
| `tools/rollout.py` | `af1cb92864be05fd90f3c9e7cd15eb0419902b43f392bd37a9c9a62e9ae89058` |
| `tools/hardware_trial.py` | `b2b6b01c9185f9c126f9cbf7a3f92ad72ef7a261560c3c484d3a87de8c85b08b` |
| `tools/recovery.py` | `a77add20c841f8adef47e25e6b8dc53074a305641aebb063cc6fad9872cb1ac3` |
| `build/wlan57-passive.log` | `4d7ff80ffd6348b136cbd338cfd1458682bdf1c4e297e0af6770c3673171687c` |

## 2026-12-18 13:19~13:21 KST · 새 부팅의 무전송 검사에서 GPU 표시 수치 오류

- 최초 예외 보존 기능으로 기동 후 157.120초의 감시기 idle 단계에서 GPU utilization 29508을 확인했다. 0~100의 백분율로 사용할 수 없는 값이다. 사용률 수치를 임의로 제한하지 않는다. 정지 후 보호, 등록 및 전원 전이, Mali의 전력 관리 계수만 읽는 검사를 추가했다. 현장 진단 전 정적 검사 통과.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-wifi-trial-ua_0xn2r/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-wifi-trial-ua_0xn2r/identity.out` | `7cb11588389d117ab84714b807935f1e89c6d9616400f3bf222d98817164b44e` |
| `evidence-private/run-wifi-trial-ua_0xn2r/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-wifi-trial-ua_0xn2r/outcome.json` | `4486229e4757ba35842268d1ff48b7b56c61bd56f27c85d6a66e9c7dc0e1e495` |
| `evidence-private/run-wifi-trial-ua_0xn2r/revision` | `83479519443d6ca255cf69d214e29544c39c839ef7f8b351a048b2115dc4441f` |
| `evidence-private/dvs-wifi-trial-08y_9pve/target.py` | `9fd3144550efd7614ecca670905bc116fa39f0665d81452911497f4652b0375a` |
| `evidence-private/dvs-wifi-trial-08y_9pve/result.json` | `413a40081ee07488160c06158c78efe97dbbb3284b6f62d3b763ff7758aa2c8e` |
| `evidence-private/run-status-ln5w1j3_/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-status-ln5w1j3_/identity.out` | `c4a239afdbf00102283bd953e31dc519754b32ae4cd81331320f27faa4d3e16e` |
| `evidence-private/run-status-ln5w1j3_/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-status-ln5w1j3_/outcome.json` | `46b6c142cecf14519821a6f5ac77bf23defedfba97c4a2465f69bc227c52ddc9` |
| `evidence-private/run-status-ln5w1j3_/revision` | `83479519443d6ca255cf69d214e29544c39c839ef7f8b351a048b2115dc4441f` |
| `evidence-private/run-status-ln5w1j3_/success.json` | `3cc44084e1dde2dc8c5a53e3cfbaef531025397b98e6cc06db66d40bd206a5b2` |
| `evidence-private/dvs-status-mlvhwqhn/target.py` | `1749493df26a36c36036f5679fed70b93d1c481a483af1e580761e570104670b` |
| `evidence-private/dvs-status-mlvhwqhn/result.json` | `668747845fdefe51b07d51990ccdef7d57f37f47a1f713ea5f037adfa5510732` |
| `tools/rollout.py` | `348e7c03a7024e7c87cb953b8e2321678101491fe5fa54fa5a81d2976628206d` |
| `tools/gpu_recovery.py` | `0bac0547772135206ccceb815da8f1e921cc452aba74f1f2dbb7a521d8460f6d` |
| `build/gpu-inspect-static.log` | `968168e84838d36946e39748b5cd3f1cbe215d3360bc74edbfb5964948471e12` |

## 2026-12-18 13:21~13:26 KST · GPU 전원 관리 시간 측정과 복구 준비

- 기존 Mali 드라이버의 frontend/gpex_dvfs_sysfs.c는 전원 상태와 저장된 사용률을 곱한다. backend/gpexbe_utilization.c에서 측정 시간이 없으면 -1이다. 29508이 나온 세부 원인은 단일 표본으로 특정하지 않았다. 정지 상태 6회 관찰에서 GPU 클럭·전원·사용률은 0이고 runtime_active_time 306ms, runtime_suspended_time 258553→259038ms였다. 보드 최고 40°C, 전원·CIS 전이·DMA 0건이다.
- GPU Active 표시와 실패 안내를 변경했다. 패키지 비교로 boot.py, panel.py, protection.py 세 파일만 달라진 것을 확인했다. 잘못된 수치를 보정해 쓰지 않는다. 같은 부팅에 실물 시험을 허용하지 않는 모의 검사에서 이전 시험의 대체 입력이 새 배포 증빙을 갖추지 못해 실패했다. 정상 증빙과 세대 불일치 사례를 분리해 검사했다. 모의 아이콘, 선택기, 전원 전환, 획득, 보호, 화면, DC와 배포 구문 검사를 통과했다. 보드 설치·DC 시험은 별도다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/gpu_recovery.py` | `eefe601193adf97664a1d9407926523a1df1493e6c91cc63cff0e390ed41e1e3` |
| `tools/field_repair.py` | `5b7fc70566ec5c54ebe26f734ed8f8f211f5f86029ce042affe580c6e0b219df` |
| `tools/rollout.py` | `caa4c9e7240e7026fabd6bf2ed8ee5fe6e3eeddd582f9534e4bd7eff6ed2a01d` |
| `tools/hardware_trial.py` | `5ad35a7d350c14e02ba74db281c43d059fe8d609c7d7b7fc5bf71550d036704b` |
| `tools/dc_check.py` | `18215822f88a9c823d02c36a71e042b8b77d9df12b9e02352dc6a57f890bfdda` |
| `tools/runtime/boot.py` | `b99de1203ad8d851f77213d34dd69f3f46eb59ee6e59ffb4179cc148381d531a` |
| `tools/runtime/protection.py` | `6095b6843644e4481afe6abd1801a95aafa47cc3408877f1061462acf9969ea9` |
| `tools/runtime/panel.py` | `4fd97d654f6b94b5663a3dbfc918aacc0e75e8b8d8e196ed137cc1bc443e4d4b` |
| `tests/test_icon.py` | `079f3755fe7aa87b96a606f4998086db0109ee5b394da69c65ebdf48a53f04d3` |
| `tests/test_field.py` | `8901f248e60f493e9624cd43e37c267841939bcb1168fb2fb0fc8331f4392fd9` |
| `evidence-private/run-gpu-inspect-vwol_wy4/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-gpu-inspect-vwol_wy4/identity.out` | `950f3b6a24a51cce12eaf76ec92b584569b1c1c194a90923a36e0088ce5ad77a` |
| `evidence-private/run-gpu-inspect-vwol_wy4/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-gpu-inspect-vwol_wy4/revision` | `101af79c83011563977286f367443abbed7009659312f1a83d29cb4672840066` |
| `evidence-private/dvs-gpu-inspect-5xv9p3fi/target.py` | `0b8839a482057e41f6197d7c6b19a91c4dd867407807605401bf182222f87f6d` |
| `evidence-private/dvs-gpu-inspect-5xv9p3fi/result.json` | `cfd999839cab76ad56a1c8ad0d2d71e22484a4809f81bc31fbc08dd6ac5144e9` |
| `build/delivery-fuyrcpli/install.zip` | `2e6b5c1e6bba5eaf2d4f0c424dfccc0ce2a87d458d7bb9d0e2593ee8c7a6f95a` |
| `build/delivery-fuyrcpli/receipts.json` | `92af04328cbe62050e9cac5641a43ec3901f93800e419b41412d24847cd1368c` |
| `build/delivery-fuyrcpli/replay.zip` | `0701234db7b30b78fdb0ed57e01e27c6622a9c436e86bfad54293343012d3b80` |
| `build/pm64-dc.log` | `76e410260f22f3cade8f58fb3991d53a42a10bbdbb6fbb7bf5d907cd5a9a73bf` |
| `build/pm64-field.log` | `203e36a0065edb0ed2269540a5cc046bb8644cb17a7e50dc46c5925a8d73945c` |
| `build/pm64-guard.log` | `dda648db241ffa6f3801907cc7380067dcde857abdcc18e3277d29a7e70a07f2` |
| `build/pm64-icon.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `build/pm64-mock.log` | `1f862515b3f2b4315ad74276daee930b4d6c6b384134ea0daa0adf414999b3e3` |
| `build/pm64-power.log` | `d885dd99d1d4a624221a373bf845f4dee51935ac380c1806120d9e1a20654662` |
| `build/pm64-protection.log` | `1c48616f8d8935ddfd7e90fc627eca48af0bfd8f3a39e71b9d4431b0e25e2d5e` |
| `build/pm64-selector.log` | `752cfe16dab9c6ca6fd33dd3952bd0e0681e1e194d05d97dd10354492136e849` |

## 2026-12-18 13:27~13:29 KST · 복구 검사 통과와 사용자 정상 종료

- daced62d에서 커널 순번 0~2490과 보호 표식 네 개를 대조하고 실패 원본과 이전 설치를 보존한 뒤 배포 66f96960을 교환했다. 앱의 무전송 시험 63과 확인 64가 통과했다. 합성 192구간 11.553초, 추론 56회, X11 대조 8회, CPU 198회, GPU 대조 18회 일치였다. CPU 4.227ms, GPU 커널 1.424ms, 전송 포함 GPU 8.600ms로 CPU가 주 경로다. 4개 구역 병렬 디코더의 밀집 입력 8,388,608워드에 1.059초, 최대 대기 1개였다.
- 보호 표본 136개, 최대 간격 136.76ms, 최고 45°C, GPU Active 최고 26%, 377MHz였다. 등록 표식 다섯 개를 원본에서 확인했고 CIS 0 유지, 전원·통신·DMA 이력 없음, CRC 0을 확인했다. SSH로 2.367초 동안 READY, 표시 시계 3개와 최고 43°C를 확인했다. 정상 종료 수신 전에 Windows 자동 연결기·뷰어·터널, J1·J5와 wlan0을 확인했다.
- 사용자가 Xfce 종료를 선택했다. UART 수신 전용으로 25,788바이트를 읽어 동기화 730.888919초, 최종 Power down 731.373449초와 중간 순서 총 일곱 항목을 확인했다. 이 시점까지는 DC 단독 기동 증거가 없다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-gpu-repair-z56nlao7/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-gpu-repair-z56nlao7/identity.out` | `b5a23f53ea33d6b790da79c472ab85e032211b58fbc387d48be23cc68ba22385` |
| `evidence-private/run-gpu-repair-z56nlao7/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-gpu-repair-z56nlao7/outcome.json` | `331ea5dc8faf422a223f3547a8a6ba25ba16b4c16c23b65ff10819d48ca39ed9` |
| `evidence-private/run-gpu-repair-z56nlao7/revision` | `cc0e0941b65f3c9a6e159ae396647473c7c923f4f44f6dc6d51298e17b139dd9` |
| `evidence-private/run-gpu-repair-z56nlao7/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-gpu-repair-z56nlao7/send.out` | `142d8f4abf2f0d9977d682b9300a56b6690aeb35b3e2dcd9f2321f8c71ea36db` |
| `evidence-private/run-gpu-repair-z56nlao7/send.py` | `5e958b8f6643ce3f616d51b6667d4722c57c7106eca322d1296f984491001742` |
| `evidence-private/run-gpu-repair-z56nlao7/success.json` | `ca3b30a3e76986b6b1864ce86339d32cb929bf7c7c952e75087713086ff51bfc` |
| `evidence-private/dvs-gpu-repair-t281jdnn/target.py` | `1a40d39b5575ecdcbb07b89dbf37b56326fd831410a437212db4c24a96c990b5` |
| `evidence-private/dvs-gpu-repair-t281jdnn/result.json` | `f93ceb6cc15c0139751bbf966b3f1d3efc9a305028fb97e92d213968d3b28b06` |
| `evidence-private/run-confirm-6wkols1f/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-confirm-6wkols1f/identity.out` | `02992719fc897946ef3bbd6c8384248f55ae209626f6feb87658adbc9a4c7742` |
| `evidence-private/run-confirm-6wkols1f/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-confirm-6wkols1f/outcome.json` | `f8434646e8f7b27950d5e199e35ac320c262e3196851826b6682b2a4786fdb32` |
| `evidence-private/run-confirm-6wkols1f/revision` | `cc0e0941b65f3c9a6e159ae396647473c7c923f4f44f6dc6d51298e17b139dd9` |
| `evidence-private/run-confirm-6wkols1f/success.json` | `db97206fbe4d1e2afe76c953bcc2027a66d7f85479397775ee18bed2b9d06768` |
| `evidence-private/dvs-confirm-pysjflz_/target.py` | `8518688641a1758b757fb3f83862d92a468e8896b6de4f12eae781be4f8b984d` |
| `evidence-private/dvs-confirm-pysjflz_/result.json` | `b65a8d8db1f5fac8b26801e24d9b738c63c1316ec2d555c9d6e6bcd0a008e33f` |
| `evidence-private/run-view-ready-uq8my5wk/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-ready-uq8my5wk/identity.out` | `25a6bfcfb9f5f80b1fc8d33bf4e4dc56a698d4739281b0279e03a43ad9c5ee6f` |
| `evidence-private/run-view-ready-uq8my5wk/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-ready-uq8my5wk/revision` | `cc0e0941b65f3c9a6e159ae396647473c7c923f4f44f6dc6d51298e17b139dd9` |
| `evidence-private/run-view-ready-uq8my5wk/success.json` | `aab14da2a5e9334284fbdc9cfadcd1f91af5519a631aad6522b9909256755fdf` |
| `evidence-private/run-view-ready-uq8my5wk/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-ready-uq8my5wk/view.out` | `1e2b2985a97f2bd2ebe2fafa9a58cd735ff93aecbc6d9c7b210bbf0236af9dcb` |
| `evidence-private/run-view-ready-uq8my5wk/view.py` | `e5f47768faebdf6404e8495aea0f0024fb5b269fe4295be00cfba61fa2876281` |
| `evidence-private/run-observe-off-1e92p0ue/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1e92p0ue/identity.out` | `0c860fdcccc887851e8b9bd428b04e333828a4410e8e98007300fd6b7bfe4e53` |
| `evidence-private/run-observe-off-1e92p0ue/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-observe-off-1e92p0ue/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1e92p0ue/revision` | `cc0e0941b65f3c9a6e159ae396647473c7c923f4f44f6dc6d51298e17b139dd9` |
| `evidence-private/run-observe-off-1e92p0ue/serial.uart` | `a1f942c5e51fbd1dc941977b7283d56a1249fd6e3906565c118d652a3d70831c` |
| `evidence-private/run-observe-off-1e92p0ue/success.json` | `0960c7e10434c8dd17fcedd169c1c1edfc32584d9d33c1818d10afeb517e333b` |
| `evidence-private/run-observe-off-1e92p0ue/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1e92p0ue/viewer.out` | `89305e3aab7d00026126914e78bc3ebe9b985abd31a20c227c51c50cc25ac1b8` |
| `evidence-private/run-observe-off-1e92p0ue/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-observe-off-1e92p0ue/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1e92p0ue/wifi.out` | `a3d005e6158b0a86bef3bbb410ad6ae66f3f948375b7c14ab9b4d915c3a587d5` |
| `evidence-private/run-observe-off-1e92p0ue/wifi.py` | `95322f7b8aff642036d99231745ef4c2f2b27ce574e7ff954250fa52b5ce74a4` |

## 2026-12-18 13:30~13:32 KST · DVS 실물에서 DC 단독 부팅과 자동 연결 통과

- 종료 후 J1·J5 분리를 관찰했다. 사용자가 DC 기동과 LED 점등을 알렸다. 첫 SSH 조회는 타임아웃으로 상태를 얻지 못했다. Windows의 기존 자동 연결기에서 새 터널과 새 뷰어가 열린 뒤 --dc-live로 확인했다. 실행기 수동 기동 없이 이뤄졌다. 자동 접속 시각과 실제 POWER를 누른 시각의 차이는 측정하지 않았다.
- 부팅 54초에 접속해 USB 미연결, wlan0, source=power, STARTING 66 → LIVE 67을 확인했다. 두 집계에서 수신 151→281쌍, 표시 92→176회, Mali 대조 12→17회, ON 46,457,786·OFF 46,026,326건까지 증가했다. DVS 화면 시계 3개와 계수 표시 5개가 2.43초간 관측됐고 최고 52°C, CRC 0, 대기 최대 3개, 감시 최대 간격 138.19ms였다.
- 바탕화면 파일의 Exec와 일치하는 --toggle을 정지·재개 전 상태를 확인한 뒤 1회만 실행하는 담당자 검사와 집계 읽기를 추가했다. 모의 DC 세대·종료 순서·아이콘 호출과 제어기 구문을 검사했다. 보드에 설치된 프로그램 변경은 없다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-diagnose-p7x0t5v5/identity.err` | `44883fa47da4ab3d887ff33a1e4d8f4c3233544b6814f2f53d4c77f7a5e977d6` |
| `evidence-private/run-diagnose-p7x0t5v5/identity.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-p7x0t5v5/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-p7x0t5v5/revision` | `a06f4da9e75af313f76a32f60a506e44e1a99d9f93883785b7eab407217b491d` |
| `evidence-private/run-dc-live-wmbeasqk/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-wmbeasqk/identity.out` | `c7d0c793624da74a3cd06f33a2caf1e30a80513e4d4d53b2ad721bca31498ef1` |
| `evidence-private/run-dc-live-wmbeasqk/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-dc-live-wmbeasqk/revision` | `a06f4da9e75af313f76a32f60a506e44e1a99d9f93883785b7eab407217b491d` |
| `evidence-private/run-dc-live-wmbeasqk/success.json` | `2a78d312a70fae9590debbfa1366a79b632e6dc7f36ce8b28761c9d964d3f1f1` |
| `evidence-private/run-dc-live-wmbeasqk/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-wmbeasqk/view.out` | `9cec0f2fe4b8c71c0dd098921fbfb62991e457855f41c0dce928c4cb1f245744` |
| `evidence-private/run-dc-live-wmbeasqk/view.py` | `3584deb1ca66a708130f1b1379ccb8c2f20b2406a66490bbe8f43b7021f18525` |
| `evidence-private/run-dc-live-wmbeasqk/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-wmbeasqk/viewer.out` | `cfd13a7cc2c5ef6a45ce9e39609dc21924812e18a305d4683a0e62a6cd91d409` |
| `evidence-private/run-dc-live-wmbeasqk/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-dc-live-wmbeasqk/wifi-end.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-wmbeasqk/wifi-end.out` | `47c55f6e2a830da2942253afa7d7417a7c11abd3b27bf5ed561fe1ef65aa6039` |
| `evidence-private/run-dc-live-wmbeasqk/wifi-end.py` | `104f240ed363422bcf6d58d59891a0b87573951726d28d85fbb1b600df9c38e8` |
| `evidence-private/run-dc-live-wmbeasqk/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-wmbeasqk/wifi.out` | `4ba9ae6aff135b44705dc97831244f3da70ad10164e28e19d1dab394434dcf4c` |
| `evidence-private/run-dc-live-wmbeasqk/wifi.py` | `104f240ed363422bcf6d58d59891a0b87573951726d28d85fbb1b600df9c38e8` |
| `tools/rollout.py` | `f622b82d9b6f4bad416d22167ce37cfe533108eb5d3983bef8395c5b5df8a945` |
| `tests/test_dc.py` | `3cc4999e2754e22dd1b04af3bf4b650a214ac63474cd8967ef5ce7c4b2370638` |
| `build/dc67-guard.log` | `9b61fb105bbddc9dc9a89cd4955bf711983a40500bcf787d1502e64f99eb154a` |
| `build/dc67-icons.log` | `68e83e20a6fd8738fabc068b9421a59bc106e470896593f522102e1790c59bea` |

## 2026-12-18 13:33~13:36 KST · DC 단독 DVS 아이콘 정지·재개 실측 통과

- 같은 부팅에서 Xfce 계정으로 DVS.desktop의 Exec와 같은 명령을 실행했다. 67→68 정지에서 전원 세션 79.151363초, 1,920쌍과 245,760행, 밝아짐 331,581,398건과 어두워짐 327,681,623건, 화면 1,304회, GPU 대조 88회 일치였다. 최고 59°C, 대기 최대 8개, 보호 간격 최대 156.34ms다. 정지 후 센서 단계 5, 레일 꺼짐과 사용자 0, 두 장치 절전, CRC 0을 확인했다.
- 1,319구간 중 위치 359회, 방향 판정 24회로 왼쪽 8, 오른쪽 5, 위 4, 아래 7회였다. ON 우세 26, OFF 우세 30, 혼합 1,263회다. 정답 자료가 없으므로 정확도나 실제 동작 횟수로 보지 않는다.
- 같은 명령으로 69→70 재개했다. 화면 2.428초 관측에서 시계 4개, 수신 표시 5개, 활성 비율 최고 11%, 377MHz, CRC 0이다. 아이콘 세션 10.844379초 시점에 231쌍, 29,568행, ON 38,187,121건·OFF 37,156,662건, 화면 179회, GPU 대조 18회다. 실제 마우스 입력이나 개인 장면을 수집하지 않았다. 같은 부팅에서 서비스 PID와 시작 시각이 유지됐다.
- 담당자용 집계 검사를 시작 원인과 상태별로 분리했다. PC 모의 실패 검사 26건과 별도로 --private에서 기존 정상 종료 원문, 무선 전원 기동과 아이콘 정지·재개 자료를 대조했다. 제어기 구문 검사도 통과했다. 운용 서비스나 보드 파일은 변경하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-icon-click-off-ktbb3ijm/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-click-off-ktbb3ijm/control.out` | `782e3f26f8fff3ad712aa1da9d195f93dd826c408a65e165c524c47d3e1ce878` |
| `evidence-private/run-icon-click-off-ktbb3ijm/control.py` | `f117a73583eeb3ec0b785cbb8387084edf5c0596906b6241cc432a42636ff4dd` |
| `evidence-private/run-icon-click-off-ktbb3ijm/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-click-off-ktbb3ijm/identity.out` | `34b59209e1e894927afb4826f6e4f6d11e1345835a137ad5e105608c978b508a` |
| `evidence-private/run-icon-click-off-ktbb3ijm/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-click-off-ktbb3ijm/revision` | `089eab89cb99b54fc02113e08fddf6c9d5e4ccda8cc30ab710b20ceb45f08cb9` |
| `evidence-private/run-icon-click-off-ktbb3ijm/success.json` | `a73a177406013eb5fbc8c2aac6ddfadaddd05432e790ead1923907ce54b6a223` |
| `evidence-private/run-view-stopped-v6u0sqdn/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-v6u0sqdn/identity.out` | `204809e3f56b8867d27cb56f061f21bb12c28f4b38a031d9729057c7e582eec8` |
| `evidence-private/run-view-stopped-v6u0sqdn/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-v6u0sqdn/revision` | `089eab89cb99b54fc02113e08fddf6c9d5e4ccda8cc30ab710b20ceb45f08cb9` |
| `evidence-private/run-view-stopped-v6u0sqdn/success.json` | `d52ed7a24e780c0b1a127687ec67a2998a6cb8a3c186eaf046eb861d7aa5f651` |
| `evidence-private/run-view-stopped-v6u0sqdn/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-v6u0sqdn/view.out` | `83282ca76edff3b13b9ae21ba2de0595e17e934d89ea90cc308304284d9cdbbe` |
| `evidence-private/run-view-stopped-v6u0sqdn/view.py` | `e38278e05658afb3a5dfb5c5b0329c7072a654cd96cb2d7d0b22973596599e33` |
| `evidence-private/run-icon-click-on-pdvptflq/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-click-on-pdvptflq/control.out` | `579f7ba7e4c60cb33f29fbf1bb72b5fb93ab3f4ea1bc17c21a18ce465155ec61` |
| `evidence-private/run-icon-click-on-pdvptflq/control.py` | `ca28a23bc0a4376d994cf4ab490b5b5a3587248d888a18d7fd49a58de43a09e9` |
| `evidence-private/run-icon-click-on-pdvptflq/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-click-on-pdvptflq/identity.out` | `8cb92dc4f7fe15f4698a657dc6d137726ac416e86dd92be91f4cf8a09568e9bc` |
| `evidence-private/run-icon-click-on-pdvptflq/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-click-on-pdvptflq/revision` | `089eab89cb99b54fc02113e08fddf6c9d5e4ccda8cc30ab710b20ceb45f08cb9` |
| `evidence-private/run-icon-click-on-pdvptflq/success.json` | `82628ec4c34b6f190746d850191a7d31f9131e41a8a52426a207e4d4b26f2d13` |
| `evidence-private/run-view-live-qhcnvp3f/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-qhcnvp3f/identity.out` | `cbd3bcd5d2d52d089303ee3fcfa8e8a4a269baa32203776fefda150c94f8c5fc` |
| `evidence-private/run-view-live-qhcnvp3f/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-qhcnvp3f/revision` | `089eab89cb99b54fc02113e08fddf6c9d5e4ccda8cc30ab710b20ceb45f08cb9` |
| `evidence-private/run-view-live-qhcnvp3f/success.json` | `957f3342073b3d3496c80b7565f50bb02833852b0f37e6ae5b8c2ac41de954c4` |
| `evidence-private/run-view-live-qhcnvp3f/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-qhcnvp3f/view.out` | `5f42ce503427388f7639ab58b764f267f37ea7093a1ed7d5b4b7092247607fcf` |
| `evidence-private/run-view-live-qhcnvp3f/view.py` | `3584deb1ca66a708130f1b1379ccb8c2f20b2406a66490bbe8f43b7021f18525` |
| `evidence-private/run-icon-sample-unjr72_p/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-unjr72_p/control.out` | `93db01cc197c7bf63554064d3fb2eb06e84301c5528fe2a6015e262fcfe7b4e5` |
| `evidence-private/run-icon-sample-unjr72_p/control.py` | `3835b097d6848121edab9d3c8aa65051cb04c9f9c0d688ff5db1d8a9964b0e12` |
| `evidence-private/run-icon-sample-unjr72_p/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-unjr72_p/identity.out` | `952f5120e0e7aa4da7eef11e6a6f9c32d384f5f670a33b8f86961fc1d046abfc` |
| `evidence-private/run-icon-sample-unjr72_p/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-unjr72_p/revision` | `089eab89cb99b54fc02113e08fddf6c9d5e4ccda8cc30ab710b20ceb45f08cb9` |
| `evidence-private/run-icon-sample-unjr72_p/success.json` | `7842e7e20cb5061b0fd59336549c06a40202d90afc23127b0cd33c30eda83864` |
| `tools/dc_check.py` | `fef9c7fafe17e7468de3ad03319b8432b9e0e54cd0efd4eff8d16a17f2f1d63f` |
| `tools/rollout.py` | `dd11789b996b077d429cea905621d2ff8f5d960a36705833bf38634da741b5f9` |
| `tests/test_dc.py` | `e6e7b1e301bfb98166fc15bcbfdf87a1e9296c4d83e81ca2ce020471af9df4ef` |
| `build/dc70-archive.log` | `029bec6206ec95b4fa90d50c0220a08f68daec95ddb7b458f24f3b9bc0f5e629` |
| `build/dc70-static.log` | `dda83538ac3b5ced494db8fcdd7b1436306a43365b5f563cf0e560b8bf5dcd72` |

## 2026-12-18 13:41 KST · 휴대전화 숫자 실험용 표적

- 네 모서리와 왼쪽 위 기준점을 공통으로 둔다. 숫자 정보는 가운데 일곱 획에만 있고 페이지 번호를 인식기에 보내지 않는다. 도형 기반 PDF를 생성해 Poppler pdftoppm으로 200×320 RGB에 렌더링했다. 페이지 10개, 기준점 50개와 독립적인 7비트 숫자 표 10개가 모두 일치했다. 실제 카메라 판정은 아직 시험하지 않았다.
- [N-MNIST 원저자 자료](https://www.garrickorchard.com/datasets/n-mnist)의 화면과 센서 사이 상대 이동 원리를 참고했다. 해당 데이터, 모델이나 판정률을 사용하지 않는다. 강의의 CIS와 DVS 차이, 참고 포크의 표시율 분리 방식을 대조했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/phone_cards.py` | `b8fc47e635779532c452e5b6685788d1ddc63a1e942441603be1af34b7ffde96` |
| `docs/dvs-digits.pdf` | `92b4dc8262467d9d6adcf0996831e5589df25bc3316c360fe3efb1abc13acec9` |
| `build/phone/page-01.ppm` | `a9e8c1018eff7f3fdbf215b61ba096bb172632c8dc797900a73d4a58dc8c6efb` |
| `build/phone/page-02.ppm` | `080224f4919dbde7df6701e829c3b85ba9b338e4f1a98329086abb415a6e8976` |
| `build/phone/page-03.ppm` | `4e687f6a3d5ea7abd2b6b12e36d965e5ec1e861ef5f6265a147235c8961dbc76` |
| `build/phone/page-04.ppm` | `d11756501e4ffb127e990bbfc357b12cf432ffbd9bf6531062812a53c2982af2` |
| `build/phone/page-05.ppm` | `b9ef1f7cfb52af008f3a5c4775f3ac26d43d679766660c64ebdb88e354925f89` |
| `build/phone/page-06.ppm` | `7a39a4a0ebfe4de0c277b7b8aae0e4eeeaffcf3cb9653183687f1825a52d9530` |
| `build/phone/page-07.ppm` | `3de3fa40464fe6ab52b6e8d3c383f6a785b7a9d60ad4cb91b36b01525bfb2118` |
| `build/phone/page-08.ppm` | `11b150d70781263ae9133ecfa21ca9556058fc4cc7ec09c80934d48d27e10334` |
| `build/phone/page-09.ppm` | `40d83125da8183363e27db12eeb5a875c6affcf5a2e04d131bb5c1c1bac53f43` |
| `build/phone/page-10.ppm` | `6283b3230b95560f6180e3d2c6cef74b612e7893441503ea4a333daff204a06a` |

## 2026-12-18 13:42~13:45 KST · J1만 연결하고 반복 영상 준비

- 522.204661초 표본에 10,305쌍, 8,666회 표시와 GPU 대조 548회, 최고 65°C, 분석 대기 최대 11개였다. 아이콘 정지 뒤 센서 절전과 CRC 0, 최고 51°C를 확인했다.
- 표적을 좌우·상하로 옮기면서 배경과 모서리 모양을 동일하게 유지했다. 기본 이동 0.6초와 간격 0.2초, 느린 이동 1.4초와 간격 0.4초다. FFmpeg 7.0.2로 MP4와 반복 GIF 각 두 개를 만들었다. 네 파일을 디코딩해 총 4,680프레임의 위치와 숫자 획, 빈 구간, 파일별 40가지 조합과 GIF 반복을 확인했다. 인식기의 실물 정확도 시험과 구분한다.

| 파일 | SHA-256 |
| --- | --- |
| `evidence-private/run-icon-sample-qxb4z8lp/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-qxb4z8lp/control.out` | `54f54edf49396523f57e67a883ba8101740b8f7aaca7de4f6f5ef43220e1d808` |
| `evidence-private/run-icon-sample-qxb4z8lp/control.py` | `3835b097d6848121edab9d3c8aa65051cb04c9f9c0d688ff5db1d8a9964b0e12` |
| `evidence-private/run-icon-sample-qxb4z8lp/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-qxb4z8lp/identity.out` | `068a9e3d33ad8186e3b63a2ec6f15709c4d5783bcd4bbb847a1716d9ce335193` |
| `evidence-private/run-icon-sample-qxb4z8lp/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-qxb4z8lp/revision` | `0ac939b6192b1db5f430dd39ba52625eb86fbbafb8be2e4bed8f56215b785eea` |
| `evidence-private/run-icon-sample-qxb4z8lp/success.json` | `b554e43eba1c19cdab46bdffe5d73e6e90d26eeb2637e5fd73247710cd4b0814` |
| `evidence-private/run-icon-off-3jnxun1i/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-off-3jnxun1i/control.out` | `238599f557b190f81e37e91b41ff27d3849345c0a903910203aba3c69bf9cf2f` |
| `evidence-private/run-icon-off-3jnxun1i/control.py` | `9fa24284345933e9b8d0086587ee4c8691914c08bc57f3f1a7a8c52eb2191bce` |
| `evidence-private/run-icon-off-3jnxun1i/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-off-3jnxun1i/identity.out` | `6a0abbbb08dfe643a8ec3778cd37f172e9b1366b056f13613e3c139923f1cc40` |
| `evidence-private/run-icon-off-3jnxun1i/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-off-3jnxun1i/revision` | `0ac939b6192b1db5f430dd39ba52625eb86fbbafb8be2e4bed8f56215b785eea` |
| `evidence-private/run-icon-off-3jnxun1i/success.json` | `df87f04738921273f04bffc40bab7bf0976ac8c919fa54de793591228b54f410` |
| `evidence-private/run-view-stopped-sqycwh03/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-sqycwh03/identity.out` | `50282583e4879f3bc2e5b58e234d421190b1da72f5b27d4f94bcf267f2d9f424` |
| `evidence-private/run-view-stopped-sqycwh03/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-sqycwh03/revision` | `0ac939b6192b1db5f430dd39ba52625eb86fbbafb8be2e4bed8f56215b785eea` |
| `evidence-private/run-view-stopped-sqycwh03/success.json` | `6acd31af01b93eb151debd97555007733ba40112592a24cb70c02bc4968397ef` |
| `evidence-private/run-view-stopped-sqycwh03/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-sqycwh03/view.out` | `11e7b386f88a8322be467b793867309c295dda27855dd2c9ac09adbb283ec3a2` |
| `evidence-private/run-view-stopped-sqycwh03/view.py` | `e38278e05658afb3a5dfb5c5b0329c7072a654cd96cb2d7d0b22973596599e33` |
| `tools/digit_video.py` | `ed61dba6a442aa9949153d8c0cb555ed218aec3223b16d1873ac9b8c7a18bbf2` |
| `tests/test_digit_video.py` | `83ba17c134422bc56762991e483ae9a216c3b1430fcadebdb8bc3f8cd990b861` |
| `docs/dvs-digits-slow.mp4` | `be95bd0c7a91b5417bbcc9173985bb03be362d4c2874469d122253d54f2736e0` |
| `docs/dvs-digits.mp4` | `ae0da54fbd65b2650bb752a5cff70d30a78a96e5ba899b08d15cce308ecb3d8b` |
| `docs/dvs-digits-slow.gif` | `bb8220e978423926546c6c6c60beb743978c0e0e05d677dd6b8acc4a9108adee` |
| `docs/dvs-digits.gif` | `49679527c0efdb2f07ad7a62bc59dcb5f7a28109d53ec6520ff21f00f38ce417` |
| `build/phone/video-all.log` | `02ce70915573cf0f03b9d145fffda804825f716f86eb6bc8d1bb66df7137d323` |

## 2026-12-18 13:46 KST · J1 전용 앱 점검 준비

- 배포 전 구문 검사를 통과했다. 앱 전용 진입점은 보드 USB 한 개와 FTDI 없음, 등록된 COM12 한 개만 허용한다. 기존 부팅·종료 작업은 UART 조건을 유지한다. 기존 설치 66f96960과 정상 정지, 센서 전원·CSI·커널 이력을 읽어 확인한다. 이 시점까지 실제 관리자 점검은 하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/acm.py` | `6e347ee55c914ca3de00e28e3b8523a85fcb409dedf23c394dba15bd0b5c8325` |
| `tools/digit_update.py` | `10a5728e7fa0edfb8eb85ee1a177adf4153c8009368360d33931516580d9f25a` |
| `tools/rollout.py` | `6d494a2dc93c9f88f25929ce1bd57cc96e06239895b95ab37abfc30a3f43bcfc` |
| `build/digits/precheck.log` | `ca866d706c6f5b631100897d750155b69167b41921dc65d57bca5c2f1ee3b546` |

## 2026-12-18 13:47~13:49 KST · J1 무전송 검사와 숫자·방향 순서 섞기

- 센서 절전, CSI 보호와 순번 0~2831, 보호 표식 4개, 이전 실물 세션 정지 상태를 확인했다. 표시 8,989회와 GPU 대조 568회, 최고 65°C였다. 기존 배포 교환에 앞서 J1 관리자 응답과 Wi-Fi, 같은 바탕화면의 생존을 확인했다.
- 숫자 10개를 한 묶음으로 네 번 섞었다. 네 파일의 모든 프레임을 다시 해독해 각 묶음에 0~9가 한 번씩 있고, 각 숫자가 네 방향으로 한 번씩만 나오고, 반복 경계까지 인접한 숫자·방향에 중복이 없으며 네 파일의 순서가 같은지 검증했다. 반복할 때마다 원래 순서가 유지되는 고정 영상이다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/digit_video.py` | `9aab32ff7a8429b675b589915379e94d39512402a10b3c8713700e05e718debc` |
| `tests/test_digit_video.py` | `7511434718f53c1c90bca80cd9995c0e40b68c7654733e3ea3145102358f8268` |
| `docs/dvs-digits-slow.mp4` | `454cc81d4ee3b3a56276d1736baa25831cd1af7a6cd8bb3f43f49a52892a1320` |
| `docs/dvs-digits.mp4` | `28fd2e2ab72596b67e22fefebf88f863fa1345fc1150d525083d949536377dff` |
| `docs/dvs-digits-slow.gif` | `0a5e44a508873d36334f628fe49ee3b56bb090b1034bacdf5456e852624f944c` |
| `docs/dvs-digits.gif` | `3899640cc55b0699bb3c311bb7cbea1713823f26649a395dc36e54db7d483797` |
| `build/phone/shuffle.log` | `c6299c6ea437369ab439a1673dbe8d04d9c6197228aeb1cc8d140385beed079b` |
| `evidence-private/run-digit-ready-73gl687_/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-ready-73gl687_/identity.out` | `ed5edda37ed4ba87bb4e6c08a59a7d53e1ee35c9b56effe34250774d1e452e73` |
| `evidence-private/run-digit-ready-73gl687_/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-ready-73gl687_/revision` | `3c425a0a7b0acd1165e566f8c5dae8c41b328856b85d17f5aca3e5e4331ccef0` |
| `evidence-private/run-digit-ready-73gl687_/success.json` | `ba2c0acb74811b4eb7d5fae064c046dca278b69c87d8144bb254bb184d707f07` |
| `evidence-private/dvs-digit-ready-cn1cngw6/target.py` | `ef20d9b10a8e6075137bf2bd435d617dcf7707841f2be65e36c9ae46a9ae9db7` |
| `evidence-private/dvs-digit-ready-cn1cngw6/result.json` | `c5973935f5ad0ad92aec6236a1bd0e849dd9885b09ff6be1cae4747fb3c6d03b` |

## 2026-12-18 13:49~14:03 KST · 숫자·방향 판독, 30ms 표시와 세대 72 앱 준비

- 실물용 처리기는 30ms에 극성 지도를 만들고 60ms에 이웃 필터 격자와 계수를 계산한다. Raw의 잔상을 줄이고 Focus는 전체 화면으로 열어 Z로 확대한다. 숫자는 공통 모서리·반전 기준·7개 획을 CPU에서 읽고 최근 5회 중 3회 투표와 주축 변위로 숫자·방향을 판정한다. M으로 합성 동작 후보를 선택한다. 보드에는 폰 영상의 정답을 제공하지 않는다.
- 빠른 GIF 15fps의 모의 판독에서 6개 보류가 발생했다. 30fps 변경 후 FFmpeg로 영상 네 개의 총 6,240장을 다시 읽었다. MP4 크기·기울기·반전·잡음 4조건, GIF 기본과 MP4 느린 각 40개 조합에서 2회 이상 최빈 판독이 40/40이고 잘못된 동시 판독 구간은 0이다. 실제 광학 정확도는 미측정이다. 동영상 파일과 재현은 [분석 문서](ANALYSIS_KO.md#숫자와-이동-방향)를 따른다.
- AArch64와 호스트용 C를 빌드했다. ARM 해석, 4분할, OpenCL 메모리 모의, 상태 전이·전원 모의, 동작 회귀와 큐 시험을 통과했다. 모의 표시 횟수의 옛 기대값 184를 175묶음의 시간으로 계산한 367로 수정하고 총 183묶음의 통계와 오류 주입 74건을 대조했다. 카운터 예외 시험에서 대상 오류 유형이 달라 ValueError를 직접 대조했다. 임시 설치로 세대 71→72와 5개 오류를 검증했다. 제어기 --check로 생성 코드와 명령 길이를 검사했다. 보드 변경은 아직 없다.
- 전달본의 드라이버, DTB, 부팅·서비스 설정은 이전과 동일하다. 설치 ID afa54b8c5cd0ff42b3a9eb56536f96b42638893de30a604974fbd4c862148a0f. J1 전용 설치에 앞서 이전 상태와 등록 근거, 서비스 설정, 카메라 단독 소유를 다시 검사한다.

| 파일 | SHA-256 |
| --- | --- |
| `tests/digit_scene.c` | `bf86d6bc825fece44bcf9d4e0a28866d91a4b5c9852d984cf8b8f9cbc693aba8` |
| `tests/test_digit_update.py` | `dc8a0a968fd2e593db2ad01a4c10e13ddb04e75a9401888e2d3e66a64f52ddd2` |
| `tests/test_digits.py` | `5069ca6ea5d58d07c4791d1ab7e00dcf64c32714cab3489f900e2869ca01ea86` |
| `tools/runtime/digits.c` | `62eedca18db6b2aabf529dcc57ecb81f75f41ebc971d06180ef7f1eaee627cb9` |
| `tests/test_acquisition.py` | `075ae6cef4f789b245fdc3809f21fbe0dc06969711034b73c828b54993d39c2d` |
| `tests/test_digit_video.py` | `7bea720940963dc4330599fa15884a14cbf7b623aa2d13d6ae996a98129e93e2` |
| `tests/test_gpu.py` | `8f1a8f8617b41d7d4e30ee421be9e37ed808275f8f18e855120269479adf5109` |
| `tests/test_icon.py` | `44b0db8c462f89330fbcd2bac2d8c5fa7e844ac9f154c5644efb4f08b6259b54` |
| `tests/test_motion.py` | `64c5340271becc7c179ed51bbafdf36c6384290cc8bb2d20c18c6f5b785cb3e9` |
| `tests/test_pipeline.py` | `533e605230ac3f9fdb6350e64572c4411cd19570061e9494c219579969731339` |
| `tests/test_power_cycle.py` | `7ca10a7a96cda965eabbb4d957e92876b5552302951b1f0a34697fe9bee0df32` |
| `tests/test_stream.py` | `8a5c850a88549e70ad4b5cb653ba177de1206460e594e211174d6a2a380df08f` |
| `tools/bundle.py` | `ed38f650203044fa4cae7018c3d72374525cd979066b458c14058dc7f2e6a4aa` |
| `tools/dc_check.py` | `0b3c1724270267cb718103a092a1b162db8b65d036ccd12b6e4dcdb626ffcf76` |
| `tools/digit_update.py` | `061ed35cb15aa42482f6a23bb486b8cd38bf0fae8cf4690fc2eebe1201ce4039` |
| `tools/digit_video.py` | `f19fc469a3b4e948dd826ff322d281199728fa83ac767555560ba9a68969c4c0` |
| `tools/rollout.py` | `dc0900512ae6f932af6a334985a5d4a75495c2d5e5bf76ae17216109f1312dc3` |
| `tools/runtime/boot.py` | `cc8d3e6b202f06566a693ef73b34e53e570fcfb6cf3d9e626c10343622b67322` |
| `tools/runtime/decoder.py` | `070a2bdfd77d0e4b6592dd36aefd79778d8c12fd01b0f3f85de723a2358900dc` |
| `tools/runtime/events.c` | `23a77f644cd70c4275c8340cd585543a37aeb9f1ce0efd180b0d359061d3062c` |
| `tools/runtime/events.h` | `883993d10c91371032ae0dafd177f9b084a0e0bf2d5c3fd90ecc35c6d8d21f1d` |
| `tools/runtime/motion.py` | `f047c12a5a9ba5a0b5c2a4722567980a31f85e6d821f495600136ce14b6c0075` |
| `tools/runtime/panel.py` | `eff990a2f371fa9fcaf116503a7525ece8ad513ae1d859b90b8b8febf60987b3` |
| `tools/runtime/pipeline.py` | `f18ca4d8ec7510d0347a7406e4a7eb9031ef8c938bedb20451e126741416cac5` |
| `tools/sensor_report.py` | `1012e064c48a175440ecbc2e9eaae68b99dd1b4d7c4a34f2adc9bb4acc617dbb` |
| `tools/train_motion.py` | `22c825727ecd5c6c24150a0f179e524801de0da045e42d01ab3fef0db5314de6` |
| `docs/dvs-digits-slow.gif` | `172cbd7dfa0a88f0cc8c8b211875c770ea84707d1f337d96b872fa192f1fae7d` |
| `docs/dvs-digits.gif` | `66c1f1a328a1bbd05b60bb62b2d40dbc9b12daba314269f99e6b2fb426df08b0` |
| `docs/dvs-digits-slow.mp4` | `454cc81d4ee3b3a56276d1736baa25831cd1af7a6cd8bb3f43f49a52892a1320` |
| `docs/dvs-digits.mp4` | `28fd2e2ab72596b67e22fefebf88f863fa1345fc1150d525083d949536377dff` |
| `build/delivery-f47joshd/install.zip` | `85eda96486b98a3206fdeda1d2464ee113ad6cca8c07040bee2172fbd36bdcdf` |
| `build/delivery-f47joshd/receipts.json` | `dffdac4e30f48e10cd1ecca7a152d12546e9d3af6595136fd6a35a90decb2e5c` |
| `build/delivery-f47joshd/replay.zip` | `1708cd9de6d231435558e54ea76734c86a32836ba0918fa9f2cef46ece0ce891` |
| `build/digits/arm.so` | `1216dbda785151326d9d1c1cb9587b2f1e823238aef65dd5cc751e060f13fa82` |
| `build/digits/digits.so` | `f75aa065906c829c1a14de78cdb7c1c30526ceb0ccb46e7014d4e2f7d896620e` |
| `build/digits/host.so` | `c54ee502d0d0b26d644a1987d5ebe4b321f6c8cb89406fe4c1c0539fc4ab26bf` |
| `build/digits/mock.so` | `5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760` |
| `build/digits/sim.so` | `e32f22fd4719e40f841f08bfab35deae4b8533c1bd5e226f5ddbf36d0895fb06` |
| `build/digits/check-dc_--private.log` | `029bec6206ec95b4fa90d50c0220a08f68daec95ddb7b458f24f3b9bc0f5e629` |
| `build/digits/check-gpu_--memory.log` | `315787f648230151ef56e8a8476e2b83725a20885e00dd2314ceef583167ea29` |
| `build/digits/check-motion.log` | `5097bb23d239107499bdd3e2777af9150c364cf403b81ea0b25a01656259c8df` |
| `build/digits/check-pipeline_build_learning-2_samples.gz.log` | `c00773c60c3c3a44c16583de162d2bafc4fb10036d6c6cc1faa7e6ab338af046` |
| `build/digits/check-selector_build_delivery-f47joshd.log` | `752cfe16dab9c6ca6fd33dd3952bd0e0681e1e194d05d97dd10354492136e849` |
| `build/digits/check-stream.log` | `0225f0114c589198dc981ecb4efdcc0d6b216032f162ad94f2bf2b598b9f5ed1` |
| `build/digits/check-stream_--arm.log` | `f761027604977292e786ac430854b407304a2caeb9404305ea66b6d909d0fd69` |
| `build/digits/sim.log` | `7c319a885fb3eca264dcecb6f4505632f6571c61ae72470aa8d181547d0ebce3` |
| `build/digits/sim30.log` | `cd8d671977377a54150cea1fb817fbba528646363060855177dc38704cfb578b` |
| `build/digits/video30.log` | `0bc13110767dd087e9e63932177781971874463e0c636e691603a3f863f4a8fd` |
| `build/digits/field.log` | `203e36a0065edb0ed2269540a5cc046bb8644cb17a7e50dc46c5925a8d73945c` |
| `build/digits/icon-card.log` | `835d72ff0b5dd91c292c8131b1d6df1ea1a109d529ff1ad8b57cd5c7461659a8` |
| `build/digits/icon-final.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `build/digits/icon.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `build/digits/acquisition.log` | `3c5ec849c4671cd6708a312a086f6f3b44b4c15988eed9056d8c05a8cb711de6` |
| `build/digits/power_cycle.log` | `948e2003b2d1e64b9977be10b4e84a3c53ff444830edad866017eb46f9a6b976` |
| `build/digit72-mock.log` | `b7be3965a431ab93732330a5ae1de490f6d876af1cd062747389944e74bdce03` |
| `build/digits/install.log` | `a953856e74a970f14715ba57c64704d833373d1a526bd2ce0c35b14d8a7da9d4` |
| `build/digits/finalcontrol.log` | `4a1585e889634d155ad15fb3314b0e0049282000bcc34d4c36982d40f5c921bb` |

## 2026-12-18 14:03~14:05 KST · 화면 준비 시 자식 프로세스 종료

- 249664a의 J1 전용 설치가 이전 세대 71의 기록 및 설치본을 보존하고 새 배포의 대기 검사에서 중단됐다. 직전 커널 0~2916, 보호 표식 4개. --digit-status의 첫 진단으로 전원 레일 비활성·사용자 0, 42°C 이하, 부모 측 X11 panel IPC closed와 실패 73을 확인했다. 최초 진단의 마지막 18행에 화면 프로세스 원인이 남지 않아 해당 서비스의 앞선 예외와 보호 원문 해시를 추가로 읽게 했다. 촬영과 부팅 조작은 없다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/digit_update.py` | `57ee133421f28d699d1456b3fbaadf68865c43ca1672f536d041af85707e23f1` |
| `build/digits/diagnostic-check.log` | `d259c7df910ca5ec30a13d5a8c45aae256f71f7f58566a8ff940212707c6f2ed` |
| `build/digits/evidence-pre.log` | `cac69b2faa8155629334c8112a256e8431d7be85e6471409c8498c97b2430b45` |
| `evidence-private/run-digit-install-bh6hcxvb/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-install-bh6hcxvb/identity.out` | `a092136a4a1d2785632d67ff4ce993db883fa4c761c73e155492c12d146839e1` |
| `evidence-private/run-digit-install-bh6hcxvb/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-install-bh6hcxvb/outcome.json` | `c87292cae42e6d3b86e2fa1b7d55380588c0d9d09c5ec8ab5c8db698a588c72f` |
| `evidence-private/run-digit-install-bh6hcxvb/revision` | `7f35b2ec952844da0460427ef8b3fc8506d4877b38904b24c2ff283c0db8d001` |
| `evidence-private/run-digit-install-bh6hcxvb/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-install-bh6hcxvb/send.out` | `6f7d6ae4e1327e16c90a2a2546a551b62176cf7a181b0978ca72b2db171c499a` |
| `evidence-private/run-digit-install-bh6hcxvb/send.py` | `b6d003cb8b7ef087db00c627c3f5e42f345f83c8be28fcdf61f306a103d5c661` |
| `evidence-private/dvs-digit-install-nhcybefd/request.json` | `1019dea6a6cbb74de22f1f1b27eca5243415e090b26e61479fa83088e7b30065` |
| `evidence-private/dvs-digit-install-nhcybefd/result.json` | `b735aa0ecd34e15b8b3c6559ecdb29075e1fafa7c5e92e087117608b64a1df9d` |
| `evidence-private/dvs-digit-install-nhcybefd/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-install-nhcybefd/start-ns` | `9839789172d40aeee2497ef177180321ba8ef83b74716c2de01c605eeafb1d96` |
| `evidence-private/dvs-digit-install-nhcybefd/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-install-nhcybefd/stdout` | `305ef497cdd4857af7c198ecb55fd473d64f798c221e12f3104c5b819e50d298` |
| `evidence-private/dvs-digit-install-nhcybefd/target.py` | `c28b1690ef5737c263db93779a1d6624e3160a1b0f463af876bae260ca0cb381` |
| `evidence-private/dvs-digit-install-nhcybefd/transport.ps1` | `9e110627186aa09509fea1a7d466fe23ab1fd3766aaa42a4f106bca28f280f5f` |
| `evidence-private/dvs-digit-status-lsc6fp2d/request.json` | `fb7ca71fd98597512418d6f985c35b919d063ab839c988a914d4f72b9a323dc7` |
| `evidence-private/dvs-digit-status-lsc6fp2d/result.json` | `8f723f4c3335814fa73f3102ef6b5f2d18e7a825a17883828906e10acfb0298f` |
| `evidence-private/dvs-digit-status-lsc6fp2d/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-status-lsc6fp2d/start-ns` | `8e6421f4f86b228d32c8a6b52706ab4c0a075421e95bd3f14ecab56e9bb28252` |
| `evidence-private/dvs-digit-status-lsc6fp2d/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-status-lsc6fp2d/stdout` | `9f01328f8eb5ae763c2dc43d240aae3dfd855bac657567b488e819bb5a11091c` |
| `evidence-private/dvs-digit-status-lsc6fp2d/target.py` | `81a0e0c24cb80682ed731e6c8b0dfce308d3b25165dc23b2105e534d2a1a490d` |
| `evidence-private/dvs-digit-status-lsc6fp2d/transport.ps1` | `a52fcb22157f3b5d1ea10786be955f2391375fcd43d6862c0c6dcb36b4ba2391` |
| `evidence-private/run-digit-status-dro82gdt/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-status-dro82gdt/identity.out` | `2a07be06cd37754482bc6049bb18035dac5de402ecfcae32bbaf92e871516e17` |
| `evidence-private/run-digit-status-dro82gdt/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-status-dro82gdt/revision` | `7f35b2ec952844da0460427ef8b3fc8506d4877b38904b24c2ff283c0db8d001` |

## 2026-12-18 14:05 KST · 중단 시 레일과 커널 보호 확인

- 8df003a로 중단 기록을 확인했다. 예외가 여러 번 기록돼 뒤에서 두 번째 기록도 부모의 예외였다. 화면 생성 부분을 명시적으로 찾고 별도의 비표시 합성 창에서 현재 코드의 화면 요소와 키 등록을 재현하도록 분리했다. 무전송 상태와 서비스 실패를 전후로 확인한다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `8df2b944ca6c45df931a1c2b291bde4ccb6338007c5826f32920c6be7c637bd3` |
| `tools/digit_update.py` | `9eb68b250aca40a6c5912427a5e3204d7b48da2af4cbd13841fbf57f7d1caa2b` |
| `build/digits/desktop-check.log` | `013819df49917414185fdfb4d1865d0c8bf4801e26da8122fe24746518224b72` |
| `evidence-private/dvs-digit-status-x9forp1e/request.json` | `a3fac3f4bdfb8c37df67db04bdf78588740a2d4859adfc8abfbd7ee0f51fed26` |
| `evidence-private/dvs-digit-status-x9forp1e/result.json` | `4165016178be4583ff3dbd52b97beaa93682d65a81969249f7dfca2da523cfb4` |
| `evidence-private/dvs-digit-status-x9forp1e/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-status-x9forp1e/start-ns` | `86508e357c191fbd7bf11ab49cf4519d6b4b9d0f33160677be8958faf8d134a3` |
| `evidence-private/dvs-digit-status-x9forp1e/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-status-x9forp1e/stdout` | `098077171b95969f3cb96519c5bb4fd8efe2f7ca9c93b4e3a84cbe7eeff0c063` |
| `evidence-private/dvs-digit-status-x9forp1e/target.py` | `f38e824033c3c9259d6285ca7cf08eb90bff6b8bcb4dfa1763ac2c8d4a60260d` |
| `evidence-private/dvs-digit-status-x9forp1e/transport.ps1` | `a52fcb22157f3b5d1ea10786be955f2391375fcd43d6862c0c6dcb36b4ba2391` |
| `evidence-private/run-digit-status-a4bwb8kh/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-status-a4bwb8kh/identity.out` | `cb0b571f7f16fcb1f9b26a81dedee0268e1e0a6a5fb04111102b1c4685f3731a` |
| `evidence-private/run-digit-status-a4bwb8kh/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-status-a4bwb8kh/revision` | `c3f44d5a0b4de495d5d63ecc9694df69526e8a79479dc1c48caa714c98bc642c` |

## 2026-12-18 14:05~14:06 KST · 화면 크기 검사에서 대기 창 중단

- d3715a9의 독립 합성 창에서 30ms, 세 가지 보기, 확대·전체와 숫자/동작 후보 전환을 통과했다. 가상 제어 응답 STOPPED 73은 시험용이다. 실제 FAILED 73과 구분한다. 자식 예외는 panel.py의 첫 update 직후 766×500 캔버스와 800×600 화면을 동시에 검사한 지점이다. 장치 접근 없이 전용 창의 표시 직후 크기와 시간에 따른 치수를 확인하도록 했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `1d818be505bc034550eccaba434531b39a37d2b8b66a65a26b70917945da42cb` |
| `build/digits/geometry-check.log` | `027688b036731b80cf23c3d7ecc6aabc325ae7a9f680e28827da3ffa08ae9d6c` |
| `evidence-private/run-digit-panel-czvdg37e/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-panel-czvdg37e/identity.out` | `e219454ea99272a135ce6775cd05d7a37445df10dd27089697db2addc1e44f4b` |
| `evidence-private/run-digit-panel-czvdg37e/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-panel-czvdg37e/panel.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-panel-czvdg37e/panel.out` | `ceb7f10ae02814c146b3234c2963664a8a5868f68cdc10d4bf6ac5a517980fed` |
| `evidence-private/run-digit-panel-czvdg37e/panel.py` | `5f3dfa9f924eeb4ddbbe62093d6f9f5206f527736afa2949a74a5a9ff85be4b3` |
| `evidence-private/run-digit-panel-czvdg37e/revision` | `a12c867598a734b03a130563df1f4253311aa4306221bda5ac229c4f44736d08` |
| `evidence-private/run-digit-status-5sduomq7/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-status-5sduomq7/identity.out` | `b72934291c781b766399040a3a3e434509f00d28a36f2fd67ec43206670ee0f5` |
| `evidence-private/run-digit-status-5sduomq7/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-status-5sduomq7/revision` | `a12c867598a734b03a130563df1f4253311aa4306221bda5ac229c4f44736d08` |
| `evidence-private/dvs-digit-status-vk_5phu4/request.json` | `c2e2a3ca6d498f616e6906c41db7cf7bb5cc3594faf3a29c62a99a3b2890db49` |
| `evidence-private/dvs-digit-status-vk_5phu4/result.json` | `495a18a74157125e3724b5b1a439415ac3adee6abf53bfe0f878abac83e7166d` |
| `evidence-private/dvs-digit-status-vk_5phu4/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-status-vk_5phu4/start-ns` | `c432d7f0887eee4164be36817c84f3f888e1ec4537c94eddfefed18886b7d466` |
| `evidence-private/dvs-digit-status-vk_5phu4/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-status-vk_5phu4/stdout` | `e3a1a3e3e47cad1e70ab39b4f214d6532d56ff293e1d3d2546dd0270f68870ce` |
| `evidence-private/dvs-digit-status-vk_5phu4/target.py` | `1df453188932b6edd6d0e18d0791b487acb90bb1a3949b145cb33d96c94ee600` |
| `evidence-private/dvs-digit-status-vk_5phu4/transport.ps1` | `a52fcb22157f3b5d1ea10786be955f2391375fcd43d6862c0c6dcb36b4ba2391` |

## 2026-12-18 14:06~14:08 KST · 실제 801×600 화면에 맞춰 창 검사 수정

- eeb0181의 독립 진단에서 화면은 처음부터 끝까지 801×600, 창은 766×500이었다. 두 번째 Tk 루트에서 파괴된 이전 창의 ThemeChanged 진단이 발생해 해당 명령은 실패 처리했다. 하나의 Tk와 실제 View 생성자로 다시 검사하도록 했다. 화면 검사와 같은 부팅의 단회 복구 세대 74만 바꿨고 두 종류의 추적 상자가 동시에 겹치지 않게 했다. 기존 센서 경로와 공급 전원, Xfce·VNC 설정을 유지했다. 허용 3종과 거부 6종, 모의 수신·오류 74건·기동과 정적 명령 검사가 통과했다. 새 패키지 ID 35ffdaadcac14c78b65dd57a632af3f7c2bc4b21a9441aecb55d94c236808ac2.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `cbe7244f5a62a488230e5432a622349646dfc0f0f1f0dbe58d14fb59b6a98730` |
| `tools/runtime/boot.py` | `e3afde8700c2661620764007169df381c8b5835ce8e319e13423c958d8edc4ae` |
| `tools/runtime/panel.py` | `6e9612500a516f86f9767e6ae458fa4d57911c532ed82c5882d421ab61428c93` |
| `tests/test_icon.py` | `db2feed675a7c6549525e16dbd05f71ebd18287187fd0a7f4a24ad64265d2b12` |
| `build/delivery-re30y7hp/install.zip` | `91c21d9606aab97a2370906a9f6c9b3a54e122f619ece774a314f02be54a9979` |
| `build/delivery-re30y7hp/receipts.json` | `c18af1a8166a24225a37127a259b51db2b80148425b8e9f3aca4f477a0f0bc21` |
| `build/delivery-re30y7hp/replay.zip` | `3abe144541403c51b9072b724b1b817ab1440b1b48fe263eeb700c9695c609f5` |
| `build/digit74-mock.log` | `3d3fe4bba9f861ad0104cffc611db7b8a9a79eb949c1f13f3d34d5332d3fab87` |
| `build/digit74-power.log` | `74992d98192766cd21c41e224ec4390b002643b99b8385d2cc87a5c6ebc3554c` |
| `build/digits/geometry74.log` | `dfbed981b90bbed78e393bdee7b9b64cf4c89a8edcca79380ec77a48b15752ad` |
| `build/digits/fit74.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `evidence-private/run-digit-panel-6_dtw1s2/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-panel-6_dtw1s2/identity.out` | `7a588e454e5d4e89db878a74e1d62e253289f62eeaee619f8df52d31e7ca82c0` |
| `evidence-private/run-digit-panel-6_dtw1s2/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-panel-6_dtw1s2/panel.err` | `15c3630eac50160a0127b84c3420a9c45d6a338f92ca5219a9ed483c825f9144` |
| `evidence-private/run-digit-panel-6_dtw1s2/panel.out` | `edfc480cc4056028146fdce3f313f9c346041f78f289d85f003ba7be8d649ecf` |
| `evidence-private/run-digit-panel-6_dtw1s2/panel.py` | `7c8ca3736b38b2a244fcd92da27d66712b6e3c27e94528b08a74b2d9aa52e9dd` |
| `evidence-private/run-digit-panel-6_dtw1s2/revision` | `5f026a9809dae8b0c84698f3295ae226adcda0ab8a34cbe454941171ed3e68bc` |

## 2026-12-18 14:08~14:10 KST · 보드 창 크기 통과와 대기 복구 시험

- 배치 전 독립 창에서 하나의 Tk로 후보 panel.py를 실행하고 10회 크기와 위치를 확인했다. 위치는 모두 동일하다. 전후 센서 상태 5와 CRC 0을 확인했다. 기존 앱은 FAILED 73이다. --digit-correct는 대상 부팅, 기존 배포와 진단 SHA, 확인한 801×600 창과 수정본 바이트를 대조한다. 이전 상태·등록 표식·보호와 접근 잠금을 검사하고 두 파일만 바꾸는 교환을 임시 폴더에서 확인했다. 기록 변경 거부와 71→72의 이전 경로 5개 예외 주입, 실물 판정기의 모의 오류 46개, --check를 통과했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `7e5c2b5e5f694287b0ffd1bf13ebe268e02c6d27e3049624ba134020cd72989d` |
| `tools/digit_update.py` | `75f33ba3fa89dda1dd5801f3ef55963cf5b5fc1a3685f9ac0fdbdd37cbe2c31a` |
| `tests/test_digit_update.py` | `e9b7d128107988036cac5d0ea26795c8e10e9a08e8fd1304340b5e8b3ccf3a22` |
| `build/digits/control74.log` | `217d137e8220502be2b3fd050c89438222d8e4134c4d98139f25c2919a2acc43` |
| `build/digits/field74.log` | `203e36a0065edb0ed2269540a5cc046bb8644cb17a7e50dc46c5925a8d73945c` |
| `build/digits/deploy74.log` | `ecb739128deca8cd00e3deb39086fc905181b20468137ef9c4d668e38cb9a946` |
| `evidence-private/run-digit-panel-_5d4lyhu/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-panel-_5d4lyhu/identity.out` | `0587e8ea5c89f68ea920751de982617327fd89f9e3d74d95b633fad866aa785c` |
| `evidence-private/run-digit-panel-_5d4lyhu/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-panel-_5d4lyhu/panel.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-panel-_5d4lyhu/panel.out` | `e577e7a8c327c969844079b7e2b3646115a192727b45a03b167285400d19d3eb` |
| `evidence-private/run-digit-panel-_5d4lyhu/panel.py` | `f5e6206d6e7c55c4182c1159a8e0223fe82d7375a56010716d27f4b3360e91d0` |
| `evidence-private/run-digit-panel-_5d4lyhu/revision` | `38d90f1959e1857ba3447582f35cdb9e0271872a822eb69d5227c0ffeb5e7f7f` |
| `evidence-private/run-digit-panel-_5d4lyhu/success.json` | `f6dd970c0c765dd2b6b76226a54a8714a7c3305dc9a77edf946c0ceca83f3028` |

## 2026-12-18 14:10~14:13 KST · 숫자 앱 실물 LIVE 76과 ARM 판독 검사

- aab7f78에서 73 실패본과 보호 원본을 보존하고 화면·기동 파일만 바꾸었다. 직전 커널 순번 0~2970, 표식 4개를 대조했다. 대기 74에서 센서 전원·CIS·DMA 무변화, CPU/GPU 대조 6회, 4구역 8,388,608워드 1.059초, 최고 50°C를 확인했다. 실제 X11 계정의 합성 창으로 보기와 두 판정 패널을 대조하고 아이콘의 실행 명령으로 한 번 기동했다.
- 실측 첫 5.706초에서 66.050초 사이 수신 120→1,167쌍, 표시 173→2,032회, GPU 대조 17→133회로 늘었다. 2.453초 동안 상태 띠의 시계 4개와 수신 수치 5개가 달랐다. CRC 0, CPU 8개 부하를 읽고 Mali 활성 최대 17%, 377MHz를 확인했다. 최고 68°C, 최대 표본 간격 148.47ms. 60ms 분석 1,100구간 중 후보 위치 459, 숫자와 방향을 함께 읽은 구간 0이다. 실제 휴대폰 기준 시점은 확인되지 않았다. 장면은 수집하지 않았다.
- 기본 32초 MP4의 중간 이동 구간 격자 267개를 따로 추출해 실제 설치 ZIP과 바이트가 같은 ARM .so를 QEMU에서 돌렸다. 모두 PC 결과와 일치했고 숫자 40개 및 주축 부호가 맞았다. 포인터·길이 오류 3개와 무신호·포화 대조 2개를 통과했다. 실물 정확도와 구분한다.

| 파일 | SHA-256 |
| --- | --- |
| `tests/digits_arm.c` | `e354e2a7baf2d32c4ec14460d53daf9635bf2022dc1afc56d5ff602c8783654d` |
| `tests/test_digits_arm.py` | `6cbce5a72aca50bf619832530d998c79467d5d83289516c143f21e3a0d8be6e7` |
| `build/digits/qemu74.log` | `47dac411291643b64a4821d496ef01a38fcb900a17e7668b6c7b1a832e8a2833` |
| `build/digits/verify74.log` | `1cae59840096b7d96f81073ffb4440e08d3c2def6f24cb04ed1219174393772c` |
| `evidence-private/run-digit-correct-2hn6p77_/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-correct-2hn6p77_/identity.out` | `0f313e3986d7e96721401b854be967b07e370e7375898fbb9698c5786e1a6a5c` |
| `evidence-private/run-digit-correct-2hn6p77_/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-correct-2hn6p77_/outcome.json` | `bb90fae04c98d44163d9a33303580dc665c685e9e7a92f5665e071359a0e7be2` |
| `evidence-private/run-digit-correct-2hn6p77_/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-digit-correct-2hn6p77_/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-correct-2hn6p77_/send.out` | `26ff2a7eadf657be8ab5bfc5932df5953d4eefff5a50e7a063266cc52f978af3` |
| `evidence-private/run-digit-correct-2hn6p77_/send.py` | `d6f9e0e263d93a9c921f3c034298cde1ba61eb3f33d821ec2fe03e6231a1e9fd` |
| `evidence-private/run-digit-correct-2hn6p77_/success.json` | `e650159b6cab9dc99b77f94bb44f202bcaa9fe5658aea725d07240caca5a1293` |
| `evidence-private/dvs-digit-install-xf_5lhgg/request.json` | `3b74ca1a888ceb408e47bb298c19292b64dea8bc3f9f5777ce47244cf99cadbb` |
| `evidence-private/dvs-digit-install-xf_5lhgg/result.json` | `9ec4470dcf4259dfc7a9dea6fd233bfa6580efd7947c0ee41ed9f77e296d22bd` |
| `evidence-private/dvs-digit-install-xf_5lhgg/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-install-xf_5lhgg/start-ns` | `0b46a957700ddff9c6f0883a8d7157ce56efad5942546a0e6f365a128e88d318` |
| `evidence-private/dvs-digit-install-xf_5lhgg/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-install-xf_5lhgg/stdout` | `d374076435cfef1180e622c7b2d1e6acc65d8e963403547718e6fd886746d9ca` |
| `evidence-private/dvs-digit-install-xf_5lhgg/target.py` | `0dedab28900cd84faba5fa0ca444e1f26394d31caf0982307ba4921111d4deb7` |
| `evidence-private/dvs-digit-install-xf_5lhgg/transport.ps1` | `9e110627186aa09509fea1a7d466fe23ab1fd3766aaa42a4f106bca28f280f5f` |
| `evidence-private/run-icon-preview-xbyuet4h/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-preview-xbyuet4h/control.out` | `2513b9c77a3c454c0b06f3e77234149b7fcfc7ff8d5dff1f088c679f7414f365` |
| `evidence-private/run-icon-preview-xbyuet4h/control.py` | `0996a5fddfa3b8a3001f7e9e7b9e94f37b5bb1a607cc3367d96191ed1cebce35` |
| `evidence-private/run-icon-preview-xbyuet4h/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-preview-xbyuet4h/identity.out` | `767204202c79d5e4988da8fea213adc22f4bd012119ed2bf0c299f57a86ab8ea` |
| `evidence-private/run-icon-preview-xbyuet4h/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-preview-xbyuet4h/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-preview-xbyuet4h/success.json` | `485f069d1b860a6951c2e7404481405fa892d4548618ab7c58b3312288e1f990` |
| `evidence-private/run-icon-click-on-mqffwqdj/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-click-on-mqffwqdj/control.out` | `fdaf2cb6c71b66e96a2c73944d78940c074f581308570581a84faec2801a9fbc` |
| `evidence-private/run-icon-click-on-mqffwqdj/control.py` | `f2656e8426cb8dac3c5ce0fa823787f8b24d0a640cab4e30347c8b1e4569ebc6` |
| `evidence-private/run-icon-click-on-mqffwqdj/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-click-on-mqffwqdj/identity.out` | `ae8f69e44a50610ca3c1c08fd654cfcdbdf8b7db2fcfe8c40d37149755cd44b3` |
| `evidence-private/run-icon-click-on-mqffwqdj/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-click-on-mqffwqdj/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-click-on-mqffwqdj/success.json` | `993aa16321ba8ee17f3d7530e1b191e91f3897e356caa840b4b85982e1d65dd8` |
| `evidence-private/run-view-live-8e5bmx7n/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-8e5bmx7n/identity.out` | `1dec7f5887f090cb5cd650b4dbc9a5b8b4e4cbe43d91f6c87ba8ff4ce31e7cbc` |
| `evidence-private/run-view-live-8e5bmx7n/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-8e5bmx7n/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-view-live-8e5bmx7n/success.json` | `05dffc194f760f7a8ca631c144ae1f99fcb46eab23daef11f594bcdbcca1d8f3` |
| `evidence-private/run-view-live-8e5bmx7n/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-8e5bmx7n/view.out` | `025a6c82e9a49105e71add387e84454b02105245c1f4f312590ea129b0182648` |
| `evidence-private/run-view-live-8e5bmx7n/view.py` | `50abfecfce6413d8fdc37a42592bbd85eaf032d6c7d81fa28492828f88953147` |
| `evidence-private/run-icon-sample-ei3bzpbo/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-ei3bzpbo/control.out` | `0ebf60d04945f754ec3a1d84de758daea8c301d8665b744819c1704c166b839d` |
| `evidence-private/run-icon-sample-ei3bzpbo/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-ei3bzpbo/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-ei3bzpbo/identity.out` | `723a3fd72396d839fd850a708787a2d66084d19361c312142f507588ee289f5d` |
| `evidence-private/run-icon-sample-ei3bzpbo/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-ei3bzpbo/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-ei3bzpbo/success.json` | `ec85b28ea44c78e5afe387d19ccb4395367cfc72dfa984fc41cb4961bfcd2225` |
| `evidence-private/run-icon-sample-km5pjxjn/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-km5pjxjn/control.out` | `f72e16cecd6ee86715fbc1af06d6c7f230727530aee361061d7cf29b179e7beb` |
| `evidence-private/run-icon-sample-km5pjxjn/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-km5pjxjn/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-km5pjxjn/identity.out` | `f732dcf8923323e1bfb8a5d98449de1a3ba5609df3b8ab718cb593ad54c351b2` |
| `evidence-private/run-icon-sample-km5pjxjn/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-km5pjxjn/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-km5pjxjn/success.json` | `1935a55256c6d72f95c98abf6e579b97873ce267c5e420410f8aef81b1bfcfb9` |
| `evidence-private/run-icon-sample-eayrr_cz/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-eayrr_cz/control.out` | `c96b382284d8b7ddf1a7833990ae95e527307ada20b57905776aca27c4478594` |
| `evidence-private/run-icon-sample-eayrr_cz/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-eayrr_cz/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-eayrr_cz/identity.out` | `8e7a4f27d2209b996ec72259088ffaa208dbb037ed14e9dbfd89351bc4e481e0` |
| `evidence-private/run-icon-sample-eayrr_cz/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-eayrr_cz/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-eayrr_cz/success.json` | `9e050da95b77e4bb932172fbd6e5cefa9aada89f6b072a4de77a03c4d72cb23f` |
| `evidence-private/run-icon-sample-khls5qvk/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-khls5qvk/control.out` | `cc6ee18ff7b65b9f4f655291021b384406e0556bb4cd6273efac8ad481464765` |
| `evidence-private/run-icon-sample-khls5qvk/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-khls5qvk/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-khls5qvk/identity.out` | `090fd16b4b98329b4263ce788aab174664cd1507d4d16e07237df80bd4313830` |
| `evidence-private/run-icon-sample-khls5qvk/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-khls5qvk/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-khls5qvk/success.json` | `9c6cace7e8f840ae635826edb32b596ccc0caeab943b6d551a0518bfc2b3d1d1` |
| `evidence-private/run-icon-sample-09b5tnzi/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-09b5tnzi/control.out` | `6d3500544f69032851c0b466703bed9daf12a203ebd276246ffe9879ed37ddf4` |
| `evidence-private/run-icon-sample-09b5tnzi/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-09b5tnzi/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-09b5tnzi/identity.out` | `c649258f0aa831f4c386e72a11ca1beed8c3be25168672e523395bfeda4de0a6` |
| `evidence-private/run-icon-sample-09b5tnzi/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-09b5tnzi/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-09b5tnzi/success.json` | `54a5a53076b3fbb2782dd8b22ad8d337a256ea5843a82b7ba0e94d71b561f967` |
| `evidence-private/run-icon-sample-_pjz2k6h/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-_pjz2k6h/control.out` | `d6e407a1039661499b0c01249890af730bae6abc7b4c837d5b43ccf8554b4031` |
| `evidence-private/run-icon-sample-_pjz2k6h/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-_pjz2k6h/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-_pjz2k6h/identity.out` | `c370a3b4094b61f8d00584fac76cbf250e78925e77ea576205c9d94eb8ed22a2` |
| `evidence-private/run-icon-sample-_pjz2k6h/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-_pjz2k6h/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-_pjz2k6h/success.json` | `d9b21e37d16364408977bd98617b221a71b22bac926a32bc9830a9612db6a166` |
| `evidence-private/run-icon-sample-orpzgyt1/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-orpzgyt1/control.out` | `28a881942b30fc412b6901d33de5ebdb00963928d87bfba722bc99709f5ad118` |
| `evidence-private/run-icon-sample-orpzgyt1/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-orpzgyt1/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-orpzgyt1/identity.out` | `d72d5eae86870214b6fcd6269b237a8f800c7c2197cc1a72808f2cd231d2ac97` |
| `evidence-private/run-icon-sample-orpzgyt1/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-orpzgyt1/revision` | `87e750b53be3a406e47fbd7982ddf8309c7e5e12571f2e088cca782193c55f98` |
| `evidence-private/run-icon-sample-orpzgyt1/success.json` | `1d0bbf8df9e9b3d847472e84871e3e01905e5cc174f0510d16ffb30548d338fb` |

## 2026-12-18 14:14~14:16 KST · 실물 숫자와 방향 관측 뒤 LITTLE1 보호 중단

- 3bc3d36에서 191.24~226.33초 시점의 숫자·방향 이력을 확인했다. 4,593쌍 시점에 557개 60ms 구간이 동시 판독되었다. 같은 카드가 여러 번 포함되며 정확도는 별도 대조한다. 후속 SSH 식별에서 온도 경계로 중단했다. 부팅 5846fb95의 실패 기록 최초 사유는 LITTLE1 온도, 마지막 사유는 센서 종료 후 미회수 버퍼 경고 순번 3046이었다. 4,841쌍을 회수하고 4,840쌍을 처리한 지점이다. 자발적 정지가 아니다. J1 전용 진단을 추가했고 76°C·전류·CRC·온도 보호를 유지한다. 사용자 장면이나 시연 영상은 저장하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/digit_update.py` | `f0f94ce08436cf083fcf0f90064b810b2dfd7f6871b8e59ecee07c289154cd39` |
| `tools/rollout.py` | `a0bf601933aaa3b64d73592c1a185b62b57f15fad407c3fe2e8255978947a94a` |
| `build/digits/controlheat.log` | `4d51bc3b61605d7f09ce4f5fb451281fc954d1b02939640bcef122d7cd483f6e` |
| `build/digits/evidence76.log` | `d3487e609acb7472eff93d02e0925dd3a45046e92af35d76c95512c0e2773218` |
| `evidence-private/run-icon-sample-tlf0szlj/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-tlf0szlj/control.out` | `88df8b043646489267317ec8250a0f3e33e8abf6d2f11b62ee5bbb6699491a96` |
| `evidence-private/run-icon-sample-tlf0szlj/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-tlf0szlj/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-tlf0szlj/identity.out` | `9ac2643d49a3fc7bddaaf30743201f4beea97f86b036944f8bbf9110bdf689e8` |
| `evidence-private/run-icon-sample-tlf0szlj/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-tlf0szlj/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/run-icon-sample-tlf0szlj/success.json` | `38f5af2ccbaf5502a14d83cbfc19d25077a42506c5c7dad4e9790c6394988dd5` |
| `evidence-private/run-icon-sample-4j28zp8x/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-4j28zp8x/control.out` | `28095502b87810c4b1a5d3d7ec052221d41562d58e4ec167b1f59dc924cc7df8` |
| `evidence-private/run-icon-sample-4j28zp8x/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-4j28zp8x/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-4j28zp8x/identity.out` | `6f4096c3f062462753fafd9358077e03224c46012937f4fd471f4a8533c7424c` |
| `evidence-private/run-icon-sample-4j28zp8x/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-4j28zp8x/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/run-icon-sample-4j28zp8x/success.json` | `1f0fb791ed480dc2782771639cad8780523a442156dd9bb9b0826fbf6ea119c9` |
| `evidence-private/run-icon-sample-4jdypef1/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-4jdypef1/control.out` | `6cdb4d4acb9d6fa802e094ffc5de2491bfe01760050051d2e1ee0a58719470a6` |
| `evidence-private/run-icon-sample-4jdypef1/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-4jdypef1/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-4jdypef1/identity.out` | `f276bfe868afd41817fd12ae4516d571663f00a776b02a3ed77fc61dcf27a923` |
| `evidence-private/run-icon-sample-4jdypef1/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-4jdypef1/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/run-icon-sample-4jdypef1/success.json` | `0be51898da27016fb922b1a78262d6d17d0f1b0d3ec281c17d6c38113f902fea` |
| `evidence-private/run-icon-sample-6zu1uxud/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-6zu1uxud/control.out` | `4ac9be3dacbacb66026744d3852bde32ca9e82c47cecd2e43cf90ef1d6ddafa6` |
| `evidence-private/run-icon-sample-6zu1uxud/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-6zu1uxud/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-6zu1uxud/identity.out` | `f867b7ff8ef7be03718a0b7c12ba829adc8856a7e2e26408cdd7225581cb2d8f` |
| `evidence-private/run-icon-sample-6zu1uxud/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-6zu1uxud/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/run-icon-sample-6zu1uxud/success.json` | `6eda396315810d63500b4e176c55a4f6ed9aef9702acc158d05d16ed9b5ff9bb` |
| `evidence-private/run-icon-sample-pt3ttldx/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-pt3ttldx/control.out` | `2969a9f96186e59dd295880c1cc147501604545b1f1020b86d15a9522f694419` |
| `evidence-private/run-icon-sample-pt3ttldx/control.py` | `d9c450c27562fb99dceb33f6d52fe35e69483a48e43c3cf095b2732ef343d0c6` |
| `evidence-private/run-icon-sample-pt3ttldx/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-pt3ttldx/identity.out` | `5c35f12c6ecb29bedc59789cc6c84dd7f4253d178d5ebf08615a8d9f2c5ae134` |
| `evidence-private/run-icon-sample-pt3ttldx/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-pt3ttldx/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/run-icon-sample-pt3ttldx/success.json` | `123da9bc4a5167251efaabb0f6c7138c0cd0277021631d0c85ae3ba9614e371a` |
| `evidence-private/run-icon-sample-bwu6hj6i/identity.err` | `dab851b3f269e2e3cd91a17e91f92892fe30651843f6d1dca46476c9e3be53d1` |
| `evidence-private/run-icon-sample-bwu6hj6i/identity.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-bwu6hj6i/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-bwu6hj6i/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/run-digit-status-gzb7kk0h/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-status-gzb7kk0h/identity.out` | `3103de0da35a7e814f9225685257f72b36a464ed7e37c3e6c67ee2204bdb2f4c` |
| `evidence-private/run-digit-status-gzb7kk0h/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-status-gzb7kk0h/revision` | `d99c68072097c6f5a6b2630b7525cd5e30e42dcdf49c4295081d1d725d32c686` |
| `evidence-private/dvs-digit-status-k1jqok5b/request.json` | `f2e9b5fe716f239efc4fde2b35809cd4f487b9dbe39c395b3c79258d845d15d3` |
| `evidence-private/dvs-digit-status-k1jqok5b/result.json` | `0dc6c682c9ec6feec1c6db1e36f2228b1e356f69fab40303f5466a73bd76cd7c` |
| `evidence-private/dvs-digit-status-k1jqok5b/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-status-k1jqok5b/start-ns` | `b30338d1894a66698039d61da118a4037a6779d9bfab8be47d70e0111687582a` |
| `evidence-private/dvs-digit-status-k1jqok5b/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-status-k1jqok5b/stdout` | `1719cfbe7eb6fe98537549f397485c952762bc61623ff85c3acb677d3087fd2d` |
| `evidence-private/dvs-digit-status-k1jqok5b/target.py` | `26cbbe018fc2c0679eaaa15b8809995258f762ab3c2e47e51cccb50384721ee4` |
| `evidence-private/dvs-digit-status-k1jqok5b/transport.ps1` | `a52fcb22157f3b5d1ea10786be955f2391375fcd43d6862c0c6dcb36b4ba2391` |

## 2026-12-18 14:16~14:18 KST · 종료 원문 대조와 발열 부하 조절 시험

- d36719e의 진단에서 231.375777초 마지막 기록 4,729쌍, 7,135회 표시, GPU 대조 452회, 판독 구간 585개를 확인했다. 커널 0~3104, 보호 표식 4개. 3044에서 CIS 5, 3045에서 front_stop 성공, 3046에서 R5 P2 잔류, 3047~3048에서 F4843·4844의 NDONE, 3073에서 C7 잔류, 3079에서 레일 끄기, 3083에서 닫기 성공이었다. 현재 센서 절전과 레일 비활성이고 모든 읽기가 48°C 이하였다. 이번 회수는 정상 완료가 아니다. 과거 오류 표식과 3043~3090의 고정 바이트를 모두 대조하며 감시 코드와 드라이버에 예외를 추가하지 않았다. 세대 77 실패본을 보존하고 78에서만 대기 검사를 준비했다. 모의 입력에 72°C를 넣고 183쌍 모두 회수, 정지, 재개 제한과 정상 재개 가능 조건을 검사했다. 앱은 표시만 조절한다. ID ed7b97c9fcd4591abf34755e75209fdc68403207ccc781518f583a7f4538b733.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `fd9b482679c5ef0e6a1245ad46d9e2ff7fd7df8bd5fb350af9b10187ebc394fb` |
| `tools/digit_update.py` | `03ace6f0e47597478f3b6cfcb85698fde0499cbec1586ec0e48bd86b9e5ffef9` |
| `tools/runtime/boot.py` | `d6901704a9a6efe852ae42cde1bdf58fd8e15fed289f60b0260d53b8bef37eab` |
| `tools/runtime/panel.py` | `86cbfb633d3d23e48915dccc7aaed993ea6d37a0435afbcd97b041eb47c576b6` |
| `tools/runtime/pipeline.py` | `9b3cb2f05767311d0c7a5a8752305070c1a265f32e8cd1c2ce87a1811f75c06d` |
| `tests/test_icon.py` | `6aed7ab9d6e0e2a09314e6479ebc564f42bf7a9ed8be9e60245cef5eb580fa28` |
| `tests/test_acquisition.py` | `8444af24714cb09fc05a7f8ccf8721e25c27d7c7835f8e3c723549c1d020f65a` |
| `tests/test_pipeline.py` | `c2c4e3bb5b43fec71ace91fccba4f7709b5dd5d8fd4b6c946d1feb7306ef0d8a` |
| `build/delivery-0_ij8nsl/install.zip` | `e549086d89348b145b49185c6c067793f0a9410243ea753b9548e15843dc3721` |
| `build/delivery-0_ij8nsl/receipts.json` | `d89c0a465e8c756b0ffcf26926276745f64ec26b73417a51c901156fdf52b4ac` |
| `build/delivery-0_ij8nsl/replay.zip` | `f3cd3b95f9c9f5e5c48e1fbe964c494887ac2627595133b79df41f8396e6bdc8` |
| `build/digit78-mock.log` | `1d4fa47c75c6a9b31c25718b56808963febb04e6a967c18f55bcddac9123c693` |
| `build/digit78-power.log` | `1c33f355103c440266f2638d53de9ad7d697af90c369e0a1b91fdabf15f06e70` |
| `build/digits/cool-acquisition.log` | `3c0efa4d60bccb603b607b635968666bb98d697e95443c6ec25b9849fe26d067` |
| `build/digits/cool-icon.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `build/digits/cool-pipeline.log` | `c00773c60c3c3a44c16583de162d2bafc4fb10036d6c6cc1faa7e6ab338af046` |
| `build/digits/thermal78.log` | `edbbbd1fe12fab5126737a64496822b2a366e987f452dddd1da4c017c43817b2` |
| `evidence-private/run-digit-heat-n7hd55te/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-heat-n7hd55te/identity.out` | `1b72b631f245806788ad2885405b1d4a60c359efd27a8cca0442aab28859e020` |
| `evidence-private/run-digit-heat-n7hd55te/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-heat-n7hd55te/revision` | `4031cb7176eb12edaeca518d79268dac5d9796e42ce3ae4ba9732c0134e155c8` |
| `evidence-private/dvs-digit-status-3hjtg4vs/request.json` | `87eab6da56b16cadcb86cdeea22c6bdf1ea45996496d986ba0e4ac6b4d286197` |
| `evidence-private/dvs-digit-status-3hjtg4vs/result.json` | `e9e423a2fb2d7cfdb2f2f5f7113fcdcf049b421bcb2656cfa77aa34b40d1f02f` |
| `evidence-private/dvs-digit-status-3hjtg4vs/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-status-3hjtg4vs/start-ns` | `4865890a3270e43c7d50bfdc0c69020b997cbe1056eaaef95b996cd988ae1bf2` |
| `evidence-private/dvs-digit-status-3hjtg4vs/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-status-3hjtg4vs/stdout` | `a1bddc79b04ed28b76aebe57fa682e20e65b7e86af35a3bf67b6071a35a13e90` |
| `evidence-private/dvs-digit-status-3hjtg4vs/target.py` | `38c5415e2e448d0ef6bffdd28d6fb861582ae84aec4024ccc5c652e3b4cf223b` |
| `evidence-private/dvs-digit-status-3hjtg4vs/transport.ps1` | `f7327eb5a370ab9c302ad8fb246bab3f42eededf8016767b2baa3c188e15e4c4` |

## 2026-12-18 14:19~14:28 KST · 온도 대응판 대기 복구와 새 기동의 무선 접속 지연

- c531bc8에서 이전 실패를 보존했다. 8,388,608워드 재생 1.058초, 큐 최대 1, CPU·Mali 6회 일치, 대기 최고 51°C, 별도 정지 검사 45°C와 CRC 0을 확인했다. 아이콘은 14:20:47까지 STOPPED 78을 반환했다. 실물 발열 정지와 재개는 이때 시험하지 않았다.
- PC 연결 기록에서 14:21:54에 이전 뷰어가 끊겼다. 14:23 아이콘 조회는 뷰어 부재로 보드에 접속하기 전 중단했다. 사용자 기동과 LED 보고 뒤 SSH 진단에서 8초 시간 초과였다. PC의 자동 연결기와 VPN이 실행 중이고 상대 표시가 온라인이었으나 마지막 통신 시각은 14:20:25, 등록한 한 대의 VPN 응답도 없었다. 종료나 부팅 실패로 단정하지 않았다. J1 추가 후 소스·명령 길이·전송기 생성 검사를 통과했다. 부팅 지문 전용 첫 요청은 커널과 현재 설치 해시, 저장장치 상태를 검사한다. 후속 읽기는 해당 지문과 보호 상태를 다시 검사한다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/acm.py` | `58c352773cb95acb7ae03be438e11523d5e8bfb9b0bac07aa92414ce8809e3a3` |
| `tools/rollout.py` | `8c3dd99363d7f022b314ad9d59144c5b3e8012ffa5be88d62a3c59ad9d98b1ea` |
| `build/digits/dclink78.log` | `14166cb969fce6d2388c4a0023fb84695b6a75daadcc15d98fce9d3e83c7bbce` |
| `evidence-private/run-digit-cool-ij1408bf/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-cool-ij1408bf/identity.out` | `eeb6494f168a95639ebb0573964b95b3a4d439805a07dbb4a3a670c7bd0bb207` |
| `evidence-private/run-digit-cool-ij1408bf/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-digit-cool-ij1408bf/outcome.json` | `b7e783902ac479da85b4823b52c268545ff091a3a5821aceba45411a1ad6475c` |
| `evidence-private/run-digit-cool-ij1408bf/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |
| `evidence-private/run-digit-cool-ij1408bf/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-digit-cool-ij1408bf/send.out` | `726fac9a8772f4f8c5be5f080843ad53e1d0fc8ca0a6cde5102f368bd21a56f8` |
| `evidence-private/run-digit-cool-ij1408bf/send.py` | `9128a995952f3d77d3499bdd10c476d6a678be0514f39a966151bf16a735295b` |
| `evidence-private/run-digit-cool-ij1408bf/success.json` | `cf4a2fb8b452826110122fcc55a8394c14e03a02abbdfbd07e5b8f745385643a` |
| `evidence-private/dvs-digit-install-hi3d37sx/request.json` | `45b13bc36c746861190bbdb7d5a536eb6e1d573dc495fba48ad47a8845317215` |
| `evidence-private/dvs-digit-install-hi3d37sx/result.json` | `c96ad53c7e8536fce1e171b8404ba75c45ea30d6cd709bc0ef5e45dc7f9f775d` |
| `evidence-private/dvs-digit-install-hi3d37sx/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-install-hi3d37sx/start-ns` | `ae638b5fe50dec3635f04b1fcb90ccd089b438ce8a17e938683d3fa255b634bf` |
| `evidence-private/dvs-digit-install-hi3d37sx/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-install-hi3d37sx/stdout` | `00430ff0b8f661709ae1d209951e0e18a53467e441caf76c37d9382716859b0f` |
| `evidence-private/dvs-digit-install-hi3d37sx/target.py` | `28a88aa1a1417a1046b53c6771f9afdb86ae6cb8ca8037c5726213aa6d246744` |
| `evidence-private/dvs-digit-install-hi3d37sx/transport.ps1` | `9e110627186aa09509fea1a7d466fe23ab1fd3766aaa42a4f106bca28f280f5f` |
| `evidence-private/run-icon-status-dnj2zw5j/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-dnj2zw5j/control.out` | `d3a30ea90decdf6992afe6004b26812e6963e5661518a9cd0d1148a99ae6ec4b` |
| `evidence-private/run-icon-status-dnj2zw5j/control.py` | `e6d4e21db0e01bde12b58717d7a06f67ad2f6eff478a1b0001bb0c0ac91b87bc` |
| `evidence-private/run-icon-status-dnj2zw5j/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-dnj2zw5j/identity.out` | `33d86c2b622256a5d064e90b36c2296d8a0ce7437e9ba3922897a890357689cf` |
| `evidence-private/run-icon-status-dnj2zw5j/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-status-dnj2zw5j/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |
| `evidence-private/run-icon-status-dnj2zw5j/success.json` | `49ec1826f12ff1e79356c77491889c7de3789e0e8e5e6ddef951427d8f29cc83` |
| `evidence-private/run-view-stopped-k0mj885b/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-k0mj885b/identity.out` | `58c229fb5e4e7fa064b68916d0eee6b73e63fe6237bf1846615a8bcbea83312a` |
| `evidence-private/run-view-stopped-k0mj885b/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-k0mj885b/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |
| `evidence-private/run-view-stopped-k0mj885b/success.json` | `f74c122a7ceb2d126c7d702b9c282b9604ff9bd178ef830aeb9caa6aee2b7cc0` |
| `evidence-private/run-view-stopped-k0mj885b/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-k0mj885b/view.out` | `213a2773d4b4b0a40d7199ad3b34a519890339f569a52e563a669efe126e33ca` |
| `evidence-private/run-view-stopped-k0mj885b/view.py` | `f717faf6b64227603fc759025c67423c3343a85a14443b04b0d733dde1027d57` |
| `evidence-private/run-icon-status-aamxejdi/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-aamxejdi/control.out` | `d3a30ea90decdf6992afe6004b26812e6963e5661518a9cd0d1148a99ae6ec4b` |
| `evidence-private/run-icon-status-aamxejdi/control.py` | `e6d4e21db0e01bde12b58717d7a06f67ad2f6eff478a1b0001bb0c0ac91b87bc` |
| `evidence-private/run-icon-status-aamxejdi/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-aamxejdi/identity.out` | `bd78471e7902f61130d51b1b2868b8379daae98b32956cb247d13ac17ea2aa79` |
| `evidence-private/run-icon-status-aamxejdi/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-status-aamxejdi/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |
| `evidence-private/run-icon-status-aamxejdi/success.json` | `b6943602587cb09806d71713e99f95ccf3d610dcda6d6af5fd6819a5ad40510f` |
| `evidence-private/run-icon-status-oxm_0_ev/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |
| `evidence-private/run-diagnose-bf9v7wqb/identity.err` | `44883fa47da4ab3d887ff33a1e4d8f4c3233544b6814f2f53d4c77f7a5e977d6` |
| `evidence-private/run-diagnose-bf9v7wqb/identity.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-bf9v7wqb/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-bf9v7wqb/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |
| `evidence-private/run-diagnose-j28w0o7d/identity.err` | `44883fa47da4ab3d887ff33a1e4d8f4c3233544b6814f2f53d4c77f7a5e977d6` |
| `evidence-private/run-diagnose-j28w0o7d/identity.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-j28w0o7d/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-j28w0o7d/revision` | `b602a7f45a1694034ec2472716eb0f579d05fa7be27edf63f765e701c6c0d8bd` |

## 2026-12-18 14:28~14:30 KST · 전원 기동 LIVE 84와 원격 미접속 분리

- 0513d07, 가동 369초에 측정했다. J1은 기동 후 추가했다. 새 부팅과 사용자의 전원 조작 시각 차이, 79~82 경과를 이 결과로 추정하지 않는다. 자동 원격 연결까지 성공한 것으로 기록할 수 없다. 현재 설치된 Xfce 서비스는 로컬 15990을 쓴다. 기존 진단의 5900·5901은 해당 포트를 확인하지 못해 검사 대상을 바로잡았다. 같은 부팅에서 동작하는 진단에 등록된 PC 한 대와 VPN 확인, 보호 상태, 실제 카운터와 서비스 정보만 추가했다. 호스트에서 대상 구문을 검증했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/acm.py` | `5109151f88491a4a65773340018281a47cc2c862b926d2966c7b18194782f930` |
| `tools/rollout.py` | `dbf76c55409525511c8b79c81ad9b3090e119d7a5c85706cc977a8b718409c87` |
| `build/digits/vpn84.log` | `a04fe6c5427c05da0c2397cb609a76abace2305bd2220dfb79745c2bc9e73474` |
| `evidence-private/run-j1-link-8n7md0je/revision` | `c6b56c1927da8ca17f890016496bd6f831c808683e197188418b2039c50e3a78` |
| `evidence-private/dvs-link-id-yi5bvidc/request.json` | `27cc631c91c92beee87566bcc7fc458000c00f002a428aecfd51422960ec9ea8` |
| `evidence-private/dvs-link-id-yi5bvidc/result.json` | `a167c9df2ca5d840297a267af7e5c7375149f69c7b62f84fd4c6b4e27e6fbfad` |
| `evidence-private/dvs-link-id-yi5bvidc/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-link-id-yi5bvidc/start-ns` | `8e760c11222c35ad13372991dab5c5fa1b2b956692b460174ff30ac55a733770` |
| `evidence-private/dvs-link-id-yi5bvidc/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-link-id-yi5bvidc/stdout` | `e6918d74dde3e04959e726a6c0bf7bd7cb2baa5dea159dacb70a1ac0b6ded0e4` |
| `evidence-private/dvs-link-id-yi5bvidc/target.py` | `5030d1b0f4e02b8779594cb07037abdc0ceb37f7ea6ba06a547bd4f7a4d3e68f` |
| `evidence-private/dvs-link-id-yi5bvidc/transport.ps1` | `f860fb738ff3f79d3391a0a07e81abc680955f262fc7821ceb7b86a34e8c0ebe` |
| `evidence-private/dvs-link-status-baipmoq8/request.json` | `3ce10cf7c70b2562f5535d507405b93c97e2997dbb045efe37ed4bdf6bcc959d` |
| `evidence-private/dvs-link-status-baipmoq8/result.json` | `cc21c30e50ead5fd1a0fd9aef4921d14c3674801d3c48cbb2724bf0e57544a1f` |
| `evidence-private/dvs-link-status-baipmoq8/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-link-status-baipmoq8/start-ns` | `d48d1868595bb428fba88fb4e64c0b748565362ddecb456c9d9cdbe1623a0bb7` |
| `evidence-private/dvs-link-status-baipmoq8/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-link-status-baipmoq8/stdout` | `b6e14c099a4599f1fe7a2536e44f807012ce23f0c9cc8ce4beb2fc9acd96cf44` |
| `evidence-private/dvs-link-status-baipmoq8/target.py` | `ccfb23e20b0236700dbeb8cb2a652188ad0f1b242cb2bb017cdaa0a996a0eb86` |
| `evidence-private/dvs-link-status-baipmoq8/transport.ps1` | `ea960d1156a7d634fabd9eee7539e5125d2664dbff9f6c226650474dfe5ccec4` |

## 2026-12-18 14:30~14:37 KST · GUI 복구와 J1 분리 후 실물 촬영, 세대 94 중단

- fc3e488에서 서비스가 동작 중이어도 PC에서 VPN 응답이 없었다. J1으로 반대 방향인 등록된 PC 한 대에 VPN 요청을 보내 응답을 확인한 뒤 14:30:49에 PC 통신, 14:31:04에 기존 자동 연결기에서 뷰어를 확인했다. 원인 전체가 이 동작으로 확정되지는 않았다. 가동 478초에 실제 8429쌍, 522초에 9367쌍과 958회 GPU 대조, 상태 띠 2.395초에 5개 값, CRC 0. 세대 85 정상 정지 시 490.386618초에 9671쌍, 최고 69°C였다. 이후 J1과 J5 없이 수동으로 촬영한 87·90에서 집계를 읽었다. 87 화면 판정 중 첫 상태가 바뀌어 수신증을 발행하지 않았다. 다음 진단은 정상 정지 CIS 5였다.
- 93에서 앱 종료 뒤 서비스 실패를 확인했다. 가동 734초에 온도 48°C 이하, CRC 0, 전원 사용자 0, 기타 서비스 활성, 저장장치 오류 0. SSH의 화면 IPC 종료와 관리자 기록의 첫 중단을 분리했다. 현재 드라이버에 대응하는 CONFIG_EXYNOS_DEVICE_MIPI_CSIS_VER4와 is-device-csi_v4.c 1319행을 확인했다. 참고 원본 SHA-256은 109345a13e4920f5f16cdc76417a3e3e0c58e6267dfcf744f7665e75ea700a85이다. 2892번부터 원문을 확인하는 제어기를 정적으로 검증했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/irq_review.py` | `d77bf97b580e31d7d59b1b5677f70bb896317df3f148c8dbb7fa2a6245b5ea01` |
| `tools/rollout.py` | `7e590484ac0c0aca26a01d70844bd5d0b949c4728ae2308153cb7268010383c1` |
| `build/digits/irq94.log` | `aa82033cd3756ba44d9c261dc06ddc06fcea28a2d1cb58443ef86606add8222e` |
| `evidence-private/run-j1-vpn-92bsapcn/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/dvs-vpn-status-otq8w96b/request.json` | `8fa9133358e3f9130d3ca1a0c4b7348e29b83c5e7e1ce81a5879ffe041e8b37b` |
| `evidence-private/dvs-vpn-status-otq8w96b/result.json` | `9839628e02664b8ae6ed65aeec80114bc6d2fdb7b643cb1300da65915e2130f5` |
| `evidence-private/dvs-vpn-status-otq8w96b/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-vpn-status-otq8w96b/start-ns` | `36b2496c4afd988a20b616d519263a57a5aad5ca8497ec57f4c8dd4cdc7c798d` |
| `evidence-private/dvs-vpn-status-otq8w96b/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-vpn-status-otq8w96b/stdout` | `e4365fa8e5785d36e63906bebcc13a858f78301ea1553677953b63b2fd649cc1` |
| `evidence-private/dvs-vpn-status-otq8w96b/target.py` | `c641874ab2aa4a270cdca53768b70a4fea06e2322dab2b873edb3243cec50a8e` |
| `evidence-private/dvs-vpn-status-otq8w96b/transport.ps1` | `b8eaf4d96c5bd37b3421b5dd04b7300c11687578816676bc4dc901cb5c1f041c` |
| `evidence-private/run-diagnose-yfmjn248/diagnostic.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-yfmjn248/diagnostic.out` | `e8a899763957b220666ad8c7cb5abe44060524ff5c9f3bca11e8267f99b1acb6` |
| `evidence-private/run-diagnose-yfmjn248/diagnostic.py` | `fc90568b65984e6c508d467e7992028b57bcab815a5d9373a17e2b05dd744aad` |
| `evidence-private/run-diagnose-yfmjn248/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-yfmjn248/identity.out` | `affe686a62bade184e04c437b4b2cb21e0b2c7e1dea485be59a647f885d94f34` |
| `evidence-private/run-diagnose-yfmjn248/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-yfmjn248/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-view-live-ayz28l97/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-ayz28l97/identity.out` | `c68dfcea886d6cc4dc93cfd5cd18cbfb6dfee98e750dd645bc7f8df43b35b129` |
| `evidence-private/run-view-live-ayz28l97/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-ayz28l97/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-view-live-ayz28l97/success.json` | `5e76d1cfdb6412249962677a2949ca87fc0032fbc302a63e94e742f65e1cf0fd` |
| `evidence-private/run-view-live-ayz28l97/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-ayz28l97/view.out` | `ef0abb5aae0ee3d78fd483c4b4a7a88490079c5470c9b5d2e1831c71cbf055cc` |
| `evidence-private/run-view-live-ayz28l97/view.py` | `10d7681c3b5a0c2a3650728c555510e7378b9c47051f54606036360a2c4b3427` |
| `evidence-private/run-icon-sample-i2be94de/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-i2be94de/control.out` | `56241c610c3d5b87b76dd30612ae9ebc3e069e54888730c5b32b56775400b843` |
| `evidence-private/run-icon-sample-i2be94de/control.py` | `583506be31070c93b9bf2f1435fe1dd38162bfae60f2b35d2e46492d2d2825a9` |
| `evidence-private/run-icon-sample-i2be94de/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-i2be94de/identity.out` | `99edd0b4a9bede7b4f2c8c13e4f040a2ba5642334083cba80b4331a21d312c97` |
| `evidence-private/run-icon-sample-i2be94de/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-i2be94de/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-icon-sample-i2be94de/success.json` | `9619ffcc8a88d43ed1c6e830e7940723273486f0072b45ff320f289a7421df03` |
| `evidence-private/run-icon-sample-549gsjjl/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-549gsjjl/control.out` | `6522698cfdafea1b852acaa12346bb31fcd9ca8ba52df10b769fcc6b86c9506e` |
| `evidence-private/run-icon-sample-549gsjjl/control.py` | `583506be31070c93b9bf2f1435fe1dd38162bfae60f2b35d2e46492d2d2825a9` |
| `evidence-private/run-icon-sample-549gsjjl/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-549gsjjl/identity.out` | `0d8573b26e1ea11695a2b2f1fdc1684ab2e06c10fd3344af5acc857175bdabd6` |
| `evidence-private/run-icon-sample-549gsjjl/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-549gsjjl/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-icon-sample-549gsjjl/success.json` | `8c62dabea5b8264b5aec7b006e0fcef4df5ac6e4739a3a9c43dcd90415c12002` |
| `evidence-private/run-diagnose-sy0gbumb/diagnostic.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-sy0gbumb/diagnostic.out` | `ded5afdb0f5ec3381408033158845fb28e2415024afb9d9f4b10e542dcaaadc8` |
| `evidence-private/run-diagnose-sy0gbumb/diagnostic.py` | `fc90568b65984e6c508d467e7992028b57bcab815a5d9373a17e2b05dd744aad` |
| `evidence-private/run-diagnose-sy0gbumb/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-sy0gbumb/identity.out` | `428046dca457ccbbbc067214547090cbf94cd7ab9d845c0f1d1ceef8c7b8b710` |
| `evidence-private/run-diagnose-sy0gbumb/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-sy0gbumb/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-icon-sample-fk5_3w4d/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-fk5_3w4d/control.out` | `171efd98582d97b661c943a20ee86178a27ce46b4a28aeb3f3d108bb9e560bed` |
| `evidence-private/run-icon-sample-fk5_3w4d/control.py` | `583506be31070c93b9bf2f1435fe1dd38162bfae60f2b35d2e46492d2d2825a9` |
| `evidence-private/run-icon-sample-fk5_3w4d/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-fk5_3w4d/identity.out` | `2d00a6fd910b5eb250fc3b8240dd440535724700ffa6da28dd67ff4f14a08cb3` |
| `evidence-private/run-icon-sample-fk5_3w4d/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-fk5_3w4d/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-icon-sample-fk5_3w4d/success.json` | `694ff78c5ce278658600c728d1a76e8c6c42d12ec5fa370d197d5de7bca5e012` |
| `evidence-private/run-view-live-mw5d5jg3/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-mw5d5jg3/identity.out` | `c98ed2bd5628a7742a187e699fba6de919cf43421a4b505e46152c3d75db868c` |
| `evidence-private/run-view-live-mw5d5jg3/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-mw5d5jg3/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-view-live-mw5d5jg3/view.err` | `e9de345394ca708c1c7eebc4183fe3ca1083d8d7d8e39f36463b4b916b4b9a89` |
| `evidence-private/run-view-live-mw5d5jg3/view.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-mw5d5jg3/view.py` | `10d7681c3b5a0c2a3650728c555510e7378b9c47051f54606036360a2c4b3427` |
| `evidence-private/run-diagnose-c59x9kdz/diagnostic.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-c59x9kdz/diagnostic.out` | `82d2a44feefadc28e909cdf7e7a50ad508a9314fe69467b772398b1d3297c01c` |
| `evidence-private/run-diagnose-c59x9kdz/diagnostic.py` | `fc90568b65984e6c508d467e7992028b57bcab815a5d9373a17e2b05dd744aad` |
| `evidence-private/run-diagnose-c59x9kdz/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-c59x9kdz/identity.out` | `544febab566adc3fe277df7dcc14580f2e3ed81acc8bb66770a8c5729f3135ce` |
| `evidence-private/run-diagnose-c59x9kdz/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-c59x9kdz/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-icon-sample-a2akhsyd/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-a2akhsyd/control.out` | `3fbf253cecc543af96685207787359f9378e254db6fbd70731b05490df003d55` |
| `evidence-private/run-icon-sample-a2akhsyd/control.py` | `583506be31070c93b9bf2f1435fe1dd38162bfae60f2b35d2e46492d2d2825a9` |
| `evidence-private/run-icon-sample-a2akhsyd/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-a2akhsyd/identity.out` | `e68d04ded432bc54ff16400fe322796bd836a325f60364f344027f6eb603717f` |
| `evidence-private/run-icon-sample-a2akhsyd/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-a2akhsyd/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-icon-sample-a2akhsyd/success.json` | `c16f6959072cebc78bbb39809bb17f2a39dc6a0a56821ee6afc218d52904976f` |
| `evidence-private/run-diagnose-vsbeqq3a/diagnostic.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-vsbeqq3a/diagnostic.out` | `d06f326df040bb2264a0dbaf2a7c9c0e16c1a1e028504092d8b3b4a33e4bc2d8` |
| `evidence-private/run-diagnose-vsbeqq3a/diagnostic.py` | `fc90568b65984e6c508d467e7992028b57bcab815a5d9373a17e2b05dd744aad` |
| `evidence-private/run-diagnose-vsbeqq3a/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-vsbeqq3a/identity.out` | `5d43b0185ee43f0789793c5e918893b4ac2715a6642f8eb76c599a3506b077c7` |
| `evidence-private/run-diagnose-vsbeqq3a/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-vsbeqq3a/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-fault-log-l7yi3hif/fault.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-fault-log-l7yi3hif/fault.out` | `e19faf0c41a6df4459693b686c8c60e1a0f514d5c8fb5d42a23cfd8073e87b87` |
| `evidence-private/run-fault-log-l7yi3hif/fault.py` | `f9af07db9c49c04672a067b31da4ec05328e4e2ca2032e6c432b7a34f6154aa1` |
| `evidence-private/run-fault-log-l7yi3hif/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/run-j1-link-x35q9xm6/revision` | `e32f2ee2d5a3b1febd9be592ad78377a5963bc0d998862ac75fe96433b138f44` |
| `evidence-private/dvs-link-id-tvnpzxyt/request.json` | `189403ddb6cc98e961ee467ae050f9df996e2818836cd59e85cc4818b0421196` |
| `evidence-private/dvs-link-id-tvnpzxyt/result.json` | `a167c9df2ca5d840297a267af7e5c7375149f69c7b62f84fd4c6b4e27e6fbfad` |
| `evidence-private/dvs-link-id-tvnpzxyt/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-link-id-tvnpzxyt/start-ns` | `d0d0e4f02bd30a282da246e9c1a6bccfa7753481c50655fd05935cf912432a89` |
| `evidence-private/dvs-link-id-tvnpzxyt/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-link-id-tvnpzxyt/stdout` | `e6918d74dde3e04959e726a6c0bf7bd7cb2baa5dea159dacb70a1ac0b6ded0e4` |
| `evidence-private/dvs-link-id-tvnpzxyt/target.py` | `5030d1b0f4e02b8779594cb07037abdc0ceb37f7ea6ba06a547bd4f7a4d3e68f` |
| `evidence-private/dvs-link-id-tvnpzxyt/transport.ps1` | `f860fb738ff3f79d3391a0a07e81abc680955f262fc7821ceb7b86a34e8c0ebe` |
| `evidence-private/dvs-link-status-flz6i2b6/request.json` | `df423f5ed5b082b72177c652cd52ea62a7de4d27d0a0ece889ed0d88893701de` |
| `evidence-private/dvs-link-status-flz6i2b6/result.json` | `ea358da956dc1de5db0d71d78b7f1a03f9b25fd9cfa45dbf83328628bef3beb5` |
| `evidence-private/dvs-link-status-flz6i2b6/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-link-status-flz6i2b6/start-ns` | `cbd68f4f7196f194ae1f0cd71c515bc85593ec1f1c0a5a9ccee82cc8c5c34448` |
| `evidence-private/dvs-link-status-flz6i2b6/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-link-status-flz6i2b6/stdout` | `be95187992862c9d5d3589f96a740253012b8849bbcefeabae2818b17b2251d3` |
| `evidence-private/dvs-link-status-flz6i2b6/target.py` | `e98d140f57f6c18133a07206e9de21464c40e4ee6903d9ebb13b1404f84945ba` |
| `evidence-private/dvs-link-status-flz6i2b6/transport.ps1` | `ea960d1156a7d634fabd9eee7539e5125d2664dbff9f6c226650474dfe5ccec4` |

## 2026-12-18 14:37~14:41 KST · CSIS1 동시 인터럽트 분류와 기동 연결 모의 시험

- 724f758에서 최초 watchdog 2892와 마지막 정리 중단 2914를 확인했다. SS1·VC0·분석 428, 태그 429. CIS 5 뒤 NDONE 430·431 두 개, 전원 차단 2960과 최종 닫기 2965까지 원문을 묶어 대조했다. 마지막 정상 보고는 358쌍이며 이후 구간 전체 무손실로 보지 않는다. 이번 보호 기록 최고 72°C, 최대 간격 153.64ms, 전체 이력 0~3007과 표식 4개를 확인했다. 무선 로밍과 전후 시각이 겹치지만 인과관계는 미확인이다.
- 첫 호스트 모의 실행에서 새 PC 확인 함수가 두 인자 전용 경로 모형을 호출했다. 시험 안에서 경로 확인을 격리하고 등록·응답·중복·대기 8개 경우와 수신 시험을 분리했다. 보호·183쌍 모의 기동·거부 경로·전송·이전 DC 기록·설치본 범위와 정적 생성을 통과했다. 실제 재배치 전이다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/irq_review.py` | `05a225b57d30c702a1325a5032852aea35caca4d357e67d5718442ed930fa5a4` |
| `tools/rollout.py` | `2980133320f11f190566e893321b0d5f882be3ca4dadd50938aa46c249fb1482` |
| `tools/runtime/boot.py` | `b9579be6ccbc8c391901ae15b94e164445bc469a872197eaf038c6e604fb7750` |
| `tools/runtime/protection.py` | `f03150f803c7da5b959af9922628c9c951dc7b1d4e73f5a649f3bd207b0bc8bc` |
| `tools/sensor_report.py` | `459490f02ecf4b60640d7be15b71144019b286f52adc5b83755cf87ea3992d7b` |
| `tests/test_peer.py` | `7f3e74ce2f71e30f0254d1878a2a62e940109c4ee79a32b4801d74af3f8320d4` |
| `tests/test_protection.py` | `f22cc5ad511618f14d5e8bb297bba8eac126f785a8343cd8b1432e8c72af12ce` |
| `tests/test_acquisition.py` | `cb7e5524d749cb9ca843dd13b276b5923e5acd6820d49cf99a5b056d3741022b` |
| `build/irq95-mock.log` | `fe5dac70dab359822de1f96ec30b154842f3e47293bca28f96fb14ae8a8855c3` |
| `build/delivery-y8dr46b7/install.zip` | `f2c2f3c1d0eb042624778fca5580b7a2dafcaa33797e53dc0a5b891327bde517` |
| `build/delivery-y8dr46b7/receipts.json` | `16881e99543dee5fb382b0020ea0a33c49e68d95008801fbf229294e55713fcd` |
| `build/delivery-y8dr46b7/replay.zip` | `9cf4f3723d6196fd4a18766d4dc66de6f2e1650dddff3997f360ffa4fc61cf3d` |
| `build/digits/irq95-acquisition.log` | `2aa0a159800683592b33a9a125533f97dd8c9c22be28cefaf636b03df2a9bcf9` |
| `build/digits/irq95-dc.log` | `029bec6206ec95b4fa90d50c0220a08f68daec95ddb7b458f24f3b9bc0f5e629` |
| `build/digits/irq95-peer.log` | `f3bfe1e1fafbea3422c7b5855bacce3e68ee2e80bf76606e0ab7fd3ba8a68bcd` |
| `build/digits/irq95-power_cycle.log` | `8c7e314c801d5ae19464e94811be9763f0dd2ade15925c10d190196d64e3896a` |
| `build/digits/irq95-protection.log` | `1c48616f8d8935ddfd7e90fc627eca48af0bfd8f3a39e71b9d4431b0e25e2d5e` |
| `build/digits/irq95-rollout.log` | `4147ce149ee1fb7633e6d9c45a8e7c38472303ca8960be17e9b5da8897ac7ba9` |
| `build/digits/restore95.log` | `a755ea38145087d9978255c5955aa381edd967b3bacea06aa1dc0ccb85096f83` |
| `evidence-private/run-irq-review-p38n770c/revision` | `0764b611a215eb5fe4939ba1d01c9b14f8fa38077f59f36c9018b125b3ad89f6` |
| `evidence-private/dvs-digit-status-7v9ovxfp/request.json` | `e9f06a9ff5c34dc788054f079248d053ca184910c4ada8da8df1fa3b8574b9d2` |
| `evidence-private/dvs-digit-status-7v9ovxfp/result.json` | `5f082c0cba18f24231c06d4985258e846496882d2fda97aa8c29aa0024321afa` |
| `evidence-private/dvs-digit-status-7v9ovxfp/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-status-7v9ovxfp/start-ns` | `afbdb82387767ed48eccd4e826c90d9e20edc928188b1301ab195346e9bd1a0a` |
| `evidence-private/dvs-digit-status-7v9ovxfp/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-status-7v9ovxfp/stdout` | `b9ddaec8437034318003d8ac5bd904ceb0376dab39e7fff1188596e450688e1c` |
| `evidence-private/dvs-digit-status-7v9ovxfp/target.py` | `6a77ab0b33e08899b60f3c53f502f4413ab8ede34971577d1c745294917b72c0` |
| `evidence-private/dvs-digit-status-7v9ovxfp/transport.ps1` | `a52fcb22157f3b5d1ea10786be955f2391375fcd43d6862c0c6dcb36b4ba2391` |

## 2026-12-18 14:41~14:43 KST · 교환 전 검사와 실제 냉각 정지 확인

- 25f328b의 선행 검사에서 이전 정지 85·88·91은 9671·334·648쌍이었다. 기존 서비스와 설치본 변경 전 후보 코드 검사에서 directory e850-remote 오류가 났다. 원격 경로를 새로 만든 직후의 권한만 허용했던 점을 고쳤다. 소유자·링크·쓰기 여부와 등록 파일 0600은 계속 검사하며 실제 모드도 기록한다. 모의 시험 11건과 재조립, 명령 검사를 통과했다. 재생 압축은 앞 항목과 동일하다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/runtime/boot.py` | `7b6d7708496636d96afb571b60dec8c0f1f6fda75fe8e331ec313371d10b108d` |
| `tools/irq_review.py` | `7d06d27660fedf995aa76267a7260402911990edc88ccade097a07653d7c1f3f` |
| `tools/rollout.py` | `7f6d0e460a0f8c9a9f4a7b8f534fb3ceaefec15a432b0bde058cb7514dc91313` |
| `tests/test_peer.py` | `ce70009429a5ee3169b03c7752b3ca4200cbdcfe3ea5bdfc30ec9519bfde896d` |
| `build/digits/peer-mode95.log` | `0e32efef16adf77d14e6bb7f37def657a8db07b80f835f3f725ed7c0beb630fe` |
| `build/digits/restore-mode95.log` | `00dc706b3ddce091d2e0b182463b0a747ecf6c1a49a66476ce760d6e89b71959` |
| `build/delivery-tx1tqnef/install.zip` | `76e0327aca0cd2ba8c48a97ecc7b552a562fe9d275e01c520dbec0cb13d3d397` |
| `build/delivery-tx1tqnef/receipts.json` | `b6c2cd2c2d063e434551debc50d3c9b87a8d3fe70e0ccd878eba44954ae2a62b` |
| `evidence-private/run-irq-restore-cb2g7k0l/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-irq-restore-cb2g7k0l/identity.out` | `e6f39bf442f054771b3f7c5bddd982c0aad1aee71a054a7df4330e52da434915` |
| `evidence-private/run-irq-restore-cb2g7k0l/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-irq-restore-cb2g7k0l/outcome.json` | `e62f3549093316e1ae190e23b4177e3c37f4d6413a8e06c212f81572da4cd4eb` |
| `evidence-private/run-irq-restore-cb2g7k0l/revision` | `5acfa8684f16bf17434d05a3377ea2b916c282079f1c8655b7ca37745cc3a450` |
| `evidence-private/run-irq-restore-cb2g7k0l/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-irq-restore-cb2g7k0l/send.out` | `056e2dfc86131f7ecd91a7f132cd4b73712c8cee0865e5f08aec9fdeda1c5f6a` |
| `evidence-private/run-irq-restore-cb2g7k0l/send.py` | `fcfc56b98a77a78b34ee24636aabff714d6bafed405fc48dcc731d96646c72da` |
| `evidence-private/dvs-digit-install-f_5t1qj1/request.json` | `811280689c1d5583e3b96da3ad49a4ab61955f6223159ca4e1d65544b8791307` |
| `evidence-private/dvs-digit-install-f_5t1qj1/result.json` | `9081ffc1ee5869999a7604d6710b28ca9c2591c34bbde83222fa95eb584d1eb4` |
| `evidence-private/dvs-digit-install-f_5t1qj1/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-install-f_5t1qj1/start-ns` | `77a57e3ce17393e321c05ebb7be25502f564a9f03fed6d7bcd7ca9edddfb31e0` |
| `evidence-private/dvs-digit-install-f_5t1qj1/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-install-f_5t1qj1/stdout` | `9b66e4daddfe7fe09ec2fc026d05f134ecde9bd3c21d5746bf729f3d938bc8f9` |
| `evidence-private/dvs-digit-install-f_5t1qj1/target.py` | `396a388d3dd579fc04dd190faaa11e65c587e045b91bad86567e241ae4e676b9` |
| `evidence-private/dvs-digit-install-f_5t1qj1/transport.ps1` | `9e110627186aa09509fea1a7d466fe23ab1fd3766aaa42a4f106bca28f280f5f` |

## 2026-12-18 14:43~14:47 KST · 대기 95 복구와 J1 분리 후 실물 LIVE 97 확인

- aa937ad에서 등록된 원격 도구 디렉터리 0755와 쌍 파일 0600을 대조했다. PC 응답이 이미 있어 추가 요청을 생략했다. 재부팅이나 수동 촬영 없이 센서 전원 차단과 95 대기, 모의 CPU·Mali 6회 대조, 8388608워드 1.058초, 대기 최대 1과 최고 50°C를 확인했다. 독립 정지 확인은 46°C와 CRC 0이었다. 이후 J1과 J5가 보이지 않는 조건에서 아이콘 시작 97, 16.136583초 459쌍, 총 223935830 이벤트, 445회 표시, GPU 34회 대조, 최고 68°C, 대기 최대 9, 표본 간격 144.29ms, 2.433초간 화면 시계 4개·수신값 5개·CRC 0을 확인했다.
- 76의 기존 읽기 전용 집계를 오프라인에서 분석했다. 첫 16개 전환으로만 정렬해 기준 시각 4610ms, 200ms 이내 14개를 확인했다. 뒤의 첫 온전한 40개는 191.410~223.410초이며 33개 일치, 오답 기록 0개, 7개 동시 확정 없음이었다. 평가 중 중앙 편차 최대 210ms다. 표시 시각을 별도 취득한 실측 정확도와 구분한다. 시간 경계, 중복 및 상충, 부팅 변경과 기록 공백 시험을 통과했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/irq_review.py` | `7d06d27660fedf995aa76267a7260402911990edc88ccade097a07653d7c1f3f` |
| `tools/runtime/boot.py` | `7b6d7708496636d96afb571b60dec8c0f1f6fda75fe8e331ec313371d10b108d` |
| `tools/runtime/protection.py` | `f03150f803c7da5b959af9922628c9c951dc7b1d4e73f5a649f3bd207b0bc8bc` |
| `tools/score_cards.py` | `bad799bd84634818e7aef52786ac0ec8c3209962f6b4991f39c2b8df2fbc29ee` |
| `tests/test_card_score.py` | `3a37ad1c79faa1f956a86e422537b25f444c1d2bb114b3ff971f75f6be5270b3` |
| `build/digits/history76.log` | `9a0793b653951f3f59fa74623bd7b3e1263d5e89010966a1339350eb36da8757` |
| `evidence-private/run-irq-restore-tbwix77e/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-irq-restore-tbwix77e/identity.out` | `a41eb48c205988545eb93e270c0d06feea8858eca8afeb9af9ff71e0206c9826` |
| `evidence-private/run-irq-restore-tbwix77e/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-irq-restore-tbwix77e/outcome.json` | `603f8e087048119c7405d15c3f94687a572f18e2ad4d2f908b3aa5d9ab387b23` |
| `evidence-private/run-irq-restore-tbwix77e/revision` | `6fbd750aa0e5918d23cba60c8998534835ed5910763732bc661065769aea8931` |
| `evidence-private/run-irq-restore-tbwix77e/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-irq-restore-tbwix77e/send.out` | `b6c67463831e2817844babb3e52d1c639d90a6527ee41bde589fd3c5c2e05a47` |
| `evidence-private/run-irq-restore-tbwix77e/send.py` | `822094236ab1b1d15cca2e883abc1ecc4a289f55af604e7c6059719e700df539` |
| `evidence-private/run-irq-restore-tbwix77e/success.json` | `10b8a76e212171d53efe66a156076da130477817bec4084fd3290079d9fd1963` |
| `evidence-private/dvs-digit-install-2p4c50o9/request.json` | `aa8703b5d2b2191da1d933b23abeb0632c8e8a48573545d1b50da472f7bcd8dc` |
| `evidence-private/dvs-digit-install-2p4c50o9/result.json` | `5e02fbb3e6e73a0bc3388823a305764d638a7fc8e54cbadc92085406b703512d` |
| `evidence-private/dvs-digit-install-2p4c50o9/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-digit-install-2p4c50o9/start-ns` | `93f184bb8423dff6a84868901830f565134d67c36670d76d322b6c73f3551ee2` |
| `evidence-private/dvs-digit-install-2p4c50o9/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-digit-install-2p4c50o9/stdout` | `e8172299a66b2b351ec6d6c2413367c3ef2ceeef7b103522374b1058b7596f95` |
| `evidence-private/dvs-digit-install-2p4c50o9/target.py` | `c695e4edbd77470666c6ae29786ec364627e572f7a62ac297504e416cf8ac4cf` |
| `evidence-private/dvs-digit-install-2p4c50o9/transport.ps1` | `9e110627186aa09509fea1a7d466fe23ab1fd3766aaa42a4f106bca28f280f5f` |
| `evidence-private/run-icon-status-orgaibhw/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-orgaibhw/control.out` | `71eb868dc49a32a266ae0ffd5cbf7d57379037fc3541f649d393abf3d08fa69a` |
| `evidence-private/run-icon-status-orgaibhw/control.py` | `86eaf689ef1464025a26104c993859fa48763d0ec70f9f48f5c113775c7da513` |
| `evidence-private/run-icon-status-orgaibhw/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-orgaibhw/identity.out` | `62c3f0895d491ff6f6f97ec0ee8babb6f7cea972d3be8116955ba43cea863389` |
| `evidence-private/run-icon-status-orgaibhw/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-status-orgaibhw/revision` | `6fbd750aa0e5918d23cba60c8998534835ed5910763732bc661065769aea8931` |
| `evidence-private/run-icon-status-orgaibhw/success.json` | `9def70c8f3cea8041ccf522a29d4a099592bc37dd662e5ea264a6094cec7edec` |
| `evidence-private/run-view-stopped-496vynyc/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-496vynyc/identity.out` | `a030bb169aa460cfd82c88d522c01cf9e0da9b8fa6c431d049cada354b918aaa` |
| `evidence-private/run-view-stopped-496vynyc/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-496vynyc/revision` | `6fbd750aa0e5918d23cba60c8998534835ed5910763732bc661065769aea8931` |
| `evidence-private/run-view-stopped-496vynyc/success.json` | `2204ab545d60b53ee345413ebe6426e3cd224ed2833ce3f12b338149ffcfaf0d` |
| `evidence-private/run-view-stopped-496vynyc/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-496vynyc/view.out` | `a5688b26943dd579fc88834ae1ae5624cf50db0c7852275e9d7a4eebecc2814c` |
| `evidence-private/run-view-stopped-496vynyc/view.py` | `1e9d3fcd1f61855a858a5350f393da64af0493d025d95fb6e53c52b992d0cab4` |
| `evidence-private/run-icon-status-ft7efvvj/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-ft7efvvj/control.out` | `fa9672d25d3bccf298a12632237597e85c2cfe29a3a8be0ff0dd0541cda71490` |
| `evidence-private/run-icon-status-ft7efvvj/control.py` | `86eaf689ef1464025a26104c993859fa48763d0ec70f9f48f5c113775c7da513` |
| `evidence-private/run-icon-status-ft7efvvj/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-status-ft7efvvj/identity.out` | `91ae0afc444b7ae99867d3b730554ed96c416f71bc6a663cf99ac8de87194180` |
| `evidence-private/run-icon-status-ft7efvvj/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-status-ft7efvvj/revision` | `6fbd750aa0e5918d23cba60c8998534835ed5910763732bc661065769aea8931` |
| `evidence-private/run-icon-status-ft7efvvj/success.json` | `67c9ae6d4e3b977f35f8bd81351a590f23dd483f247c85c1b1de41ac6cdfeae7` |
| `evidence-private/run-icon-sample-q6jjvhrz/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-q6jjvhrz/control.out` | `88226931b3af97d59a6794b8ce4f50ec053be872850264153692a8b307319be5` |
| `evidence-private/run-icon-sample-q6jjvhrz/control.py` | `583506be31070c93b9bf2f1435fe1dd38162bfae60f2b35d2e46492d2d2825a9` |
| `evidence-private/run-icon-sample-q6jjvhrz/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-q6jjvhrz/identity.out` | `114eb38cd14af1e7fe594ac0eefbdd151dba8878dca05dafb3ef4434a4ee81a0` |
| `evidence-private/run-icon-sample-q6jjvhrz/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-q6jjvhrz/revision` | `6fbd750aa0e5918d23cba60c8998534835ed5910763732bc661065769aea8931` |
| `evidence-private/run-icon-sample-q6jjvhrz/success.json` | `612deaf78acf840cc095ef7087ab273b5d7eb5d7841238b9e3a42c4e9ee12e77` |
| `evidence-private/run-view-live-qmz_huql/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-qmz_huql/identity.out` | `8b80596b6de7a713d59f1acb116bb641e913eb063dc5ad191300df5a102f761b` |
| `evidence-private/run-view-live-qmz_huql/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-qmz_huql/revision` | `6fbd750aa0e5918d23cba60c8998534835ed5910763732bc661065769aea8931` |
| `evidence-private/run-view-live-qmz_huql/success.json` | `22c3a62c19ee9d18a2d5d575057a20c1bb231cd05cbf99932767c1d28cab8ac7` |
| `evidence-private/run-view-live-qmz_huql/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-qmz_huql/view.out` | `425613312a3ef60de1fbc0c636b9c738ce331539795cdf6e31bd8b9661f1a5b8` |
| `evidence-private/run-view-live-qmz_huql/view.py` | `10d7681c3b5a0c2a3650728c555510e7378b9c47051f54606036360a2c4b3427` |
| `evidence-private/run-icon-sample-tlf0szlj/success.json` | `38f5af2ccbaf5502a14d83cbfc19d25077a42506c5c7dad4e9790c6394988dd5` |
| `evidence-private/run-icon-sample-4j28zp8x/success.json` | `1f0fb791ed480dc2782771639cad8780523a442156dd9bb9b0826fbf6ea119c9` |
| `evidence-private/run-icon-sample-4jdypef1/success.json` | `0be51898da27016fb922b1a78262d6d17d0f1b0d3ec281c17d6c38113f902fea` |
| `evidence-private/run-icon-sample-6zu1uxud/success.json` | `6eda396315810d63500b4e176c55a4f6ed9aef9702acc158d05d16ed9b5ff9bb` |
| `evidence-private/run-icon-sample-pt3ttldx/success.json` | `123da9bc4a5167251efaabb0f6c7138c0cd0277021631d0c85ae3ba9614e371a` |

## 2026-12-18 14:47~14:49 KST · 무선 아이콘 재개 100과 다음 DC 검사 준비

- 4baf0b9에서 PC USB 콘솔 0, 뷰어 1, 65.855210초 1266쌍, 표시 1580회, GPU 대조 105회, 숫자와 방향 동시 판독 327구간을 읽었다. 보호 최고치는 같은 서비스의 이전 촬영과 공유되므로 순간 온도에 사용하지 않는다. PC 제어기의 기존 DC 최초 시험은 UART 관찰을 전제했다. 일상 점검에서는 승인된 SSH와 기존 PC 등록만으로 현재 케이블과 연결을 검사하고 향후 다른 부팅의 세대·기동 이유·카운터 증가 검사를 구분한다. 이전 열세 가지 부적합 입력과 현재 기동의 두 기준을 포함한 모의 검사를 통과했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `df4d3669717b907bafb986c52b9f43620ca39956410afe9cea9fc1b221796a64` |
| `tools/dc_check.py` | `d90450bc37e2f7f8c6ba7b70c5165e5a47368ec24382370efa8793f5f3ebbda2` |
| `tests/test_dc.py` | `28337e427d985ea74c66169b5c4a750f9ee023ddae19c550cdeac54affadcb53` |
| `build/digits/dc-current.log` | `74abd14b6980e2eef66e5f857f831a09061d2f6603cea89bf9e67992a01ac3f7` |
| `build/digits/dc-check.log` | `72f588b01122bb3623308d27aa362dd042773ed8367678a898b93a8840ce9ca0` |
| `evidence-private/run-icon-sample-er3xv1do/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-er3xv1do/control.out` | `9baed20943f05a19ac5e97e098ff61a828e73c8c33a04cedf41adeda7b9fd8d2` |
| `evidence-private/run-icon-sample-er3xv1do/control.py` | `583506be31070c93b9bf2f1435fe1dd38162bfae60f2b35d2e46492d2d2825a9` |
| `evidence-private/run-icon-sample-er3xv1do/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-er3xv1do/identity.out` | `35bdb358a30827239c2eea5be4a577ce4bef0d12054718ef67deb193859e1fc4` |
| `evidence-private/run-icon-sample-er3xv1do/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-er3xv1do/revision` | `02340df4001a4c78cd52987e0e5461040cc4ec1c43568e1e096d31b202378ff6` |
| `evidence-private/run-icon-sample-er3xv1do/success.json` | `f29ee2d1b367e697100679777739bc0e8151811fd745671285e187c8800bec4b` |

## 2026-12-18 14:49~14:51 KST · USB 상태와 무선 비교 자료 구분

- 6706ac7의 --dc-session은 SSH 명령이 USB 상태 검사에서 중단됐다. USB 상태 문자열은 오류에 포함되지 않았으므로 추측하지 않았다. 새 --wifi-reference는 보드 상태와 속도, CRC 및 촬영 집계를 읽는 전환 전 자료다. DC 판정 명령은 configured와 suspended를 계속 거부한다. 모의 부정 입력 18건을 포함한 검사와 대상 구문 검사를 통과했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/dc_check.py` | `fde848b5f6827ec1eadcb45362b12e61206cbd03bfef8a5d80ce2682f2fd2188` |
| `tools/rollout.py` | `b724e172d0f52f5b268deaa8d7bd445a0704e32e0169ae13aa951729a49c6015` |
| `tests/test_dc.py` | `5820657192924fd361d301ea7c26fa2414d43967b9c23528639793d1299c2644` |
| `build/digits/wifi-reference.log` | `d9ae050bb56f81941b8c93ef0961ecfb61fa0b144626f3435156359953c4d28c` |
| `build/digits/reference-check.log` | `206be7dfd15f2149709e30755d02038c343c55ba63e840a01b2ff4ed620575d6` |
| `evidence-private/run-dc-session-hoo8kupn/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-session-hoo8kupn/identity.out` | `404a666e95723abbd340902acc85d569f39ee98e41538e61183d8b68a9d4382b` |
| `evidence-private/run-dc-session-hoo8kupn/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-dc-session-hoo8kupn/revision` | `02c811683d80014061ffed027606ec2af8c79a3c201c0a77d58b795100a0b2de` |
| `evidence-private/run-dc-session-hoo8kupn/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-session-hoo8kupn/viewer.out` | `4f3cae1541fee8cb44b6a3a7aa600040e6ac192c42dd4457aefe2784922798d0` |
| `evidence-private/run-dc-session-hoo8kupn/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-dc-session-hoo8kupn/wifi.err` | `bef1921e1469012062b04c16efd92a837cdcdd9391afb8322202ff276f20ef12` |
| `evidence-private/run-dc-session-hoo8kupn/wifi.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-session-hoo8kupn/wifi.py` | `5d20657f6a9605d1c8545953e72ff262b9f650558d21aa11ced42a7103741b5b` |

## 2026-12-18 14:51~14:54 KST · 무선 촬영 정지 104와 사용자 종료 보고

- 129ce88에서 `--wifi-reference`로 기존 뷰어와 터널, `wlan0` 경로, 보드 `configured`와 `high-speed`, PC의 ACM·J1·J5 미열거를 대조했다. `--dc-session`의 판정을 그대로 유지했다. 사진과 화면 원본은 수집하지 않았다.
- 아이콘 시작 102의 정지 집계 104. 97.723743초, 수신 2,236쌍, 286,208행, ON 906,037,184건, OFF 1,094,649,767건, 화면 1,766회, CPU·GPU 대조 117회, 대기 최대 3개, 감시 간격 최대 150.27ms. 60ms 분석 1,628구간 중 273구간에서 숫자와 방향이 함께 확정됐다. 집계의 72°C는 서비스 누적 최고치로 개별 정지 원인을 판정하지 않았다.
- `--view-stopped`는 정지 후 1.151초 검사에서 `IDLE_AFTER_STREAM`, 최고 55°C, CRC 0을 확인했다. 이후 사용자가 보드 종료를 알렸다. 이때 UART 수신은 없었고 종료 명령은 보내지 않았다. 다음 자동 기동 허가 여부는 아직 알 수 없다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `b724e172d0f52f5b268deaa8d7bd445a0704e32e0169ae13aa951729a49c6015` |
| `tools/dc_check.py` | `fde848b5f6827ec1eadcb45362b12e61206cbd03bfef8a5d80ce2682f2fd2188` |
| `tools/desktop_evidence.py` | `7e3db6b6fa401555c5f86288d7709b322be5ece2812175be3f107a5cbd13e19d` |
| `evidence-private/run-wifi-reference-5a89kxfv/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-wifi-reference-5a89kxfv/identity.out` | `36e2ac9e9345b5c4cc678cd4a4a5a2dfe33f5f6c4243bff27230da11ac4f2c49` |
| `evidence-private/run-wifi-reference-5a89kxfv/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-wifi-reference-5a89kxfv/revision` | `f7cbbe19e1ad83bad0b110c6b5f814662a6fdf46f4cb6fe6b12fab26aa04eb1e` |
| `evidence-private/run-wifi-reference-5a89kxfv/success.json` | `428eee37ffc8e090701c92860a5971b655fb293ec4ba4a1c374c49fceb0766d5` |
| `evidence-private/run-wifi-reference-5a89kxfv/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-wifi-reference-5a89kxfv/viewer.out` | `4f3cae1541fee8cb44b6a3a7aa600040e6ac192c42dd4457aefe2784922798d0` |
| `evidence-private/run-wifi-reference-5a89kxfv/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-wifi-reference-5a89kxfv/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-wifi-reference-5a89kxfv/wifi.out` | `78b451a90eebf489e514a8041b1a0a5928251b799855cb92eda2b81e6e1403b5` |
| `evidence-private/run-wifi-reference-5a89kxfv/wifi.py` | `56927cf6a65147c19195b475e5434f07c336f5c6d6f54bd45492ef5ff0e55723` |
| `evidence-private/run-view-stopped-94ib9m_b/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-94ib9m_b/identity.out` | `ef071cc6dd0ac752033e56befab5fc8617428cfa7531194cd1123b490d555601` |
| `evidence-private/run-view-stopped-94ib9m_b/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-94ib9m_b/revision` | `f7cbbe19e1ad83bad0b110c6b5f814662a6fdf46f4cb6fe6b12fab26aa04eb1e` |
| `evidence-private/run-view-stopped-94ib9m_b/success.json` | `32e3d2caaf2a4b58a5e33c4c6cf9bbd465ab0f2658c24b524f7412a64bbd54d2` |
| `evidence-private/run-view-stopped-94ib9m_b/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-94ib9m_b/view.out` | `2042c58a92b86bc8105c1a9ddaee6be5b4ad2adf5d5c8a0f201e2888cd8184df` |
| `evidence-private/run-view-stopped-94ib9m_b/view.py` | `1e9d3fcd1f61855a858a5350f393da64af0493d025d95fb6e53c52b992d0cab4` |

## 2026-12-18 14:54~15:00 KST · J5 수신과 새 부팅 HOLD 108

- b445ed9에서 J5 FTDI 0403:6001 수신 전용으로 사용자 전원 기동을 관찰했다. 203,376바이트, U-Boot 한 번, 저장된 커널 인수 일치, TMU LITTLE0 45°C·LITTLE1 44°C·G3D 40°C, 초기화 완료를 확인했다. PC 뷰어는 0에서 1로 바뀌었다. 당시 J1은 미연결이었다. 원본은 비공개다.
- `--icon-sample`은 가동 62초에 서비스 비활성과 카메라 모듈 부재로 중단했다. `--diagnose`는 종료 코드 0, 서비스 재시작 0회, 레일 disabled/0을 확인했다. 이후 사용자 J1 연결, `--status`에서 HOLD 108과 `E850_DVS_HOLD no start permit`을 확인했다. `--history`의 DSS 2MiB는 모두 0이었다. 세대 차이로 이전 오류의 종류를 단정하지 않는다.
- `--hold-review`는 이 부팅의 직전 저널 가용성, 설치본, 원래 부팅과 보호, 빈 서비스 디렉터리를 읽는다. `--check`의 전송 문자열 대조와 이전 수신증 입력, 다른 부팅·모듈·서비스 상태 거부 3건을 호스트에서 확인했다. 실기 검사는 다음 단계다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `d37c2671cb2aaa27791ef7677a37de87f1fc41c103382b4cc71d63647b0172ad` |
| `tools/hold_review.py` | `385b4f01a00cb13e89a365280b1388f998a8943e7e7e67d490a0eebd82753b9e` |
| `tools/uart_receive.py` | `8a9b59e64aebab3467bf923d35bde05cbb66e62d7c491d721cb906d1d91baba7` |
| `tools/hardware_trial.py` | `5ad35a7d350c14e02ba74db281c43d059fe8d609c7d7b7fc5bf71550d036704b` |
| `build/hold/precheck.log` | `055fc85be20735bf00a344cfd12e03c8507ae6a5b9330f62951c467e27a39b60` |
| `evidence-private/run-listen-boot-i65qxp2e/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-listen-boot-i65qxp2e/revision` | `d5ff0e6ef63c62727c117e0582ed615a016cdb90bc5125f47540da51e4f2f105` |
| `evidence-private/run-listen-boot-i65qxp2e/serial.uart` | `3ec72477615043949c8b5ce7f3c31c9ac7841170da73f16ff5559d9a14673ca5` |
| `evidence-private/run-icon-sample-78x50b8d/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-78x50b8d/identity.out` | `6d4ca1297eda358af7cd8aba4c7e7960a0e74d8c83bbed0b8542fb8e5831707e` |
| `evidence-private/run-icon-sample-78x50b8d/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-78x50b8d/revision` | `d5ff0e6ef63c62727c117e0582ed615a016cdb90bc5125f47540da51e4f2f105` |
| `evidence-private/run-diagnose-27hnkayl/diagnostic.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-27hnkayl/diagnostic.out` | `f42da04e9a1a7c5c51880b691c06b013366db4224e7c27ce9e97d31230a1c13c` |
| `evidence-private/run-diagnose-27hnkayl/diagnostic.py` | `72e0c68b80083f5d02acbb589de7905fce2ff5c7e12af94508659d40a827bcdd` |
| `evidence-private/run-diagnose-27hnkayl/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-diagnose-27hnkayl/identity.out` | `9df3500f8e9e50d18e83fb663e0795de50a27b863f09f7292166c5772395479d` |
| `evidence-private/run-diagnose-27hnkayl/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-diagnose-27hnkayl/revision` | `d5ff0e6ef63c62727c117e0582ed615a016cdb90bc5125f47540da51e4f2f105` |
| `evidence-private/run-status-mbcmht5u/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-status-mbcmht5u/identity.out` | `44d3f0630288a98d37b934b27bcf6dd1fb6cd41412a2cba2d24f7e9835068b03` |
| `evidence-private/run-status-mbcmht5u/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-status-mbcmht5u/outcome.json` | `a9dbaf4211a8808d7eaa3643610014d3b15eb69fb255e033b2630c34fe5110ff` |
| `evidence-private/run-status-mbcmht5u/revision` | `d5ff0e6ef63c62727c117e0582ed615a016cdb90bc5125f47540da51e4f2f105` |
| `evidence-private/run-status-mbcmht5u/success.json` | `a77baaa9c8a1c3f9e278143d21527e97c2521cf13681a5d66e3ecfbbc22dd745` |
| `evidence-private/dvs-status-9is10kl6/request.json` | `118e1388bd2d00b8f6df3db308c0088de13878e7c5a58c99e6144e33012cb0d7` |
| `evidence-private/dvs-status-9is10kl6/result.json` | `57ee1c34cebc592c6e1a6a82dd90f6cb42808c7de93d361a1b5c3c1c4dabcbad` |
| `evidence-private/dvs-status-9is10kl6/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-status-9is10kl6/start-ns` | `04a9599570238cbccc5bbe34971eb15f42dea9c1b4159a32f79798eae9736917` |
| `evidence-private/dvs-status-9is10kl6/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-status-9is10kl6/stdout` | `262ba73b8a68c3ee3b89ddd8f461db5c877cc114bd7b6c72012f1fcaa4b51a28` |
| `evidence-private/dvs-status-9is10kl6/target.py` | `19bbaf30a096bc3c238d45e63126d91ad29fdb73096094f820d1c8bf0181a2f0` |
| `evidence-private/dvs-status-9is10kl6/transport.ps1` | `d6f045a8646d4d7633e90afe3319acd481531099fdea7e4229c918bbd84f87db` |
| `evidence-private/run-history-qi55xys2/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-history-qi55xys2/identity.out` | `f432cb8d4b01cb76e494026ba91a8bccb958cd6f66ac8e6a642e353a01f59eff` |
| `evidence-private/run-history-qi55xys2/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-history-qi55xys2/last.kmsg` | `5647f05ec18958947d32874eeb788fa396a05d0bab7c1b71f112ceb7e9b31eee` |
| `evidence-private/run-history-qi55xys2/previous.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-history-qi55xys2/previous.out` | `2abe67f804fabad855adeac30fed1d8c0d91177c06b88f330efc3220dd98acf0` |
| `evidence-private/run-history-qi55xys2/previous.py` | `f6bd0820e86b0b941ec4cccf3e0a86feb70a5bf0e3364108834196ad5551dcb3` |
| `evidence-private/run-history-qi55xys2/revision` | `d5ff0e6ef63c62727c117e0582ed615a016cdb90bc5125f47540da51e4f2f105` |

## 2026-12-18 15:01~15:04 KST · 직전 처리 지연과 현 부팅의 별도 저장장치 경고

- b25365d의 `--hold-review`가 영구 저널의 -1 부팅 지문 일치, `analysis backlog, device queue drained`, 서비스 실패, 사용자 전원 종료 확인을 순서대로 확인했다. 이 경우 GPU IPC 종료도 기록된다. 대기열 검사가 실패한 사실과 GPU 고장을 구별한다. 버퍼별 결과는 소실돼 무손실 판정을 내리지 않는다.
- 현 부팅의 검사는 커널 1217에서 중단됐다. UART 11.872932초의 dwmmc0 경고와 14.717411초 루트 재마운트를 확인했다. 커널 `drivers/mmc/host/dw_mmc.c`의 `dw_mci_cto_timer`가 완료 또는 오류 인터럽트 대기를 보고하는 분기다. 기존 무선 서비스의 초기 이력 판정과 대조한다. 보드의 I/O 상태와 실제 기록을 재확인하기 전에는 센서 시험으로 진행하지 않는다.
- 호스트에서 기동기 보존 원문의 우선순위 4 단일 행, 재마운트 순서, 읽기·쓰기 루트, ext4 오류 0, 다른 저장장치 오류 없음 및 WLAN과 동일 순번·횟수인 경우만 분류하도록 변경했다. 새 경고와 운용 중 오류는 계속 차단한다. `test_guard.py` 11건, `test_protection.py` 및 고정 COM12 전송문 생성을 확인했다. 다음 실행에서 실측한다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/hold_review.py` | `c577c534e21672229a8f4c456bc2e6ed87206ba21499dd6f97097d9231b958df` |
| `tools/device_health.py` | `6f99cba223fd444525e7e3aebbd2aee9355cb886954153754d086d679ec66aeb` |
| `tools/runtime/protection.py` | `8b4dee82b3dceb65a2e0bc51b090f38849cb39d902571ed3dd1857f80a6e0860` |
| `tests/test_guard.py` | `7ff95dc1942c05c26a2c4331a56428ab68e51ff3543c546c59e6ab9f9a9011dd` |
| `build/hold/guard.log` | `3c4546d50591d7d5a1cbab25e6594ac67d09d6805af2912fa404d95a69217349` |
| `build/hold/protection.log` | `1c48616f8d8935ddfd7e90fc627eca48af0bfd8f3a39e71b9d4431b0e25e2d5e` |
| `evidence-private/run-hold-review-hkyspq04/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-hold-review-hkyspq04/identity.out` | `7565dbf08daa2b06101ae1a893699d231d1f89b6f98717d33a53bff954d88761` |
| `evidence-private/run-hold-review-hkyspq04/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-hold-review-hkyspq04/outcome.json` | `f072cd36e206abb3a092f0316ad60c7e05235cf33eab5944a3483730c9d6de31` |
| `evidence-private/run-hold-review-hkyspq04/revision` | `5d2ec52b41c5e7e2ff03907f515c338272068d2a7ff7d7a4bfc5fe6a58a0a091` |
| `evidence-private/dvs-hold-review-mxj4t9ik/request.json` | `3d21c8c7f0b7562e7d3127c0d933c5f2428da557534551b16cf0a00677c9215c` |
| `evidence-private/dvs-hold-review-mxj4t9ik/result.json` | `cea158c6cf98a9bc9a72a522fdbdb20c1fa82c287753ef94ecc574a001ef2bfb` |
| `evidence-private/dvs-hold-review-mxj4t9ik/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-hold-review-mxj4t9ik/start-ns` | `d9704fb783c669f2fa4e63aa1bb7dffe13c420370d8014d579c3647161da13d0` |
| `evidence-private/dvs-hold-review-mxj4t9ik/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-hold-review-mxj4t9ik/stdout` | `279399f9d94e4e458e7bac275c2514632a07aab4752df223e593d6eab7c593f7` |
| `evidence-private/dvs-hold-review-mxj4t9ik/target.py` | `5e5d3ccc32ac9868b48645bf8ecd184272c5d42535270e72b74d0b9d4c7b145e` |
| `evidence-private/dvs-hold-review-mxj4t9ik/transport.ps1` | `e52585e37ca9f0bc284c1a9d6129b242b5708ea4c192e2271313f9df530f2c9f` |

## 2026-12-18 15:04~15:10 KST · 1217번 확인과 대기열 제어 모의 시험

- 770e0c7의 재검토는 커널 0~2286과 보호 표식 4개, 무선 진행 75건·초기 eMMC 검토 1건, 종료 시점 최고 45°C를 확인했다. `storage()`가 boot1과 기존 부팅 파일 3개, 복귀본을 대조했다. 가동 중 중복·다른 오류는 없었다.
- D38의 화면 조절과 32개 예방 정지, 56개 과부하 차단을 모의했다. 밀린 32개와 처리 중 1개, 추가 8개를 순서대로 회수했다. 최초 호스트 묶음 02d90338의 전원 시험 명령이 지원하지 않는 `--private`를 지정해 인자 검사에서 종료했다. 정식 진입점으로 수정하고 새 무전송 시험도 고밀도 큐 검사를 하도록 한 d8880f1a를 만들었다.
- 설치 36e4d5c4와 모의 자료를 고정 SHA로 열고 `bundle.archive`가 같은 바이트열을 만드는지 대조한 뒤 device_health·protection·boot·pipeline 네 소스만 갱신했다. `test_power_cycle.py` 모의 등록 3개와 단계, `test_selector.py`, `test_acquisition.py` 183쌍과 거부 74건, `test_backlog.py` 4건, 아이콘과 전송기 검사를 통과했다. `--hold-prepare`와 `--confirm`은 검토한 현 부팅의 센서 무전송 단계까지만 허용한다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/device_health.py` | `6f99cba223fd444525e7e3aebbd2aee9355cb886954153754d086d679ec66aeb` |
| `tools/runtime/boot.py` | `0e2429515152cd7bad7fae13ef328c9e9973e368f9e3501d8cd0c6b03d8fd169` |
| `tools/runtime/protection.py` | `8b4dee82b3dceb65a2e0bc51b090f38849cb39d902571ed3dd1857f80a6e0860` |
| `tools/runtime/pipeline.py` | `c353be35bce909b5f2793b20d18bae9866a1a87ec089aafd41d41e61e16d4667` |
| `tools/hold_review.py` | `01b55995b24765d16d2996ce9bc14467d8ee965c6012efdcd39a4aaaf5e59a6f` |
| `tools/hardware_trial.py` | `cf2d62b81bd9c56a9dbc7cd9334218ec23d83873e2b1b1eca3e1d2f216bd79cf` |
| `tools/rollout.py` | `d26ed35a2394d2f25b27498bb50993a327440b6a75edc0ae8ba15ab42d1f5819` |
| `tools/bundle.py` | `ed38f650203044fa4cae7018c3d72374525cd979066b458c14058dc7f2e6a4aa` |
| `tests/test_backlog.py` | `02026a58e6a4cb3bacf73ceef03fbb3be908d8e88c82b87a8f860550ae8e6bb1` |
| `tests/test_acquisition.py` | `cb7e5524d749cb9ca843dd13b276b5923e5acd6820d49cf99a5b056d3741022b` |
| `tests/test_power_cycle.py` | `7ca10a7a96cda965eabbb4d957e92876b5552302951b1f0a34697fe9bee0df32` |
| `build/delivery-tx1tqnef/install.zip` | `76e0327aca0cd2ba8c48a97ecc7b552a562fe9d275e01c520dbec0cb13d3d397` |
| `build/delivery-tx1tqnef/replay.zip` | `9cf4f3723d6196fd4a18766d4dc66de6f2e1650dddff3997f360ffa4fc61cf3d` |
| `build/delivery-branmel2/install.zip` | `62e879b354658bbaa3a86b4f840c76fc2ef9c0b92102c4b5e6a46c3298d14ce5` |
| `build/delivery-branmel2/receipts.json` | `6f2a260a1d0d4aa21fc812a64bc5f1edd49c1955f68ed8be5a0994e09b3d6807` |
| `build/delivery-branmel2/replay.zip` | `6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983` |
| `build/delivery-5nzml69k/install.zip` | `ef7b6d5d4e5eb81de37640130f39f4a49bdfac02d97851bba0ba32bad1342ed7` |
| `build/delivery-5nzml69k/receipts.json` | `e6d718da4b861de91e400e8e7644be99a82cdb6873a2059b1f5e4934ddba7f6d` |
| `build/delivery-5nzml69k/replay.zip` | `6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983` |
| `build/hold/acq-final.log` | `8bba37d51ff6c9e7de70b4859bf1fc4cfe1c47f68113a46dc287d8b0bd4bc8b0` |
| `build/hold/acq.log` | `9a9ce497a4daa1a813c43ef40f5c57ef81271842a676b8c6ab2c5273b9cb26ee` |
| `build/hold/backlog.log` | `d094b1bd2c8318c96097f80c50da282add5b2972970a77046de8db6c8935f6ca` |
| `build/hold/cycle.log` | `f9258bfe656e1dfca582e73cdd22ed2cb3f121ab4d09426169e35537ced299ff` |
| `build/hold/guard.log` | `3c4546d50591d7d5a1cbab25e6594ac67d09d6805af2912fa404d95a69217349` |
| `build/hold/icon.log` | `d17ba39b8e6e3610d5c6152641b74b6514fa690c1e8202aa38fdf815452e2f85` |
| `build/hold/power.log` | `8341be52c0a29d6fbe38ac327fb9c2dbdcdf7917f45dcbcfd00d19426a68fee3` |
| `build/hold/precheck.log` | `055fc85be20735bf00a344cfd12e03c8507ae6a5b9330f62951c467e27a39b60` |
| `build/hold/protection.log` | `1c48616f8d8935ddfd7e90fc627eca48af0bfd8f3a39e71b9d4431b0e25e2d5e` |
| `build/hold/rollout.log` | `4147ce149ee1fb7633e6d9c45a8e7c38472303ca8960be17e9b5da8897ac7ba9` |
| `build/hold/selector.log` | `752cfe16dab9c6ca6fd33dd3952bd0e0681e1e194d05d97dd10354492136e849` |
| `build/hold/transport.log` | `40d5cc54a871770c59df0acd5c9773d64451654a09c5189f3845c7715e07e393` |
| `evidence-private/run-hold-review-budl5c1j/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-hold-review-budl5c1j/identity.out` | `21f400e7d7c7c45aa9a7b528194461fe3a52e465f3c31487298a4e78be9ac0b5` |
| `evidence-private/run-hold-review-budl5c1j/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-hold-review-budl5c1j/outcome.json` | `8ba2649e95f194409ca40646d1bbf10d715ab32582dd9d5af65028578665768a` |
| `evidence-private/run-hold-review-budl5c1j/revision` | `8f6a284bebe7ab5e4f9a4cd83878464a1a2abe95ed4621dc916ef398dcd57c68` |
| `evidence-private/run-hold-review-budl5c1j/success.json` | `e8ccbbd745eff33390d3d7111b585b346de9800299030f20714d3a52ecf26ecd` |
| `evidence-private/dvs-hold-review-67phetks/request.json` | `cafe70a3b497d7b326b709354581aa2b80a43e7a7668e97e34630b62bde0afef` |
| `evidence-private/dvs-hold-review-67phetks/result.json` | `2551c5c5691229673dd766dfac80f369caf65e6809b55ba978ed5cd8c7c97fb4` |
| `evidence-private/dvs-hold-review-67phetks/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-hold-review-67phetks/start-ns` | `5564a8df4e88919cae0c4888b7dc3b6c5419f9439a04165e26599667034d6aca` |
| `evidence-private/dvs-hold-review-67phetks/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-hold-review-67phetks/stdout` | `9473a516663eb12c710df079a918789c070d9c541f8323e4d1c3a2ca70b3427d` |
| `evidence-private/dvs-hold-review-67phetks/target.py` | `84910ba98deedb69869a9c768d717226812bdc93259c514a65ddc1016783ca06` |
| `evidence-private/dvs-hold-review-67phetks/transport.ps1` | `e52585e37ca9f0bc284c1a9d6129b242b5708ea4c192e2271313f9df530f2c9f` |

## 2026-12-18 15:10~15:12 KST · 수정판 실제 배치와 센서 무전송 READY 112

- 316c351에서 새 앱을 전송하고 기존 설치본과 선택 파일을 보존했다. 승인된 네 소스 외 차이가 없고 커널 0~2322의 보호 표식과 이전 부팅의 저널 지문이 일치했다. 호스트가 POWER 명령을 보내지 않았다.
- 보드의 고정 합성 재생 11.549초, CPU·Mali 18회 일치, 고밀도 8,388,608워드 1.060초에 대기 최대 1개, 최고 49°C, 감시 간격 최대 132.72ms, 센서 전원·CIS·DMA 전이 0건. 독립 대기 화면 검사는 2.389초에 45°C, CRC 0건이다. 실물 이벤트 전송은 다음 부팅에서 확인한다.
- 정지 확인기와 기존·신규 READY 64·112의 전환 조건을 호스트에서 모의했다. 이전 DC 시험 수신증 재생과 종료 검사 거부 33건, 시간 초과 1건을 확인했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `7259495310894753bdc79d383ff389fd132a24f3f2edbfea445b3b2b02772305` |
| `tests/test_dc.py` | `7da2ca662d04c4ce2bf4e43642055dc490afdd30d98d5e1d222e968e3cdfd0a3` |
| `tests/test_shutdown_observer.py` | `01f46f218f23dda521b495d1359a5db4f92726f1913b934f1470dbc3f43919e3` |
| `tools/shutdown_observer.py` | `4fd2e50c6f7f2e13374aa5305eaa9d052cd87ba7ecc86f84a15b78a82cd43e49` |
| `build/hold/dc.log` | `d9ae050bb56f81941b8c93ef0961ecfb61fa0b144626f3435156359953c4d28c` |
| `build/hold/observer.log` | `10e921f94a10220a0c03efb1e12f453f8b0bd4122216e682be37c524b5714b22` |
| `evidence-private/run-hold-prepare-ue0qzk27/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-hold-prepare-ue0qzk27/identity.out` | `a7ca85621587abddde4715d3352013cdf1993c1a3540ecf9de5c0d1ad3f3c476` |
| `evidence-private/run-hold-prepare-ue0qzk27/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-hold-prepare-ue0qzk27/outcome.json` | `1149409b0e419a2241e4ff2907809d1250164248fed8d419500e6e2b12ad1354` |
| `evidence-private/run-hold-prepare-ue0qzk27/revision` | `ba9aaa31a75258598590a57abf5a48233bcecd13a965ab980a20fb35af50cbd1` |
| `evidence-private/run-hold-prepare-ue0qzk27/send.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-hold-prepare-ue0qzk27/send.out` | `9119a61149adcfd083328736b62a778427ba09d5576b3facc45368d4482eec9c` |
| `evidence-private/run-hold-prepare-ue0qzk27/send.py` | `c8e655a3ae265a74b9427e71d9f4eea200950a25f063945c2ca8d0a572f65bac` |
| `evidence-private/run-hold-prepare-ue0qzk27/success.json` | `90604334e02aed4a7a00cf3fef0f42c66a6ae7d97f139e91e9e1c91047fb0484` |
| `evidence-private/dvs-hold-prepare-668zm8dy/request.json` | `9699df1740bb57a52784d164a0bb5e5a8d2f49dca082f61a02da19253eb69009` |
| `evidence-private/dvs-hold-prepare-668zm8dy/result.json` | `bbedd3c8437d0636639c969e11e8825cfb551e174855a1e1e5da96cce38db282` |
| `evidence-private/dvs-hold-prepare-668zm8dy/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-hold-prepare-668zm8dy/start-ns` | `4330d513d38b2945f7d3e4b359dfd82edac479642ebddcda1700dd02441472fd` |
| `evidence-private/dvs-hold-prepare-668zm8dy/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-hold-prepare-668zm8dy/stdout` | `150849031e0089e139c5771ba1f5dfcd23fc32f869b948c095e497dfd0173627` |
| `evidence-private/dvs-hold-prepare-668zm8dy/target.py` | `31283a83d56f962bc0395c241ea7d816cdae2af2d139a5300130406d108f950f` |
| `evidence-private/dvs-hold-prepare-668zm8dy/transport.ps1` | `9e110627186aa09509fea1a7d466fe23ab1fd3766aaa42a4f106bca28f280f5f` |
| `evidence-private/run-confirm-egv8mrl2/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-confirm-egv8mrl2/identity.out` | `51bda06041e01f4bd5ff8ada6b62e8eea71c6c728bdcfc05fae539c2568522c5` |
| `evidence-private/run-confirm-egv8mrl2/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-confirm-egv8mrl2/outcome.json` | `4489f12017a9bd6e7b6afa27e27bed2987822b68c1632cc604813c03b357b7e2` |
| `evidence-private/run-confirm-egv8mrl2/revision` | `ba9aaa31a75258598590a57abf5a48233bcecd13a965ab980a20fb35af50cbd1` |
| `evidence-private/run-confirm-egv8mrl2/success.json` | `d6deb987e8ac0fc5911c68da96f46791fc4b91bb510418414fa9ad5790232409` |
| `evidence-private/dvs-confirm-lesf_io4/request.json` | `e4ee72fab752b25df340356fb5118f7d4ece2d7dc2f8231d971cdc3fd3626bc1` |
| `evidence-private/dvs-confirm-lesf_io4/result.json` | `d5c5447abf0ba3fd02246b1468e32aa90ca15c2ecb0d18e099ab2bb82f52fce8` |
| `evidence-private/dvs-confirm-lesf_io4/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-confirm-lesf_io4/start-ns` | `6894bfaa9860c7f1d9a727be22b5033fd438a61dafc409e56fd3bc1d7b30406f` |
| `evidence-private/dvs-confirm-lesf_io4/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-confirm-lesf_io4/stdout` | `f9e2f20a3b14ae976088977e837df037810c2d9c9dfebdbb6e727e933463f31d` |
| `evidence-private/dvs-confirm-lesf_io4/target.py` | `39a9114d5e57ffc73d82a1b5ea7dd0930ef755b964a7ae99523ada3aca87797b` |
| `evidence-private/dvs-confirm-lesf_io4/transport.ps1` | `d6f045a8646d4d7633e90afe3319acd481531099fdea7e4229c918bbd84f87db` |
| `evidence-private/run-view-ready-9hlb3t_k/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-ready-9hlb3t_k/identity.out` | `960e234f57ec4c2f5c264ce1d5c7406de1dc482800cbae81b7d8691c607e1b20` |
| `evidence-private/run-view-ready-9hlb3t_k/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-ready-9hlb3t_k/revision` | `ba9aaa31a75258598590a57abf5a48233bcecd13a965ab980a20fb35af50cbd1` |
| `evidence-private/run-view-ready-9hlb3t_k/success.json` | `ba9f15f58e187b13643312c6b526e89f2d0af5056f9376af6e65d19b04c9bf2f` |
| `evidence-private/run-view-ready-9hlb3t_k/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-ready-9hlb3t_k/view.out` | `6fceb4e053132b32ee14a2736af6c88e0b9cf285ce600e3244d7349caa9dab53` |
| `evidence-private/run-view-ready-9hlb3t_k/view.py` | `6fcb835d42e3d2bdacabfb2fcd0ccdb0e62f13f8dc8ddb0c1f7b5ef6e1cd6467` |

## 2026-12-18 15:12~15:25 KST · UART 종료와 수정판 전원 기동 LIVE 115

- 0130561에서 첫 수신은 210초 동안 종료 표식 없이 끝났다. 2,234바이트 원문을 보존하고 사용자가 READY 대기를 확인한 뒤 다시 수신했다. 두 번째 기록에는 1562.367774초 동기화부터 1562.804481초 Power down까지 7개 표식이 순서대로 있다. 이어서 J5를 수신 전용으로 열고 사용자가 POWER로 기동했다.
- 부팅 원문 230,938바이트, NUL 6개, 수신기 표준 오류 0바이트다. 앞선 HOLD 부팅과 이번 부팅을 별도 보고서로 뽑았다. `tools/uart_report.py`는 이미 받은 UART 파일만 읽는다. `python3 -IB tests/test_uart_report.py`에서 개인 문자열 비노출, 부팅 순서, 76°C, 지문, 경로와 오류 파일 거부를 확인했다. 부팅 등록과 실물 촬영을 따로 대조했다.
- 52480823에서 무선 뷰어 0→1, 아이콘 집계 115의 시작 원인 power, 11.324초 110쌍부터 71.817초 686쌍까지 증가했다. 화면 표본 5개가 달랐다. J1으로 확인한 31.557초, 300쌍과 38,400행, CRC 0, 표시 880회, GPU 대조 61회, 전체 커널 감시와 최대 표본 간격 144.85ms를 기록했다. 마지막 무선 측정에서 최고 62°C, 대기 최대 1개였다. 보드의 촬영 원본은 수집하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/uart_report.py` | `90ca06f19f3bc3ed6fe31134964614c3aaed524951776434742d11b1dbc4a164` |
| `tests/test_uart_report.py` | `aa6d7ccfd4ca0a8259c3ecab23b7597454a77e2555ab905b7602a0fe12ff160a` |
| `tools/uart_receive.py` | `8a9b59e64aebab3467bf923d35bde05cbb66e62d7c491d721cb906d1d91baba7` |
| `tools/hardware_trial.py` | `cf2d62b81bd9c56a9dbc7cd9334218ec23d83873e2b1b1eca3e1d2f216bd79cf` |
| `tools/shutdown_observer.py` | `4fd2e50c6f7f2e13374aa5305eaa9d052cd87ba7ecc86f84a15b78a82cd43e49` |
| `tools/rollout.py` | `7259495310894753bdc79d383ff389fd132a24f3f2edbfea445b3b2b02772305` |
| `docs/evidence/dvs-hold-20261218.md` | `526b6b2654f3a470536f6dcd3ff47a86e7a3dc1dee50cdc28f8decbad099521a` |
| `docs/evidence/dvs-power-20261218.md` | `b1f670f2f8c6826e4587f8d816a05bf85a4b09a8ef4502ebdc176dc64d2d5f9a` |
| `evidence-private/run-observe-off-4glsagg8/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-4glsagg8/identity.out` | `62388617f153491f9dbe7cd91236e132d0718b0dd953b54ffbf31ce49c809999` |
| `evidence-private/run-observe-off-4glsagg8/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-observe-off-4glsagg8/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-4glsagg8/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-observe-off-4glsagg8/serial.uart` | `eeb42a99e2696466aa4a3ddf744cf37ce7a2cba68d6ec4466479eb05ff7f3533` |
| `evidence-private/run-observe-off-4glsagg8/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-4glsagg8/viewer.out` | `babe318e49b8be769ef17971761e781b8531bc1d43ae8b41db74faffd8a07190` |
| `evidence-private/run-observe-off-4glsagg8/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-observe-off-4glsagg8/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-4glsagg8/wifi.out` | `0f0dd83a3416102ff6f93c9be3a0604f66fdbf584aa2bcf4a976a53af82913ba` |
| `evidence-private/run-observe-off-4glsagg8/wifi.py` | `b613a005b4e4bc4843b12ffb0d78ea980da2cc5390b79af01c075c54c6a95167` |
| `evidence-private/run-observe-off-v9gd6ceq/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-v9gd6ceq/identity.out` | `973c7fbb54999e50f5d53355ecec55e78db8d04f11d191e3b4a825bf87e69a14` |
| `evidence-private/run-observe-off-v9gd6ceq/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-observe-off-v9gd6ceq/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-v9gd6ceq/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-observe-off-v9gd6ceq/serial.uart` | `db70ec8cf08450508bcf8df12232ed262d9ed024a25639d7a55fd4903a15348e` |
| `evidence-private/run-observe-off-v9gd6ceq/success.json` | `d22d7968f42e0c900d18fec3413d4df5e7cfaa58784eadd70c4a79a28671d663` |
| `evidence-private/run-observe-off-v9gd6ceq/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-v9gd6ceq/viewer.out` | `babe318e49b8be769ef17971761e781b8531bc1d43ae8b41db74faffd8a07190` |
| `evidence-private/run-observe-off-v9gd6ceq/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-observe-off-v9gd6ceq/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-v9gd6ceq/wifi.out` | `a57fe27bea93a7c8314e15e06d69c2f46bcb2e551e535c7dd7fdbdad147a63e1` |
| `evidence-private/run-observe-off-v9gd6ceq/wifi.py` | `b613a005b4e4bc4843b12ffb0d78ea980da2cc5390b79af01c075c54c6a95167` |
| `evidence-private/run-listen-boot-r_nfhu2j/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-listen-boot-r_nfhu2j/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-listen-boot-r_nfhu2j/serial.uart` | `83c23cc62a4ec56ccd60d71496732588e2868806b43daeca1ce32cf0e9d5ca7b` |
| `evidence-private/run-icon-sample-klqumdqw/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-klqumdqw/control.out` | `b6966fb7d6dca701effa00ef4a9c396ec9093194c384ab124f43fd5e1afa640b` |
| `evidence-private/run-icon-sample-klqumdqw/control.py` | `9cec526ee2e98039b48411b749334ab0c992c6b91782f11b5092e36cf5c0eac2` |
| `evidence-private/run-icon-sample-klqumdqw/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-klqumdqw/identity.out` | `6381edc12582eadba540d8657447fd939d7ea5b9bb35405b72935fe50f4b4334` |
| `evidence-private/run-icon-sample-klqumdqw/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-klqumdqw/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-icon-sample-klqumdqw/success.json` | `8a54ad34397e976d1afad8841b33def933261eb42887bb31609ba42399ee7b39` |
| `evidence-private/run-view-live-onhbhoyt/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-onhbhoyt/identity.out` | `10b51c0e8440ecb99f09b455f04b0bd3a0a181c3169075f3e6450f012757e52a` |
| `evidence-private/run-view-live-onhbhoyt/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-live-onhbhoyt/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-view-live-onhbhoyt/success.json` | `a7e8fedec921a25587280d88b2973046d8112037aa7c27f9d04932e64a766269` |
| `evidence-private/run-view-live-onhbhoyt/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-live-onhbhoyt/view.out` | `397c7837a180428f555c7cabd44f915beeef62d6a93141fc1b8586c8165c23ff` |
| `evidence-private/run-view-live-onhbhoyt/view.py` | `1ebf2e6804d7f1eed6c606ae48252e55edea999ec0418e888030c005760dae7f` |
| `evidence-private/run-sensor-report-_ji1muh8/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-sensor-report-_ji1muh8/identity.out` | `bfeb1b7d7b35d2eb596c54ad88a47ab6fcb1540578b4a8cd46b6360fe77bf413` |
| `evidence-private/run-sensor-report-_ji1muh8/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-sensor-report-_ji1muh8/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-sensor-report-_ji1muh8/status.json` | `b276d9a7c9486f39d32ef9b4f5b9fdddf08ea80bca6579b2a75eb41ed7cd0e25` |
| `evidence-private/run-sensor-report-_ji1muh8/success.json` | `6fa961e98016c51a67408205673b1bac845c09d87659213f32705185ceb1fd1f` |
| `evidence-private/dvs-report-an9v3kny/request.json` | `51e65b2f70320c5c7a5ba4f82f3b882237299b186de8c958f0e2d2f9d4b16ed4` |
| `evidence-private/dvs-report-an9v3kny/result.json` | `9a9007b804412ef22f048f0011fd631038da11caff1d646c0571c84931bcf2ea` |
| `evidence-private/dvs-report-an9v3kny/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-report-an9v3kny/start-ns` | `a45895fa57beeb45f739bf4346b7ecb462518c33edeb3a3bb4fab1b9814cc69f` |
| `evidence-private/dvs-report-an9v3kny/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-report-an9v3kny/stdout` | `bbaefe092ebd16afbfa1cd4b7c8bb9449d7cdb6f16da5331d8b6f35ef626c534` |
| `evidence-private/dvs-report-an9v3kny/target.py` | `0437c82684e669904c6d1815e3ae268deaf26c2576948da04b649ea661bbbb8c` |
| `evidence-private/dvs-report-an9v3kny/transport.ps1` | `64a39b6348bc94627033d370e08cd959984758dee57134a1748a3aa832a685af` |
| `evidence-private/run-icon-sample-z21u9tab/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-z21u9tab/control.out` | `316bcb91736efac43e013a3a1e95b59262f5bf90a775be0ff42931b7280cfea8` |
| `evidence-private/run-icon-sample-z21u9tab/control.py` | `9cec526ee2e98039b48411b749334ab0c992c6b91782f11b5092e36cf5c0eac2` |
| `evidence-private/run-icon-sample-z21u9tab/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-icon-sample-z21u9tab/identity.out` | `04da98634c40718732d5dd6e8b128be247a617df56268b1592fec209c45c082e` |
| `evidence-private/run-icon-sample-z21u9tab/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-icon-sample-z21u9tab/revision` | `09e217b5cfc2d7b519dd4edd9735ee4c01e62e94946409098b0acfa7c83c8b6d` |
| `evidence-private/run-icon-sample-z21u9tab/success.json` | `f582ea94df5f954ead68b784f43e852aa4bc63672478534e9861ad68af863632` |

## 2026-12-18 15:26~15:27 KST · 유선 촬영 종료 후 DC 단독 전환 검사

- 115 전원 촬영이 정지하면 116, 다음 정상 전원 촬영은 119다. 이전 아이콘 촬영 전용 검사와 구분하고 이전 세대와 7개 종료 표식, 새 뷰어·터널과 입력 증가를 요구한다. `test_dc.py --private`의 새 모의 전환과 거부 12건, 기존 수신증 재생, `test_rollout.py`와 `--check`가 통과했다.
- 이전 모의 재생 묶음과 같은 SHA의 사본이 2개여서 과거 기록 검사가 파일 하나만 기대하다 중단됐다. 모든 원본을 각각 해시 검사하고 사본의 바이트도 대조했다. 1,901개 지문과 설치 26개·재생 16개 항목이 일치했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/dc_check.py` | `56b97b02c4d6b0bd52f21567b051c8cb19dcb8be9638f2b9e8e4b0c2826b058b` |
| `tools/rollout.py` | `593936b4a24b44e824d460675a62fa6f7192da4542737d1404bbad50522975f3` |
| `tests/test_dc.py` | `37f0312c7f7492211c6184cbd20ae90e984cb67a0c09ef0fcfc1690a2e4c12b9` |
| `tests/test_evidence.py` | `763cb62bfc439a36d6090bdeccc2d5d1dd5beafacbff6ca2ad767e667cfe8aa9` |

## 2026-12-18 15:27~15:35 KST · 전원 촬영 115 정상 회수와 수정판의 DC 단독 기동 119

- bbdfa2b에서 사용자의 Stop 후 161.437초, 1,837쌍을 정상 회수했다. 최고 70°C, 대기 최대 11, 표시 4,473회, CPU·GPU 대조 286회, CRC 0, `cooling=false`와 `backlog_pause=false`를 확인했다. SS1 shot mismatch 1건을 계수하고 독립 연속성 검사와 정상 회수를 대조했다. 새 32개 회수 조건까지 가지 않았다.
- USB와 무선의 행 수와 극성·위치·방향 집계가 같았다. 정상 종료 7개 표식 후 J1·J5가 모두 PC에서 사라졌다. 전원 기동 119에서 무선 경로, 보드 USB 미연결, PC 자동 재연결과 실제 계수 159→342쌍, 화면 351→670회, CPU·GPU 28→48회 대조를 확인했다. CRC 0건, 별도 2.411초 화면 검사 최고 62°C였다.
- `python3 -IB tests/test_dc.py --private`로 정지·종료 원문과 시각, 전환 세대, 자동 연결기와 두 기동의 UART 공개본을 다시 대조했다. DC 단독 부팅 자체에는 UART가 없다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/rollout.py` | `593936b4a24b44e824d460675a62fa6f7192da4542737d1404bbad50522975f3` |
| `tools/sensor_report.py` | `459490f02ecf4b60640d7be15b71144019b286f52adc5b83755cf87ea3992d7b` |
| `tools/dc_check.py` | `56b97b02c4d6b0bd52f21567b051c8cb19dcb8be9638f2b9e8e4b0c2826b058b` |
| `tools/shutdown_observer.py` | `4fd2e50c6f7f2e13374aa5305eaa9d052cd87ba7ecc86f84a15b78a82cd43e49` |
| `tests/test_dc.py` | `dd2dc94da810a3c100b6382f82f1e0ffc4cbd521085f08e674d7cdca8faac9f8` |
| `evidence-private/run-view-stopped-cicn1wpx/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-cicn1wpx/identity.out` | `d9fe22b0fb345f9e5ea6f0ba9e16da3c2d03c23f745593163b9132a51d1c88ff` |
| `evidence-private/run-view-stopped-cicn1wpx/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-view-stopped-cicn1wpx/revision` | `45d7f548b8b7cecbba493978c162f5cdb40a53a1e677645d591ca656f7d7061c` |
| `evidence-private/run-view-stopped-cicn1wpx/success.json` | `064903e0445abd425d91e16f30162e9307c7bb56e7113b8021658e9b3247b7d0` |
| `evidence-private/run-view-stopped-cicn1wpx/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-view-stopped-cicn1wpx/view.out` | `5e6d4d54c1a4bda3057682b8d4e807940c912fb023dcb8619d0a37da62e2d001` |
| `evidence-private/run-view-stopped-cicn1wpx/view.py` | `beeb2ce3fd3d3bdaf26e1c1aff9c6bac8b7309c0b4be3cb0df3eacb71c7655af` |
| `evidence-private/run-sensor-report-15paxkrd/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-sensor-report-15paxkrd/identity.out` | `06f83f68748ca4093bca74577dc69d553f1f9502334a361a3739b6e8901d649e` |
| `evidence-private/run-sensor-report-15paxkrd/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-sensor-report-15paxkrd/revision` | `45d7f548b8b7cecbba493978c162f5cdb40a53a1e677645d591ca656f7d7061c` |
| `evidence-private/run-sensor-report-15paxkrd/status.json` | `effec021c6f729f2e2fe4de4332201701bd189b541f95af6f314d9bddd912efc` |
| `evidence-private/run-sensor-report-15paxkrd/success.json` | `daa717572750d9d6f37135096c47d9c764c75c0dea3a3cf9793e1327e3823813` |
| `evidence-private/dvs-report-chjg6lie/request.json` | `ca8a54b8f041d6887cd87a884ae0542a3b8d8bfb2271863d6f746a1ba186618c` |
| `evidence-private/dvs-report-chjg6lie/result.json` | `f50d4024b4971e13696bdb452585bd1dde8c77d55ad7f5e801d0855b2846e5dd` |
| `evidence-private/dvs-report-chjg6lie/returncode` | `5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9` |
| `evidence-private/dvs-report-chjg6lie/start-ns` | `38fba56b8a230bdd9337f94f1b0f17f9794ad95eb0281e0e69e042e2f14fa771` |
| `evidence-private/dvs-report-chjg6lie/stderr` | `c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2` |
| `evidence-private/dvs-report-chjg6lie/stdout` | `1a29505654412cfd6059e4f3ac5092094e9caf90dd94f9f4e6c8eb09429017b4` |
| `evidence-private/dvs-report-chjg6lie/target.py` | `0437c82684e669904c6d1815e3ae268deaf26c2576948da04b649ea661bbbb8c` |
| `evidence-private/dvs-report-chjg6lie/transport.ps1` | `64a39b6348bc94627033d370e08cd959984758dee57134a1748a3aa832a685af` |
| `evidence-private/run-dc-preflight-4hv2ot3n/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-preflight-4hv2ot3n/identity.out` | `682bba935f62eecfd50d72fd0b03736685a6bb4584513f077cd8c2fe8eae159f` |
| `evidence-private/run-dc-preflight-4hv2ot3n/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-dc-preflight-4hv2ot3n/revision` | `45d7f548b8b7cecbba493978c162f5cdb40a53a1e677645d591ca656f7d7061c` |
| `evidence-private/run-dc-preflight-4hv2ot3n/success.json` | `1d72aa1f97183f6384605345cd384e761c8e263f93ee5c4774a24ed4cf4e6f20` |
| `evidence-private/run-dc-preflight-4hv2ot3n/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-preflight-4hv2ot3n/viewer.out` | `a254b2d40932ef6cd7ea956dc0e47c3d588a20570c7441442aef050e25a95915` |
| `evidence-private/run-dc-preflight-4hv2ot3n/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-dc-preflight-4hv2ot3n/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-preflight-4hv2ot3n/wifi.out` | `35175a5e8bcab181c635f2e8ee9bc8d7420cff7b1d9d9dc09a477adcfd302f1b` |
| `evidence-private/run-dc-preflight-4hv2ot3n/wifi.py` | `4c445d30a50a42fa335ff6850f17535dfa7bc45f7c7fb0e060a43c20748ac8f6` |
| `evidence-private/run-observe-off-1d2furn8/control.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1d2furn8/control.out` | `d1f794f74386bc091a71cb6caf4d905f02150b8a154c919654cf56a0733197bd` |
| `evidence-private/run-observe-off-1d2furn8/control.py` | `53cda6ee65c9b850329c98ed204889a929029ec9f30cdd6e23273c20c009b84f` |
| `evidence-private/run-observe-off-1d2furn8/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1d2furn8/identity.out` | `ec1fc860f46cde26dfa0d1e4e138ab045984dc8923d2c70af0d0ffb08526d717` |
| `evidence-private/run-observe-off-1d2furn8/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-observe-off-1d2furn8/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-observe-off-1d2furn8/revision` | `45d7f548b8b7cecbba493978c162f5cdb40a53a1e677645d591ca656f7d7061c` |
| `evidence-private/run-observe-off-1d2furn8/serial.uart` | `12d4f5785ea7598260c54f322ac4b10961d0a9eb97281c1380b58823ce5e24b6` |
| `evidence-private/run-observe-off-1d2furn8/success.json` | `fbbb36879d57efc7e2de53fd40b403c86ea25bae5b6676bb6b0ad432a92d36f6` |
| `evidence-private/run-dc-live-x6l7ai23/identity.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-x6l7ai23/identity.out` | `2f53b423c1a6c75e4eb2cc06ec87fe06620caf02509442c372c054a844a96ede` |
| `evidence-private/run-dc-live-x6l7ai23/identity.py` | `744404a26042463ae9c1dbcec703158c4d4bb0e0c17a4f6d605808bdbe4c5935` |
| `evidence-private/run-dc-live-x6l7ai23/revision` | `45d7f548b8b7cecbba493978c162f5cdb40a53a1e677645d591ca656f7d7061c` |
| `evidence-private/run-dc-live-x6l7ai23/success.json` | `94db31d847715f795a9c8a01c86d0436cc065e002e91913435616dd26c0ea648` |
| `evidence-private/run-dc-live-x6l7ai23/view.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-x6l7ai23/view.out` | `dff98cd6d6ba420ad85def4b52d0a6b5dd6504072725501ded0af9c6c62e720c` |
| `evidence-private/run-dc-live-x6l7ai23/view.py` | `c618565e04cff0f27ace6d4261a4756dd9615f61d7dae058ab6240ed550301a0` |
| `evidence-private/run-dc-live-x6l7ai23/viewer.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-x6l7ai23/viewer.out` | `11e037a3b605ec226d3481c1dda2f58d06dc287e7ab786068dea39537d3bf8d0` |
| `evidence-private/run-dc-live-x6l7ai23/viewer.ps1` | `cc20e8f4e7a9af472667859e5660229b561f3778d5225bd366769a10cdf673c6` |
| `evidence-private/run-dc-live-x6l7ai23/wifi-end.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-x6l7ai23/wifi-end.out` | `daf617899df6a8039ecbdb34200fe918d39a15a4faa6a43078572a28a84a610c` |
| `evidence-private/run-dc-live-x6l7ai23/wifi-end.py` | `d1ecb737b577ccc6459acecf2b2a0795da91086c3414703776881e46ef20020d` |
| `evidence-private/run-dc-live-x6l7ai23/wifi.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-dc-live-x6l7ai23/wifi.out` | `2adb439430be4d8e21418af249d4eae0ff9e6c1287f22d93205aed70772cc80e` |
| `evidence-private/run-dc-live-x6l7ai23/wifi.py` | `d1ecb737b577ccc6459acecf2b2a0795da91086c3414703776881e46ef20020d` |

## 2026-12-18 15:36~15:40 KST · 부팅 덤프 없이 앱과 재생 묶음 재현

- 고정한 플랫폼 소스 6개와 승인된 모듈 3개, 분리형 DTB를 사용했다. 부팅 원본과 복귀본 검사가 필요한 배치 경로는 유지했다. C 소스 4개를 AArch64 GCC 13.3으로 다시 빌드하고 합성 입력을 재생성했다.
- 1차 조립 후 ZIP 구조와 모드, 파일별 지문, 완성본 다시 읽기를 추가했다. `tests/test_release_app.py --delivery build/delivery-ez3tarhi`, `cmp` 3건과 `tests/test_rollout.py`가 통과했다. 두 번 생성한 ZIP 모두 실물 대조 기준과 같다. 케이블·실물 보드·네트워크 입력은 사용하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/bundle.py` | `1d44cced0a658419243d9f307323fb683998f14f53d1525f5593c7bbe508ef07` |
| `tools/release_app.py` | `f611bacf98185591d93bbd0f4c7953c9c5fa403172edffae08a6960d56ee9d96` |
| `tests/test_release_app.py` | `288d7c3c66f990d9a0345faf7284c2d2a828bfaccb357881dc7e16a773556102` |
| `tools/baseline.py` | `3a35502d8fbad6ff78eb55f140873045e2657dc728e776684ef1b5bf4b41b43f` |
| `tools/train_motion.py` | `22c825727ecd5c6c24150a0f179e524801de0da045e42d01ab3fef0db5314de6` |
| `tools/scene.py` | `7b74c031b21bea9f5771b307296201f31bee69e244c92f7758107e04c1f0e89f` |
| `tools/runtime/digits.c` | `62eedca18db6b2aabf529dcc57ecb81f75f41ebc971d06180ef7f1eaee627cb9` |
| `tools/runtime/events.c` | `23a77f644cd70c4275c8340cd585543a37aeb9f1ce0efd180b0d359061d3062c` |
| `tools/runtime/planes.c` | `0b661e8db70b733342aedf7bbec79752f20658ad2f10304024c04e3aa52f7ccc` |
| `tools/runtime/track.c` | `464b64e44c9814e3a46b46ff344548a1e360964f8b2b6bed1c971c54751d8fe5` |
| `tools/runtime/motion.json` | `204455106cb59d3a916557ac521c1e9e215cee827031f0205f84190c361e1199` |
| `build/kit-check-9l0s2day/events.so` | `1216dbda785151326d9d1c1cb9587b2f1e823238aef65dd5cc751e060f13fa82` |
| `build/kit-check-9l0s2day/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |
| `build/delivery-arker5c9/events.so` | `1216dbda785151326d9d1c1cb9587b2f1e823238aef65dd5cc751e060f13fa82` |
| `build/delivery-arker5c9/install.zip` | `ef7b6d5d4e5eb81de37640130f39f4a49bdfac02d97851bba0ba32bad1342ed7` |
| `build/delivery-arker5c9/receipts.json` | `e6d718da4b861de91e400e8e7644be99a82cdb6873a2059b1f5e4934ddba7f6d` |
| `build/delivery-arker5c9/replay.zip` | `6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983` |
| `build/delivery-arker5c9/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |
| `build/delivery-ez3tarhi/events.so` | `1216dbda785151326d9d1c1cb9587b2f1e823238aef65dd5cc751e060f13fa82` |
| `build/delivery-ez3tarhi/install.zip` | `ef7b6d5d4e5eb81de37640130f39f4a49bdfac02d97851bba0ba32bad1342ed7` |
| `build/delivery-ez3tarhi/receipts.json` | `e6d718da4b861de91e400e8e7644be99a82cdb6873a2059b1f5e4934ddba7f6d` |
| `build/delivery-ez3tarhi/replay.zip` | `6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983` |
| `build/delivery-ez3tarhi/samples.gz` | `3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5` |
| `build/driver-6js411ip/modules.json` | `feb0e73dfd8586ca43abc7e3e6f1fb5f64f5240640bc65d470472a5024ba2e8e` |
| `build/driver-6js411ip/e850-dvs-ports.ko` | `ddda6b37841b042ec2d60195ca7df9455b800c8f81ccc4fe5a8502b6e321bbd1` |
| `build/driver-6js411ip/fimc-is.ko` | `c21790689e8f68325376f8d903fffdd70a8e21cf418a921d67ffc8b2f9b7cafe` |
| `build/driver-6js411ip/is-cis-s5krc1s.ko` | `cf1b63c4b3d41ea3c84f7bc456a3908a156e22c47e42290651b059cb26d1f99d` |
| `build/driver-6js411ip/ports.dtb` | `3367578bdbf5843861af19d22320011261f5dc3e2b25265cde857d8c26110a99` |

## 2026-12-18 15:42~15:50 KST · 시간순 UART 2455줄과 수신 종료 조건 수정

- 기존 수신 16건 중 수정판 원본은 230,938바이트다. CRLF 2,450개와 단독 CR 5개, NUL 6개, ANSI 지우기 5개, 탭 21개를 확인했다. 개인용 텍스트 230,887바이트와 별도 식별 정보 제거본 모두 원본 순서 2,455줄과 커널 시각 2,417개를 보존했다. 정리본은 손실된 내용을 복원한 파일이 아니다. 이후 세션의 집계와 종료 기록을 붙이지 않았다.
- `test_uart_stream.py --private`, `test_uart_report.py`, `test_rollout.py`, `test_shutdown_observer.py`, `test_dc.py --private`, `rollout.py --check`를 통과했다. 원본 끝에서 중단된 실제 사례와 커널 시각·순서·큐 조건이 맞는 합성 추가 표식을 구분한다. 대기 시각 169초, 분할 수신, 기동 이후 56초 초과, 전송 없음, 초과 입력과 다른 원문의 공개 거부를 확인했다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/uart_text.py` | `f73b109071cc9fd5356667301c59d5c125118b73fc92d2d71bb25f5c003d4bdc` |
| `tools/uart_report.py` | `da62aeac8d0ec9bd2b433074fa07636ed17e9784963a6663c9a6529b522d43f2` |
| `tools/hardware_trial.py` | `8c6af6379dd95667bd39110e5035b77096e5944a5a19db99e798a93804a72b44` |
| `tools/rollout.py` | `86e15587b7ebd2e412325f0b63604b2e3a1317c77f2fab0de9fc02d397a681bd` |
| `tools/uart_receive.py` | `6882e268f62d971f0f682f553fb6578c60e6cfb30ccbf7f49859f73eb8518894` |
| `tests/test_uart_stream.py` | `89ab96adea2c3faf5ae4e6862f390c8a8089d972117266c014e7a566667ba3d3` |
| `docs/evidence/dvs-power-20261218.md` | `cb6c15ebd89523877afa0dfbe3f0a9290338b89abac1958864bed6b53c848a5a` |
| `docs/evidence/dvs-power-20261218.txt` | `643976a79968d26fb498314102975ae5747e0b552d5e8c0eec5d8e87d3b745ff` |
| `evidence-private/UART-20261218-1523/E850-DVS-boot.txt` | `d1e47fef9109ce0e785b78e6ce29b485e982a2df952ba360979f2b11f70983c1` |
| `evidence-private/run-listen-boot-r_nfhu2j/serial.uart` | `83c23cc62a4ec56ccd60d71496732588e2868806b43daeca1ce32cf0e9d5ca7b` |

## 2026-12-18 15:58~15:59 KST · 현장 부팅 수신의 자동 시간 종료 제거

- 56초 제한에 이어 새로 설정했던 170·180초와 DMA 후 15초 자동 종료 역시 늦은 부팅 또는 긴 확인을 끊을 수 있었다. 현장 수신은 로컬 입력으로만 끝내고 FTDI 단선과 과다 입력, 중복 부팅, 표식 누락을 성공에서 제외했다. 다른 진단 모드의 상한은 그대로다.
- `test_uart_stream.py --private`의 모의 시각 390초 U-Boot, 650초 전송, 680초 로컬 종료와 15:23 부분 수신 경계를 확인했다. `test_rollout.py`, `rollout.py --check` 통과. 장비에 쓰지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/hardware_trial.py` | `6717bf8b53a20acd1b5498c8af253c5e7e18b0e340fbfaca118ac68f255f9a9f` |
| `tools/rollout.py` | `0971a5af19386025d4d547e90a805800f2b14efde981ef0ddb1199a21d07ee58` |
| `tools/uart_receive.py` | `74f1417fdc7797254b4659f97b561f74aa62aaaa452602fe35d7595961bfdb89` |
| `tests/test_uart_stream.py` | `5d60cf962b583b53c713a6a2bfa7ffff5b924a5bbbafcd1d495c1bd856471ef2` |
| `docs/SCRIPT_ENGINEERING_KO.md` | `25c4661c77a5e7fb571faf80738c91a6c03e5cc1f3a3ef11aaf134bbc9abc52d` |

## 2026-12-18 16:01~16:19 KST · 전원 기동 123, 종료 124, J5 원문만 2,563줄 발췌

- 사용자가 J1과 J5를 연결하고 POWER로 시작했다. 7de0781의 수신기는 입력 대기 상태에서 U-Boot를 받았다. 영상이 잘 보인다는 답을 종료 동의로 잘못 판단해 첫 수신을 닫았다. FTDI 수신기는 두 구간 모두 종료 코드 0, 오류 0바이트다. 두 외부 제어기 판정은 각각 J5 DMA 표식 부재와 종료 구간의 U-Boot 부재 때문에 실패했다. 두 파일을 하나의 연속 수신으로 인정하지 않는다.
- 동일 부팅 e7f6efa8의 독립 dmesg 두 기록은 1,971줄이 겹쳤다. 첫 기록과 J5의 시각·내용 비교에서 공백을 정규화하면 1,826줄이 일치했다. 이 비교는 읽기용 분석이다. 수신 원본에는 다른 자료를 추가하지 않는다. 센서의 콘솔 레벨 조정은 8→5→8이며 보드의 커널 기록과 보호 감시는 유지된다. 별도 USB 보고의 LIVE 123, STOPPED 124, CSI CRC 0, 마지막 1,971쌍과 클록, 포트, 보호, Mali 348회, 대기 검사와 시스템 종료는 [별도 기록](evidence/dvs-session-20261218.md)에 구분했다.
- 정상 정지 이후 사용자가 Power Off를 선택했다. 이전의 독립 가동 시간과 실제 시각 범위를 대조해 동기화부터 Power down까지 일곱 종료 표식을 확인했다. J1 소실 이후에도 PC 수신기 읽은 바이트 수가 3회 연속 일정할 때까지 J5를 유지했다. 454.199222초 전원 칩 출력은 상태값 앞의 NUL에서 끊겼다. 이 줄을 완성하지 않았다. 보조 CPU 정지 지연과 오프라인 CPU 배정 경고를 남겼다. 읽기 전용 커널 트리에서 확인한 smp.c SHA-256 2e7b6c068ecb83c2efc950b7ef3d652bcda07b28fb87e55ab36181c87b796054, sched/core.c 6d63340a039889b6e32b92cfed41de32efe4ab72847743bd1b1569d6106feeb8, exynos-reboot.c ad86713711baf863e5460e44641614944490e701a1a0c1e67cdf100706647870, s2mpu12-regulator.c 2b4b6bd4ca26b8050e995169c44dbddaa555f65afce7910e0ba23bc31c52d87c.
- 사용자가 요청한 J5 원문 발췌는 `UART.txt` 하나다. 245,917바이트에서 온전한 240,507바이트를 선택했다. `uart_extract.py --check`와 `test_uart_extract.py --private`로 모든 출력 줄이 원문 바이트와 순서까지 같은지 대조했다. `test_uart_stream.py --private`, `test_shutdown_observer.py`, `test_rollout.py`, `rollout.py --check`도 통과했다. 이후 현장 수신기가 전원 칩 표식 전의 finish를 거부하고 cancel을 실패로 보존하게 했다. 두 원본을 붙여 경계만 검사한 모의 시험은 새 실측이 아니다.

| 파일 | SHA-256 |
| --- | --- |
| `tools/uart_extract.py` | `7404bc008128827ca84ac3a633682002fc0446d116c9c8be1827704abf927013` |
| `tests/test_uart_extract.py` | `b5feacccbd37a2545c9fdfc87a6bcdddc59b211dc21dbbda3f26ae165b449e09` |
| `tools/uart_receive.py` | `74f1417fdc7797254b4659f97b561f74aa62aaaa452602fe35d7595961bfdb89` |
| `tools/hardware_trial.py` | `0fc25de96ca848f15c623e2a6256d7cbba0a8a96a38aa5c07f34ebeb7481cb08` |
| `tools/rollout.py` | `45c0b595124354cf10162de9228509dfe4532aff8ed07c0c459ef32467720899` |
| `tools/shutdown_observer.py` | `d0cdd231378fe1be5396de87af8d5dbfd6bffd89a0d0bc5ad472fdb63329daa8` |
| `tools/field_check.py` | `1cf9c5d4be03760ea63f606e9b26861386aa40c556e69ffc97216dda223620da` |
| `tools/sensor_report.py` | `459490f02ecf4b60640d7be15b71144019b286f52adc5b83755cf87ea3992d7b` |
| `tools/runtime/capture.py` | `e2e6c7e3b7c1ea02629081d6c50eb56a5d42539833357c899a35a6cdc2dff779` |
| `docs/evidence/dvs-session-20261218.md` | `c9c0ea4f2c93046f32202568f7bbfcd8f031a80f05994cccfc09cfc2bc3f718c` |
| `evidence-private/run-listen-boot-saybnapi/serial.uart` | `6e168dde3ed62b14ad8c55dcd8b861dc3adfc2fe81345109eaeb04e3832244b6` |
| `evidence-private/run-listen-boot-saybnapi/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-listen-boot-b2gaevag/serial.uart` | `8c14e0da846a526500a88eba83ee9743b4ef6e2e3c414de1c6081873ac01a771` |
| `evidence-private/run-listen-boot-b2gaevag/receiver.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `evidence-private/run-fault-log-l4eqc6gg/fault.out` | `fbc838b7f42ba6891a38dd0769a46ec20eb1d0240ebc3a4cad3b5854b85209d3` |
| `evidence-private/run-fault-log-l4eqc6gg/fault.py` | `f9af07db9c49c04672a067b31da4ec05328e4e2ca2032e6c432b7a34f6154aa1` |
| `evidence-private/run-fault-log-h6h6d4ko/fault.out` | `b9dc646494a57f33d9889427d9ddee85917f934eb2bf9cbfa461649f1f8cd426` |
| `evidence-private/run-fault-log-h6h6d4ko/fault.py` | `f9af07db9c49c04672a067b31da4ec05328e4e2ca2032e6c432b7a34f6154aa1` |
| `evidence-private/run-sensor-report-8stsyt78/status.json` | `1c9129cb81f6bcf6d400198a57b9b48137efcbd5dc2614d1c8f0401fa9947a81` |
| `evidence-private/run-sensor-report-8stsyt78/success.json` | `d11e34c8f538312f28aa5f9e50199252be9c6cc7bd0a6318f7d3fc90c12f0bd5` |
| `evidence-private/run-sensor-report-8stsyt78/identity.out` | `3e1e1e25fb0e920a15a03fd3bdd61f7c2692b5b9616693ae6d08bad620b8a4a8` |
| `evidence-private/run-sensor-report-2wbxsczc/status.json` | `956e525ea95aacfb79e633b3012b00144dcb3e8ee3f3bd4c54e1603d58da8cb3` |
| `evidence-private/run-sensor-report-2wbxsczc/success.json` | `48ecbf719f847d9884945c68fb1bd530ea99fca4989cc63825e4fca275c7f18f` |
| `evidence-private/run-sensor-report-2wbxsczc/identity.out` | `4e46d183e627f64281139328c97bdf95d7bbb6d703b67d0964c73aa1602fd499` |
| `evidence-private/dvs-report-vbwrvz85/target.py` | `0998e20ecd1e6c7d1af408c535444113ea643a65f7889001f1da2237af7dd25d` |
| `evidence-private/dvs-report-vbwrvz85/result.json` | `e40d984ad9b1dee9edab4b330b3b04fe86433e1fedb6e20c9600149c2ee2af31` |
| `evidence-private/dvs-report-xpj5wtjt/target.py` | `0998e20ecd1e6c7d1af408c535444113ea643a65f7889001f1da2237af7dd25d` |
| `evidence-private/dvs-report-xpj5wtjt/result.json` | `2c7027b4b7090412e5a2c3aef2a26fb7b1d44dba1324554d8cdaa1cd0e2b8d60` |
| `evidence-private/run-view-stopped-_7uva1gr/view.out` | `030cfef941e49f2ae4146ab2afbfcaa90ca4bb8976e1e9cbb37d6cf027bc42e0` |
| `evidence-private/run-view-stopped-_7uva1gr/success.json` | `8171799b08182478ba934a2f4ccaa9f3be8f771a74d3349d515dae9f37329b31` |
| `evidence-private/run-view-stopped-_7uva1gr/identity.out` | `13933d20f4d415f8d19afc9b80dcf1fc1618bdd562f9b9cc064529c6e661220a` |
| `evidence-private/UART-20261218-1602/UART.txt` | `b2a76f8b1f9a9476f23afdf4c995b11b0f34bd1ae77130ecf423569edee3262b` |

## 2026-12-18 16:20~17:01 KST · 단안 DVS 전체 이미지와 설치 도구 RC1 검증

- 사용자가 요청한 E850-96 단안 S5KRC1S 설치 파일을 PC에 조립했다. 전원 종료가 확인된 기존 장비를 다시 켜거나 UART·J1에 접속하지 않았다. 현재 장비의 원본 부팅, 카메라 프로필, 등록 키와 네트워크에 변경이 없다. 실물 결과는 [직전 실측](evidence/dvs-session-20261218.md)에 있다. 이번 단계는 호스트 검사다.
- [전체 이미지 안내](IMAGE_KO.md)와 [입력별 범위](RELEASE_COMPOSITION_KO.md#신규-설치-파일의-검증-범위)를 만들었다. 플랫폼 `74bba0b3289ffc761673adaab732f4a1a10777a5`의 시작 코드와 `1a45db460698ed6c4a86940dac5a5ef1b62e8e1d`의 조립 코드를 GitHub와 로컬 Git에서 대조했다. 객체 식별자는 각각 `3b7fe740f5d9833be60367fc96e81932570127e4`, `8dfbfcb18617434c3018e251ac88e95a985b0f0a`다. 조립기 SHA-256은 `5e6641b18af701357624018dae177e9b33667f98e2c3cbf311e7cc08ae5d0386`, 입력 준비 도구는 `77756c03553a32861c3c114fed135dfdf29c5057279300c736a9a1178242d8a6`이다. 커널은 통합 Git 트리 `1a3d5e983757d00303d82518f5b0b3ca4d568fe9`의 사본 인덱스를 사용했다. 참조 프로젝트와 빌드 트리에 쓰지 않았다.
- 오프라인 입력 401개와 Debian 패키지 375개, 트리 29,620건을 대조했다. Debian tar의 SHA-256은 `953febac3bdfc674424017b14c037d188c55abee7cd176f289f91f39bf6f5139`, 직접 보유한 Arm 입력은 `c41b6aec84a583d660ad84cbaad6080ea7b1ca687c5eec03e7fab874a2705186`이다. 플랫폼 77개 모듈의 적재 경로, Wi-Fi 6개, 공통 계획 19개, DVS 모듈별 버전 있는 참조 심볼 25·306·20개, 별도 DTB의 GPIO와 보드 연결을 확인했다. 커널과 초기 RAM 파일 및 보드 DTB는 새 이미지별로 다시 대조했다. 설치된 원본에는 별도 계정 등록이 필요하다.
- 첫 조립기 SHA-256 `a194325f17d78e78f733505fa420d0cf256fff7b57d66b465fd07bb63568c0c6`와 등록 템플릿 `8af23507c67a2a466fec68705e9c148b65e773984e9262830b71e3d93872ea66`으로 만든 16:30 시험 원본은 `247e564c9e71328f6a40a02c62cd754d659d1bb8d2fce896d703a03c193e815f`다. 이 ext4에서만 읽어 다시 만든 simg가 `64656e589831e442122a39496de3c4816d50bbdec262f90343d03e61329e3e46`로 일치했다. 첫 원본과 재생성 결과의 이미지 2개, U-Boot 설정 2개, Windows 스크립트 2개와 파일시스템 검사 출력이 같았다. 다음 단계에서는 과거 장비의 기본 경로와 잘못된 검증기 표시명을 제거하고, 초기 등록의 로컬 단말·서로 다른 화면 증거·최신 대기 상태 확인을 추가했다.
- 후보 ZIP을 새 디렉터리에 풀어 `tools/install_kit.py`로 새 Linux를 조립했다. 드라이버 다섯 파일만 다른 개인 폴더에 넣어 상대 경로로 호출할 때 `ValueError: source path`가 발생했다. 원인은 `Path.absolute()`가 남긴 상위 경로였다. 정규화와 실제 경로 일치를 모두 요구하도록 고쳤다. 공개 도구 최종본에서 이 다섯 파일로 다시 만든 앱과 재생 ZIP은 실제 배치 당시의 두 파일과 각각 바이트가 같았다. 모의 거부 7개와 ZIP 역할 검사를 통과했다. 배포 후보와 최종본의 이미지 조립기·최초 등록 코드·운용 소스는 모두 같은 바이트이고 호스트 경로, 검사·복원·압축과 안내만 보완했다.
- `e2fsck -fn`의 5단계와 debugfs 읽기 검사를 통과했다. 최종 ext4는 3,221,225,472 B, SHA-256 `ae64644970eaca0f69aba8aebc868f365e1ca6b5b15a321c73a18a74fff71ff6`, simg는 1,061,021,496 B, SHA-256 `ca24cde24897de62e98e9f9da047f6014dbfbc4a65bf4ec40b593fdbdfee4279`다. 127개 sparse 청크의 전체 기록 범위와 역변환 후 SHA-256, 16 MiB 단위 192개 PC 참조 CRC를 대조했다. 실제 eMMC를 읽은 결과가 아니다. 등록 전에는 선택 파일과 자동 시작 링크가 없다. 최초 상태에서 개인 키·Wi-Fi 설정·기기 ID 부재를 확인했다.
- 새 이미지의 DVS 목록 SHA-256은 `1ce62dac762bc6630434e2f983902a0527cd15989b52bdabfc7ca3c2ba62b1e7`이다. 두 생성본 사이 운용 목록의 차이는 새 initramfs 지문을 넣은 장치 검사와 플랫폼 표뿐이다. 최종 트리에서 설치 목록 573개와 플랫폼 지문 39개, systemd 유닛 6개를 대조했다. 이미지 내 ARM64 Python 3.11, Tk 8.6과 C 해독기를 QEMU로 실행했다. 생성 데이터 버퍼 183개, 60 ms 분석 창 192개, 추론 56회, 범주 8개가 기준과 일치했다. 모의 등록에서 잘못된 증거와 보호 경계 21건을 거부했다. 실물 GPU·화면 및 실제 센서 실행은 이 호스트 시험에 포함하지 않았다.
- 최초 대용량 압축과 병행 검사에서 프로세스가 종료 코드 143으로 중단됐다. 원인은 확정하지 않았다. 출력 중이던 `.partial`은 사용하지 않았다. 완성된 원본의 해시와 설치 트리 검사를 독립적으로 마친 후 최종 ZIP의 `--pack`을 실행했다. 개인 ZIP은 829,776,095 B, SHA-256 `02def0d7aded93c9b2eeb38159f06743131c3d0d813a713ec84f792ea498a891`다. 스트리밍 입력과 ZIP 내부 16개 항목을 확인했다. 압축 해제 후 후속 검사도 143으로 중단되어 별도로 `sha256sum -c`와 `cmp`로 모든 파일·표·안내서를 대조했다. 초기 암호는 해당 빌드와 일치하는 비공개 경로 한 곳에 분리했다.
- GitHub 배포물에는 조립 코드와 문서·시험 및 검증표 41개만 넣었다. `E850-DVS-installer.zip`은 137,119 B, SHA-256 `578dcbb1949676bde43131410af996fe97d343f85e6bcacf8f656576eb095c5d`다. 실험 제어기의 실행부는 제외하고 기준 ZIP과 목록 검증용 상수만 넣었다. 내부 참조와 Git의 등록된 소스, 검증표에 대해 검사하고 변형 2건을 거부했다. 원문 UART와 개인 키, 비밀번호, 설치 이미지, 강의 파일과 배포 제한 입력은 게시하지 않는다.
- 최종 배포용 폴더에서 `tools/from_ext4.py`를 별도 해시 인자 없이 최종 PC 원본에 실행했다. ext4와 simg, Windows 접속 파일 2개, U-Boot 설정 2개, 참조 검증기 2개와 e2fsck 로그 9개가 동일했다. 최초 암호를 복원하거나 생성하지 않았다. [배포물 회귀 검사](../tests/test_release_kit.py)는 Git 인덱스와 같은 버전의 소스 목록을 대조한다.

| 파일 | SHA-256 |
| --- | --- |
| `README.md` | `f32201b052367fad95288afcd622de0b768f971253b3f8027c4a9894597abf00` |
| `docs/INSTALL_KO.md` | `e097401606c988fb6f4236ea7462053af2f97a5cbbaa0d11ed433b09342982d1` |
| `docs/IMAGE_KO.md` | `4fad448fbe056f63c23ee8f597c6ea5dc915afa5b912fa06bfe0688d7d849678` |
| `docs/RELEASE_COMPOSITION_KO.md` | `86f01a9ca139e3353bb1dc5f270214a08b705996fdfc7a7ef3121e776f8093cc` |
| `docs/START_HERE_KO.md` | `6623bd5ec2486215f5a23ef6069316fc1834cdc16a2829c39653839f904c5002` |
| `docs/SCRIPT_ENGINEERING_KO.md` | `315ba519a0328efc38f1b1c950941a8f3fabbc207758b279b4ba6223c5868247` |
| `tools/from_ext4.py` | `6bb9985f38a2c11203cb8d9926cc6161a5301899c8d73f682da0bddea314b657` |
| `tools/image_setup.py` | `ffb54e4b23b9aa06044ae8c9e940672143f900bef4bb5a93a0fdd3763cfbd4a6` |
| `tools/install_kit.py` | `7bbc1c625acdabbda93e34788bc6be75b2696061477f4d157f7a7a4d93c60b3c` |
| `tools/release_app.py` | `83a66434de6185e374ae835078b975c518608ca00f5c32fee72c1a79b7af1efd` |
| `tools/release_image.py` | `1c7d4ef99dac5d5363c5b8b599fedc8d16b161dd94b0fbd1f468348cb7f6e1b3` |
| `tools/release_kit.py` | `d9a8995d1838a8362b51c4ded27ec37b3e5f51bf926c2452be0124ff2727d86d` |
| `tests/test_release_app.py` | `c8e0f953807d5e6f7d5d6989e54827504efdef522f357e3c8849a487289441f1` |
| `tests/test_release_image.py` | `d29e76506319aefb59acec651b24f814265ab4778520ae73bcb5a86f07866fc4` |
| `tests/test_release_kit.py` | `9a376645fd8d81227ca9cb21e8570d0aa30523ed18c25f10d33e995dfd88d238` |
| `tests/image_replay.py` | `9fa12dea9d2b5008a86ccbf6d2388db3a460b1bc9a4b8768220f64a1094eb2bb` |
| `build/dvs-linux-uv2q41q_/e850-dvs/SHA256SUMS` | `08afe708b31602d1cd7917b19780fe89e983a2a7bc8efd8be4e591aa2e0c7b25` |
| `build/dvs-linux-uv2q41q_/e850-dvs/build.json` | `dfb1f38d2321a02cf68bd27436c8d2ab9abb578af2833dac3562376f5f3e51ff` |
| `build/from-ext4-orplg4jk/e850-dvs/SHA256SUMS` | `9df42926a798c63cbb4d4a1ae1d5d69814031f1ee72a07c1428c44d1f8844459` |
| `build/github-installer-w6qt47is/E850-DVS-installer.zip` | `84f02a1b465d3b1ce10fedc938c265557876b3e44a57b25c6ad8d180cfc00ec3` |
| `build/github-installer-za9__rj9/E850-DVS-installer.zip` | `578dcbb1949676bde43131410af996fe97d343f85e6bcacf8f656576eb095c5d` |
| `build/github-installer-za9__rj9/E850-DVS-installer.zip.sha256` | `48c550d8a71e28460264c2d45ef3b8755e37c32b2db11c77408c16b645ead0c1` |
| `build/github-installer-za9__rj9/release.md` | `98422074bafde91cf88b6b5534ae29c51361fdbc124321e7cd54884c6c0b5555` |
| `build/github-installer-za9__rj9/E850-DVS-installer/build/delivery-hfh9d45t/install.zip` | `ef7b6d5d4e5eb81de37640130f39f4a49bdfac02d97851bba0ba32bad1342ed7` |
| `build/github-installer-za9__rj9/E850-DVS-installer/build/delivery-hfh9d45t/replay.zip` | `6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983` |
| `build/github-installer-za9__rj9/E850-DVS-installer/build/delivery-hfh9d45t/receipts.json` | `e6d718da4b861de91e400e8e7644be99a82cdb6873a2059b1f5e4934ddba7f6d` |
| `build/E850-DVS-20261218/E850-DVS-private.zip.sha256` | `d900768b7867f1fdbb3be3dbf01f915e326129d071b79be04d67b66ff0cc62da` |
| `build/E850-DVS-20261218/README_KO.md` | `e92dac86f57126f6c50689a0e7f96e01150c0c6626580241cc3b0ad0c7a3ad1f` |
| `build/E850-DVS-20261218/driver.sha256` | `e164380bdefe2e757f25a3112abe55da8aa2f5e41ea1e1784fd921c3dead0577` |
| `build/E850-DVS-20261218/e850-dvs/SHA256SUMS` | `bc36a233f627b3b95c90ebc750ab604b9494259b770de45f6a16a4615aef40f2` |
| `build/E850-DVS-20261218/e850-dvs/build.json` | `06eaeaf2389e4aa98a748e1fad5737e7fbc0ca116a613815784027f65c5b69b5` |
| `build/E850-DVS-20261218/e850-dvs/dvs-abi.json` | `d6878f5b621c2308779ec0cfcd471f83b2b67a9106baefbbec0dda22e65f6450` |
| `build/E850-DVS-20261218/e850-dvs/e2fsck.log` | `fbb8aa764084978ade76af90e7c782b561ab9d4128b4c971925df196ffeee9ce` |
| `build/E850-DVS-20261218/e850-dvs/installed-files.json` | `e48824e66b96b49927d72ebe08f832d02867987fc312996455c5b8c2b7440f58` |
| `build/E850-DVS-20261218/e850-dvs/e850-dvs-readback.py` | `0cd9650ee62fc70b0685859ecd4016553f29a85402546a3e8da5378164ffe6c1` |
| `build/E850-DVS-20261218/e850-dvs/e850-prepare-readback.py` | `c197f3a0d6c11004d170265222c254f626b13063124b51d00273c22cd1035b8e` |
| `build/E850-DVS-20261218/e850-dvs/u-boot-boot.txt` | `dbffe712703edc918967326ace1d352e6b8ed2d9549fa2edb17280ab5f9c337d` |
| `build/E850-DVS-20261218/e850-dvs/u-boot-verify.txt` | `774fa50c9448e6d68e3b29101fed623e7750b1782a7ad4e3b54e83f0ba4b1210` |
| `build/github-installer-w6qt47is/E850-DVS-installer/build/dvs-linux-wq83pgwa/.image-d315e4is/readback-xdq2tj0p/rootfs-readback.tsv` | `67330febfdfb2fda15f430c7da1973e6fa008d190aaf7ab0199c388e5ce450b8` |
| `build/github-installer-za9__rj9/E850-DVS-installer/build/from-ext4-prkj_v8z/e850-dvs/SHA256SUMS` | `6e17adbb0084b43ac87baa0c24bb819bb411a63ac706b11fd7195fdf6944adc2` |

## 2026-12-18 17:02~17:07 KST · GitHub RC1 게시와 재다운로드 대조

- GitHub의 [RC1](https://github.com/khi103/e85096-linux-dvs-bringup/releases/tag/dvs-2026.12.18-rc1)은 17:02:44 KST에 게시했다. 릴리스 목록에서 사전 릴리스 상태를 확인하고 GitHub의 태그 해석 결과가 검증한 커밋 `f709d1986aa81eafdeb2945632158f02b1030e6c`과 같은지 확인했다. 이후 main에 게시 결과만 기록한다. 설치 코드나 자산은 바꾸지 않는다.
- `gh release download`로 새 비공개 폴더에 사용자 자산 두 개를 모두 받았다. 원본과 내려받은 ZIP 및 SHA-256 파일에 각각 `cmp`를 실행하고 검증표도 통과했다. [배포 검사](../tests/test_release_kit.py)가 Git 소스, 압축 내부 SHA-256, 경로·권한·링크와 실행부 제외를 확인했다. `RELEASE_KIT_OK 41`, `TAMPER_REJECTED 2`를 확인했다. GitHub ZIP은 137,119 B이고 PC의 개인용 설치 파일은 829,776,095 B다. 비밀값, 개인 이미지와 원문 UART는 게시하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `build/github-readback-qkZZpbES/E850-DVS-installer.zip` | `578dcbb1949676bde43131410af996fe97d343f85e6bcacf8f656576eb095c5d` |
| `build/github-readback-qkZZpbES/E850-DVS-installer.zip.sha256` | `48c550d8a71e28460264c2d45ef3b8755e37c32b2db11c77408c16b645ead0c1` |
| `tests/test_release_kit.py` | `9a376645fd8d81227ca9cb21e8570d0aa30523ed18c25f10d33e995dfd88d238` |

## 2026-12-18 17:14 KST · 설치 도구 정식 릴리스 전환

- 사용자 요청으로 [기존 게시물](https://github.com/khi103/e85096-linux-dvs-bringup/releases/tag/dvs-2026.12.18-rc1)에 `gh release edit`의 `--prerelease=false --latest`를 적용하고 제목과 설명을 갱신했다. `gh release list`에서 `E850-96 단안 DVS 설치 도구 · 2026.12.18`의 상태가 `Pre-release`에서 `Latest`로 바뀐 것을 확인했다. 태그와 대상 커밋 `f709d1986aa81eafdeb2945632158f02b1030e6c`은 유지했다.
- 전환 뒤 `gh release download`로 두 자산을 새 폴더에 받았다. `sha256sum -c`가 통과했고 기존 다운로드본과 각각 `cmp`로 대조해 동일함을 확인했다. 기록한 SHA-256은 전환 전후의 게시 문안 파일과 다운로드 결과에 해당한다. 기존 앱과 재생 ZIP의 동일성은 앞선 재현 시험에서 확인했다. 전체 새 조립본의 루트 UUID와 초기 비밀번호는 새로 생성된다. 새 보드의 기록과 부팅은 미시험이다. 보드와 원본 이미지에는 접근하지 않았다.

| 파일 | SHA-256 |
| --- | --- |
| `build/github-installer-za9__rj9/release.md` | `98422074bafde91cf88b6b5534ae29c51361fdbc124321e7cd54884c6c0b5555` |
| `build/release-stable-lvnkk5z9/release.md` | `04e0197e2400fde01e363a70fa87bef4a8e55f5cacce53163f86f2db00f09eb7` |
| `build/release-stable-lvnkk5z9/download/E850-DVS-installer.zip` | `578dcbb1949676bde43131410af996fe97d343f85e6bcacf8f656576eb095c5d` |
| `build/release-stable-lvnkk5z9/download/E850-DVS-installer.zip.sha256` | `48c550d8a71e28460264c2d45ef3b8755e37c32b2db11c77408c16b645ead0c1` |
| `README.md` | `acbc7841d564719f6e68e37b80f2102f17437540739a54a22b8b681110b21400` |
| `docs/START_HERE_KO.md` | `cfa1a329e34496d26f76af1d9d2d77ea1bca9b46f7ffedfe9bf69beddf60b5aa` |
