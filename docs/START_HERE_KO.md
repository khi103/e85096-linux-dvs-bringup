# 처음 시작하는 실습자에게

**이미 단안 DVS를 연결한 실습 보드**에서는 [보기 전환과 초점 확인](FIELD_KO.md#보기-전환과-초점-확인)을 먼저 읽는다. [숫자와 방향](FIELD_KO.md#휴대폰-숫자-카드와-방향)은 휴대폰의 반복 영상을 이용한다. 수신 중에는 Stop으로 촬영을 끄고, 정상 정지 후 바탕화면의 DVS 아이콘으로 다시 연다.

**`READY`는 센서 전원을 켜지 않고 검사를 통과한 상태다.** 이미 DVS를 연결했다면 리본과 커넥터는 그대로 두고 [정상 종료와 DC 전환](STARTUP_KO.md#이미-연결한-dvs를-일상적으로-사용할-때)을 따른다. OV5647이 연결된 최초 교체 때는 [교체 순서](BEFORE_SWAP_KO.md)부터 읽는다. 아래 저장소 확인 명령은 보드에 접근하지 않는다.

[검증 보고서](REPORT_EVIDENCE_KO.md)에서 PC 모의 시험과 보드 측정값을 비교하고 [첫 실물 시험](FIELD_KO.md)에서 교체 후 확인할 항목을 확인한다.

새 PC에서 설치 파일을 만들 때는 [설치 도구 ZIP](https://github.com/khi103/e85096-linux-dvs-bringup/releases/tag/dvs-2026.12.18-rc1)과 [전체 설치 안내](IMAGE_KO.md)를 먼저 확인한다. 기존 원본 ext4를 갖고 있다면 드라이버를 다시 빌드할 필요가 없다. 실습용 앱만 재현할 때는 [앱 조립 안내](INSTALL_KO.md)를 따른다.

## WSL Ubuntu

기존 작업 폴더가 있는 PC에서는 다음 명령으로 시작한다.

```bash
cd ~/soc-project/e85096-linux-dvs-bringup
git status --short --branch
git remote get-url origin
git log -1 --oneline
```

새 PC에서는 GitHub에서 이 비공개 저장소에 접근할 수 있는 본인 계정으로 인증한 후 다음 명령을 사용한다.

```bash
mkdir -p ~/soc-project
cd ~/soc-project
git clone https://github.com/khi103/e85096-linux-dvs-bringup.git
cd e85096-linux-dvs-bringup
```

새 환경은 [인계 문서](HANDOFF_KO.md)와 [단안 자동 시작과 복귀](STARTUP_KO.md)를 참고한다. 저장소 복제로 부팅 파일이나 전용 센서 설정표, 계정과 연결 정보가 설치되지 않는다. 현재 센서에 맞는 부팅 설정을 준비하기 전에 센서 교체나 전원 인가를 하지 않는다.

## 보드 없이 저장소에서 확인할 수 있는 범위

실습 PC의 기준은 Ubuntu 24.04, Python 3.12.3, GCC와 AArch64 GCC 13.3.0, QEMU 8.2.2다. 전체 Git 이력이 있으면 아래 첫 명령으로 문서와 공개 가능한 코드의 지문을 대조한다. 두 번째 명령은 부팅 전 중단 조건을 임시 폴더로 시험한다. 두 명령 모두 원격 접속과 전원 제어를 하지 않는다.

```bash
python3 -IB tests/test_evidence.py
python3 -IB tests/test_power_cycle.py --interlocks
```

연산과 모델은 [PC 라이브러리 빌드](ANALYSIS_KO.md#pc-재현) → [동작 모델 재학습](ANALYSIS_KO.md#재학습과-검증) → [행·묶음 경계 시험](DRIVER_KO.md#스캔이-행과-묶음-경계를-넘는-경우) 순서로 확인할 수 있다. PC 환경을 새로 구성하는 경우 원본 실습 보드와 분리된 빈 작업 폴더를 사용한다. 모의 시험 출력으로 실제 DVS의 작동 여부를 판정할 수 없다.
