"""Write, judge, take and close handoff files. Existing lines are never rewritten or deleted."""
import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import settings

HERE = Path(__file__).resolve().parent
TITLES = {"goal": {"en": "Goal", "ko": "목표"},
          "reason": {"en": "Reason", "ko": "근거"},
          "done": {"en": "Done when", "ko": "완료 기준"},
          "session": {"en": "Session id", "ko": "세션 식별자"},
          "prompt": {"en": "Start prompt", "ko": "시작 프롬프트"},
          "log": {"en": "Log", "ko": "기록"}}
JUDGED = ("goal", "reason", "done", "session", "prompt")
KEYS = {title: key for key, names in TITLES.items() for title in names.values()}
STATES = {"created": "waiting", "taken": "taken", "closed": "closed"}
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")
IDENT = re.compile(r"\d{8}-\d{4}-[a-z0-9][a-z0-9-]{0,60}")
CODE = re.compile("`[^`]+`")
CRITERION = re.compile(r"- \[([ xX])\] (.+?) \| (?:check|확인): ?(.*?)(?: \| (?:result|결과): ?(.*))?")
SOURCE = re.compile(r"- (?:source|근거 파일): ?(.+)")
ENTRY = re.compile(r"- (\S+) \| (created|taken|closed) \| (.+)")
VAGUE = re.compile(r"\bworks? (?:well|correctly|properly|fine|as expected)\b|\blooks? (?:good|fine|right)\b"
                   r"|\bgood enough\b|\bas (?:needed|appropriate)\b|\b(?:properly|appropriately)\b"
                   r"|잘 (?:동작|작동|된|됨|되)|적절(?:히|하게)|문제 ?없이|정상(?:적으로)? ?(?:동작|작동)|제대로", re.I)
TEMPLATE = {
    "en": """# {title}

## Goal
<!-- One or two sentences: what this work must achieve. -->

## Reason
<!-- One sentence: why you hand it over. Then at least one file that backs it up.
- The session is almost out of context.
- source: `path of the file` -->

## Done when
<!-- One line per action. Name a command, file or value in backticks and say what passing looks like.
- [ ] action | check: `command` exits 0 | result: -->

## Session id
- {session}

## Where it stands
<!-- State what is true now, not what you did. Say where the changes are: committed, pushed, or only on this computer. Name blockers. -->

## Files
<!-- - `path`: what it is for. Only files this session opened or changed. -->

## Next steps
<!-- - [ ] first concrete action -->

## Start prompt
<!-- One or two commands to paste into the next session. Name the target in backticks. -->

## Log
- {time} | created | {by}
""",
    "ko": """# {title}

## 목표
<!-- 이 일로 이루려는 것을 한두 문장으로 적으십시오. -->

## 근거
<!-- 왜 넘기는지 한 문장과 그 판단을 뒷받침하는 파일을 하나 이상 적으십시오.
- 세션의 문맥이 거의 찼습니다.
- 근거 파일: `파일 경로` -->

## 완료 기준
<!-- 행동마다 한 줄씩 적으십시오. 명령, 파일, 값을 백틱으로 적고 통과한 모습을 쓰십시오.
- [ ] 행동 | 확인: `명령` 종료 코드 0 | 결과: -->

## 세션 식별자
- {session}

## 현재 상태
<!-- 한 일이 아니라 지금 상태를 적으십시오. 변경이 커밋됐는지, 푸시됐는지, 이 컴퓨터에만 있는지, 막힌 것이 있는지 적으십시오. -->

## 참조 파일
<!-- - `경로`: 용도. 이번 세션에서 읽거나 고친 파일만 적으십시오. -->

## 다음 할 일
<!-- - [ ] 첫 번째 구체적 행동 -->

## 시작 프롬프트
<!-- 다음 세션에 붙여 넣을 명령형 한두 문장입니다. 대상을 백틱으로 적으십시오. -->

## 기록
- {time} | created | {by}
"""}
UNKNOWN = {"en": "unknown: no session variable was found", "ko": "미확인: 세션 변수를 찾지 못했습니다"}


def stamp():
    return datetime.now().astimezone()


def one_line(value, what):
    value = value.strip()
    if not value or len(value.splitlines()) != 1:
        raise ValueError("Use one line for the " + what + ".")
    return value


def session_id(cfg, given=None):
    """Look the identifier up. Never guess it."""
    if given is not None:
        return one_line(given, "session id")
    names = cfg.get("session_env", [])
    if not isinstance(names, list):
        raise ValueError("Set session_env to a list of variable names.")
    for key in names:
        value = os.environ.get(key, "").strip()
        if value:
            return one_line(value, "session id")
    return ""


