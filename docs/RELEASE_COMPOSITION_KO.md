# 구성과 원본 출처

| 대상 | 기준과 용도 |
| --- | --- |
| 보드 | [96Boards E850-96 매뉴얼](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=9)과 [회로도](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=12)에서 실제 커넥터, CSI와 전원 경로를 대조한다. 센서 어댑터 호환 여부는 별도다. |
| Linux 원본 | [Linaro E850-96 kernel 3b6b9ca5](https://gitlab.com/Linaro/96boards/e850-96/kernel/-/tree/3b6b9ca5103485746684be1921bc01c0c04c8420). Exynos 850 및 Samsung 카메라 드라이버 기반이다. |
| 사용자 보드 | [Linux 카메라 실측 구성](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/release/ov5647/README.md)과 [독립 POWER 시험](https://github.com/khi103/e85096-linux-camera-bringup/blob/74bba0b3289ffc761673adaab732f4a1a10777a5/docs/REPORT_EVIDENCE_KO.md)을 기준으로 공통 플랫폼을 보존한다. |
| 개발 참고 | WSL의 기존 `~/soc-project/e85096-dvs-bringup`은 참고용 포크다. 로컬 기준 `ff875bb8fa31bfece6f6b1e937374761fea31170`의 CN4 연결 가이드, I²C 표기와 CSI 디코더를 대조한다. `/mnt/c/Users/Public/E850-Lecture/`의 DVS 강의 3건도 참고용이다. 최종 소스 취득 경로에서 제외한다. |
| DVS | S5KRC1S 후보, 참고 자료의 7비트 주소는 0x10이다. 기존 OV5647 주소나 다른 세션의 I²C 버스 번호를 재사용하지 않는다. ACK만으로 CHIP_ID나 실제 이벤트 동작을 인정하지 않는다. |

GitHub의 [참고 포크 최신 비교](https://github.com/khi103/e85096-dvs-bringup/compare/ff875bb8fa31bfece6f6b1e937374761fea31170...e514a95b4df96ef0d8406793fbfa10442339886a)에서 교수님 쪽 PR #6 병합을 확인했다. [PLL 시험](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/DVS-PLL-TESTS.md)과 [Pablo 변경](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/modules/s5krc1s-pablo/README.md)은 다른 보드에서 얻은 근거다. 참고 보드의 자동 재시작, 보호 설정 변경, 별도 Wi-Fi 환경은 도입하지 않는다. 사용자의 요청에 따라 양안 자료는 제외한다.

코드·펌웨어·센서 자료의 배포 권리와 변경 근거를 각각 기록한다. 적법하게 공개할 수 없는 입력은 취득 경로와 버전, 공개 가능한 대체 방법을 명시한다. 원본 사진·강의 파일·로컬 빌드 산출물은 배포하지 않는다.

## 신규 설치 파일의 검증 범위

[설치 안내](IMAGE_KO.md)에서 입력에 맞는 절차를 고른다. [설치 도구](../tools/install_kit.py)는 Linux 루트와 개인용 ZIP을 만들고 [원본 복원 도구](../tools/from_ext4.py)는 보유한 Linux 루트에서 전송 파일을 만든다. 두 도구 모두 PC에서 실행하며 연결된 보드에 쓰지 않는다.

| 구성 | 대조한 내용 |
| --- | --- |
| 검증한 기존 앱 | 실물에 배치한 앱과 재생 ZIP의 바이트, 내부 목록, SHA-256을 대조한다. [평가 경로](REPORT_EVIDENCE_KO.md)에 실제 기동과 촬영 결과가 있다. |
| 새 Debian 이미지 | [플랫폼 소스](https://github.com/khi103/e85096-linux-camera-bringup/tree/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d)와 정식 입력으로 Linux를 새로 조립한다. 공통 모듈 19개와 DVS 모듈 3개를 분리한다. 세 부팅 파일은 새로 생성한 값에 고정하고 boot1 대조값은 장비별로 등록한다. |
| 초기 설치 | [최초 등록 코드](../tools/image_setup.py)는 복구 콘솔과 단안 연결, 별도 복구본, 해당 환경 지문, 센서 전원 차단, Wi-Fi 접속과 보호 상태를 확인한다. 초기 선택 기록이 없고 DVS 서비스의 자동 기동도 비활성이다. 승인 전 합성 재생과 실제 센서 기동을 나눈다. |
| PC 검사 | [회귀 시험](../tests/test_release_image.py)은 76°C 경계, 전원·전송 이력 및 GPU 증거 등 21개 이상 상태를 거부하는지 확인한다. [ARM64 시험](../tests/image_replay.py)은 이미지의 Python과 C 해독기로 생성 스트림 183개, 분석 창 192개, 추론 56회와 8개 동작 범주를 대조한다. |
| 별도 장비 | 실제 p24 쓰기 및 192구간 읽기, 초기 로그인과 새 키 등록, 신규 장비에서의 DVS 실물 시험은 미실시다. 기존 정상 장비에 신규 이미지를 덮어쓰지 않는다. |

[GitHub 배포 도구](../tools/release_kit.py)는 선택한 소스·안내서·검사와 SHA-256만 묶는다. 현장 제어기에서 앱 ZIP과 내부 목록을 확인하는 상수만 가져온다. 배포용 ZIP에는 원본 UART, 촬영 데이터, 실험 제어기 실행부, 전용 드라이버와 GPU 바이너리, 초기 암호가 없다. 개인용 ZIP에는 Linux 이미지와 전송 파일이 함께 들어가며 초기 비밀번호는 별도 보관한다.
