# 🪶 文析 · 文本洞察工作台（Text Insight Studio）

基于 **Streamlit** 构建的中英文文本分析 Web 应用：粘贴或上传一段文字，几秒钟看清它的字数、词频、句长分布、段落结构与可读性，并支持文本清洗与导出。

> 🔗 **在线体验**：<https://wenxi-text-insight.streamlit.app>

## ✨ 功能特性

- **📊 文本概览**：总字符数、汉字数、英文单词数、句子数、段落数、预计阅读时长；平均句长、去重词数、词汇丰富度等可读性指标与自动点评。
- **🔤 词频分析**：中文使用 `jieba` 分词、英文按单词切分；可开关停用词过滤、英文小写归一、自定义最小词长与停用词；Altair 横向柱状图 + 词频明细表，支持导出 CSV。
- **📈 结构洞察**：句子长度分布直方图、最长句子 Top 5、逐段字数对比柱状图。
- **🧹 清洗导出**：去除网址、标点、数字、多余空白，英文转小写，实时预览清洗结果并导出 TXT。
- **多种输入方式**：内置示例文本、直接粘贴、上传 `.txt / .md / .log / .csv`（自动识别 UTF-8 / GB18030 / UTF-16 编码）。

## 🗂️ 项目结构

```
text-insight/
├── app.py                  # 应用主程序（单文件）
├── requirements.txt        # 依赖清单
├── .streamlit/
│   └── config.toml         # 主题与界面配置
├── .gitignore
└── README.md
```

## 🚀 本地运行

需要 Python 3.10 及以上版本：

```bash
pip install -r requirements.txt
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`。

## ☁️ 部署到 Streamlit Community Cloud

1. 将本仓库推送到 GitHub（Public 仓库）。
2. 打开 <https://share.streamlit.io>，使用 GitHub 账号登录。
3. 点击 **Create app** → **Deploy a public app from GitHub**。
4. 选择 Repository（本仓库）、Branch（`main`）、Main file path（`app.py`），按需修改自定义子域名后点击 **Deploy!**。
5. 等待 1–2 分钟构建完成，即可获得形如 `https://<app-name>.streamlit.app` 的公开访问地址。

## 🛠️ 技术栈

- [Streamlit](https://streamlit.io/) —— Web 应用框架
- [pandas](https://pandas.pydata.org/) —— 数据处理
- [Altair](https://altair-viz.github.io/) —— 交互式图表
- [jieba](https://github.com/fxsjy/jieba) —— 中文分词

## 📄 说明

- 应用完全在浏览器端通过 Streamlit 服务运行，不保存、不上传用户输入的任何文本。
- 仅用于学习与演示目的。