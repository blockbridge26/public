# 블록브릿지 대기실 (고친 NanoLimbo)

[English](README.md) · **한국어**

블록브릿지로 연 마인크래프트 서버가 꽉 차면, 블록브릿지 PC 앱은 넘친 사람이 자리가 날 때까지 같은 PC 의 작은 대기실에서 기다리게 해요. 대기실은 Nan1t 의 [NanoLimbo](https://github.com/Nan1t/NanoLimbo) 를 블록브릿지가 고친 것이에요. NanoLimbo 는 GNU General Public License v3 라서, 고친 소스도 같은 라이선스로 여기에 공개해요.

## 파일

| 파일 | 내용 |
| --- | --- |
| [nanolimbo-blockbridge.patch](nanolimbo-blockbridge.patch) | 블록브릿지가 바꾼 것 전부(아래 업스트림 커밋 위에 얹는 패치 하나) |
| [LICENSE](LICENSE) | GNU General Public License v3 (NanoLimbo 와 이 변경의 라이선스) |

## 같은 jar 만들기

1. `https://github.com/Nan1t/NanoLimbo.git` 를 받아 커밋 `bed6f1925be972eb5aaa722109d499a381c1a83c` 로 바꿔요.
2. 패치를 얹어요: `git apply --binary nanolimbo-blockbridge.patch`
3. `src/main/resources/dimension` 폴더를 지워요(아래 설명).
4. `gradle/libs.versions.toml` 의 `netty = "4.2.15.Final"` 을 `netty = "4.2.17.Final"` 로 바꿔요(보안 수정).
5. JDK 21 로 `./gradlew shadowJar` 를 실행해요. 결과는 `build/libs/NanoLimbo.jar` 예요.

## 블록브릿지가 바꾼 것

- 대기열 제어는 PC 앱이 표준 입력으로만 보내요(제어 포트 없음). 게임 포트는 운영체제가 고른 번호를 표준 출력으로 알려요. 표준 입력이 닫히면 대기실도 끝나요.
- 화면에 대기 순번 표시(액션바·보스바·제목), 자리가 나면 마인크래프트 서버로 이동(1.20.5+ 는 Transfer, 그 전 버전은 다시 접속하라는 안내).
- 마인크래프트 26.4·26.4.1 지원. 대기실보다 새 버전도 거절하지 않고 로그인 단계에서 순서를 지키며 기다리게 해요.
- 정품 로그인 확인(암호화·모장 세션 서버)은 PC 앱이 부탁할 때만 해요. 결과는 대기열 우선순위에만 써요. 플레이어 UUID 는 메모리에만 있어요.
- 로그 파일을 쓰지 않아서 플레이어 닉네임이 디스크에 남지 않아요.
- 버전 데이터는 jar 에 넣지 않았어요. 1.16.2 이상 클라이언트에게는 마인크래프트 게임 데이터에서 나오는 레지스트리 데이터(차원·바이옴·채팅 종류·피해 종류 등)가 필요한데, 블록브릿지는 이것을 배포하지 않아요. 어떤 버전의 사람이 처음 오면 PC 앱이 같은 PC 에서 모장 공식 주소로 그 버전의 마인크래프트 서버 jar 를 받고(모장 SHA-1 확인), 이 패치에 들어 있는 `LimboDataGen` 이 그 jar 로 데이터를 만들어요. 1.16.2~1.19.2 는 먼저 모장의 데이터 생성기를 돌려요. 그동안 그 사람은 로그인 단계에서 기다려요. 1.16·1.16.1 은 이 패치에 적은 값으로 만든 차원 하나를 써요.

블록브릿지가 바꾸거나 더한 소스 파일은 모두 맨 위에 그 사실과 날짜를 적었어요.

## 라이선스

GNU General Public License v3 이상. [LICENSE](LICENSE) 를 보세요. NanoLimbo 는 Copyright (C) 2020 Nan1t 이고, 블록브릿지의 변경도 같은 라이선스예요.

마인크래프트 공식 제품이 아니에요. 모장·마이크로소프트가 승인하거나 관련된 것이 아니에요.
