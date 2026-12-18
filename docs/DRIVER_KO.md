# 단안 S5KRC1S 드라이버

## 부팅과 센서 선택

현재 U-Boot가 읽는 Image·DTB·초기 RAM 파일을 유지한다. 별도 `ports.dtb`는 커널이 부팅된 후 DVS 모듈만 읽는 단안 설정이다. 라이브 장치 트리의 속성을 바꾸지 않는다. 사용자 공간에서 OV 카메라 로더와 서비스의 자동 시작을 분리했다. 연습 부팅에서 OV 드라이버 미결합과 DVS 무전송 등록까지 확인했다. [교체 절차](BEFORE_SWAP_KO.md)와 실물 검증을 분리한다.

1. [ports_dtb.py](../tools/ports_dtb.py)가 센서 1개, 제어 버스 1개, 전면 센서 번호와 GPIO 참조를 컴파일한다. 두 번째 모드와 기존 센서의 이름·핸들을 가져오지 않는다. 컨트롤러·리셋 핀과 장치 주소는 [보드 자료](RELEASE_COMPOSITION_KO.md)와 고정한 DT에서 대조한다.
2. [e850-dvs-ports.c](../tools/driver/e850-dvs-ports.c)가 포함된 DTB를 분리된 메모리에서 읽는다. 실제 GPC0[2], HSI2C와 핀 설정을 확인한다. 기본값은 검증만 한다. 등록을 선택한 경우에만 전용 플랫폼 이름과 주소 0x10의 I²C 클라이언트를 만든다. [Linux 5.10의 명시적 장치 등록](https://docs.kernel.org/5.10/i2c/instantiating-devices.html)을 사용한다. 주소 검색, 라이브 트리 교체, GPIO 출력, 센서 전원 인가와 레지스터 전송은 이 모듈에서 하지 않는다.
3. [build_pablo.py](../tools/build_pablo.py)는 Pablo가 전용 플랫폼 이름과 정해진 구성을 함께 확인하도록 한정한다. 기존 `samsung,sensor-module` 호환 문자열은 이 드라이버를 선택할 수 없다. 라이브 DT의 OV5647 클라이언트 7-0036에 드라이버가 결합됐거나 원본 ISP·RAW 서비스가 실행되면 진행하지 않는다.
4. 센서 접근 시 [전원 제어](../tools/driver/dvs-power.h)가 소유권, 3.3 V 설정과 리셋을 검사한다. 이미 활성인 LDO32는 건드리지 않는다. [Linux regulator API](https://docs.kernel.org/5.10/driver-api/regulator.html)의 enable과 disable을 대응시키고 오류 뒤 자동 재시작을 막는다. 전압 설정을 바꾸지 않는다.
5. [전송 상태 검사](../tools/driver/dvs-transfer.h)는 [I²C 전송 결과](https://docs.kernel.org/5.10/driver-api/i2c.html)를 읽기 두 메시지, 쓰기 한 메시지로 검사한다. 0x10에서 대기 모드·출력 형식 기본값과 참고 기록의 초기 레지스터 9개를 먼저 확인한다. 알려진 고유 칩 ID는 없다. 0x36은 DVS의 보조 주소일 수도 있다. ACK로 종류를 추정하지 않는다.
6. [전용 CIS](../tools/driver/is-cis-s5krc1s.c)는 지정한 표의 적용 뒤 PLL과 출력 설정을 되읽는다. 프로필은 두 레인, RAW8, 8192바이트 행이다. 0x391A의 값 0x7F를 보존하고 [참고 실측 11.46](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L3015-L3018)을 바탕으로 CSI 수신 높이와 버퍼를 **128행**으로 잡았다. VRESOL 불일치·CRC·오버플로 검사와 하드웨어 오류 상태 회수를 유지한다. 이 가정은 실제 DMA로 검증해야 한다. 데이터의 실제 공간 해상도는 960×720이다.

### 스캔 주기와 수신 단위

이 보드용 묶음에는 설정표의 `DTAG_FRM_MARGIN` 2가 그대로 들어 있다. [포크의 마진별 관측](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L1948-L1976)과 초기 시험을 기준으로 약 494 µs를 예상한다. 현재 해독기는 247~741 µs 범위와 스캔 종료 번호 연속성을 모두 요구한다. [포크의 24시간 시험](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L3172-L3194)은 별도 실행기에서 마진 17을 사용해 약 985 µs였다. 다른 조건의 수신률이나 내구 시험 시간을 이 보드의 실적으로 쓰지 않는다.

스캔은 센서가 붙이는 시각 단위이고, 수신 묶음은 CSI가 전송한 128행이다. 한 묶음 안의 스캔 수는 장면에 따라 달라진다. 화면과 분류는 센서 시각 60 ms 단위다. 보드에서 실제 주기가 이 범위를 벗어나면 원인과 설정을 확인한다. 비트 보정과 누락 은폐는 하지 않는다.

## 작업 PC용 재빌드

아래 절차는 이미 검증한 r3 외부 모듈 트리가 있는 개발 PC용이다. 공용 배포판의 원본 재구축 단계는 별도로 관리한다. 저장소에는 보드 부팅 바이너리, 센서 설정표, 원본 강의와 사용자 덤프를 넣지 않는다. 고정한 입력과 한 바이트라도 다르면 다음 단계로 넘어가지 않는다.

| 인자 | 입력 |
| --- | --- |
| `KERNEL` | 실행 중인 r3의 Image, 설정, 전체 Module.symvers와 GKI 헤더가 있는 빌드 디렉터리 |
| `ACTIVE` | 활성 OV5647 초기 RAM 파일 `1517cafd…`를 포함한 21항목 대조용 스냅샷 |
| `ROLLBACK` | 이전 초기 RAM 파일 `b6609ba6…` |
| `PAIRED` | 고정한 DVS용 준비 빌드와 Pablo 소스가 있는 폴더. 입력으로만 사용한다. |
| `LLVM` | clang r450784e의 bin 디렉터리 |
| `SETFILE` | 사용 권한이 있는 S5KRC1S 설정표. [참고한 변경](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/modules/s5krc1s-pablo/README.md)의 PLL 00/8B/B0 구성이다. |

```bash
python3 -IB tools/build_driver.py --kernel "$KERNEL" --active "$ACTIVE" \
  --rollback "$ROLLBACK" --source "$PAIRED" --llvm "$LLVM" --setfile "$SETFILE"
```

`--setfile`을 생략하면 전용 장치 설명 모듈까지만 빌드한다. 출력은 매번 새로운 비공개 `build/driver-*` 아래에 만든다. `modules.json`의 해시는 해당 빌드 산출물의 값이다. 커널 빌드는 경로·저장소 리비전에 따라 달라질 수 있다. 모든 import 이름과 CRC, 제공자, 공개 심볼 52개와 모듈 의존성을 다시 확인한다. 파일을 옮기거나 커널에 적재하지 않는다.

## 실제 수신기의 사전 시험

[수신기](../tools/runtime/capture.py)는 상위 제어기의 보호 검사와 함께 사용하는 내부 함수다. 단독 장치 실행 명령은 없다. 기존 카메라와 같은 잠금 파일로 배타 접근한다. 센서 초기값을 확인한 뒤 형식 설정 작업의 완료를 기다린다. SS1 리더와 VC0에 8쌍을 준비한다. 메타데이터는 매번 기록한다. 제어 값은 센서 크기, RAW8, 프레임 카운터와 소유권을 기준으로 대조한다.

- [Linux 5.10의 큐 반환 규약](https://docs.kernel.org/5.10/userspace-api/media/v4l/vidioc-qbuf.html)에 따라 큐에 넘긴 동안에는 사용자 공간이 매핑을 만지지 않는다. 반환 번호·오류 비트, 두 평면의 길이·파일 번호·오프셋과 VC0의 리더 번호를 대조한다. `bytesused=0`인 경우에도 마지막 행, 시각과 실제 내용을 모두 검사한다.
- [DMA 버퍼 동기화](https://docs.kernel.org/5.10/driver-api/dma-buf.html) 구간 안에서만 캐시된 VC0 데이터를 복사하고 다음 수신을 위해 0으로 지운다. Pablo의 재매핑 동작 때문에 ARM64에서 [캐시 정리](../tools/runtime/planes.c)와 완료 장벽을 적용한다. 뒤쪽 1 MiB를 전부 검사한다. 이 코드는 해당 보드에서 장치 접근 전 별도 검증한다.
- 정상 종료는 새 요청을 중단하고 대기 쌍을 회수한다. 장애가 나면 즉시 스트림을 정리한다. 센서, 리더, VC0, 열었던 장치, 매핑 순으로 정리하고 절전과 전원 상태를 확인한다. UART의 정보 출력량과 CAM 주파수 요청은 기존 미리보기 정책의 범위에서만 일시 조정한다. 커널 링과 보호 감시는 유지한다.

```bash
umask 077
mkdir -p build/exercises
python3 -IB tests/test_capture.py
gcc -std=c11 -Wall -Wextra -Werror -O2 -g -fsanitize=address,undefined \
  -fno-sanitize-recover=all tests/planes.c tools/runtime/planes.c -o build/exercises/planes
ASAN_OPTIONS=detect_leaks=0 build/exercises/planes
aarch64-linux-gnu-gcc -std=c11 -Wall -Wextra -Werror -O3 -static \
  tests/planes.c tools/runtime/planes.c -o build/exercises/arm-planes
qemu-aarch64-static build/exercises/arm-planes
```

## 전원과 통신 모의 시험

```bash
umask 077
mkdir -p build
for check in transfer power
do
  gcc -std=c11 -O2 -g -Wall -Wextra -Werror -fsanitize=undefined \
    -fno-sanitize-recover=all "tests/$check.c" -o "build/$check" || exit 1
  "build/$check" || exit 1
  aarch64-linux-gnu-gcc -static -std=c11 -O2 -Wall -Wextra -Werror \
    "tests/$check.c" -o "build/arm-$check" || exit 1
  qemu-aarch64-static "build/arm-$check" || exit 1
done
```

C 검사기는 실제 드라이버에 들어가는 헤더와 합성 레지스터 표, 가상 전원·전송 함수를 사용한다. 짧은 전송, NACK, 잘못된 값, 순서 오류, 점유와 정리 중 실패를 확인한다. 보드의 아날로그 전압·타이밍과 커널의 실제 드라이버 호출 순서는 별도 실험이다.

## 버퍼 소유권과 이벤트 해독

- 수신부의 의도는 센서 그룹에서 리더 3개까지 처리 중인 상태로 두고 VC0에는 동작 중 1개와 다음 1개까지만 제공하는 것이다. DMA 시작 인터럽트 뒤 CTRL의 다음 명령이 비었고 ACT_CTRL의 동작 상태와 큐의 소유권이 맞는지 확인한다. [검사식](../tools/driver/dvs-queue.h)은 1 MiB 범위의 겹침과 잘린 주소를 거부한다. 기존 OV5647 대기 방식은 해당 프로필에 그대로 있다.
- 라인 인터럽트에서 다음 프레임을 예약한다. 리더의 발행 기록과 아직 반환받지 못한 VC0 비트는 따로 관리한다. 실제 FEND 카운터와 VC0 완료가 두 가지 모두 충족돼야 리더를 돌려준다. 중도 정리 오류와 정상 수신을 분리한다.
- [해독기](../tools/runtime/events.c)는 8192 × 128바이트를 한 묶음으로 본다. 각 행은 빅엔디언 32비트 단어와 0 패딩으로 이뤄진다. [참고한 형식](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/tools/linux510/dvsview.c#L28-L34)에 따라 단일·복수 그룹, 열, 기준 시각과 하위 시각, 스캔 종료 번호를 구분한다. 물리 좌표, 행 끝과 시계 순환을 검사한다. 첫 묶음에서 기준이 없는 앞부분은 별도 계수한다. 비트 수정이나 시각 보간은 하지 않는다.
- 센서 시각 60 ms마다 480×360 극성 지도와 160×120의 ON·OFF 두 채널을 만든다. 1 ms 구간 2개를 보관한다. 자기 자신을 제외한 8개 이웃 중 현재 또는 직전 구간에 반응한 픽셀이 있으면 동작 분석에 넣는다. 미지원 이벤트는 원시 계수에 남긴다. 표시 단계는 별도 3×3 이웃 검사로 밝기를 정한다.
- 모의 시험은 하드웨어의 IRQ 전달 시점, DMA 내용·지속률과 CIS 실제 전압·타이밍을 검증할 수 없다. 실제 첫 실행에서는 보호 상태, CSI 오류, 양쪽 큐 반환, 스캔, 시각, 마지막 행과 정리 결과를 함께 판정한다.

```bash
umask 077
mkdir -p build/exercises
for check in queue parser
do
  src=("tests/$check.c")
  if [ "$check" = parser ]; then src+=(tools/runtime/events.c); fi
  gcc -Wall -Wextra -Werror -std=c11 -O2 -g -fsanitize=address,undefined \
    -fno-sanitize-recover=all "${src[@]}" -o "build/exercises/$check" || exit 1
  ASAN_OPTIONS=detect_leaks=0 "build/exercises/$check" || exit 1
  aarch64-linux-gnu-gcc -static -Wall -Wextra -Werror -O3 -std=c11 \
    "${src[@]}" -o "build/exercises/arm-$check" || exit 1
  qemu-aarch64-static "build/exercises/arm-$check" || exit 1
done
```

### 스캔이 행과 묶음 경계를 넘는 경우

[PC 연산 라이브러리](ANALYSIS_KO.md#pc-재현)를 준비한 뒤 저장소 맨 위에서 실행한다. 두 번째 명령은 설치본과 SHA-256이 같은 ARM64 라이브러리, AArch64 GCC와 QEMU가 있어야 한다. 실습 보드나 카메라를 사용하지 않는다.

```bash
python3 -IB tests/test_stream.py
python3 -IB tests/test_stream.py --arm
```

[합성 입력 생성기](../tests/test_stream.py)는 이벤트 좌표와 극성을 먼저 정한다. 각 픽셀의 마지막 시각을 따로 저장해 주변 8곳의 지지 여부를 계산한다. 이 기준값을 패킷으로 인코딩한 뒤 [해독기](../tools/runtime/events.c)의 출력과 비교한다. 빈 스캔, 한 행에 여러 스캔이 있는 경우와 반대로 한 스캔이 여러 행을 차지하는 경우를 섞는다. 기준 밀리초가 변할 때만 REF를 보내고, 시각과 종료 번호의 순환을 포함한다.

2026-12-18 시험에서 수신 묶음 18개 중 8개는 앞 묶음의 열에 속하는 이벤트 그룹부터 시작했다. 128번째 행에 SUB 패킷 14개가 있었다. [ARM64 시험](../tests/stream.c)은 완성한 60 ms 구간과 각 묶음 끝의 미완성 지도를 포함해 극성 지도, 동작 분석용 격자와 계수값을 비교했다. 247·741 µs를 허용하고 246·742 µs는 거부했다. 128번째 행에서 깨진 시각과 패킷 종류를 주입했을 때 그 위치에서 멈췄다. 실제 센서의 빈 행 여부와 시간 분포는 교체 후에만 확인할 수 있다.


## 대기와 예외 종료를 구분하는 방법

두 장치 모두 비차단 모드로 연다. 첫 데이터가 준비되기 전이나 다음 묶음을 기다리는 동안 DQBUF의 EAGAIN은 정상 대기다. Pablo의 blocking 인자에는 O_NONBLOCK 비트가 들어간다. SS1과 VC0 호출은 이 경우에만 오류 인쇄를 생략하고 반환값을 유지한다. 그 밖의 장치 오류와 잘못된 데이터 및 CSI 보호 중단을 유지한다.

정지 신호를 받으면 대기 중인 두 큐를 비우고 버퍼 수와 DMA 종료 번호를 대조한다. 도중에 보호가 작동하면 센서를 즉시 정지한다. 센서 단독 경로의 프런트가 멈춘 뒤 남은 요청이 있으면 취소 비트를 우선 설정한다. CSI가 정지하고 DMA 소유권이 남지 않은 프레임만 기존 오류 완료 함수로 반환한다. 이때 발생하는 NDONE과 완전한 정상 회수를 구별한다. 실제 적용 코드는 [변환 규칙](../tools/build_pablo.py)과 [업무별 반환 조건](../tools/driver/dvs-queue.h)에 있다.
