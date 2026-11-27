"""Generate synthetic demo & test files (no copyrighted or private content)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

SAMPLES = ROOT / "samples"
SAMPLES.mkdir(exist_ok=True)


def set_run_font(run, cn="宋体", en="Times New Roman", size=12, bold=False):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), cn)


def add_para(doc, text, cn="宋体", en="Times New Roman", size=12, bold=False, align=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, cn, en, size, bold)
    if align is not None:
        p.alignment = align
    return p


def make_messy_thesis():
    doc = Document()
    add_para(doc, "基于深度学习的校园能耗预测方法研究", "黑体", "Arial", 20, True, WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_heading("1 绪论", level=1)
    add_para(doc, "随着高校规模不断扩大,校园建筑能耗管理面临新的挑战.  本文提出一种基于深度学习的能耗预测方法,  为节能决策提供数据支持。", size=12)
    doc.add_heading("1.1 研究背景", level=2)
    add_para(doc, "校园能耗数据具有明显的季节性与周期性。。传统统计模型难以刻画复杂的非线性关系，，因此需要引入更强大的建模工具。", size=14)
    doc.add_heading("1.2 研究意义", level=2)
    add_para(doc, "准确的能耗预测可以帮助后勤部门优化设备调度,降低运行成本。", size=10.5)
    doc.add_heading("2 数据采集与预处理", level=1)
    add_para(doc, "实验数据来自某高校 2023 年全年智能电表记录，采样间隔为 15 分钟。原始数据包含缺失值与异常值，需要进行清洗。", size=12)
    doc.add_heading("2.1 缺失值处理", level=2)
    add_para(doc, "对于连续缺失不超过 4 个采样点的情况采用线性插值,超过阈值的区段直接剔除。", size=12)
    doc.add_heading("2.1.1 插值策略", level=3)
    add_para(doc, "线性插值在短缺失区段上表现稳定，均方误差低于 0.8%。", size=12)
    doc.add_heading("3 模型设计", level=1)
    add_para(doc, "本文采用 LSTM 网络对能耗序列进行建模，输入窗口为 96 个采样点，输出未来 24 小时的预测值。模型结构如图1所示。", size=12)
    fig, ax = plt.subplots(figsize=(4, 2.2))
    ax.plot([1, 2, 3, 4], [10, 14, 12, 18], color="#245BDB")
    ax.set_title("LSTM loss curve")
    img_path = SAMPLES / "_tmp_loss.png"
    fig.savefig(img_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    doc.add_picture(str(img_path), width=Mm(110))
    add_para(doc, "图1 LSTM 训练损失曲线", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "对比实验结果见表1，本文方法在三个指标上均优于基线。", size=12)
    add_para(doc, "表1 不同模型预测误差对比", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    table = doc.add_table(rows=4, cols=4)
    table.style = "Table Grid"
    data = [["模型", "MAE", "RMSE", "MAPE"], ["ARIMA", "3.42", "4.87", "12.5%"], ["SVR", "2.98", "4.12", "10.8%"], ["LSTM", "2.31", "3.36", "8.4%"]]
    for i, row in enumerate(data):
        for j, v in enumerate(row):
            table.cell(i, j).text = v
    add_para(doc, "图3 展示了预测值与真实值的对比，整体趋势吻合良好。", size=12)
    doc.add_picture(str(img_path), width=Mm(110))
    add_para(doc, "图3 预测值与真实值对比", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_heading("5 结论与展望", level=1)
    add_para(doc, "实验表明，LSTM 模型能够有效捕捉校园能耗的时序特征。未来工作将引入气象与课表等多源数据,进一步提升预测精度。", size=12)
    doc.add_heading("参考文献", level=1)
    add_para(doc, "[1] 张三, 李四. 建筑能耗预测研究综述[J]. 节能技术, 2022, 40(3): 210-218.", size=10.5)
    add_para(doc, "[2] Wang L, Chen X. Deep learning for building energy prediction[J]. Energy, 2023, 265: 126301.", size=10.5)
    img_path.unlink(missing_ok=True)
    doc.save(SAMPLES / "thesis_messy.docx")


def make_clean_template(name, cn_heading, body_size, line_spacing, heading1_size, left_margin=30):
    doc = Document()
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(25)
        section.bottom_margin = Mm(25)
        section.left_margin = Mm(left_margin)
        section.right_margin = Mm(25)
    styles = doc.styles
    for lvl, size in ((1, heading1_size), (2, 14), (3, 12)):
        st = styles[f"Heading {lvl}"]
        st.font.name = "Arial"
        st.font.size = Pt(size)
        st.font.bold = True
        st.element.rPr.rFonts.set(qn("w:eastAsia"), cn_heading)
        st.paragraph_format.line_spacing = line_spacing
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(body_size)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = line_spacing
    add_para(doc, f"{name}示例模板", cn_heading, "Arial", 22, True, WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_heading("1 一级标题样例", level=1)
    doc.add_heading("1.1 二级标题样例", level=2)
    doc.add_heading("1.1.1 三级标题样例", level=3)
    doc.add_paragraph("这是正文样式样例段落。正文使用宋体小四号字，1.5 倍行距，首行缩进两个字符。本段用于模板反向解析时提取正文格式规范，内容本身无实际含义。")
    doc.add_paragraph("图1 图注样式样例")
    doc.add_paragraph("表1 表注样式样例")
    t = doc.add_table(rows=2, cols=3)
    t.style = "Table Grid"
    for j, v in enumerate(["列A", "列B", "列C"]):
        t.cell(0, j).text = v
        t.cell(1, j).text = "0.00"
    doc.add_heading("参考文献", level=1)
    doc.add_paragraph("[1] 示例文献条目. 示例期刊, 2024.")
    doc.save(SAMPLES / f"template_{name}.docx")


def make_header_footer_doc():
    doc = Document()
    section = doc.sections[0]
    section.header.paragraphs[0].text = "DocuLab 示例文档页眉"
    section.footer.paragraphs[0].text = "第 1 页 · 示例页脚"
    doc.add_heading("1 页眉页脚测试", level=1)
    doc.add_paragraph("本文档包含页眉与页脚，用于验证解析器能够识别页面元素并在格式处理后保留它们。")
    doc.save(SAMPLES / "thesis_header_footer.docx")


def make_data_files():
    rng = np.random.default_rng(42)
    months = ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"]
    bar = pd.DataFrame({
        "月份": months,
        "教学楼": rng.integers(800, 1600, 12),
        "宿舍区": rng.integers(600, 1400, 12),
        "实验楼": rng.integers(1000, 2000, 12),
    })
    line = pd.DataFrame({
        "日期": pd.date_range("2024-01-01", periods=60).strftime("%m-%d"),
        "实测能耗": np.cumsum(rng.normal(0, 8, 60)) + 300,
        "预测能耗": np.cumsum(rng.normal(0, 6, 60)) + 302,
    })
    scatter = pd.DataFrame({
        "温度": rng.uniform(5, 35, 120).round(1),
        "能耗": rng.uniform(5, 35, 120) * 12 + rng.normal(0, 40, 120),
        "建筑类型": rng.choice(["教学楼", "宿舍", "实验楼"], 120),
    })
    scatter["能耗"] = scatter["能耗"].round(1)
    box = pd.DataFrame({
        "组别": np.repeat(["对照组", "实验A", "实验B", "实验C"], 30),
        "测量值": np.concatenate([rng.normal(50, 8, 30), rng.normal(58, 6, 30), rng.normal(63, 10, 30), rng.normal(55, 5, 30)]).round(2),
    })
    heat = pd.DataFrame(
        rng.uniform(0, 100, (8, 6)).round(1),
        columns=["指标A", "指标B", "指标C", "指标D", "指标E", "指标F"],
    )
    heat.insert(0, "样本", [f"S{i+1}" for i in range(8)])

    # classification / survival / confusion datasets for the statistical charts
    n_roc = 90
    truth = np.array([0, 1] * (n_roc // 2))
    rng.shuffle(truth)
    scores_a = np.clip(rng.normal(np.where(truth == 1, 0.68, 0.34), 0.14), 0.01, 0.99).round(3)
    scores_b = np.clip(rng.normal(np.where(truth == 1, 0.60, 0.42), 0.17), 0.01, 0.99).round(3)
    roc = pd.DataFrame({
        "模型": np.repeat(["模型A", "模型B"], n_roc),
        "真值": np.tile(truth, 2),
        "预测概率": np.concatenate([scores_a, scores_b]),
    })

    n_surv = 60
    t_ctrl = (rng.exponential(11, n_surv) + 1).round(1)
    t_trt = (rng.exponential(17, n_surv) + 1).round(1)
    cens_ctrl = rng.random(n_surv) < 0.18
    cens_trt = rng.random(n_surv) < 0.18
    survival = pd.concat([
        pd.DataFrame({"时间": t_ctrl, "事件": (~cens_ctrl).astype(int), "分组": "对照组"}),
        pd.DataFrame({"时间": t_trt, "事件": (~cens_trt).astype(int), "分组": "治疗组"}),
    ], ignore_index=True)

    classes = ["类别A", "类别B", "类别C"]
    true_c = rng.choice(classes, 120)
    pred_c = [t if rng.random() < 0.76 else rng.choice([c for c in classes if c != t]) for t in true_c]
    confusion = pd.DataFrame({"真实类别": true_c, "预测类别": pred_c})
    # inject missing values for missing-value handling tests
    bar.loc[2, "宿舍区"] = np.nan
    scatter.loc[5, "能耗"] = np.nan

    bar.to_csv(SAMPLES / "energy_bar.csv", index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(SAMPLES / "experiment_data.xlsx", engine="openpyxl") as writer:
        bar.to_excel(writer, sheet_name="月度能耗", index=False)
        line.to_excel(writer, sheet_name="时序对比", index=False)
        scatter.to_excel(writer, sheet_name="温度散点", index=False)
        box.to_excel(writer, sheet_name="分组实验", index=False)
        heat.to_excel(writer, sheet_name="指标矩阵", index=False)
        roc.to_excel(writer, sheet_name="分类评估", index=False)
        survival.to_excel(writer, sheet_name="生存分析", index=False)
        confusion.to_excel(writer, sheet_name="混淆矩阵", index=False)
    box.to_csv(SAMPLES / "experiment_box.csv", index=False, encoding="utf-8-sig")


def main():
    make_messy_thesis()
    make_clean_template("undergrad", "黑体", 12, 1.5, 16)
    make_clean_template("sci", "黑体", 12, 2.0, 14, left_margin=25.4)
    make_clean_template("competition", "黑体", 12, 1.5, 15)
    make_header_footer_doc()
    make_data_files()
    print("Generated samples:")
    for p in sorted(SAMPLES.iterdir()):
        print(f"  {p.name}  ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()