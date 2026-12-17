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
