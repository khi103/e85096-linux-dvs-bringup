# 단안 DVS 설치 파일 만들기

Linux 전체를 설치하려면 [설치 이미지와 ext4 복원 절차](IMAGE_KO.md)를 먼저 읽는다. 아래 두 ZIP은 앱과 재생의 재현에 쓰인다.

현재 실습 보드는 [수정판의 DC 단독 기동](REPORT_EVIDENCE_KO.md#수정판의-dc-단독-실측)까지 확인했다. 실습자는 [일상적인 기동과 종료](STARTUP_KO.md#이미-연결한-dvs를-일상적으로-사용할-때)를 따른다. 이 문서는 별도 PC에서 설치 파일을 만드는 경우에 사용한다. 전원이 들어온 보드나 카메라에 접근하지 않는다.

## 현재 실습 보드에 배치한 앱 재현

[호스트 조립기](../tools/release_app.py)는 배치 당시의 부팅 이미지나 개인 백업을 읽지 않는다. 아래에 적은 플랫폼 소스 6개, 승인된 모듈 3개와 분리형 DTB, 이 프로젝트의 코드와 모델로 설치 파일을 다시 만든다. 역할별 SHA-256은 [배치 제어기](../tools/rollout.py)가 고정한다. 실물 확인과 복귀본 검사는 [기존 설치 절차](STARTUP_KO.md#기존-부팅을-유지하는-방법)에 남아 있다.

| 필요한 입력 | 확인 방법 |
| --- | --- |
| [E850 Linux 카메라 플랫폼](https://github.com/khi103/e85096-linux-camera-bringup/tree/74bba0b3289ffc761673adaab732f4a1a10777a5) | Git 이력에서 서비스와 모듈 목록, 시작 계획과 코드, 부팅 환경 참고문, 전원 종료 코드만 읽는다. [원본 지문](../tools/baseline.py)을 각각 대조한다. |
| DVS 입력 폴더 | 정식 사용 권한이 있는 [드라이버 빌드](DRIVER_KO.md) 결과 중 아래 5개가 필요하다. 설정표와 센서 정의는 공급자에게 해당 모듈 버전으로 요청한다. 권리와 지문을 확인하기 전에는 유사 센서 설정으로 대체하지 않는다. |
| 빌드 도구 | WSL Ubuntu 24.04 일반 사용자, Python 3.12.3, AArch64 GCC 13.3.0, GNU binutils. 다른 빌드 도구가 다른 코드를 만들면 중단한다. |

| 드라이버 입력 | SHA-256 |
| --- | --- |
| modules.json | `feb0e73dfd8586ca43abc7e3e6f1fb5f64f5240640bc65d470472a5024ba2e8e` |
| e850-dvs-ports.ko | `ddda6b37841b042ec2d60195ca7df9455b800c8f81ccc4fe5a8502b6e321bbd1` |
| fimc-is.ko | `c21790689e8f68325376f8d903fffdd70a8e21cf418a921d67ffc8b2f9b7cafe` |
| is-cis-s5krc1s.ko | `cf1b63c4b3d41ea3c84f7bc456a3908a156e22c47e42290651b059cb26d1f99d` |
| ports.dtb | `3367578bdbf5843861af19d22320011261f5dc3e2b25265cde857d8c26110a99` |

아래 명령은 DVS 저장소 최상위에서 실행한다. 처음 준비한 PC에서는 권한이 있는 다섯 파일을 `private/driver`에 둔다. 이미 플랫폼 저장소가 있으면 복제 단계를 생략한다. 기존 작업 트리와 브랜치를 변경하지 않는다.

```bash
umask 077
git clone --no-checkout https://github.com/khi103/e85096-linux-camera-bringup.git ../e85096-linux-camera-bringup
python3 -IB tools/release_app.py --ov ../e85096-linux-camera-bringup --driver private/driver
```

`PRIVATE_BUILD`가 가리키는 새 디렉터리를 `DELIVERY`에 지정한다. `VERIFIED_APPLICATION_ONLY`가 표시된 경우에만 다음 검사를 진행한다.

```bash
python3 -IB tests/test_release_app.py --delivery "$DELIVERY"
sha256sum "$DELIVERY/install.zip" "$DELIVERY/replay.zip"
```

| 결과 | 크기와 SHA-256 |
| --- | --- |
| install.zip | 3,309,867바이트, 26개 항목. `ef7b6d5d4e5eb81de37640130f39f4a49bdfac02d97851bba0ba32bad1342ed7` |
| replay.zip | 779,401바이트, 16개 항목. `6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983` |
| receipts.json | 두 파일의 길이, 파일 수, ZIP과 내부 파일 목록의 SHA-256을 구분한다. |

설치 ZIP은 검증한 기존 보드의 선택기용이다. Fastboot 입력으로 사용하거나 새 보드에 그대로 풀지 않는다. 재생 ZIP에는 센서 드라이버가 없다. Git에는 조립기, 공개 가능한 소스와 검증 기록을 넣는다. 두 ZIP, 고객별 설정표, 펌웨어, GPU 배포본, 비밀번호, SSH 키와 원문 로그는 비공개로 관리한다.
