"""Start the local Web chat server detached."""
import os
import subprocess

WS = r"C:\Users\16686\WorkBuddy\2026-12-03-14-38-11"
py = r"C:\Users\16686\.workbuddy\binaries\python\envs\default\Scripts\python.exe"
script = os.path.join(WS, "ollama-local-deploy", "scripts", "web_chat_server.py")
log = open(os.path.join(WS, "_downloads", "web_ui.log"), "ab", buffering=0)
p = subprocess.Popen(
    [py, script],
    stdout=log,
    stderr=subprocess.STDOUT,
    stdin=subprocess.DEVNULL,
    creationflags=0x00000008 | 0x08000000,
    cwd=os.path.dirname(script),
)
print("web chat pid", p.pid, flush=True)
