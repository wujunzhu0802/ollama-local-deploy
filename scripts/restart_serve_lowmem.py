"""Restart ollama serve with a low-memory configuration (CPU-only, no repack)."""
import os
import subprocess
import time

WS = r"C:\Users\16686\WorkBuddy\2026-12-03-14-38-11"
exe = os.path.join(WS, "_ollama", "ollama.exe")
log_path = os.path.join(WS, "_downloads", "ollama_serve_lowmem.log")

# stop previous serve process(es)
subprocess.run(["taskkill", "/IM", "ollama.exe", "/F"],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)

env = os.environ.copy()
env.update({
    "OLLAMA_HOST": "127.0.0.1:11434",
    "OLLAMA_CONTEXT_LENGTH": "1024",
    "OLLAMA_NUM_PARALLEL": "1",
    "OLLAMA_MAX_LOADED_MODELS": "1",
    "OLLAMA_FLASH_ATTENTION": "1",
    "OLLAMA_KV_CACHE_TYPE": "q8_0",
    "LLAMA_ARG_REPACK": "0",           # disable the extra ~1.7 GB repack buffer
    "LLAMA_ARG_THREADS": "4",
    "OLLAMA_DEBUG": "INFO",
})
log = open(log_path, "ab", buffering=0)
p = subprocess.Popen(
    [exe, "serve"],
    stdout=log,
    stderr=subprocess.STDOUT,
    stdin=subprocess.DEVNULL,
    env=env,
    creationflags=0x00000008 | 0x08000000,
    cwd=os.path.dirname(exe),
)
print("low-memory ollama serve pid", p.pid, flush=True)
