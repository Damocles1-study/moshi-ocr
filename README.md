# 墨识 · Moshi OCR

**[下载 Mac 版 ZIP · v1.1.0](https://github.com/Damocles1-study/moshi-ocr/releases/download/v1.1.0/Moshi-1.1.0-macOS-arm64.zip)** · [本版说明](https://github.com/Damocles1-study/moshi-ocr/releases/tag/v1.1.0) · [识别流程与验证记录](docs/architecture.md) · [专项测试](tests/test_review.py)

**把手写稿转成可编辑的文章，逐字看清哪些地方值得再读一遍。**

在 Apple 芯片 Mac 上离线运行，需 macOS 13 或更新版本。支持中文、英文、常用标点与基础算式。可以对照原图复查偏旁误分、删除线和漏字，手动画框重读，排版后导出 Word。

![墨识首页](docs/home.png)

从首页点「开始识别」，可以先用内置样张试读，不必准备自己的手稿。

## 从一份有涂改的手稿开始

1. 进入工作台，选择内置样张「修改稿」，也可选择、拖放或粘贴自己的图片。
2. 看「稿面复核」里的两处删除线。单击缩略图查看局部，确认后点「排除」。随时可以恢复。两处都排除后，开头应为「今天放晴，我沿着小路向前走」。
3. 发现原图有字而正文漏了，选择「框选重读」，在原图拖出一段单行文字。核对识别候选与替换范围，选择按原图位置写入，或替换正文选区、插入光标处。
4. 切到「文章」查看自动分段和首行缩进。自由编辑后可复制或导出 Word、TXT、JSON。编辑切换有提示，排版和稿面操作支持撤回。

![稿面复核与文章排版](docs/review.png)

「下雨」和「昨日」都被划去了。对照左边的原稿，逐处确认右边的正文该保留哪些字。

## 一个字，还是两个字？

在「中英随笔」里点一下「风」，就能对照原图、二值图、连通区域和骨架。这里的分数只反映模型对这一个字的判断，不能用来估计整页的正确率。

![单字复核，查看「风」的字形、候选和复读结果](docs/character.png)

把 [合字样张](tests/pair.png) 保存到本机，再拖进工作台。初读得到「女马」，两个字框挨得很近。点开「偏旁合读」可以看到候选「妈」，按「应用修改」后才会写入正文。换成间距正常的 [对照样张](tests/separate.png)，「女子」会保留为两个字。

![偏旁合读，核对原图和「妈」的候选结果](docs/merge.png)

这两张局部截图来自本机 Chrome 工作台。「中英随笔」是 AI 合成样张，合字与对照样张由 [测试脚本](tests/manuscript.py) 排版生成。

## 工作台

| 功能 | 用法 |
| --- | --- |
| 逐字追踪 | 点字框或字符查看原图、二值化、连通区域、骨架、候选与词典依据 |
| 合字与拆字 | 对窄邻框尝试联合复读，对异常宽的框尝试拆读，保留原始判断等待确认 |
| 涂改处理 | 标记疑似删除线，逐项排除、忽略或恢复，避免自动丢字 |
| 漏字检查 | 查找字框之外的墨迹，重新识别并建议插入位置 |
| 文章整理 | 原行保留换行，文章尝试还原段落，连排合并普通行。简单等式可单独整理空格和减号 |
| 校字记忆 | 单字修改在本机留下记录。同形再现时提示复核，相似字仅供参考 |
| 笔迹档案 | 至少五个有效字符时可命名保存，按特征距离找相似样本。结果不能用于确认身份 |
| 批量转写 | 命令行按文件夹导出 TXT、DOCX、JSON 和待审 CSV 汇总 |

## 运行

**Mac 应用**　解压[最新版发布页](https://github.com/Damocles1-study/moshi-ocr/releases/latest)中的 arm64 ZIP，打开「墨识.app」。应用自带推理环境和模型，使用本地临时签名，未做 Apple 开发者公证。仅在 Apple 芯片 Mac 上实测。下载后如遇系统限制，可按下面的方法从源码运行。

**源码运行**　在 macOS 上安装 Python 3.9 至 3.12、Git。仓库已包含模型和词表。首次安装依赖需要网络。

```sh
git clone https://github.com/Damocles1-study/moshi-ocr.git
cd moshi-ocr
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py
```

浏览器打开 [本机工作台](http://127.0.0.1:18761/#studio)。按 Control+C 停止服务。应用使用端口 18762，浏览器开发版使用 18761，校字记忆和样本记录分开保存。

**批处理**　准备一个装有图片的目录，指定一个尚不存在的输出目录。脚本不递归，不修改输入文件，保留疑似删除内容供复核。CSV 按文件名排序，首条数据对应 0001，失败文件保留序号并注明错误。

```sh
.venv/bin/python batch.py ./input ./output
```

**测试与打包**　Python 测试使用仓库自带图片。重建 Mac 应用另需 Swift、Xcode Command Line Tools 和图标工具。打包前退出旧版。

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/benchmark.py
./build.sh
墨识.app/Contents/MacOS/Moshi --smoke
```

运行浏览器测试还需 Node.js、Chrome 与 Playwright。在本机服务运行时另开终端执行以下命令。

```sh
npm install --no-save --package-lock=false playwright
node tests/browser.cjs
node tests/proof.cjs
```

## 隐私与边界

- 识别在本机回环地址完成，无需账号、云端密钥或远程字体。应用不主动保存上传原图。退出前请导出需要保留的正文。
- 笔迹档案保存名称、日期、有效字数和风格向量。校字记忆最多保留 500 条记录，包含可还原的字形缩略特征。两者都能在「笔迹档案」删除。导出的 JSON 可能包含排除的原文。
- 建议使用正向、清晰的横排 JPG 或 PNG。单图不超过 25 MB、4500 万像素、1500 个非空字符。多栏、竖排、大角度斜拍、密集涂黑、草书和复杂数学公式仍需人工校对。
- 文章模式按行框和文字推测段落，不复刻纸张版式。切换排版时会用复核后的字框重建正文，建议先完成复核，再自由编辑。

## 实现与来源

[识别引擎](engine.py) · [稿面分析](review.py) · [交互与排版](web/proof.js) · [Word 输出](export_docx.py) · [Mac 原生窗口](native/main.swift)

在 CPU 上用 ONNX Runtime 运行 RapidOCR 3.10.1 包中的 PaddleOCR PP-OCRv6 small ONNX 预训练检测与识别权重，原始权重未改动。模型来源与许可见 [MODEL_LICENSES.md](models/MODEL_LICENSES.md) 和 [Apache 2.0](models/LICENSE)。中文词频表来自 jieba 0.42.1，见 [MIT 许可](models/jieba-LICENSE)。英文查询使用系统 /usr/share/dict/words。

首页主视觉和中英随笔为 AI 合成素材。其他样张由 [fixtures.py](tests/fixtures.py) 和 [manuscript.py](tests/manuscript.py) 用本机字体排版。演示中的字形数据是本机引擎输出的快照。