def sections(text):
    """Return the known sections as lists of non-empty lines. Comments do not count as content."""
    found, current, fenced, last = {}, None, False, None
    for line in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        if line.startswith("```"):
            fenced = not fenced
            continue
        if line.startswith("## ") and not fenced:
            title = line[3:].strip()
            current = last = KEYS.get(title, title)
            if current in TITLES and current in found:
                raise ValueError("Duplicate section: " + title)
            found.setdefault(current, [])
        elif current and line.strip():
            found[current].append(line.strip())
    if last != "log":
        raise ValueError("Keep the Log section last.")
    return found


def state(parts):
    entries = [m.groups() for m in map(ENTRY.fullmatch, parts["log"]) if m]
    if not entries:
        raise ValueError("The Log section has no entry.")
    return entries[-1]


def criteria(parts):
    """Return (number, met, action, check, result). A line in another shape has no check."""
    out = []
    for number, line in enumerate(parts.get("done", []), 1):
        match = CRITERION.fullmatch(line)
        if match:
            mark, action, check, result = match.groups()
            out.append((number, mark != " ", action, check.strip(), (result or "").strip()))
        else:
            out.append((number, False, line, "", ""))
    return out


def observable(check):
    plain = CODE.sub("", check)
    vague = VAGUE.search(plain)
    if not check:
        return "no check"
    if vague:
        return 'vague words "%s"' % vague.group()
    if not CODE.search(check):
        return "no command, file or value in backticks"
    if not re.search(r"\w", plain):
        return "does not say what passing looks like"
    return ""


def judge(text):
    """Return (item, notes) for each judged item. Empty notes mean the item is ready."""
    parts = sections(text)
    notes = {key: [] for key in JUDGED}
    for key in JUDGED:
        if not parts.get(key):
            notes[key].append("missing" if key not in parts else "empty")
    if parts.get("reason"):
        sources = [line for line in parts["reason"] if SOURCE.fullmatch(line)]
        if not sources:
            notes["reason"].append("no source file")
        if len(sources) == len(parts["reason"]):
            notes["reason"].append("no sentence that says why")
    for number, _, _, check, _ in criteria(parts):
        problem = observable(check)
        if problem:
            notes["done"].append("line %d: %s" % (number, problem))
    if parts.get("session"):
        first = parts["session"][0].lstrip("- ")
        if re.fullmatch(r"(?:unknown|미확인)\W*", first, re.I):
            notes["session"].append("unknown without a reason")
    if parts.get("prompt") and not CODE.search(" ".join(parts["prompt"])):
        notes["prompt"].append("no target in backticks")
    return list(notes.items())


def report(ident, text, lang):
    rows = judge(text)
    parts = sections(text)
    current = STATES[state(parts)[1]]
    print("Handoff %s | %s" % (ident, current))
    print("Item | Verdict | Note")
    for key, notes in rows:
        print("%s | %s | %s" % (TITLES[key][lang], "FAIL" if notes else "ok", "; ".join(notes) or "-"))
    failed = sum(1 for _, notes in rows if notes)
    if failed:
        print("Not ready. Fix %d item(s) and check again." % failed)
    elif current == "closed":
        print("Already closed.")
    else:
        print("Ready. Paste this into the next session:")
        print("  " + " ".join(parts["prompt"]))
    return not failed


def new(cfg, slug, title=None, given=None, now=None):
    if not slug or not SLUG.fullmatch(slug):
        raise ValueError("Use lowercase letters, digits and hyphens for the name.")
    lang = cfg["language"]
    now = now or stamp()
    found = session_id(cfg, given)
    path = Path(cfg["directory"]) / (now.strftime("%Y%m%d-%H%M-") + slug + ".md")
    text = TEMPLATE[lang].format(title=one_line(title or slug, "title"), session=found or UNKNOWN[lang],
                                 time=now.isoformat(timespec="seconds"), by=found or "unknown")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(text)
    print("Created " + str(path))
    print("Fill every section, then run check --name " + path.stem)
    return path


def handoffs(cfg):
    folder = Path(cfg["directory"])
    return sorted(p for p in folder.glob("*.md") if IDENT.fullmatch(p.stem) and p.is_file() and not p.is_symlink())


def find(cfg, name):
    if not name:
        raise ValueError("Pass --name with the handoff to use.")
    paths = handoffs(cfg)
    exact = [p for p in paths if p.stem == name]
    matches = exact or [p for p in paths if p.stem[14:] == name]
    if len(matches) != 1:
        raise ValueError("%d handoffs match %s. Use the full name from list." % (len(matches), name))
    return matches[0]


