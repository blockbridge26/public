# 변경 기록 — 블록브릿지 음성 API v1

[English](CHANGELOG.md) · **한국어**

음성 API v1 의 주요 변경을 새것부터 적어요. 정식 시작 전에는 v1 이 제자리에서 바뀔 수 있어요([버전 정책](README.ko.md#버전-정책) 참고).

| 버전 | 나온 날 | 경로 |
| --- | --- | --- |
| v1 | 2026-11-29 | `/voice/v1/ws` |

## 2026-12-01

### 추가

- `me` 에 필수 필드 `earphones`(bool)를 더했어요. 마인크래프트 서버 주인이 '이어폰 필수'를 켰다는 뜻이에요. `true` 면 연결할 때마다 이어폰을 꼈는지 사용자에게 확인받은 뒤에 마이크 소리를 보내 주세요. 확인 전에도 듣기는 돼요. 확인 결과는 저장하지 마세요.

## 2026-11-30

### 문서

- 문서를 이 공개 저장소로 옮겼어요. 한국어 문서(*.ko.md)와 함께 영어 문서(README.md, SKILL.md, CHANGELOG.md)를 둬요.
- 실제로 돌려 볼 수 있는 Node.js·Python 예제와 빠른 시작([examples/](examples/)), 인증 흐름 순서 그림, 메시지마다 예시 JSON, 오류·속도 제한과 크기 제한·보안 주의 절을 더했어요.
- 프로토콜은 바뀌지 않았어요.

## 2026-11-29

### 추가

- 말하기 키 기기(`client:"ptt"`): 창 없는 짝 맺기(`pairreq`·`pairwait`·`paired`·`pttok`), 음성 웹에서 키 설정(`pttlink`·`pttreq`·`pttpair`·`pttpaired`·`pttset`·`pttunlink`·`pttcfg`), 키 상태 전달(`ptt`).
- v1 을 `/voice/v1/ws` 로 냈어요: 기기 열쇠(ECDSA P-256) 등록과 도전값 서명, 게임 주소 인증, 마인크래프트 서버 고르기와 허용 확인, [README.ko.md](README.ko.md) 에 적은 글 메시지와 소리 조각.
