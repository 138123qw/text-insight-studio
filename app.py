# -*- coding: utf-8 -*-
"""
文析 · 文本洞察工作台
=====================
基于 Streamlit 的中英文文本分析 Web 应用：
一键查看字数、词频、句长分布、段落结构与可读性，并支持文本清洗与导出。

本地运行：
    streamlit run app.py
"""

from __future__ import annotations

import logging
import re
from collections import Counter

import altair as alt
import jieba
import pandas as pd
import streamlit as st

jieba.setLogLevel(logging.WARNING)

# ---------------------------------------------------------------------------
# 页面基础配置
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="文析 · 文本洞察工作台",
    page_icon="🪶",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# 全局样式
# ---------------------------------------------------------------------------
_CSS = """
<style>
.block-container{padding-top:1.5rem;padding-bottom:3rem;max-width:1180px;}
.hero{background:linear-gradient(135deg,#0f172a 0%,#1d4ed8 58%,#0ea5e9 100%);border-radius:20px;padding:30px 36px 26px;color:#fff;box-shadow:0 18px 40px rgba(29,78,216,.22);margin-bottom:22px;}
.hero-kicker{font-size:.78rem;letter-spacing:3px;color:#7dd3fc;font-weight:700;}
.hero h1{font-size:2.1rem;margin:6px 0 8px;font-weight:800;letter-spacing:.5px;color:#fff;padding:0;}
.hero p{margin:0 0 14px;color:rgba(255,255,255,.9);font-size:1rem;}
.chip{display:inline-block;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.28);color:#fff;padding:3px 12px;border-radius:999px;font-size:.82rem;margin-right:8px;margin-bottom:4px;}
[data-testid="stMetric"]{background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;padding:14px 18px 10px;box-shadow:0 4px 14px rgba(15,23,42,.04);}
[data-testid="stMetricLabel"]{color:#64748b;}
[data-testid="stMetricValue"]{color:#0f172a;font-weight:700;}
.preview-box{background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;padding:18px 22px;line-height:1.9;}
.tip{color:#64748b;font-size:.9rem;}
.footer-note{text-align:center;color:#94a3b8;font-size:.85rem;margin-top:28px;}
</style>
"""
st.markdown(_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 示例文本 / 停用词表
# ---------------------------------------------------------------------------
SAMPLE_TEXT = """数据正在成为这个时代最重要的生产要素之一。每天，人们通过社交媒体、新闻报道、在线课程和即时通讯产生海量文本。如何从这些看似杂乱无章的文字中提炼出有价值的信息，是数据科学中最迷人的问题之一。

文本分析（Text Mining）是自然语言处理的重要分支。它通过分词、去停用词、词频统计、关键词提取等方法，把非结构化的文字转化为可以度量的指标。例如，词频反映了作者最关注的话题，句子长度则往往与文本的可读性密切相关。

对于初学者来说，动手实践比死记硬背概念更重要。Streamlit 让 Python 开发者无需掌握前端技术，就能在几分钟内搭建出一个交互式的 Web 应用。把分析代码和可视化图表放在同一个页面里，既方便自己调试，也方便把结果分享给同学和老师。"""

CN_STOPWORDS = set(
    """的 了 和 是 就 都 而 及 与 着 或 一个 没有 我们 你们 他们 她们 它们 这个 那个 这些 那些
    之 也 不 在 有 我 你 他 她 它 很 到 说 要 去 会 可以 把 被 让 给 对 从 向 于 等 吗 呢 啊 吧
    呀 哦 嗯 还 又 再 已经 因为 所以 但是 然而 如果 虽然 并且 以及 其中 通过 进行 能够 需要 可能
    应该 一些 什么 怎么 如何 为什么 这 那 其 为 以 上 下 中 内 外 前 后 时 地 得 过 并 且 但 或
    者 所 使 啦 嘛 哈 么 一 个 种 次 位 名 多 少 大 小 高 低 好 更 最 非常 比较 十分 特别 每 各
    该 本 此 某 几 两 三 四 五 六 七 八 九 十 百 千 万 亿 年 月 日 天 号 点 分 秒 把 将 被 给
    吗 呀 哇 唉 嘿 只 曾 刚 才 便 即 则 另 别 另 外 并 非 由 由 于 经 经过 据 按 照 依 据 随 着
    一 样 一 起 一 直 一 些 一 种 一 个 我 们 你 们 他 们""".split()
)

EN_STOPWORDS = set(
    """a an the and or but if then else when while of to in on at by for with from as is are was were
    be been being this that these those it its he she they we you i me my your our their them his her
    not no do does did have has had will would can could should may might must shall about into over
    under again further once here there all any both each few more most other some such only own same
    so than too very just now""".split()
)

# ---------------------------------------------------------------------------
# 文本处理工具函数
# ---------------------------------------------------------------------------
SEG_RE = re.compile(r"[\u4e00-\u9fff]+|[A-Za-z][A-Za-z'\-]*")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
EN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")
SENT_SPLIT_RE = re.compile(r"[。！？!?…]+|(?<!\d)\.(?!\d)|\n+")


def decode_bytes(raw: bytes) -> str:
    """按常见编码依次尝试解码上传的文本文件。"""
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return raw.decode("utf-8", errors="ignore")


def tokenize(
    text: str,
    lowercase: bool = True,
    remove_stopwords: bool = True,
    min_len: int = 1,
    extra_stopwords: set[str] | None = None,
) -> list[str]:
    """中英文混合分词：中文使用 jieba，英文按单词切分，并可选过滤停用词。"""
    extra = extra_stopwords or set()
    tokens: list[str] = []
    for m in SEG_RE.finditer(text):
        seg = m.group(0)
        if CJK_RE.match(seg):
            words = jieba.lcut(seg)
        else:
            words = [seg.lower() if lowercase else seg]
        for w in words:
            w = w.strip()
            if not w or len(w) < min_len:
                continue
            lw = w.lower()
            if remove_stopwords and (w in CN_STOPWORDS or lw in EN_STOPWORDS or w in extra or lw in extra):
                continue
            tokens.append(w)
    return tokens


def split_sentences(text: str) -> list[str]:
    """按中英文句末标点与换行切分句子。"""
    out: list[str] = []
    for s in SENT_SPLIT_RE.split(text):
        s = s.strip()
        if s and re.sub(r"\s", "", s):
            out.append(s)
    return out


def split_paragraphs(text: str) -> list[str]:
    """每个非空行视为一个段落。"""
    return [p.strip() for p in text.splitlines() if p.strip()]


def visible_len(s: str) -> int:
    """去除空白后的字符数。"""
    return len(re.sub(r"\s", "", s))


def fmt_read_time(seconds: float) -> str:
    seconds = max(1, int(round(seconds)))
    if seconds < 60:
        return f"{seconds} 秒"
    minutes, sec = divmod(seconds, 60)
    return f"{minutes} 分 {sec} 秒" if sec else f"{minutes} 分钟"


def clean_text(
    text: str,
    rm_url: bool = True,
    rm_punct: bool = False,
    rm_digit: bool = False,
    lower: bool = False,
    collapse: bool = True,
) -> str:
    """按勾选的规则清洗文本。"""
    out = text
    if rm_url:
        out = re.sub(r"https?://\S+|www\.\S+", "", out)
    if rm_punct:
        out = re.sub(r"[^\w\s\u4e00-\u9fff]", "", out)
    if rm_digit:
        out = re.sub(r"\d+", "", out)
    if lower:
        out = out.lower()
    if collapse:
        out = re.sub(r"[ \t\u3000]+", " ", out)
        out = re.sub(r"\n\s*\n+", "\n", out)
        out = "\n".join(line.strip() for line in out.splitlines() if line.strip())
    return out.strip()


# ---------------------------------------------------------------------------
# 侧边栏：输入与设置
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🪶 文析工作台")
    st.caption("Text Insight Studio")
    st.divider()

    source = st.radio(
        "文本来源",
        ["📄 示例文本", "✍️ 粘贴文本", "📁 上传文件"],
        index=0,
        horizontal=False,
    )

    text = ""
    if source == "📄 示例文本":
        text = SAMPLE_TEXT
        st.caption("已载入一段科技短文示例，可直接查看分析效果。")
    elif source == "✍️ 粘贴文本":
        text = st.text_area(
            "在此粘贴文本",
            height=220,
            placeholder="把想分析的中文、英文或中英混合文本粘贴到这里……",
        )
    else:
        uploaded = st.file_uploader(
            "上传文本文件",
            type=["txt", "md", "log", "csv"],
            help="支持 UTF-8 / GB18030 / UTF-16 编码的纯文本文件。",
        )
        if uploaded is not None:
            text = decode_bytes(uploaded.getvalue())
            st.success(f"已读取：{uploaded.name}（{len(text):,} 字符）")
        else:
            st.caption("支持 .txt / .md / .log / .csv 纯文本文件。")

    st.divider()
    st.markdown("### ⚙️ 分析设置")
    remove_stop = st.toggle("过滤停用词", value=True)
    lower_en = st.toggle("英文统一为小写", value=True)
    min_len = st.slider("最小词长（保留 ≥ 该值的词）", 1, 4, 2)
    top_n = st.slider("展示高频词数量", 5, 50, 20, step=5)
    extra_raw = st.text_input("自定义停用词（空格或逗号分隔）", placeholder="例如：例如 比如 进行")
    extra_stopwords = {w for w in re.split(r"[\s,，、;；]+", extra_raw.strip()) if w}

    st.divider()
    st.caption("© 2026 文析 · Text Insight Studio")

# ---------------------------------------------------------------------------
# 主区域：Hero 横幅
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">TEXT INSIGHT STUDIO</div>
      <h1>文析 · 文本洞察工作台</h1>
      <p>粘贴或上传一段文字，几秒钟看清它的字数、词频、句长分布与可读性 —— 支持中英文混合文本。</p>
      <span class="chip">📊 一键概览</span>
      <span class="chip">🔤 中英文分词</span>
      <span class="chip">📈 可视化图表</span>
      <span class="chip">🧹 清洗导出</span>
    </div>
    """,
    unsafe_allow_html=True,
)

if not text or not text.strip():
    st.info("👈 请在左侧选择「✍️ 粘贴文本」或「📁 上传文件」输入一段文字，或直接使用「📄 示例文本」体验全部功能。")
    st.stop()

# ---------------------------------------------------------------------------
# 核心统计与分词
# ---------------------------------------------------------------------------
text = text.strip()
chars_total = len(text)
chars_no_space = visible_len(text)
cjk_count = len(CJK_RE.findall(text))
en_words = EN_WORD_RE.findall(text)
sentences = split_sentences(text)
paragraphs = split_paragraphs(text)
tokens = tokenize(
    text,
    lowercase=lower_en,
    remove_stopwords=remove_stop,
    min_len=min_len,
    extra_stopwords=extra_stopwords,
)
counter = Counter(tokens)
total_tokens = sum(counter.values())
unique_tokens = len(counter)
avg_sent_len = chars_no_space / len(sentences) if sentences else 0.0
lexical_richness = unique_tokens / total_tokens if total_tokens else 0.0
reading_seconds = cjk_count / 350 * 60 + len(en_words) / 220 * 60

# 顶部指标
m_cols = st.columns(6)
m_cols[0].metric("总字符数", f"{chars_total:,}")
m_cols[1].metric("汉字数", f"{cjk_count:,}")
m_cols[2].metric("英文单词", f"{len(en_words):,}")
m_cols[3].metric("句子数", f"{len(sentences):,}")
m_cols[4].metric("段落数", f"{len(paragraphs):,}")
m_cols[5].metric("预计阅读", fmt_read_time(reading_seconds))

st.write("")

tab_overview, tab_freq, tab_structure, tab_clean = st.tabs(
    ["📊 文本概览", "🔤 词频分析", "📈 结构洞察", "🧹 清洗导出"]
)

# ---------------------------------------------------------------------------
# Tab 1：文本概览
# ---------------------------------------------------------------------------
with tab_overview:
    st.subheader("📄 文本预览")
    with st.container(height=300, border=True, key="preview_box"):
        st.markdown(text)

    st.write("")
    st.subheader("💡 可读性速评")
    o_cols = st.columns(3)
    o_cols[0].metric("平均句长", f"{avg_sent_len:.1f} 字/句")
    o_cols[1].metric("去重词数", f"{unique_tokens:,}")
    o_cols[2].metric("词汇丰富度", f"{lexical_richness:.1%}")

    if avg_sent_len <= 20:
        sent_comment = "句子整体简短，阅读起来轻松流畅。"
    elif avg_sent_len <= 35:
        sent_comment = "句长适中，阅读节奏比较舒服。"
    else:
        sent_comment = "长句偏多，可以适当拆分句子来提升可读性。"

    if lexical_richness >= 0.6:
        rich_comment = "用词丰富、重复较少。"
    elif lexical_richness >= 0.35:
        rich_comment = "词汇多样性处于中等水平。"
    else:
        rich_comment = "高频词集中、重复偏多，主题较为聚焦。"

    st.success(f"**阅读建议：** {sent_comment} {rich_comment}")
    st.caption("说明：词汇丰富度 = 去重词数 ÷ 总词数，仅统计经过侧边栏设置过滤后的词语。")

# ---------------------------------------------------------------------------
# Tab 2：词频分析
# ---------------------------------------------------------------------------
with tab_freq:
    st.subheader("🔤 高频词排行")
    st.caption(
        f"共切分出 **{total_tokens:,}** 个词，其中不重复词 **{unique_tokens:,}** 个 ｜ "
        f"停用词过滤：{'开启' if remove_stop else '关闭'} ｜ 最小词长：{min_len}"
    )

    if not counter:
        st.warning("当前设置下没有匹配到任何词语，请放宽过滤条件（例如关闭停用词过滤或降低最小词长）。")
    else:
        freq_df = pd.DataFrame(counter.most_common(top_n), columns=["词语", "词频"])
        freq_df.insert(0, "排名", range(1, len(freq_df) + 1))
        freq_df["占比"] = (freq_df["词频"] / total_tokens * 100).round(1).map(lambda v: f"{v}%")
        chart_df = freq_df.copy()
        chart_df["占比数值"] = freq_df["词频"] / total_tokens * 100

        bars = (
            alt.Chart(chart_df)
            .mark_bar(cornerRadiusEnd=6)
            .encode(
                x=alt.X("词频:Q", title="出现次数"),
                y=alt.Y("词语:N", sort="-x", title=None, axis=alt.Axis(labelLimit=160)),
                color=alt.Color("词频:Q", scale=alt.Scale(scheme="blues"), legend=None),
                tooltip=[
                    alt.Tooltip("排名:Q", title="排名"),
                    alt.Tooltip("词语:N", title="词语"),
                    alt.Tooltip("词频:Q", title="词频"),
                    alt.Tooltip("占比数值:Q", title="占比(%)", format=".1f"),
                ],
            )
        )
        labels = bars.mark_text(align="left", dx=4, color="#334155", fontSize=12).encode(text="词频:Q")
        st.altair_chart((bars + labels).properties(height=max(340, 27 * len(chart_df))), width="stretch")

        st.write("")
        st.dataframe(freq_df, hide_index=True, width="stretch", height=min(420, 38 * (len(freq_df) + 1) + 40))
        st.download_button(
            "⬇️ 下载词频表 (.csv)",
            data=freq_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="word_frequency.csv",
            mime="text/csv",
        )

        with st.expander("🔍 查看切分出的词语（前 150 个）"):
            st.write("　".join(tokens[:150]) + ("　……" if len(tokens) > 150 else ""))

# ---------------------------------------------------------------------------
# Tab 3：结构洞察
# ---------------------------------------------------------------------------
with tab_structure:
    st.subheader("📈 句子长度分布")
    if not sentences:
        st.warning("未识别到有效句子。")
    else:
        sent_df = pd.DataFrame(
            {
                "句子序号": range(1, len(sentences) + 1),
                "长度": [visible_len(s) for s in sentences],
            }
        )
        hist = (
            alt.Chart(sent_df)
            .mark_bar(color="#3b82f6", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("长度:Q", bin=alt.Bin(maxbins=12), title="句子长度（字符数）"),
                y=alt.Y("count():Q", title="句子数量"),
            )
        )
        st.altair_chart(hist.properties(height=300), width="stretch")
        s_cols = st.columns(3)
        s_cols[0].metric("最长句", f"{int(sent_df['长度'].max())} 字")
        s_cols[1].metric("最短句", f"{int(sent_df['长度'].min())} 字")
        s_cols[2].metric("平均句长", f"{sent_df['长度'].mean():.1f} 字")

        st.write("")
        st.subheader("📝 最长句子 Top 5")
        top_sent = sorted(sentences, key=visible_len, reverse=True)[:5]
        rows = [
            {
                "排名": i + 1,
                "字数": visible_len(s),
                "句子": (s[:80] + "…") if len(s) > 80 else s,
            }
            for i, s in enumerate(top_sent)
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    st.write("")
    st.subheader("🧱 段落字数分布")
    if len(paragraphs) <= 1 and not text.count("\n"):
        st.caption("当前文本只有一个段落，按行分隔多个段落后可查看逐段字数对比。")
    para_df = pd.DataFrame(
        {
            "段落": [f"第{i + 1}段" for i in range(len(paragraphs))],
            "字数": [visible_len(p) for p in paragraphs],
        }
    ).head(40)
    pbar = (
        alt.Chart(para_df)
        .mark_bar(color="#0ea5e9", cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("段落:N", sort=None, title=None, axis=alt.Axis(labelAngle=-35 if len(para_df) > 8 else 0)),
            y=alt.Y("字数:Q", title="段落字数"),
            tooltip=["段落:N", "字数:Q"],
        )
    )
    ptext = pbar.mark_text(dy=-6, color="#334155", fontSize=12).encode(text="字数:Q")
    st.altair_chart((pbar + ptext).properties(height=300), width="stretch")
    if len(paragraphs) > 40:
        st.caption("段落数超过 40，仅展示前 40 个段落。")

# ---------------------------------------------------------------------------
# Tab 4：清洗导出
# ---------------------------------------------------------------------------
with tab_clean:
    st.subheader("🧹 文本清洗与导出")
    st.caption("按需勾选清洗规则，实时预览清洗结果，并可一键导出为 TXT 文本。")

    c1, c2, c3 = st.columns(3)
    rm_url = c1.checkbox("去除网址链接", value=True)
    rm_punct = c2.checkbox("去除标点与特殊符号", value=False)
    rm_digit = c3.checkbox("去除数字", value=False)
    c4, c5 = st.columns(2)
    lower_clean = c4.checkbox("英文转为小写", value=False)
    collapse = c5.checkbox("合并多余空白与空行", value=True)

    cleaned = clean_text(
        text,
        rm_url=rm_url,
        rm_punct=rm_punct,
        rm_digit=rm_digit,
        lower=lower_clean,
        collapse=collapse,
    )
    reduced = (1 - len(cleaned) / len(text)) * 100 if text else 0.0

    c_cols = st.columns(3)
    c_cols[0].metric("清洗前字符数", f"{len(text):,}")
    c_cols[1].metric("清洗后字符数", f"{len(cleaned):,}")
    c_cols[2].metric("字符减少", f"{reduced:.1f}%")

    st.text_area("清洗结果（可直接复制）", value=cleaned, height=260)
    st.download_button(
        "⬇️ 下载清洗后的文本 (.txt)",
        data=cleaned.encode("utf-8"),
        file_name="cleaned_text.txt",
        mime="text/plain",
    )

st.markdown('<div class="footer-note">文析 · 文本洞察工作台 ｜ 基于 Streamlit 构建 · 部署于 Streamlit Community Cloud</div>', unsafe_allow_html=True)