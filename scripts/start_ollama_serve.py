"""Start ollama serve detached, with a log file."""
import os
import subprocess
import sys

WS = r"C:\Users\16686\WorkBuddy\2026-12-03-14-38-11"
exe = os.path.join(WS, "_ollama", "ollama.exe")
log_path = os.path.join(WS, "_downloads", "ollama_serve.log")
log = open(log_path, "ab", buffering=0)
env = os.environ.copy()
env["OLLAMA_HOST"] = "127.0.0.1:11434"
p = subprocess.Popen(
    [exe, "serve"],
    stdout=log,
    stderr=subprocess.STDOUT,
    stdin=subprocess.DEVNULL,
    env=env,
    creationflags=0x00000008 | 0x08000000,  # DETACHED_PROCESS | CREATE_NO_WINDOW
    cwd=os.path.dirname(exe),
)
print("ollama serve pid", p.pid, "log", log_path, flush=True)
