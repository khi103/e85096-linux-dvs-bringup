# 단안 자동 시작과 복귀

현재 교체 판정은 [인계 첫 항목](HANDOFF_KO.md)에서 확인한다. 아래는 구현과 검증 방법이다. 합성 재생과 드라이버 등록을 실물 이벤트 시험으로 보고하지 않는다.

## 기존 부팅을 유지하는 방법

U-Boot 기본 환경과 저장 영역, GPT, Image, OV5647 DTB, 초기 RAM 파일과 이전 복귀본을 그대로 사용한다. 별도 DVS DTB의 카메라 부분과 드라이버 세 개를 별도 디렉터리에 둔다. [포트 구성](DRIVER_KO.md)에 따라 커널의 기존 카메라 노드에 OV 센서를 자동 연결하지 않는다. 원래 모듈 자동 적재 금지 두 줄과 실제 바인딩을 모두 대조한다.

[조립기](../tools/bundle.py)는 OV5647의 검증된 초기화 코드에서 로컬 카메라 두 개만 빼고 공통 모듈 19개와 초기 온도 확인, 저장된 부팅 인수, 원본 승인 파일과 TMU 판독기를 유지한다. 시작 지연 중 열 보호를 끄지 않는다. 장치를 다시 시작하거나 전원 종료를 요청하는 동작은 조립기에 없다.

[설치기](../tools/runtime/installer.py)는 다음 경로만 추가한다.

| 경로 | 용도 |
| --- | --- |
| `/opt/e850-dvs` | 실행 파일, 해시 목록, 센서 구성, 모델과 합성 시험 입력 |
| `/var/lib/e850-dvs/selection.json` | 부팅 지문, 묶음 지문, 단계와 전이 횟수 |
| `/run/e850-dvs` | 해당 부팅의 보호 기록, 검사 결과와 대기 신호 |
| `/etc/systemd/system/e850-dvs.service`와 대상 링크 | 플랫폼, 원격 화면, 네트워크와 종료 소켓을 기다리는 앱 |
| 서비스별 `90-e850-dvs.conf` | 초기화와 종료 명령 분리, OV 카메라·아이콘 4개와 HDMI 2개 차단 |

서비스 파일과 전원 종료 프로그램 원본은 유지한다. [systemd의 조건과 추가 설정](https://manpages.debian.org/bookworm/systemd/systemd.unit.5.en.html)에 따라 플랫폼 추가 설정 파일이 있을 때만 DVS를 시작한다. 이 파일은 같은 디렉터리에서 마지막에 이름을 바꿔 적용한다. 원본의 단위 파일 해시 17개와 Wi-Fi 전용 설정 경로를 비교한다. 신규 [서비스](../tools/runtime/e850-dvs.service)는 자동 재시작과 강제 종료를 사용하지 않는다. [서비스 제어](https://manpages.debian.org/bookworm/systemd/systemd.service.5.en.html)와 [실행 디렉터리 및 권한](https://manpages.debian.org/bookworm/systemd/systemd.exec.5.en.html)을 참고한다.

## POWER 전후의 상태

| 단계 | 의미와 다음 조건 |
| --- | --- |
| TRIAL | 기존 OV5647 부팅에 설치했다. 같은 부팅에서는 새 앱을 실행할 수 없다. |
| TESTING | 다음 부팅에서 승인 한 번을 소비한다. LDO32가 꺼진 상태로 DVS 드라이버만 등록한다. I²C 전송, 스트림 시작과 센서 전원 공급을 금지한다. |
| TESTED | 합성 재생과 CPU, GPU, X11 검사를 통과했다. 호스트의 별도 승인을 기다린다. |
| READY | 같은 부팅의 증거와 복구 경로를 대조한 뒤 사용자의 정상 종료를 기다린다. |
| ARMED | 사용자 본인이 Xfce 전원 종료 창에서 확인했다. 종료 완료와 외부 전원 격리는 사용자가 따로 확인한다. |
| STARTING | 새 부팅에서 실물 시작 권한을 한 번 소비한다. 전원·식별·CSI와 최초 버퍼를 검사한다. |
| LIVE | 실물 데이터 검증 기준을 통과해 연속 수신 중이다. |
| STOPPED | 수신 중지와 버퍼 회수, 센서와 전원 정지를 확인했다. 다음 정상 종료 때만 다시 준비한다. |
| FAILED, HOLD | 실패, 중단, 유효하지 않은 다음 부팅이다. 자동 재시도하지 않는다. |

[전환기](../tools/runtime/selector.py)는 로컬 사용자와 토큰, 종료 전후 점검을 기존 종료 프로그램에서 그대로 사용한다. 준비 단계에서 최근 4초 이내의 대기 신호, 묶음 지문, 실제 보호, 장치 소유자, 모듈과 센서 절전을 다시 확인한다. 전원을 정상 종료하는 주체는 사용자다. 셸에서 임의로 단계를 바꾸거나 빠른 전원 차단으로 진행하지 않는다.

복구는 기존 부팅의 TRIAL 상태에서만 새 파일과 디렉터리의 해시와 소유권을 확인한 뒤 별도 이름으로 보존하는 절차를 먼저 시험한다. 다른 부팅이나 실물이 바뀐 뒤에는 기존 OV5647 드라이버로 자동 복귀하지 않는다. 중단 시 마지막 로그와 센서, 실제 급전 상태부터 확인한다.

## PC 조립과 시험

빌드 입력은 [드라이버](DRIVER_KO.md)와 [분석·표시](ANALYSIS_KO.md)의 검증 결과를 사용한다. 커널 빌드, 기존 활성 후보, 이전 RAM 파일, ARM64 공유 라이브러리, 합성 자료, 드라이버 폴더를 각각 지정한다.

```bash
python3 -IB tools/bundle.py --kernel "$KERNEL" --active "$ACTIVE" --rollback "$ROLLBACK" \
  --native "$ARM_LIBRARY" --samples "$SAMPLES" --driver "$DRIVER"
python3 -IB tests/test_selector.py "$DELIVERY"
```

`DELIVERY`는 조립기가 새로 표시한 비공개 디렉터리다. `replay.zip`에는 커널 모듈과 설치기가 없다. `install.zip`은 실습 보드 전용이며 두 묶음 모두 공개하지 않는다. 파일 지문은 `receipts.json`으로 대조한다. PC 시험은 임시 폴더와 [systemd-analyze verify](https://manpages.debian.org/bookworm/systemd/systemd-analyze.1.en.html)를 사용한다. 실제 전원 전환이나 장치 적재 여부는 [실험 이력](EXPERIMENT_LOG.md)에서 따로 확인한다.
