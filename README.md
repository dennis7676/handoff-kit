# Handoff Kit

[English](README.en.md)

**하던 일을 새 세션이나 다른 에이전트에게 넘길 때, 무엇을 하면 끝나는지까지 적어서 넘깁니다.**

![끝을 확인할 수 있게 고쳐서 넘기는 모습](docs/overview.ko.svg)

## 이럴 때 쓰십시오

- 에이전트와 나눈 대화가 길어져 새 세션으로 옮겨야 할 때
- 하던 일을 다른 에이전트나 다른 컴퓨터에 맡길 때
- 넘긴 일이 끝났는지 알 수 없어 목록에 쌓일 때

## 시작하는 법

1. Claude Code가 있는 컴퓨터의 터미널에서 두 줄을 실행하십시오.

<pre>claude plugin marketplace add dennis7676/handoff-kit
claude plugin install handoff-kit@handoff-kit-catalog</pre>

2. 새 세션을 열고 `/handoff-kit:handoff-kit`을 입력한 뒤 이렇게 말하십시오. **"이 일을 다음 세션으로 넘겨 주세요"**
3. 목표, 완료 기준, 시작할 때 붙여 넣을 문장이 담긴 파일 하나를 받습니다. 새 세션에서 "대기 중인 핸드오프를 이어받아 주세요"라고 말하면 이어서 일합니다. 완료 기준마다 결과를 적어야 닫힙니다.

핸드오프는 지난 대화의 요약이 아닙니다. 다음 세션이 닫을 수 있는 일입니다.

## 30초 안에 예제 확인하기

설치하지 않고 먼저 볼 수도 있습니다. 저장소를 내려받은 폴더에서 아래 두 줄을 실행하십시오. 예제는 저장소에 든 가상 핸드오프 한 건을 임시 폴더에서 처음부터 끝까지 처리합니다. 컴퓨터의 다른 파일은 읽지 않습니다.

```sh
tool=plugins/handoff-kit/scripts/main.py
python3 "$tool" example
```

<details>
<summary>예제 출력 전체 보기</summary>

```text
[1] check
Handoff 20260105-1840-rename-exports | waiting
Item | Verdict | Note
Goal | ok | -
Reason | ok | -
Done when | FAIL | line 1: vague words "works well"
Session id | ok | -
Start prompt | ok | -
Not ready. Fix 1 item(s) and check again.

[2] check, after line 1 is rewritten
Handoff 20260105-1840-rename-exports | waiting
Item | Verdict | Note
Goal | ok | -
Reason | ok | -
Done when | ok | -
Session id | ok | -
Start prompt | ok | -
Ready. Paste this into the next session:
  Run `rename.py` on a copy of `exports`, compare the 12 names with `docs/export-plan.md`, then rename the originals.

[3] list, in a later session
Handoff | State | Days | Goal
20260105-1840-rename-exports | waiting | 1 | Name every export file by date so the monthly report can find it.
Waiting 1 | Taken 0 | Closed 0

[4] take
Taken at 2026-01-07T09:10:00+09:00 by example-session-2
Goal: Name every export file by date so the monthly report can find it.
Done when 1: Rename the old files | `python3 rename.py --dry-run` prints 0 files to rename
Done when 2: Keep every file | `ls exports` shows 12 names
Start: Run `rename.py` on a copy of `exports`, compare the 12 names with `docs/export-plan.md`, then rename the originals.

[5] close, before the results are written
Line | Met | Action | Result
1 | NO | Rename the old files | no result
2 | NO | Keep every file | no result
Not closed. 2 of 2 criteria are not met.

[6] close, with a result on every line
Line | Met | Action | Result
1 | yes | Rename the old files | printed 0 at 09:32
2 | yes | Keep every file | 12 names at 09:33
Closed at 2026-01-07T09:45:00+09:00 by example-session-2
```

</details>

1단계에서 "the export works well"은 미통과입니다. 읽는 사람마다 판정이 다를 수 있기 때문입니다. 5단계에서는 결과가 비어 있어 닫히지 않습니다.

## 왜 요약으로는 부족합니까

요약은 지난 일을 설명합니다. 받는 세션에 필요한 것은 무엇을 하면 끝나는지입니다. 끝을 판정할 수 없는 핸드오프는 아무도 닫지 못하고 목록에 남습니다. 그래서 네 항목을 요구합니다.

