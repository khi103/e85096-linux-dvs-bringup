# 처음 시작하는 실습자에게

이 저장소는 DVS 실물 검증 전 단계다. PC에서 인계 자료를 확인할 수 있다. 아래 명령은 보드에 접근하지 않는다.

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

[인계 문서](HANDOFF_KO.md)의 모듈 확인과 별도 부팅 준비부터 진행한다. 현재 센서에 맞는 부팅 설정을 준비하기 전에 센서 교체나 전원 인가를 하지 않는다. 이후 실물에서 검증된 명령만 이 문서에 추가한다.
