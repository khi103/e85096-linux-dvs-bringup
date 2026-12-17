# 이벤트 표시와 분석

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
mkdir -p build/exercises
"$LLVM/clang" -target aarch64-linux-gnu -cl-std=CL1.2 -x cl -fsyntax-only \
  -Werror -Wall -Wextra tools/runtime/events.cl
set -e
umask 077
for machine in host arm; do
    if [ "$machine" = host ]; then compiler=gcc; else compiler=aarch64-linux-gnu-gcc; fi
    "$compiler" -fPIC -shared -std=c11 -O3 -Wl,-z,relro,-z,now -Wall -Wextra -Werror tools/runtime/events.c tools/runtime/planes.c -o "build/exercises/$machine.so"
done
aarch64-linux-gnu-readelf --version-info build/exercises/arm.so | grep 'Name: GLIBC'
mkdir -p build/exercises
gcc -std=c11 -O3 -fPIC -shared -Wl,-z,relro,-z,now -Wall -Wextra -Werror tests/opencl.c -o build/exercises/mock.so
python3 -IB tests/test_gpu.py --memory
```

`--memory`는 메시지를 4 KiB씩 조각내 전달한다. 같은 시험을 인자 없이 실행하면 로컬 Unix 소켓 쌍을 사용한다. 두 시험은 OpenCL 호출 규약을 모의 구현한 PC 시험이다.
