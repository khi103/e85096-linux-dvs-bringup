# 처음 시작하는 실습자에게

**실습 보드 화면에 `READY`가 보이면 [교체 순서](BEFORE_SWAP_KO.md)부터 읽는다.** 이미 준비한 보드에는 설치·재기동 명령이 필요 없다. 아래 저장소 확인 명령은 보드에 접근하지 않는다.

[검증 보고서](REPORT_EVIDENCE_KO.md)에서 PC 모의 시험과 보드 측정값을 비교하고 [첫 실물 시험](FIELD_KO.md)에서 교체 후 확인할 항목을 확인한다.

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
