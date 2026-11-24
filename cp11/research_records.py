"""Append CP11's actual execution and findings to the append-only journals."""
from pathlib import Path

from cp10.run import read

D = Path("cp11/results")


def append(name, text):
    with Path(name).open("a") as f:
        f.write(text)


def main():
    summary = read(D/"summary.json")
    freeze = read(D/"freeze.json")
    state = {k:v["status"] for k,v in summary["dispositions"].items()}
    p = next((r for r in summary["records"] if r["batch"]=="P0" and r["model"]=="S2" and
                r["N"]==50 and r["dose"]==.4 and r["valid"]),None)
    state_text = "、".join(f"{k}={v}" for k,v in state.items())
    finding = (f"唯一主终点 {p['reject']:,}/{p['valid']:,} = {p['fpr']:.2%}，"
               f"下限 {p['lo95']:.2%}。"
               f"{'超过' if p['lo95']>.06 and p['attempted']==p['planned'] else '未建立超过'}预定 6% 的证据。"
               if p else "主终点无可认证结果。")
    append("RESEARCH_PROGRESS.md",f"""

## CP11｜2026-11-24｜选择不对称与联合交换性

学生批准 CP10-A/B 的限定结果，授权本轮。冻结 GitHub 提交 `{freeze['commit']}`，独立预检与预算后执行批次：{state_text}。{finding}P0 重用物理家族展开 η 和 N，P2 读取 CP9 固定几何并抽新符号，P3 用 CP10-B 完整嵌套几何测试公平但相关的符号。另交付 FPR 图、独立上尾回放、候选状态和原始 SHA-256。未推进 CP12、真实数据、N-body 或 LRT。 [报告](CHECKPOINT_11_REPORT.md)
""")
    append("RESEARCH_NOTE.md",f"""

## CP11｜2026-11-24｜实际过程

学生给定假设、网格、主要终点和 6% 判读。Codex 核对 A1–A5、旧归档和 CP7 条件定理，证明保留后分支赔率并重做共享因子反例，分别冻结和执行独立物理与固定几何样本。首次确定性测试在反射输入和预知并列夹具报错，均保留旧日志。{finding}CP11 的模拟结果只回答给定合成选择或依赖机制的问题。真实稳定性需真实成对筛选资料。 [数值审计](CP11_NUMERICAL_AUDIT.md) · [结果档案](CP11_FILES.md)
""")
    append("DEBUG_LOG.md",f"""

## CP11｜2026-11-24｜测试及派发状态

首轮 7 项有两处夹具错误。反射输入改取轨道状态并增加非平面方向，共同翻转夹具加入已知并列参考。正确定性复测 7/7，原失败和修订说明都保留。正式状态 {state_text}，不补样、不替换。 [测试与回放](CP11_NUMERICAL_AUDIT.md) · [归档状态](cp11/results/summary.json)
""")
    append("PROMPT_LOG.md",f"""

实际执行摘要：{state_text}。{finding}完整逐项科学解释及证据见本轮交付报告。 [结论](CHECKPOINT_11_REPORT.md)
""")


if __name__=="__main__":
    main()
