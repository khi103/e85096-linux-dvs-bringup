# 이벤트 표시와 분석

## 실제 보드의 합성 재생

![OV5647이 절전 중인 E850-96의 X11에서 합성 걷기 이벤트와 CPU·GPU를 표시한 화면](evidence/dvs-replay-20261217.png)

2026-12-17 23:46 KST, OV5647이 연결된 E850-96의 Xfce 세션에서 [패널](../tools/runtime/panel.py)이 합성 재생 19번째 구간의 앱 내부 766×500 영역만 저장했다. 480×360 극성 지도는 상자 표시 전에 실제 루트 화면에서 읽어 전송한 RGB와 따로 대조했다. 사용자의 다른 창이나 카메라 영상은 저장하지 않았다. 전체 화면의 `REPLAY` 표시는 합성 입력을 뜻한다.

| 확인 항목 | 결과 |
| --- | --- |
| 해독 및 표시 | 183묶음, 23424행, 949704이벤트, 192구간, 11.558초 |
| X11 대조 | 서로 다른 8개 구간 픽셀 일치 |
| 동작 후보 | 추론 56회, 합성 동작 8종 관측 |
| Mali-G52 r0p0 | OpenCL 3.0, GPU 18회, CPU와 전부 일치 |
| 보정 중앙값 | CPU 3.655 ms, GPU 커널 1.469 ms, 전송 포함 GPU 7.488 ms |
| 보호·부하 | 보호 표본 126회, 최고 48°C, GPU 최고 377 MHz |

화면의 GPU 사용률과 주파수는 그 시점의 sysfs 표본이다. 이번 실행에서 사용률 표본은 모두 0%였다. GPU 실행은 장치 파일과 매핑, 명령 완료 코드, 프로파일링 시각과 출력 바이트로 확인했다. 전송 시간까지 포함해 CPU가 기본 표시를 맡았고 GPU로 6개 보정 입력과 12개 재생 구간을 처리했다. 실제 DVS 이벤트 분포, 실제 사람에 대한 정확도와 연속 수신률은 이 결과로 판단할 수 없다.

### DVS 드라이버를 등록한 뒤의 두 번째 보드 시험

2026-12-18 00:06 KST에 같은 합성 입력으로 183묶음과 이벤트 949,704개를 192구간에 걸쳐 11.557초 동안 처리했다. X11 비교 8회와 동작 추론 56회를 확인했다. CPU 198회, GPU 18회 중 양쪽에서 실행한 18회 모두 결과가 같았다. 보정 중앙값은 CPU 3.117 ms, GPU 커널 1.472 ms, 전송 포함 GPU 6.811 ms였다. CPU를 주 경로로 유지했다. GPU 표본 최고치는 7%와 377 MHz였고 보호 표본 135개의 최고 온도는 45°C였다.

센서 전원과 DMA 전이는 없었다. `READY`에서 연산 횟수가 0으로 돌아가는 것은 별도의 대기 창이기 때문이다. 카메라 대기 화면과 두 재생 시험 모두 실물 센서 데이터가 없다.

## CPU와 Mali 연산 비교

[해독기 연결부](../tools/runtime/decoder.py)의 입력은 [128행 수신기](DRIVER_KO.md)에서 얻은 60 ms 구간이다. 원시 패킷 해독과 이웃 검사는 CPU가 담당한다. 결과에는 ON·OFF·필터 통과 수, 2채널 격자와 480×360 극성 지도가 있다. 표시용 밝기와 RGB 변환은 [CPU](../tools/runtime/events.c)와 [OpenCL](../tools/runtime/events.cl)에 각각 구현했다.