def listing(cfg, everything=False, now=None):
    """Show every open handoff. There is no date window, so an old one cannot drop out of sight."""
    now = now or stamp()
    counts = {"waiting": 0, "taken": 0, "closed": 0, "unreadable": 0}
    print("Handoff | State | Days | Goal")
    for path in handoffs(cfg):
        try:
            text = path.read_text(encoding="utf-8")
            parts = sections(text)
            event = state(parts)[1]
            created = next(match.group(1) for match in map(ENTRY.fullmatch, parts["log"]) if match)
            days = (now - datetime.fromisoformat(created)).days
            current = STATES[event]
            goal = (parts.get("goal") or ["-"])[0]
            to_fix = sum(1 for _, notes in judge(text) if notes)
        except (ValueError, OSError, TypeError) as exc:
            counts["unreadable"] += 1
            print("%s | unreadable | - | %s" % (path.stem, exc))
            continue
        counts[current] += 1
        if current != "closed" or everything:
            shown = current + (", %d to fix" % to_fix if to_fix else "")
            print("%s | %s | %d | %s" % (path.stem, shown, days, goal))
    print(" | ".join("%s %d" % (name.capitalize(), count) for name, count in counts.items() if count or name != "unreadable"))


def move(path, event, by, lang, now=None):
    """Append one log line under a lock, so two sessions on one computer cannot take the same handoff."""
    with path.open("a+", encoding="utf-8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        text = stream.read()
        parts = sections(text)
        when, last, who = state(parts)
        expected = "created" if event == "taken" else "taken"
        if last != expected:
            raise ValueError("This handoff is %s since %s by %s." % (STATES[last], when, who))
        if any(notes for _, notes in judge(text)):
            report(path.stem, text, lang)
            return False
        rows = criteria(parts)
        if event == "closed":
            left = 0
            print("Line | Met | Action | Result")
            for number, met, action, _, result in rows:
                verdict = "yes" if met and result else "NO"
                left += verdict == "NO"
                note = result or "no result"
                if result and not met:
                    note += " (box not checked)"
                print("%d | %s | %s | %s" % (number, verdict, action, note))
            if left:
                print("Not closed. %d of %d criteria are not met." % (left, len(rows)))
                return False
        time = (now or stamp()).isoformat(timespec="seconds")
        stream.write(("" if text.endswith("\n") else "\n") + "- %s | %s | %s\n" % (time, event, by))
    if event == "closed":
        print("Closed at %s by %s" % (time, by))
        return True
    print("Taken at %s by %s" % (time, by))
    print("Goal: " + " ".join(parts["goal"]))
    for number, _, action, check, _ in rows:
        print("Done when %d: %s | %s" % (number, action, check))
    print("Start: " + " ".join(parts["prompt"]))
    return True


def example():
    data = json.loads((HERE / "example.json").read_text(encoding="utf-8"))
    lang = settings.read(settings.DEFAULTS)["language"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / (data["id"] + ".md")
        text = "\n".join(data["document"]) + "\n"
        taken, closed = (datetime.fromisoformat(data[key]) for key in ("taken", "closed"))
        path.write_text(text, encoding="utf-8")
        print("[1] check")
        report(path.stem, text, lang)
        text = text.replace(*data["rewrite"])
        path.write_text(text, encoding="utf-8")
        print("\n[2] check, after line 1 is rewritten")
        report(path.stem, text, lang)
        print("\n[3] list, in a later session")
        listing({"directory": tmp}, now=taken)
        print("\n[4] take")
        move(path, "taken", data["receiver"], lang, taken)
        print("\n[5] close, before the results are written")
        move(path, "closed", data["receiver"], lang, closed)
        text = path.read_text(encoding="utf-8")
        for pair in data["results"]:
            text = text.replace(*pair)
        path.write_text(text, encoding="utf-8")
        print("\n[6] close, with a result on every line")
        move(path, "closed", data["receiver"], lang, closed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["setup", "config", "example", "new", "check", "list", "take", "close"])
    parser.add_argument("--directory")
    parser.add_argument("--name")
    parser.add_argument("--title")
    parser.add_argument("--session")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--lang", choices=["en", "ko"])
    args = parser.parse_args()
    if args.command == "example":
        example()
        return 0
    if args.command == "setup":
        settings.setup(args.directory)
        return 0
    cfg = settings.load(args.directory)
    if args.command == "config":
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
        return 0
    cfg["language"] = args.lang or cfg["language"]
    if cfg["language"] not in ("en", "ko"):
        raise ValueError("Set language to en or ko.")
    if args.command == "new":
        new(cfg, args.name, args.title, args.session)
        return 0
    if args.command == "list":
        listing(cfg, args.all)
        return 0
    path = find(cfg, args.name)
    if args.command == "check":
        done = report(path.stem, path.read_text(encoding="utf-8"), cfg["language"])
    else:
        by = session_id(cfg, args.session) or "unknown"
        done = move(path, "taken" if args.command == "take" else "closed", by, cfg["language"])
    return 0 if done else 1


if __name__ == "__main__":
    try:
        code = main()
    except (ValueError, OSError, TypeError, AttributeError, KeyError) as exc:
        sys.exit("Check the handoff and the configuration before retrying. " + str(exc))
    sys.exit(code)
