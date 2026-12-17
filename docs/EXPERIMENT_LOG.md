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