| 항목 | 적을 것 | 도구가 미통과로 판정하는 경우 |
|---|---|---|
| 근거 | 왜 넘기는지 한 문장과 그 판단을 뒷받침하는 파일 | 문장이나 파일이 없습니다. |
| 목표 | 이 일로 이루려는 것 | 비어 있습니다. |
| 완료 기준 | 행동마다 한 줄, 확인 방법과 통과한 모습 | "잘 동작함" 같은 표현이 있거나, 백틱으로 적은 명령, 파일, 값이 없거나, 통과한 모습이 없습니다. |
| 세션 식별자 | 이 일을 한 세션의 식별자 | 비어 있거나 이유 없이 "미확인"만 있습니다. |

여기에 다음 세션에 붙여 넣을 시작 프롬프트를 더합니다. "이어서 해 줘"는 대상이 없어서 미통과입니다. 백틱으로 적은 파일, 명령, 식별자가 하나 이상 있어야 합니다.

시각과 식별자는 기억으로 적지 않습니다. 시각은 도구가 컴퓨터의 시계로 찍습니다. 세션 식별자는 환경 변수에서 조회합니다.

만든 사람은 이 도구의 바탕이 된 개인용 스킬에서 handoff를 484회, handon을 413회 호출했습니다.

## 완료 기준 쓰는 법

| 미통과 | 통과 |
|---|---|
| 내보내기가 잘 동작함 | `python3 rename.py --dry-run`이 바꿀 파일 0개를 출력함 |
| 테스트를 적절히 추가 | `python3 -m unittest` 종료 코드 0 |
| 문서 정리 완료 | `docs/guide.md`에 "설치" 절이 있음 |

한 줄에 행동 하나를 적으십시오. 형식은 다음과 같습니다.

```text
- [ ] 이전 파일 이름 바꾸기 | 확인: `ls exports`에 이름 12개가 나옴 | 결과:
```

## 설치하기

