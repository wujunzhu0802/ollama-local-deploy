"""Open a real Windows cmd window, run commands, capture that window as evidence.

Usage: python terminal_shot.py <output.png> <window-title> <command1> [command2 ...]

Environment:
  OLLAMA_BIN_DIR  directory prepended to PATH inside the console (optional)
  SHOT_WAIT       max seconds to wait for the last command to finish (default 240)
"""
import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes
from PIL import ImageGrab

CREATE_NEW_CONSOLE = 0x00000010
SW_RESTORE = 9


def find_window(title):
    user32 = ctypes.windll.user32
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    for _ in range(25):
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            return hwnd
        time.sleep(0.4)
    return None


def window_rect(hwnd):
    rect = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def main():
    out = os.path.abspath(sys.argv[1])
    title = sys.argv[2]
    commands = sys.argv[3:]
    workdir = os.path.dirname(out)
    tmp = os.path.join(workdir, "_run_commands.cmd")
    marker = os.path.join(workdir, "_commands_done.flag")
    with open(marker, "w", encoding="utf-8") as f:
        f.write("")

    lines = [
        "@echo off",
        "chcp 65001 >nul",
        "mode con: cols=160 lines=40",
        "color 0F",
    ]
    ollama_dir = os.environ.get("OLLAMA_BIN_DIR")
    if ollama_dir:
        lines.append('set "PATH=%s;%%PATH%%"' % ollama_dir)
    lines += [
        "title " + title,
        "echo ============================================================",
        "echo   " + title,
        "echo ============================================================",
        "echo.",
    ]
    for cmd in commands:
        lines.append("echo ^> " + cmd)
        lines.append(cmd)
        lines.append("echo.")
    lines.append("echo [done]")
    lines.append('echo done > "%s"' % marker)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")

    proc = subprocess.Popen(
        ["cmd.exe", "/k", tmp],
        creationflags=CREATE_NEW_CONSOLE,
        cwd=workdir,
    )
    try:
        hwnd = find_window(title)
        max_wait = int(os.environ.get("SHOT_WAIT", "240"))
        t0 = time.time()
        while time.time() - t0 < max_wait:
            try:
                with open(marker, "r", encoding="utf-8") as f:
                    if f.read().strip() == "done":
                        break
            except OSError:
                pass
            time.sleep(1)
        time.sleep(2)
        if hwnd:
            user32 = ctypes.windll.user32
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.SetForegroundWindow(hwnd)
            # pin the console to the top-left and keep it above other windows
            user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND,
                                           ctypes.c_int, ctypes.c_int,
                                           ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            user32.SetWindowPos(hwnd, wintypes.HWND(-1), 20, 20, 0, 0, 0x0001 | 0x0040)
            time.sleep(2)
            box = window_rect(hwnd)
            ImageGrab.grab(bbox=box, all_screens=True).save(out)
            print("saved window crop", box, "->", out, flush=True)
        else:
            ImageGrab.grab(all_screens=True).save(out)
            print("saved full screen ->", out, flush=True)
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
