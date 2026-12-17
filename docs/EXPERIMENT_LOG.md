# DVS 실험 이력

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
