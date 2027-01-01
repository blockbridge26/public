# 블록브릿지 플러그인

[English](README.md) · **한국어**

블록브릿지 PC 앱이 마인크래프트 서버에 넣는 것과 같은 플러그인 파일이에요.

## 무료로 누구나

- 이 플러그인은 무료예요. 블록브릿지에 가입하지 않아도, 블록브릿지 서비스와 상관없이 누구나 내려받아 자기 마인크래프트 서버에 쓸 수 있어요.
- 블록브릿지 서비스에 연결해야 하는 기능(웹 음성 채팅처럼 블록브릿지 서버를 거치는 기능)은 블록브릿지로 연 마인크래프트 서버에서만 동작해요.
- 블록브릿지 PC 앱에서도 이 플러그인은 선택이에요. 끄면 PC 앱이 이 파일을 마인크래프트 서버에 넣지 않아요.
- 소스 코드는 공개하지 않아요.

## 파일

| 파일 | 내용 |
| --- | --- |
| [BlockBridge.jar](BlockBridge.jar) | 플러그인 파일. Paper·Purpur·Folia 마인크래프트 서버의 `plugins` 폴더에 넣어요 |
| [BlockBridge.jar.sha256](BlockBridge.jar.sha256) | 파일 확인용 SHA-256 값 |

SHA-256: `64390b1264a6e3f85da946ade458acccf2331988fab44fbd094a33ecaf5d47b4`

내려받은 파일이 같은지 확인하는 법:

- 윈도우: `certutil -hashfile BlockBridge.jar SHA256`
- 리눅스·macOS: `sha256sum BlockBridge.jar` 또는 `shasum -a 256 BlockBridge.jar`

## 함께 들어 있는 오픈 소스

이 jar 안에는 Rhino(Mozilla Public License 2.0, 소스: <https://github.com/mozilla/rhino>)와 Gson(Apache License 2.0, 소스: <https://github.com/google/gson>)이 들어 있어요. 라이선스 전문은 jar 안의 `META-INF/` 에 있어요.

## 면책

마인크래프트 공식 서비스가 아니며, Mojang·Microsoft의 승인을 받거나 관련된 서비스가 아니에요.

## 문의

문의는 <https://blockbrg.com> 의 문의하기에서 남겨 주세요.
