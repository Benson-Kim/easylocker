"""Walks through the demo of the field app on an Android device that adb can reach."""

import html
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

APP = "ke.easylocker.field.demo"
PATIENCE_S = 60
MOST_CRASH_LINES = 80
NODE = re.compile(r"<node ([^>]*)>")
FIELD = re.compile(r'([\w-]+)="([^"]*)"')
BOUNDS = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")


@dataclass(frozen=True)
class Item:
    words: str
    is_field: bool
    middle: tuple[int, int]


def adb(*arguments: str) -> bytes:
    program = shutil.which("adb")
    if program is None:
        raise SystemExit("adb is not on PATH")
    command = [program, *arguments]
    return subprocess.run(  # noqa: S603
        command, check=True, capture_output=True, timeout=120
    ).stdout


def on_screen() -> list[Item]:
    try:
        adb("shell", "uiautomator", "dump", "/sdcard/window.xml")
        window = adb("exec-out", "cat", "/sdcard/window.xml").decode()
    except subprocess.CalledProcessError:
        return []
    items = []
    for text in NODE.findall(window):
        node = {name: html.unescape(value) for name, value in FIELD.findall(text)}
        words = node.get("content-desc") or node.get("text") or ""
        found = BOUNDS.fullmatch(node.get("bounds", ""))
        if found and words:
            left, top, right, bottom = map(int, found.groups())
            is_field = node.get("class") == "android.widget.EditText"
            items.append(Item(words, is_field, ((left + right) // 2, (top + bottom) // 2)))
    return items


def is_running() -> bool:
    try:
        return bool(adb("shell", "pidof", APP).strip())
    except subprocess.CalledProcessError:
        return False


def crash_lines() -> str:
    """The end of what Android wrote about programs that stopped."""
    written = adb("logcat", "-b", "crash", "-d", "-v", "brief").decode(errors="replace")
    return "\n".join(written.splitlines()[-MOST_CRASH_LINES:]) or "Android wrote of no crash"


class Walk:
    def __init__(self, pictures: Path) -> None:
        self.pictures = pictures
        self.step = 0

    def see(self, words: str) -> Item:
        end = time.monotonic() + PATIENCE_S
        items: list[Item] = []
        while time.monotonic() < end:
            items = on_screen()
            for item in items:
                if words in item.words:
                    self.say(f"seen: {words}", items)
                    self.picture(words)
                    return item
            time.sleep(1)
        self.picture(f"missing {words}")
        self.say(f"not on the screen: {words}", items)
        print(f"the app is {'still' if is_running() else 'no longer'} running", flush=True)
        print(crash_lines(), flush=True)
        raise SystemExit(f"stopped at: {words}")

    def say(self, what: str, items: list[Item]) -> None:
        """Pictures cannot be looked at everywhere, so the log says what stood on the screen."""
        print(f"\n[{self.step + 1:02}] {what}", flush=True)
        for item in items:
            print(f"     {'(field) ' if item.is_field else ''}{item.words}", flush=True)

    def press(self, words: str) -> None:
        self.tap(self.see(words))

    def tap(self, item: Item) -> None:
        adb("shell", "input", "tap", *map(str, item.middle))
        time.sleep(1)

    def type_keys(self, digits: str) -> None:
        keys = {item.words: item for item in on_screen() if re.fullmatch(r"\d", item.words)}
        for digit in digits:
            self.tap(keys[digit])

    def picture(self, name: str) -> None:
        self.step += 1
        file = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        shot = adb("exec-out", "screencap", "-p")
        (self.pictures / f"{self.step:02}-{file}.png").write_bytes(shot)


def main(pictures: Path) -> None:
    pictures.mkdir(parents=True, exist_ok=True)
    walk = Walk(pictures)
    adb("shell", "settings", "put", "secure", "show_ime_with_hard_keyboard", "0")
    adb("shell", "monkey", "-p", APP, "-c", "android.intent.category.LAUNCHER", "1")
    walk.see("Demo, sample data")
    walk.press("Your phone number")
    field = next((item for item in on_screen() if item.is_field), None)
    if field:
        walk.tap(field)
    adb("shell", "input", "text", "0700000471")
    walk.press("Send me a code")
    walk.see("Type the code")
    walk.type_keys("123456")
    walk.press("Check")
    walk.press("Use this phone")
    walk.see("What we record about you")
    walk.press("Next")
    walk.press("I have read this")
    walk.press("Work without my position")
    walk.see("You are holding nothing")
    adb("shell", "am", "force-stop", APP)
    adb("shell", "monkey", "-p", APP, "-c", "android.intent.category.LAUNCHER", "1")
    walk.see("You are holding nothing")
    print("the demo signs in, pairs, keeps its log and opens again")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
