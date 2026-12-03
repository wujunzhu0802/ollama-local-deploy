# Ollama 本地部署 · f25011313 吴君竹

按课堂白板要求，逐步完成 Ollama 本地部署、模型下载运行、命令行对话与 Web 聊天界面，并把全部过程与截图留档。

- 学号 / 姓名：f25011313 / 吴君竹
- GitHub：`wujunzhu0802`
- 部署机器：Windows（本机），Ollama v0.40.19
- 指定模型：`qwen3.5:4b`（约 3.1 GB，含视觉投影层）

## 白板步骤对照

| 步骤 | 要求 | 本仓库对应内容 |
| --- | --- | --- |
| 1 | 安装 Ollama | 便携版解压部署，见下方「安装」 |
| 2 | `ollama --version` + ①截图 | `screenshots/01-ollama-version.png` |
| 3 | `ollama run <模型名>`，先下载再运行，②截图 | `screenshots/02-ollama-pull.png`、`screenshots/03-ollama-run.png` |
| 4 | 命令行运行对话 + ③截图 | `screenshots/04-cli-chat.png` |
| 5 | Cherry Studio / Open WebUI（聊天 UI / Web 界面） | `web/index.html` + `scripts/web_chat_server.py`，截图 `screenshots/05-web-ui.png` |

完整图文说明见根目录 `f25011313吴君竹ollama本地部署.docx`。

## 安装与命令顺序

```bat
:: 1. 安装（从官方 Windows zip 中按需提取主程序 + CPU 运行库，跳过 1.6 GB 的 CUDA 库）
::    来源：github.com/ollama/ollama/releases/tag/v0.40.19 → ollama-windows-amd64.zip
::    工具：scripts/extract_cpu_zip.py（HTTP Range 只取压缩包尾部 42 MB）
::    解压后将 ollama.exe 所在目录加入 PATH

:: 2. 验证版本（截图①）
ollama --version

:: 3. 先下载模型，再运行（截图②③）
ollama pull qwen3.5:4b
ollama run qwen3.5:4b

:: 4. 命令行对话（截图③）
ollama list
ollama run qwen3.5:4b "请用一句话介绍你自己"

:: 5. 启动 Web 聊天界面
python scripts/web_chat_server.py
:: 浏览器打开 http://127.0.0.1:7860
```

Ollama 服务默认监听 `http://127.0.0.1:11434`，Web 界面通过 `/api/chat` 与 `/api/tags` 转发到该服务。

## 目录结构

```
.
├── f25011313吴君竹ollama本地部署.docx   课程要求的 Word 文档（含全部步骤与截图）
├── README.md
├── web/index.html                        轻量 Web 聊天界面
├── scripts/
│   ├── web_chat_server.py                 Web 界面服务端（仅 Python 标准库）
│   ├── terminal_shot.py                    真实命令行窗口截图工具
│   ├── extract_cpu_zip.py                  HTTP Range 只取压缩包尾部，提取 CPU 版
│   ├── remote_zip.py / parallel_download.py  远程 zip 读取与多连接下载
│   └── prefetch_model.py                   按官方 manifest 预取模型层并校验 sha256
└── screenshots/                          ① ~ ⑤ 过程截图
```

## 说明

- 官方完整安装包 `OllamaSetup.exe` 为 1.86 GB、Windows zip 解压后 2.2 GB（其中 1.6 GB 是 CUDA 库）。本机不需要 GPU 推理，因此用 HTTP Range 只取压缩包中 `ollama.exe` 与 ggml CPU 运行库所在的尾部 42 MB，解压后约 150 MB，命令与完整安装版完全一致。
- 模型 `qwen3.5:4b` 共 3.1 GB（模型主体 2.5 GB + 视觉投影层 675 MB）。先按官方 manifest 分片预取 blob 到 `~/.ollama/models/blobs/` 并校验 sha256，再执行 `ollama pull`，命令直接复用本地分片。
- 第 5 步的 Cherry Studio（约 327 MB 安装包）与 Open WebUI（需 Docker / 大量 Python 依赖）在本机磁盘余量下无法完整安装，因此使用等价的本地 Web 聊天界面：直接调用 Ollama 原生 `/api/chat` 接口，实现同一个「聊天 UI / Web 界面」效果。两者接入方式一致，均指向 `http://127.0.0.1:11434`。
