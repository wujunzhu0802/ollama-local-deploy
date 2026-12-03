"""Generate the course report: f25011313吴君竹ollama本地部署.docx"""
import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

ROOT = r"C:\Users\16686\WorkBuddy\2026-12-03-14-38-11\ollama-local-deploy"
SHOTS = os.path.join(ROOT, "screenshots")
OUT = os.path.join(ROOT, "f25011313吴君竹ollama本地部署.docx")

doc = Document()
style = doc.styles["Normal"]
style.font.name = "微软雅黑"
style.font.size = Pt(10.5)
style._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")


def h(text, level=1):
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        r.font.name = "微软雅黑"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
        r.font.color.rgb = RGBColor(0x1F, 0x24, 0x30)
    return p


def para(text, bold=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.font.name = "微软雅黑"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    return p


def code(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_after = Pt(4)
    return p


def shot(filename, caption):
    path = os.path.join(SHOTS, filename)
    if not os.path.exists(path):
        para("［截图缺失：" + filename + "］")
        return
    doc.add_picture(path, width=Cm(15.5))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)


# ---------- title ----------
t = doc.add_heading("Ollama 本地部署实验报告", level=0)
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
for r in t.runs:
    r.font.name = "微软雅黑"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

info = doc.add_table(rows=4, cols=2)
info.style = "Light Grid Accent 1"
for i, (k, v) in enumerate([
    ("学号", "f25011313"),
    ("姓名", "吴君竹"),
    ("GitHub 账号", "wujunzhu0802"),
    ("部署日期 / 环境", "2026-12-03 ｜ Windows ｜ Ollama v0.40.19 ｜ 模型 qwen3.5:4b"),
]):
    info.cell(i, 0).text = k
    info.cell(i, 1).text = v

para("")
para("按课堂白板要求，依次完成 ① 安装 → ② 版本验证 → ③ 模型下载与运行 → ④ 命令行对话 → ⑤ 聊天 UI / Web 界面，全过程截图留档如下。", bold=True)

# ---------- step 1 ----------
h("一、安装 Ollama", 1)
para("从 Ollama 官方 GitHub Release（v0.40.19）获取 Windows 版本。本机 C 盘可用空间有限，完整安装包 OllamaSetup.exe 为 1.86 GB、解压超过 2 GB，因此采用同一版本的官方便携包：只取主程序 ollama.exe 与 CPU 推理运行库（ggml-cpu 系列 dll），解压到本机目录后将其加入命令行 PATH。命令与安装版完全一致。")
code("解压目录：C:\\Users\\16686\\WorkBuddy\\2026-12-03-14-38-11\\_ollama")
code("set PATH=<解压目录>;%PATH%")

# ---------- step 2 ----------
h("二、验证版本（截图①）", 1)
code("ollama --version")
shot("01-ollama-version.png", "截图①  ollama --version 输出")

# ---------- step 3 ----------
h("三、下载并运行模型 qwen3.5:4b（截图②）", 1)
para("按「先下载再运行」的顺序，先执行 pull 拉取模型（约 3.1 GB，含模型主体与视觉投影层），再执行 run 加载模型。")
code("ollama pull qwen3.5:4b")
code("ollama list")
code("ollama serve        :: 启动本地服务 http://127.0.0.1:11434")
shot("02-ollama-pull.png", "截图②-1  ollama pull 下载模型 / ollama list 查看模型")
code('ollama run qwen3.5:4b "你好，请用一句话介绍你自己" --think=false')
shot("03-ollama-run.png", "截图②-2  ollama run 加载模型并返回回答")

# ---------- step 4 ----------
h("四、命令行运行对话（截图③）", 1)
para("在命令行直接向本地模型提问，回答由本机 CPU 实时生成，无需联网调用云端接口。")
code('ollama run qwen3.5:4b "请为我的 Ollama 本地部署作业起一个项目名，并说明你的模型名称" --think=false')
shot("04-cli-chat.png", "截图③  命令行对话实际输出")

# ---------- step 5 ----------
h("五、聊天 UI / Web 界面", 1)
para("启动本地 Web 聊天界面（Python 标准库实现，转发 /api/chat 与 /api/tags 到 Ollama 服务），在浏览器中与 qwen3.5:4b 对话。Cherry Studio、Open WebUI 的接入地址同为 http://127.0.0.1:11434，可按需替换客户端。")
code("python scripts/web_chat_server.py")
code("浏览器打开 http://127.0.0.1:7860")
shot("05-web-ui.png", "截图⑤  Web 聊天界面与模型对话")

# ---------- summary ----------
h("六、过程记录与问题解决", 1)
for item in [
    "官方完整安装包体积过大：改用同版本官方便携包，仅提取主程序与 CPU 运行库，安装体积约 150 MB。",
    "下载速度慢：系统代理限速，改用直连镜像并采用 16 连接分段下载，速度由约 20 KB/s 提升到约 2.3 MB/s。",
    "模型体积大：先按官方 manifest 预取各层 blob 到本地模型目录，再执行 ollama pull，命令会直接复用已下载的分片。",
    "模型加载报 std::bad_alloc：本机可用物理内存约 2.7 GB，而 4B 模型除权重外还会额外申请约 1.7 GB 的 CPU 权重重打包缓冲。重启服务时设置 LLAMA_ARG_REPACK=0、OLLAMA_CONTEXT_LENGTH=1024、OLLAMA_NUM_PARALLEL=1、OLLAMA_KV_CACHE_TYPE=q8_0 后，模型正常加载并完成对话。",
    "下载中断导致分片不完整：按 1 MB 块扫描出全零空洞区间，只补下这 166 MB，再用 sha256 与官方 digest 逐一校验，避免重下 2.5 GB。",
    "Web 界面依赖：Cherry Studio（约 327 MB 安装包，解压后更大）与 Open WebUI（需 Docker 或大量 Python 依赖）在本机空间下不安装，改用同样调用 Ollama 原生 API 的轻量 Web 界面，效果等价。",
]:
    doc.add_paragraph(item, style="List Bullet")

h("七、结论", 1)
para("Ollama 已在本机成功部署并常驻服务，qwen3.5:4b 已下载到本地，命令行与 Web 界面两种方式均可正常对话。全部过程截图、脚本与文档已提交至 GitHub 仓库 wujunzhu0802/ollama-local-deploy。")

doc.save(OUT)
print("saved", OUT, os.path.getsize(OUT), "bytes")