1. [전용 프로세스](../tools/runtime/gpu.py)는 설치된 [Arm 사용자 공간 드라이버](https://developer.arm.com/Downloads/-/Mali%20GPUs%20User-Space%20Binary%20Drivers)와 필요한 라이브러리의 파일 지문, 실제 메모리 매핑, Mali 장치 번호·열린 파일과 장치 종류를 확인한다. 프로세스 전용 라이브러리 검색 경로를 쓴다. 전역 설치나 디렉터리 권한 변경은 없다.
2. 6개 입력의 모든 출력 바이트가 같아야 한다. 출력 묶음의 SHA-256도 확인한다. 1회 준비 후 5회 중앙값으로 전체 처리 시간이 짧은 쪽을 선택한다. CPU가 선택돼도 16개 표시 요청마다 한 번씩 양쪽에서 계산해 실시간으로 비교한다. 이때 양쪽이 일치하면 GPU 출력을 쓴다.
3. GPU 처리 시간은 프로세스 간 전송, GPU 입출력과 동기화까지 포함한다. 커널 시간은 [Khronos의 이벤트 시작과 종료 시각](https://github.com/KhronosGroup/OpenCL-Headers/blob/main/CL/cl.h)을 사용한다. 프로세서 사용률과 처리 시간을 섞지 않는다. 절전 시 주파수·사용률이 0으로 읽힐 수 있다.
4. 해독기와 출력의 실패는 제어기로 전파한다. PC의 모의 구현은 배포하지 않는다. 보드에서 실제 OpenCL 성공을 확인하려면 특정 장치, 보호 상태, 작업 완료 코드, 입출력 일치, 자원 해제를 모두 확인해야 한다.

## PC 재현

ARM GPU 강의 자료 중 CPU·GPU 작업 분리와 전송 비용 비교 부분을 참고했다. 자료 원본은 배포하지 않는다. `LLVM`은 드라이버 빌드에서 쓴 clang의 bin 디렉터리다.

```bash
umask 077
mkdir -p build/exercises build/digits
"$LLVM/clang" -target aarch64-linux-gnu -cl-std=CL1.2 -x cl -fsyntax-only \
  -Werror -Wall -Wextra tools/runtime/events.cl
set -e
umask 077
for machine in host arm; do
    if [ "$machine" = host ]; then compiler=gcc; else compiler=aarch64-linux-gnu-gcc; fi
    "$compiler" -fPIC -shared -std=c11 -O3 -Wl,-z,relro,-z,now -Wall -Wextra -Werror \
      tools/runtime/events.c tools/runtime/planes.c tools/runtime/track.c tools/runtime/digits.c -o "build/digits/$machine.so"
done
aarch64-linux-gnu-readelf --version-info build/digits/arm.so | grep 'Name: GLIBC'
mkdir -p build/exercises
gcc -std=c11 -O3 -fPIC -shared -Wl,-z,relro,-z,now -Wall -Wextra -Werror tests/opencl.c -o build/digits/mock.so
python3 -IB tests/test_gpu.py --memory
```

`--memory`는 메시지를 4 KiB씩 조각내 전달한다. 같은 시험을 인자 없이 실행하면 로컬 Unix 소켓 쌍을 사용한다. 두 시험은 OpenCL 호출 규약을 모의 구현한 PC 시험이다.

## GPU의 Active와 작업 수

12월 18일 배포 66f96960부터 `Active`는 최근 측정 구간 중 GPU가 런타임 전원 관리의 활성 상태에 머문 비율이다. 활성 상태에서도 연산을 쉬는 시간이 있다. 첫 측정 전에는 대시가 보인다. 이전 화면의 순간 사용률 수치와 단순 비교할 수 없다. OpenCL이 실제로 일한 횟수는 `GPU jobs`, 실행 시간은 `Kernel`, 전송까지 걸린 시간은 `Total`에서 읽는다. 아래 동작 후보는 CPU에서 계산한다.

## 동작 후보와 독립적인 검사

[분류 코드](../tools/runtime/motion.py)는 60ms마다 다음 세 값을 만든다. 영상 렌더링과 분리해 CPU에서 수행한다. 화면 표시 요청을 생략하더라도 분류 구간 수는 유지된다.

- 3×3 구역은 160×120 격자에서 단일 덩어리의 가중 중심을 사용한다. 상단 왼쪽부터 행을 따라 0~8로 센다. 확대 상태에서도 기준은 전체 화면이다.
- 방향은 연속 네 구간의 중심으로 계산한다. 주축 이동량이 3칸 이상이고 반대 축 이동량의 1.6배 이상이어야 한다. 주축을 따라 두 번 이상 0.5칸 이상 이동하고 역방향 변화가 없어야 한다. 추적을 잃거나 위치가 급변하면 이력을 지운다. 사람의 진행 방향과 이벤트 중심의 이동은 다를 수 있다.
- 극성은 원래 ON과 OFF 합계가 100건 이상일 때 전체의 60% 이상인 쪽을 표시한다. 구역과 방향이 미정이어도 계산한다. 색이나 조도 자체를 재는 수치는 아니다.

[모의 검사](../tests/test_motion.py)는 같은 크기의 덩어리를 상하좌우로 이동하고 아홉 구역, 대각선, 역전, 분리된 두 물체, 소실과 극성 경계값을 대조한다. [실습 방법](FIELD_KO.md#사람이-없어도-가능한-분류-실험)과 [실측값](REPORT_EVIDENCE_KO.md#12월-18일-앱-복구-후-실측)을 참고한다.

추가로 가로 64픽셀, 세로 64픽셀의 영역을 움직이는 합성 RAW8 패킷을 네 방향으로 만들었다. 각 방향에서 이동을 시작한 뒤 첫 세 구간은 이력을 쌓는다. 이후 15구간씩 총 60구간에서 예상 방향이 일치했다. 극성은 방향마다 앞 9구간 ON, 뒤 9구간 OFF로 총 72구간을 대조했다. 실제 장치와 같은 네 구역 병렬 해독 코드와 센서 시각 순환을 거쳤다. 정답이 정해진 단순 입력이므로 실제 환경에서의 정확도를 추정하는 데 사용하지 않는다.

## 동작 후보의 의미

[참고 포크의 사람 동작 설계](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/superpowers/specs/2026-11-07-dvs-person-action-design.md)는 두 극성의 60 ms 누적 격자와 신경망을 사용한다. 이 작업의 입력 크기와 시간 단위도 같다. 확인한 강의 폴더, 참고 소스와 보드의 두 후보 위치에 학습을 마친 ONNX 파일은 없었다. 무작위 가중치를 실제 분류에 쓰지 않는다.

여기서는 [합성 궤적](../tools/scene.py)을 [학습](../tools/train_motion.py)해 얻은 [작은 모델](../tools/runtime/motion.json)을 사용한다. 클래스별로 k-means 중심 6개와 거절 반경을 학습했다. [공간 분석기](../tools/runtime/track.c)는 배경의 중앙값과 사분위 범위로 문턱값을 구하고, 8방향으로 연결된 영역을 찾는다. [시계열 분석](../tools/runtime/motion.py)은 연속한 12구간(720 ms)의 위치·폭·높이·이동 속도 등 19개 특징을 가장 가까운 중심과 비교한다. 후보 간 거리가 비슷하거나 학습 범위를 벗어나면 보류한다. 같은 후보가 세 번 이어졌을 때만 표시한다. 거리 차이는 분류 확률이 아니다.

| 화면의 후보 | 해석 |
| --- | --- |
| Walk, Sit down, Stand up | 수평 이동, 앉기, 일어서기와 비슷한 변화 |
| Bend, Lie down, Fast down | 몸 굽힘, 눕기, 급격한 하강과 비슷한 변화 |
| Wave, Other | 손 흔들기와 비슷한 변화 또는 기타 학습 패턴 |
| Quiet, Multiple, Tracking, Uncertain | 단일한 동작을 판정할 근거가 부족함 |

**합성 학습 시연용이다.** 물체 이동이나 조명 변화도 비슷한 패턴을 만든다. 정지한 사람과 빈 장면을 구분할 수 없다. 카메라 상하 방향과 촬영 거리도 영향을 준다. 실제 사람 인식률은 미측정이다. 급격한 하강과 눕기를 혼동한 시험 사례가 있다. 안전·낙상 경보에 사용하지 않는다.

## 재학습과 검증

위 PC 빌드 후 빈 출력 디렉터리 이름을 사용한다. 합성 예시로 8종을 각각 192번 생성한다. 12구간 모두 추적한 경우만 학습한다. 별도 시드로 기본 시험과 가림·배경 잡음을 더한 시험을 수행한다. 보고할 때는 정답, 보류, 오분류를 따로 센다. `samples.gz`는 실제 사람 영상이 없는 합성 RAW8이다. 보드 재생은 이 파일과 미리 계산한 지문을 사용한다.

```bash
python3 -IB tools/train_motion.py build/my-training
cmp tools/runtime/motion.json build/my-training/motion.json
python3 -IB tests/test_motion.py
gcc -Wall -Wextra -Werror -std=c11 -O2 -g -fsanitize=address,undefined -fno-sanitize-recover=all tests/track.c tools/runtime/track.c -o build/exercises/track
ASAN_OPTIONS=detect_leaks=0 build/exercises/track
aarch64-linux-gnu-gcc -static -Wall -Wextra -Werror -O3 -std=c11 tests/track.c tools/runtime/track.c -o build/exercises/arm-track
qemu-aarch64-static build/exercises/arm-track
```

실물 검증은 주변을 비운 장면, 동의한 한 사람이 한 방향으로 움직이는 장면과 동작별 반복을 구분한다. 장면별 시각 범위와 정답은 출력과 독립적으로 기록한다. 촬영에 동의하지 않은 사람의 원본은 보관하지 않는다. 오탐을 측정할 때 움직임 없는 구간도 포함한다.

## 수신, 표시와 보호 경계

- [보호 제어기](../tools/runtime/protection.py)는 직전 부팅과 일치하는 원본 커널 기록을 확인하고, 실시간 기록의 순번을 이어서 검사한다. 실제 TMU 세 곳과 에뮬레이션 비활성화, CPU 8개와 주파수 정책 2개, PMIC의 OCP·OI·온도 인터럽트, 저장 장치, 이종 카메라 바인딩과 CSI 설정을 확인한다. 76°C 이상 또는 표본 누락, 보호 미확인 시 중단한다. 커널 원문은 실행별 비공개 파일에 최대 4 MiB, 전체 해시와 최근 오류 전후 문맥은 별도로 유지한다.
- [실행부](../tools/runtime/pipeline.py)는 확인된 보드 모드에 따라 재생과 실물 수신을 분리한다. 실물에서는 16쌍 이상, 행·시계·종료·극성·필터와 첫 CSI 순번까지 대조해야 LIVE를 표시한다. 확인이 끝나지 않으면 수신 128쌍 또는 첫 수신 뒤 12초 한도로 중단한다. 화면이 느릴 때는 밀린 표시 요청만 대체한다. 센서 시계열 해독과 분석은 모든 구간에 적용한다.
- [원격 화면](../tools/runtime/panel.py)은 기존 e850 계정의 Xfce에 표시한다. 상단 모드, 극성별 초당 이벤트, 8코어 사용률, CPU·GPU 주파수와 온도, GPU 작업수·시간, 초당 수신 묶음과 표시 횟수를 확인한다. REPLAY는 합성 재생이다. 정지·비활성 구간에 마지막 결과를 남기는 경우 Last로 표시한다. 실물 영상 저장은 하지 않는다.
- 실제 재생 검사는 X11에 표시된 합성 창 안의 그림 부분을 8회 읽어 RGB와 직접 비교한다. 원본을 비공개로 보존하고 개인 정보가 없는 앱 내부 합성 예시만 확인 후 게시한다. PC 모의 화면은 X11 출력이나 보드 연산의 증거가 될 수 없다.

```bash
python3 -IB tests/test_protection.py
python3 -IB tests/test_capture.py
python3 -IB tests/test_pipeline.py build/my-training/samples.gz
```


## 실물 수신에서의 병렬 처리

[캡처 코드](../tools/runtime/capture.py)가 SS1과 VC0의 같은 번호를 확인하고 동기화한 뒤 해석용 사본을 만든다. 영상 장치와 DMA의 소유자는 한 곳이다. [분석 스레드](../tools/runtime/pipeline.py)가 사본을 순서대로 처리하는 동안 수신 스레드는 다음 버퍼를 돌려준다. 사본 64개가 모두 대기 중이면 수신을 중단한다. 표시가 밀릴 때는 이전 표시 요청을 최신 것으로 바꿀 수 있으므로 수신 묶음, 분석 구간, 실제 표시 횟수를 구분한다.

[해석기](../tools/runtime/decoder.py)는 960열을 240열씩 네 구역으로 나눈다. 구역마다 양옆 한 열의 원래 신호 이력을 사용해 경계에서도 3×3 이웃 검사를 유지한다. 소유한 열의 이벤트만 합산한다. 센서 시각과 행, 프레임 순서가 네 구역에서 모두 일치해야 한다. 실물 경로는 30ms마다 480×360 극성 지도를 만들고, 60ms마다 160×120 두 채널 격자를 복원한다. [독립 기준과 비교하는 시험](../tests/test_stream.py)은 구역 결합 결과와 단일 해석의 모든 구간 및 계수를 대조한다.

GPU는 이벤트 지도의 색상을 계산하며 CPU 결과와 주기적으로 비교한다. 보정에서 전송까지 포함한 시간이 짧은 장치를 기본으로 선택한다. 동작 모델은 CPU에서 추론한다. 분류 결과가 Quiet, Tracking, Multiple에 머물면 분류기의 실제 추론 횟수도 별도로 확인한다.

## 보기별로 무엇이 달라지는가

60ms 동안의 원시 이벤트 수, 동작 분석용 2채널 격자와 성능 측정은 보기 선택과 무관하다. 기본 Clean은 마지막 6ms 중 이웃이 있는 신호만 그린다. Raw는 30ms 전체의 극성을 표시하며 이웃 검사를 통과하지 못한 점은 흐리게 보인다. Focus는 3ms 필터 결과의 두 극성을 흰색으로 통일한다. 전체 화면으로 시작하며 Z를 눌러 가운데 240×180을 480×360으로 확대하거나 원래대로 복귀한다. 창 전환 순간에는 앞서 모아 둔 데이터가 한 구간에 섞일 수 있다. 해석기와 표시 사이에는 최대 두 장의 표시 대기가 있다. 실제 갱신율은 view/s에서 확인한다.

[직접 만든 초점표 원본](dvs-focus.svg)과 [출력용 PDF](dvs-focus.pdf)는 36쌍 방사형 무늬, 선폭 4·2·1·0.5mm의 평행선과 인쇄 축척 확인용 50mm 선을 포함한다. 초점 위치를 시각적으로 비교하는 용도다. `--icon-preview`는 현재 앱을 조작하지 않고 보드 계정으로 별도의 숨은 Tk 창에서 합성 흑백 점과 색상, 확대 범위 및 모드 신호만 검사한다. 실물 영상은 읽지 않는다.

## 숫자와 이동 방향

[판독기](../tools/runtime/digits.c)는 60ms 동안 두 극성의 이웃 검사를 통과한 이벤트를 합쳐 네 모서리와 비대칭 점을 찾는다. 점을 기준으로 상하·좌우 반전을 보정한 뒤 일곱 획의 신호를 대조한다. [추적기](../tools/runtime/motion.py)는 최근 5개 관측에 같은 숫자가 3회 이상 있고 마지막 두 관측에 모순이 없을 때 숫자를 표시한다. 이동 방향은 최근 최대 4개 중심 위치에서 주축의 변위를 비교한다. 고정된 영상 재생 순서나 정답은 보드에 들어가지 않는다.

두 판정은 보드 CPU에서 실행한다. 별도 합성 동작 분류기는 M으로 전환해 본다. GPU는 표시 색 변환과 CPU 비교에 쓴다. 숫자별 카운터와 함께 판독한 구간 수는 60ms 단위다. 최근 16개 전환은 구간 번호, 숫자, 방향 번호(좌 0, 우 1, 상 2, 하 3)만 보관한다. 정답 비교 시 연속한 여러 구간을 독립적인 카드 여러 장으로 세지 않는다.

### 기본 영상과 실물 기록 대조

[PC 판정기](../tools/score_cards.py)는 같은 세션의 `--icon-sample` 결과를 시간순으로 받는다. 16개 기록 사이에 겹치는 부분이 없거나 같은 부팅·설치·촬영임을 확인할 수 없으면 계산을 중단한다. 첫 기록에서 각 판독 시각과 예상 순서의 차이를 32초 주기로 환산한다. 경계에서 끊기는 값들은 가까운 주기로 옮기고 중앙값으로 기준 시각을 정한다. 16개 중 최소 12개가 그 시각에서 200ms 이내여야 한다. 다음 40개의 완전한 800ms 구간에 이 값을 고정한다. 같은 구간에 잘못된 판독이 하나라도 있으면 오답으로, 동시 판독 전환이 없으면 미확정으로 센다.

실습 PC에서는 `python3 -IB tools/score_cards.py` 뒤에 수신증 경로들을 시간순으로 지정한다. [모의 시험](../tests/test_card_score.py)은 `python3 -IB tests/test_card_score.py`로 실행한다. 원본을 보존한 PC에서만 `--private`로 [실물 대조](REPORT_EVIDENCE_KO.md#실물에서-숫자와-방향-대조)를 재현할 수 있다.

### 영상과 모의 판독 재현

FFmpeg를 사용할 수 있는 PC에서 아래처럼 [부호화 검사](../tests/test_digit_video.py)와 [모의 판독](../tests/test_digits.py)을 재현한다. 두 번째 시험은 영상 차분으로 [가상 이벤트](../tests/digit_scene.c)를 만든다. 실제 휴대전화 디스플레이의 주사, PWM, 렌즈와 센서 잡음의 영향은 실물로 따로 평가한다.

```bash
mkdir -p build/digits
gcc -O3 -std=c11 -Wall -Wextra -Werror -fPIC -shared tests/digit_scene.c tools/runtime/digits.c -o build/digits/sim.so
python3 -IB tests/test_digit_video.py
python3 -IB tests/test_digits.py
python3 -IB tests/test_digits_arm.py
```

세 번째 [AArch64 시험](../tests/test_digits_arm.py)은 위 절차의 PC·ARM 라이브러리와 [배포본](STARTUP_KO.md)을 먼저 준비한 실습 PC에서 실행한다. FFmpeg 경로가 다르면 각 시험에 `--ffmpeg 경로`를 지정한다. 설치 압축 파일에서 읽은 `events.so`와 ARM 라이브러리가 동일해야 한다. 같은 [작은 검사 프로그램](../tests/digits_arm.c)을 PC용과 ARM용으로 빌드한 뒤 QEMU에서 ARM용을 실행한다. 기본 MP4 각 구간의 이동 중간 부분에서 추출한 격자에 대해 두 구현의 위치·크기·반전·숫자와 이동 부호를 확인한다.
