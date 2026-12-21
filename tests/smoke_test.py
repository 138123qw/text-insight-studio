# -*- coding: utf-8 -*-
"""用 Streamlit AppTest 对 app.py 做一次无头冒烟测试。"""
import sys
import traceback
from streamlit.testing.v1 import AppTest

APP = sys.argv[1] if len(sys.argv) > 1 else "app.py"

at = AppTest.from_file(APP, default_timeout=60)
at.run()
print("exceptions:", len(at.exception))
for e in at.exception:
    print("EXC:", e.message)
    print(e.stack_trace if hasattr(e, "stack_trace") else "")
print("tabs:", [t.label for t in at.tabs])
print("metrics:", len(at.metric))
for m in at.metric:
    print(f"  {m.label} = {m.value}")
print("dataframes:", len(at.dataframe))
print("download buttons:", len(at.get("download_button")))
print("warnings:", [w.value for w in at.warning])
print("errors:", [e.value for e in at.error])
print("success:", [s.value for s in at.success])
if at.exception:
    sys.exit(1)

# 切换到「粘贴文本」并输入空内容 → 应给出提示而不是报错
at.sidebar.radio[0].set_value("✍️ 粘贴文本").run()
print("\n[empty paste] exceptions:", len(at.exception), "| info:", [i.value[:30] for i in at.info])
assert not at.exception

# 输入一段测试文本，调整部分设置
at.sidebar.text_area[0].set_value("Streamlit 很好用！Streamlit 让数据分析变简单。Hello world, hello Streamlit.").run()
print("[custom text] exceptions:", len(at.exception))
for m in at.metric[:6]:
    print(f"  {m.label} = {m.value}")
assert not at.exception

# 关闭停用词过滤、最小词长设为 1
at.sidebar.toggle[0].set_value(False).run()
at.sidebar.slider[0].set_value(1).run()
print("[toggle/slider] exceptions:", len(at.exception))
assert not at.exception

# 上传文件分支：用真实上传文件模拟
at2 = AppTest.from_file(APP, default_timeout=60)
at2.run()
at2.sidebar.radio[0].set_value("📁 上传文件").run()
print("[upload branch without file] exceptions:", len(at2.exception), "| info:", len(at2.info))
assert not at2.exception
print("\nALL SMOKE TESTS PASSED")