가장 빠른 방법은 [시작하는 법](#시작하는-법)의 두 줄입니다. 아래는 저장소를 내려받아 쓰는 방법입니다.

macOS 또는 Linux에서 Python 3.9 이상을 사용하십시오. Git으로 내려받거나 ZIP을 풀면 됩니다. 추가 패키지는 필요 없습니다. 다른 코딩 에이전트에서도 아래 명령을 그대로 사용할 수 있습니다.

Claude Code에서 사용하려면 저장소 루트에서 다음 명령을 실행하십시오.

```sh
claude plugin marketplace add .
claude plugin install handoff-kit@handoff-kit-catalog
```

새 세션에서 `/handoff-kit:handoff-kit`을 입력한 뒤 "이 일을 다음 세션으로 넘겨 주세요" 또는 "대기 중인 핸드오프를 이어받아 주세요"라고 요청하십시오. 설치한 플러그인을 중지하려면 Claude Code의 플러그인 메뉴에서 비활성화하십시오.

## 처음 설정하기

1. 핸드오프를 모아 둘 폴더를 만들고 지정하십시오. 해당 폴더가 이미 있어야 합니다.

```sh
mkdir -p "$HOME/handoffs"
python3 "$tool" setup --directory "$HOME/handoffs"
python3 "$tool" config
```

2. 처음 설정하면 `~/.config/handoff-kit/config.json`이 생깁니다. XDG_CONFIG_HOME을 지정했다면 해당 폴더 아래에 저장합니다. [예시 설정](config.example.json)을 참고하십시오.

## 넘기기

1. 새 핸드오프를 만드십시오. 파일 이름 앞에 시각이 붙습니다. 같은 이름의 파일이 있으면 덮어쓰지 않고 중단합니다.

```sh
python3 "$tool" new --name rename-exports --title "내보낸 파일 이름 바꾸기" --lang ko
```

2. 만들어진 Markdown 파일의 각 절을 채우십시오. 절 안의 주석이 적을 것을 안내합니다.
3. 판정하십시오. 미통과가 있으면 종료 코드 1을 돌려줍니다. 통과하면 다음 세션에 붙여 넣을 시작 프롬프트를 출력합니다.

```sh
python3 "$tool" check --name rename-exports
```

## 이어받기

1. 대기 중인 핸드오프를 확인하십시오. 닫히지 않은 핸드오프는 오래됐어도 모두 표시합니다.

```sh
python3 "$tool" list
```

2. 하나를 맡으십시오. 목표, 완료 기준, 시작 프롬프트를 출력합니다. 다른 세션이 이미 맡았다면 중단합니다.

```sh
python3 "$tool" take --name rename-exports
```

3. 일을 시작하기 전에 핸드오프에 적힌 파일과 커밋이 이 컴퓨터에 있는지 확인하십시오. 핸드오프 파일이 도착했다고 결과물도 도착한 것은 아닙니다.
4. 완료 기준마다 확인 방법을 실행하고, 줄의 상자를 `[x]`로 바꾸고, "결과:" 뒤에 관찰한 값을 적으십시오.
5. 닫으십시오. 상자나 결과가 빠진 줄이 있으면 닫지 않고 종료 코드 1을 돌려줍니다.

```sh
python3 "$tool" close --name rename-exports
python3 "$tool" list --all
```

같은 이름의 핸드오프가 둘 이상이면 list에 나온 전체 이름을 사용하십시오.

## 도구가 바꾸는 것

- new는 새 파일 하나를 만듭니다.
- take와 close는 해당 파일의 마지막에 한 줄을 덧붙입니다. 이미 적힌 줄은 바꾸거나 지우지 않습니다.
- git 명령을 실행하지 않습니다. 할 일 목록이나 다른 장부도 고치지 않습니다.
- 맡은 것을 되돌리려면 파일의 기록 절에서 마지막 줄을 직접 지우십시오. 핸드오프를 없애려면 파일을 직접 지우십시오.

## 설정 항목

폴더 경로는 명령 인자 `--directory`, 환경 변수 `HANDOFF_KIT_DIRECTORY`, 사용자 설정, 기본값 순으로 선택합니다. 처음 setup에 지정한 경로를 저장합니다. 이후에는 설정 파일을 직접 수정하십시오.

| 항목 | 기본값 | 용도 |
|---|---|---|
| version | 1 | 설정 형식을 구분합니다. |
| directory | 홈 아래 handoffs | 핸드오프를 저장할 폴더를 지정합니다. |
| language | en | 새 파일의 절 제목과 안내를 en 또는 ko로 만듭니다. 명령에 `--lang ko`를 붙여도 됩니다. |
| session_env | CLAUDE_CODE_SESSION_ID | 세션 식별자를 조회할 환경 변수 이름의 목록입니다. 앞에서부터 값이 있는 것을 사용합니다. |

## 업데이트하기

Git으로 받았다면 저장소에서 `git pull --ff-only`를 실행하십시오. ZIP을 사용한다면 새 폴더에 압축을 푸십시오. 플러그인은 마켓플레이스를 갱신한 뒤 업데이트하십시오. 사용자 설정과 핸드오프는 저장소 밖에 남습니다. 새 설정 항목은 실행할 때 기본값으로 채웁니다. 기존 파일은 변경하지 않습니다.

## 자주 묻는 질문

**도구가 결과의 진위도 확인합니까?** 확인하지 않습니다. 완료 기준의 형식과 결과가 적혔는지만 판정합니다. 결과가 맞는지는 확인 방법을 다시 실행한 사람이나 에이전트가 판단합니다. 받는 쪽이 완료 기준 자체를 고친 것도 알아내지 못합니다.

**다른 코딩 에이전트의 세션 식별자는 어떻게 적습니까?** 해당 에이전트가 제공하는 환경 변수 이름을 session_env에 추가하십시오. 변수가 없다면 `--session` 뒤에 조회한 값을 적으십시오.

**다른 컴퓨터로 넘길 수 있습니까?** 두 컴퓨터가 함께 쓰는 폴더를 지정하면 파일을 주고받을 수 있습니다. 같은 핸드오프를 동시에 맡지 못하게 하는 잠금은 한 컴퓨터 안에서만 동작합니다. 다른 컴퓨터와 함께 쓴다면 맡은 뒤 list로 다시 확인하십시오.

**비밀번호나 접속 키를 적어도 됩니까?** 적지 마십시오. 값 대신 보관한 위치나 환경 변수 이름을 적으십시오.

## 문제 해결

- vague words가 표시되면 해당 표현을 명령, 파일, 값으로 바꾸십시오. 백틱 안의 표현은 판정하지 않습니다.
- no check가 표시되면 줄의 형식을 확인하십시오. "| 확인:"과 "| 결과:"가 모두 필요합니다.
- Keep the Log section last가 표시되면 기록 절을 파일의 마지막으로 옮기십시오.
- 목록에 파일이 없으면 이름을 확인하십시오. 도구가 만든 이름 형식의 파일만 표시합니다.
- "No folder is set yet"가 표시되면 "처음 설정하기"의 setup 명령을 먼저 실행하십시오.
- "Folder not found"가 표시되면 폴더가 있는지 확인하십시오. 새 터미널에서는 먼저 예제의 tool 변수를 다시 지정하십시오.

## 관련 자료

[변경 내역](CHANGELOG.md), [참여 방법](CONTRIBUTING.md), [보안 안내](SECURITY.md)를 확인하십시오. [MIT](LICENSE) 조건을 따릅니다.
