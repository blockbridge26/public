# 블록브릿지 공개 파일

[English](README.md) · **한국어**

블록브릿지(<https://blockbrg.com>)의 공개 규격 문서와 기본 파일이에요. 블록브릿지에 붙는 음성 채팅 클라이언트를 만든다면 여기서 시작하세요.

이 저장소의 파일은 모두 블록브릿지 소스 저장소에서 자동으로 만들어 올려요. 여기 있는 파일을 고쳐 보내 주셔도 다음 발행 때 덮어써지니 보내지 말아 주세요.

## 목차

- [무엇이 있나](#무엇이-있나)
- [버전과 지원](#버전과-지원)
- [보안 문제 알리기](#보안-문제-알리기)
- [라이선스](#라이선스)
- [면책](#면책)
- [문의](#문의)

## 무엇이 있나

| 폴더 | 내용 | 라이선스 |
| --- | --- | --- |
| [voice-api/](voice-api/) | 음성 공개 API: 버전별 문서, AI 스킬 파일, 변경 기록, 돌려 볼 수 있는 예제. 지금 버전: [v1](voice-api/v1/) | CC BY 4.0 (예제: MIT) |
| [resourcepack/](resourcepack/) | 리소스팩 기본 파일 (준비 중) | MIT |
| [shaders/](shaders/) | 셰이더 기본 파일 (준비 중) | MIT |
| [plugin/](plugin/) | 블록브릿지 플러그인(BlockBridge.jar, 마인크래프트 서버용)과 SHA-256 값 — 누구나 무료, 소스 비공개 | 무료 사용 (plugin/README.ko.md 참고) |
| [waiting-room/](waiting-room/README.ko.md) | 블록브릿지 대기실 소스: NanoLimbo 에 얹은 변경(패치 하나)과 만드는 법 | GPL-3.0 |

음성 API 는 이 순서로 읽어 보세요.

1. [voice-api/v1/README.ko.md](voice-api/v1/README.ko.md) — 개요, 빠른 시작, 인증 흐름, 메시지 레퍼런스, 오류, 한도, 보안 주의.
2. [voice-api/v1/SKILL.ko.md](voice-api/v1/SKILL.ko.md) — 클라이언트 코드를 짜는 AI 에게 함께 주는 파일.
3. [voice-api/v1/CHANGELOG.ko.md](voice-api/v1/CHANGELOG.ko.md) — 언제 무엇이 바뀌었나.

## 버전과 지원

- 지금 음성 API 버전은 **v1** 이고 주소는 `/voice/v1/ws` 예요.
- 블록브릿지 정식 시작 전에는 v1을 제자리에서 고칠 수 있어요. 바뀐 내용은 모두 변경 기록에 적어요.
- 정식 시작 뒤에는 기존 클라이언트가 깨지지 않는 변경(필드 추가 등)만 v1 안에서 해요. 깨지는 변경은 새 경로 `/voice/v2/ws` 의 v2로 내요.
- v2가 나와도 v1은 v2가 나온 날부터 정해진 기간 동안 더 유지해요. 그 기간과 끝나는 날은 v2를 낼 때 이 저장소에 함께 알려요. 기간이 끝나면 v1 연결은 닫힘 코드 4426(지원하지 않는 버전)으로 닫혀요.

## 보안 문제 알리기

취약점은 공개 이슈가 아니라 비공개로 알려 주세요. [SECURITY.ko.md](SECURITY.ko.md) 를 보세요.

## 라이선스

- 문서(voice-api/ 의 문서와 이 안내 글): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ko). 출처(블록브릿지)를 밝히면 상업적 이용을 포함해 공유·변경할 수 있어요.
- 코드(voice-api/*/examples/ 의 예제 프로그램, 리소스팩·셰이더 기본 파일): MIT. 저작권 고지를 남기면 공개·비공개 상관없이 내 모드와 프로그램에 쓸 수 있어요.
- 플러그인(plugin/BlockBridge.jar): 누구나 무료로 내려받아 쓸 수 있고, 오픈 소스는 아니에요. 안에 든 오픈 소스는 각자의 라이선스를 따라요(plugin/README.ko.md 참고).
- 대기실(waiting-room/): 바탕인 NanoLimbo 와 같은 GNU General Public License v3. 전문은 [waiting-room/LICENSE](waiting-room/LICENSE) 에 있어요.
- 전문은 [LICENSE](LICENSE) 에 있어요.

## 면책

마인크래프트 공식 서비스가 아니며, Mojang·Microsoft의 승인을 받거나 관련된 서비스가 아니에요.

## 문의

문의는 <https://blockbrg.com> 의 문의하기에서 남겨 주세요. 로그인하면 문의를 남기고 답변을 볼 수 있어요.
