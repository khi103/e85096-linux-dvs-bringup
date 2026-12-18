# E850-96 단안 DVS 설치 이미지

**정상 동작 중인 실습 보드에는 설치 작업이 필요 없다.** 이미 설치한 DVS는 [일상 기동과 종료](https://github.com/khi103/e85096-linux-dvs-bringup/blob/main/docs/STARTUP_KO.md) 절차를 따른다. 이 안내는 PC에서 설치 파일을 만들거나 복구 가능한 별도 장비를 처음 설정하는 경우에 사용한다.

| 현재 보유한 자료 | 진행할 단계 |
| --- | --- |
| 개인용 `E850-DVS-private.zip`과 같은 빌드의 `first-login.txt` | 개인 폴더에 압축을 풀고 [PC에서 검사](#pc에서-검사)한다. |
| `e850-dvs.ext4`와 그 이미지의 초기 비밀번호 | [원본 하나로 설치 파일 복원](#원본-하나로-설치-파일-복원)을 따른다. 드라이버 재빌드나 GPU 원본이 추가로 필요하지 않다. |
| GitHub의 `E850-DVS-installer.zip` | [처음부터 이미지 만들기](#처음부터-이미지-만들기)를 따른다. 권한 있는 부품 입력과 플랫폼 저장소가 필요하다. |
| 배치 당시 앱과 합성 재생만 필요 | [앱 ZIP 재현](INSTALL_KO.md)을 따른다. |

`e850-dvs.ext4`는 3 GiB Linux 루트 원본이다. 커널과 초기 RAM 파일, 보드 장치 트리, Debian, Wi-Fi와 원격 Xfce, DVS 제어기와 모듈 3개, 센서용 `ports.dtb`, 이벤트 해독기와 화면, CPU·온도 표시, Mali-G52 OpenCL 사용자 라이브러리가 들어간다. `e850-dvs.simg`는 같은 내용을 Fastboot가 전송하기 좋은 형식으로 바꾼 파일이다. **보드에 한 번만 쓴다.** 전체 eMMC, GPT, 부트로더, 기기별 환경의 백업은 별도로 필요하다.

기존 실습 보드에서는 단안 S5KRC1S 실시간 표시, 숫자와 방향 판정, 정지·재시작, DC 단독 기동, Wi-Fi 원격 연결과 종료를 [실측](https://github.com/khi103/e85096-linux-dvs-bringup/blob/main/docs/REPORT_EVIDENCE_KO.md)했다. 이 새 이미지의 검증 범위는 PC 조립, 파일시스템 검사와 ARM64 합성 재생까지다. 신규 장비의 기록, 최초 로그인과 실제 센서 기동은 미시험이다.

## PC 준비

WSL Ubuntu 24.04 일반 계정의 Linux 파일시스템에서 작업한다. 조립 도구는 Python 3.12.3과 AArch64 GCC 13.3.0 환경에서 검사했다. 빈 폴더에 배포 ZIP과 별도 SHA-256 파일을 둔다. ZIP을 이미 풀었다면 내부 검사부터 진행한다.

```bash
umask 077
sha256sum -c E850-DVS-installer.zip.sha256
python3 -IB -m zipfile -e E850-DVS-installer.zip .
cd E850-DVS-installer
sha256sum -c SHA256SUMS
python3 -IB tests/test_release_image.py
```

마지막 검사는 PC 임시 폴더에서 가짜 등록 상태를 사용한다. `HOST_MOCK_ONLY`를 확인한다. Git에서 직접 작업할 때는 DVS 저장소 최상위에서 시작한다. 기존 작업 폴더를 재사용할 때는 기존 브랜치나 파일을 변경하지 않는다.

다음은 두 경로에서 공통으로 사용하는 플랫폼 저장소다. `1a45db4`의 조립 도구와 `74bba0b`의 실측 플랫폼 소스가 모두 있는 전체 Git 이력이 필요하다. 이미 보유했다면 `OV`만 그 경로로 바꾼다. 새 복제본에서만 아래 clone과 checkout을 사용한다.

```bash
OV="$HOME/e850-platform-input"
git clone --no-checkout https://github.com/khi103/e85096-linux-camera-bringup.git "$OV"
git -C "$OV" checkout --detach 1a45db460698ed6c4a86940dac5a5ef1b62e8e1d
git -C "$OV" cat-file -e 74bba0b3289ffc761673adaab732f4a1a10777a5^{commit}
```

## 원본 하나로 설치 파일 복원

`e850-dvs.ext4`의 신뢰할 수 있는 원래 SHA-256을 먼저 확인한다. 기본값으로 다음 두 파일만 허용한다.

| 조립본 | SHA-256 |
| --- | --- |
| 12월 18일 최종 PC 설치본 | `ae64644970eaca0f69aba8aebc868f365e1ca6b5b15a321c73a18a74fff71ff6` |
| 12월 18일 16시 30분 첫 복원 시험용 | `247e564c9e71328f6a40a02c62cd754d659d1bb8d2fce896d703a03c193e815f` |

WSL에 Git, Python, e2fsprogs, android-sdk-libsparse-utils와 여유 공간 9 GiB 이상이 필요하다. 조립할 때마다 루트 UUID와 초기 비밀번호가 달라진다. 직접 새로 만든 다른 빌드를 복원할 때는 해당 조립의 검증표에서 확인한 값을 `--sha256` 인자로 추가한다. 출처를 모르는 파일에서 새로 계산한 해시를 검증 기준으로 삼지 않는다.

```bash
umask 077
python3 -IB tools/from_ext4.py --ov "$OV" --ext4 "$HOME/private/e850-dvs.ext4"
```

비공개 복사본의 길이·해시와 파일시스템을 먼저 검사한다. 원본을 마운트하거나 수정하지 않는다. `debugfs`로 읽은 부팅 파일에 맞춰 U-Boot 설정 두 개를 생성하고, DVS 목록과 모듈 지문, 전송 형식의 모든 구간을 대조한다. `SPARSE_ROUNDTRIP_OK`와 `DVS_PRIVATE_HOST_IMAGE`, `REFERENCE_OK 192`를 확인한다. 이 도구는 초기 비밀번호를 복원하지 않는다. 초기 비밀번호를 잃어버린 새 설치 원본은 아래 절차로 다시 만들 수 있다.

## 처음부터 이미지 만들기

1. [고정한 플랫폼의 준비 안내](https://github.com/khi103/e85096-linux-camera-bringup/blob/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d/docs/START_HERE_KO.md)의 1~2절에서 호스트 패키지와 ARM64 Docker를 준비한다. 아래에서는 WSL의 Docker를 사용한다. 커널과 패키지는 충분한 저장 공간과 다운로드 시간이 필요하다.
2. [Arm 배포 페이지](https://developer.arm.com/Downloads/-/Mali%20GPUs%20User-Space%20Binary%20Drivers)에서 해당 이용 조건에 따라 ODROID-N2+용 GNU/Linux r38p0 `BXODROIDN2PL-r38p0-01eac0.tar`를 직접 준비한다. SHA-256은 `c41b6aec84a583d660ad84cbaad6080ea7b1ca687c5eec03e7fab874a2705186`이다. 이 압축 파일에서 필요한 사용자 라이브러리만 읽는다.
3. [검증된 드라이버 입력 5개](INSTALL_KO.md#현재-실습-보드에-배치한-앱-재현)를 같은 개인 폴더에 둔다. 공급받은 S5KRC1S용 설정과 지문이 맞는 빌드가 필요하다. 해당 자료가 없으면 여기서 중단한다. GitHub 배포물에 전용 설정표와 GPU 바이너리는 없다.
4. 플랫폼 빌드 전용 경로를 새로 만든다. 아래 명령은 위 커밋으로 준비한 복제본에서 실행한다. 이미 같은 리비전으로 완성한 캐시와 통합 커널이 있으면 재빌드를 생략하고 각 경로를 지정한다. `--engine docker`는 일반 계정에서 직접 Docker를 사용할 수 있을 때 선택한다.

```bash
umask 077
ASSETS="$HOME/e850-dvs-assets"
DRIVER="$HOME/private/driver"
MALI="$HOME/private/BXODROIDN2PL-r38p0-01eac0.tar"
mkdir -m 700 "$ASSETS"
python3 -I "$OV/tools/e850-install.py" fetch --work "$ASSETS"
python3 -I "$OV/tools/e850-install.py" kernel --work "$ASSETS" --jobs 2
python3 -I "$OV/tools/e850-install.py" modules --work "$ASSETS" --jobs 2
python3 -I "$OV/tools/e850-install.py" debian --work "$ASSETS" --engine wsl
```

아래 조립은 DVS 설치 도구 폴더에서 일반 사용자로 실행한다. Git 객체와 빌드 트리는 읽기 전용으로 사용한다. 커널 인덱스는 별도 작업 폴더로 복사한다. 이미지 조립에만 여유 공간 13 GiB 이상이 필요하다. 정상 완료한 설치 묶음은 개인 폴더에만 보관한다.

```bash
python3 -IB tools/install_kit.py --ov "$OV" --driver "$DRIVER" \
  --assets "$ASSETS" --kernel "$ASSETS/linux" --mali "$MALI"
```

- `VERIFIED_APPLICATION_ONLY`는 배치한 앱 ZIP과 합성 재생 ZIP을 재현한 단계다.
- `DVS_ABI_AND_PORTS_OK 351`은 커널 심볼과 별도 센서 장치 트리 연결을 확인한 단계다. 공통 모듈은 19개다. OV5647 카메라 모듈 자동 적재를 막는다.
- `EXT4_READBACK_OK`, `SPARSE_ROUNDTRIP_OK`, `REFERENCE_OK 192`가 모두 필요하다. 실패 시 미완성 폴더를 사용하지 않는다.
- `PRIVATE_ONLY`에 개인용 ZIP이 표시된다. `KEEP_LOGIN_PRIVATE`의 `first-login.txt`는 같은 조립의 초기 로그인 파일이다. 다른 빌드와 섞지 않는다. 따로 보호하고 온라인에 게시하지 않는다.

이미 `DVS_PRIVATE_HOST_IMAGE`까지 통과하고 압축 단계에서만 중단됐다면 그 폴더를 아래의 `OUT`에 지정한다. 원본 검사 성공을 먼저 확인한다. `python3 -IB tools/install_kit.py --pack "$OUT"`은 검사한 전체 조립본을 새 폴더에 포장한다. 부분 압축본이나 원본 복원 전용 폴더는 사용하지 않는다.

## PC에서 검사

개인 ZIP을 받은 경우 별도 SHA-256 표로 ZIP부터 확인하고 WSL의 빈 개인 폴더에 푼다. `umask 077`을 적용하고 `e850-dvs` 폴더의 모드는 0700으로 둔다. Windows 공용 폴더나 자동 동기화 폴더를 피한다. 직접 조립했다면 `DVS_PRIVATE_HOST_IMAGE`에 표시된 경로를 `OUT`에 지정한다.

```bash
OUT="$HOME/private/e850-dvs"
(cd "$OUT" && sha256sum -c SHA256SUMS)
python3 -IB "$OUT/e850-dvs-readback.py" --image-dir "$OUT"
```

`HOST_REFERENCE_OK 192`와 `UART_NOT_OPENED`가 로컬 검사의 정상 결과다. 이는 16 MiB 단위로 만든 192개 참조 CRC다. 실제 eMMC에 기록된 값과 비교하는 단계는 별도다.

직접 전체 조립한 경우에만 생성한 트리를 사용해 다음 추가 검사를 할 수 있다. ZIP을 풀어 만든 폴더와 원본 복원 폴더에는 이 임시 트리가 없다.

```bash
python3 -IB tests/test_release_image.py --image "$OUT" --tree "$OUT"/../.image-*/tree
```

`PROFILE_TREE_AND_UNITS_OK`와 `AARCH64_SYNTHETIC_OK 183 192 56 8`을 확인한다. ARM64 Python에서 생성 데이터 183개를 해독한 결과다. 실제 센서, 실제 Mali 실행과 보드 온도는 이 검사에 포함되지 않는다.

## 별도 신규 장비에 기록

**이 단계는 대상의 기존 userdata를 삭제한다.** 프로젝트의 실습 보드에서는 실행하지 않는다. 공식 [E850-96 U-Boot 안내](https://docs.u-boot.org/en/latest/board/samsung/e850-96.html), [Fastboot 명령](https://docs.u-boot.org/en/latest/android/fastboot.html)과 [기준 GPT 표](https://github.com/khi103/e85096-linux-camera-bringup/blob/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d/release/ov5647/partitions.tsv)를 대조한다. 보드의 기존 부팅 환경과 복귀본, eMMC boot0·boot1, GPT 양 끝, 전체 userdata, 장비 고유 자료를 외부에 백업하고 복구 경로와 해시를 먼저 확인한다. 새 장비의 모듈이 단안 S5KRC1S이고 연결 방향을 확인했을 때만 진행한다. 센서·케이블·POWER는 사용자가 직접 조작한다. FPC는 정상 종료 후 모든 외부 전원을 격리하고 잔류 급전이 없을 때만 만진다.

1. J5 FTDI는 U-Boot, J1은 Fastboot와 Linux ACM 복구 콘솔에 쓴다. 터미널은 115200, 8N1, 흐름 제어 없음이다. 다른 프로그램의 점유가 없어야 한다. [포트와 메모리 대조](https://github.com/khi103/e85096-linux-camera-bringup/blob/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d/release/ov5647/INSTALL_KO.md)의 2~3절에서 포트 식별과 읽기 전용 검사만 참조한다. U-Boot 프롬프트에서 `version`, `bdinfo`, `mmc dev`, `mmc info`, `mmc part`, `printenv`를 확인한다. 기기 식별자와 환경 원본은 비공개로 보관한다.
2. 기준은 U-Boot 2026.01 계열, mmc0 사용자 영역, 512 B 섹터, 24번 userdata의 LBA `0x88b010`~`0x747bfaf`다. 메모리 `0x80000000`~`0xffffffff`와 LMB 예약 7개를 확인한다. 읽기 검증 버퍼 `0x88000000`부터 `0x1400000`바이트와 부팅 파일을 적재하는 각 시점의 예약 영역이 겹치지 않아야 한다. 다른 구성이라면 중단한다.
3. 대상과 삭제 범위를 명시적으로 승인한 후 U-Boot에서 `fastboot usb 0`을 실행한다. WSL에서 새로 나타난 J1만 확인한다. J5 연결을 유지한다. 조회한 대상과 파티션 크기, 전송 한도가 불확실하면 쓰지 않는다.

```bash
fastboot devices
read -r -p '확인한 Fastboot 대상의 시리얼을 입력하세요. ' SERIAL
fastboot -s "$SERIAL" getvar product
fastboot -s "$SERIAL" getvar partition-size:userdata
fastboot -s "$SERIAL" getvar max-download-size
```

대상 userdata 57,950,552,064 B, 기준 전송 버퍼 768 MiB, 올바른 장비 한 대를 확인한 후 아래 **한 명령만 한 번** 실행한다. GPT 변경, 다른 파티션 쓰기, 추가 초기화나 확장을 하지 않는다.

```bash
fastboot -s "$SERIAL" -S 16M flash userdata "$OUT/e850-dvs.simg"
```

각 조각의 전송·쓰기 완료와 전체 종료 코드 0을 확인한다. 실패하거나 응답이 없으면 재시도와 강제 재부팅을 금지한다. 성공 후 [기준 보드의 Fastboot 종료 절차](https://github.com/khi103/e85096-linux-camera-bringup/blob/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d/release/ov5647/INSTALL_KO.md#5-기록한-바이트-확인)를 따라 U-Boot `=>`로 돌아온다. 터미널을 리셋 없이 닫고, 같은 J5 장치의 실제 경로를 `UART`에 설정한다. 다음 명령만 J5에 읽기 검증 명령을 전송한다.

```bash
python3 -IB "$OUT/e850-dvs-readback.py" --image-dir "$OUT" --port "$UART" --at-uboot-prompt
```

`192/192 PASS`와 부팅 파일 목록 검사를 모두 통과해야 한다. 전송용 원본은 3 GiB만 차지한다. 파티션 나머지 영역이 초기화되거나 기존 자료가 보존됐다고 판단하지 않는다.

## 임시 부팅과 첫 등록

1. 검증기가 포트를 닫은 뒤 J5 터미널을 다시 연다. 이번 생성본의 `u-boot-verify.txt`에 있는 `setenv` 행을 직접 한 줄씩 적용한 후 `printenv`로 대조한다. `mmc 0:18`의 18은 16진수이고 Linux 파티션 번호는 24다. 부팅 파일은 `/boot/Image-r3`, `/boot/e850-r3-tmu-trial/ov5647.dtb`, `trial-initramfs.cpio.gz`다. 보드 DTB 이름은 기존 경로를 유지하고 단안 DVS 설정은 별도 `/opt/e850-dvs/ports.dtb`에서 읽는다. [booti](https://docs.u-boot.org/en/latest/usage/cmd/booti.html)에 쓰는 initramfs 길이는 해당 생성본을 따른다.
2. 임시 `run bootcmd` 후 J1 복구 콘솔에서 `READ-ONLY ROOT VERIFY PASS`, switch_root 미실행, p24 마운트 해제와 `/sys/block/mmcblk0/inflight`의 I/O 0을 확인한다. 검증 모드의 설정을 저장하지 않는다. 정상 종료·복귀가 가능한 상태에서만 다시 U-Boot로 진입한다. 강제 재시작을 사용하지 않는다.
3. 이번에는 `u-boot-boot.txt`를 같은 방식으로 대조하고 `run bootcmd`로 임시 부팅한다. J1 ACM에서 사용자 `e850`과 같은 조립의 `first-login.txt`로 로그인하고 암호를 변경한다. 시각, TMU 세 영역, CPU 0~7, 루트 `/dev/mmcblk0p24 ext4`, 오류 수 0, boot1 쓰기 보호 1과 `e850-platform.service` 상태를 확인한다.
4. [처음 로그인하고 원격 화면 등록](https://github.com/khi103/e85096-linux-camera-bringup/blob/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d/release/ov5647/REMOTE_KO.md)의 1~4절만 따른다. 2.4 GHz EAP-TTLS/PAP 기관망과 확인된 인증 서버 도메인을 사용한다. 다른 인증 방식을 이 설정에 넣지 않는다. Wi-Fi, Tailscale과 Windows 접속 키를 각각 등록한다. 개인 설정을 다른 보드에서 복사하지 않는다. Windows 쪽에는 이번 조립의 `Connect-PC.ps1`과 `Open-E850.ps1`을 사용한다. Windows 로그인 직후 자동 접속은 해당 PC의 Tailscale 로그인, SSH 에이전트와 실행기 설정까지 확인해야 한다.
5. 정상 로그인과 복구, 무선 접속까지 확인한 뒤 같은 장비의 백업과 변경 권한을 확인한다. [부팅 변수 유지 조건](https://github.com/khi103/e85096-linux-camera-bringup/blob/1a45db460698ed6c4a86940dac5a5ef1b62e8e1d/release/ov5647/INSTALL_KO.md#7-검증한-설정만-유지하기)에 따라 이번 `u-boot-boot.txt`의 12개 변수와 전체 환경을 검토한다. 환경 저장은 별도 승인된 장비에서만 한다. 도구는 환경을 저장하거나 boot1을 직접 쓰지 않는다. 이후 정상 부팅에서 유지 여부를 확인한다. OV 카메라와 물리 HDMI 활성화 단계는 사용하지 않는다.

## 단안 DVS의 최초 승인

첫 로그인 시 DVS 센서는 꺼져 있어야 한다. 보드, 카메라, 복구 경로와 boot1의 검토된 처음 131,072바이트 SHA-256을 다시 확인한다. 이 해시는 보드에 저장한 환경에 고유하다. 다른 장비의 값을 사용하지 않는다. J1 콘솔에서 첫 명령으로 **읽기만** 수행하며 읽기 성공과 외부 검토본의 일치를 모두 확인한다.

```bash
set -o pipefail
sudo dd if=/dev/mmcblk0boot1 bs=65536 count=2 iflag=fullblock status=none | sha256sum
```

해시 대조를 마친 상태에서만 J1 로컬 관리자 콘솔에서 한 번 실행한다.

```bash
sudo python3 -IB /usr/local/sbin/e850-dvs-setup.py prepare
```

`TRIAL_NEXT_BOOT`가 표시되면 작업을 저장하고 J1에서 `sudo systemctl poweroff`로 정상 종료한다. 종료 확인 후 사용자가 POWER를 누른다. 다음 기동은 드라이버 등록과 합성 재생을 수행한다. 실제 촬영은 보류한다. `STANDBY` 창과 다음 로그의 `E850_DVS_PASSIVE_TEST_PASS`를 모두 확인한다.

```bash
sudo journalctl -b -u e850-dvs.service --no-pager
```

합성 표시를 확인하고 보호 상태가 정상이면 J1에서 한 번 승인한다.

```bash
sudo python3 -IB /usr/local/sbin/e850-dvs-setup.py confirm
```

`READY_EXIT_CONSOLE_THEN_DESKTOP_POWER_OFF`와 READY를 확인한다. J1 로그인을 `exit`로 종료하고 원격 데스크톱에서 READY 창을 닫은 뒤 **바탕화면 Power Off**로 종료한다. 다음 촬영 권한은 보호 상태와 정지를 확인한 정상 종료에서 부여한다. 임의의 서비스 재시작이나 강제 전환을 하지 않는다.

다음 POWER에서 실제 단안 영상과 숫자·방향, CPU·온도와 GPU 표시를 확인한다. CPU가 숫자와 방향을 판정하고 Mali는 이벤트 화면 처리와 CPU 대조에 사용한다. Stop으로 정상 정지한 뒤 DVS 아이콘에서 다시 시작해 본다. 시험을 마칠 때도 Stop 후 Power Off를 사용한다. 종료가 확인되면 외부 전원을 격리하고 마지막으로 J1·J5 없이 DC 전원과 POWER만으로 원격 접속과 화면을 검증한다.

## 중단 기준

76°C 이상, 온도 감시 누락, 실제 TMU·DVFS·전류 보호 이상, 센서 오류나 CSI/CRC 이상, 저장장치 오류, 프로필 충돌이나 불명확한 전원 상태이면 종속 시험을 중단한다. 오류 로그와 현재 상태를 보존한다. 자동 재시작, 시작 차단 해제, 권한 임의 변경, 환경 저장, 케이블 조작으로 문제를 덮지 않는다. 전원과 FPC 조작은 사용자만 수행한다.
