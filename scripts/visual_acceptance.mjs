// 文序 Wenxu V1.1 visual acceptance: real API chart rendering + 1440x900 browser screenshots
// and client-side flowchart exports (SVG / PNG / vector PDF).
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("../frontend/node_modules/playwright-core");

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUT = path.join(ROOT, "docs", "visual");
const API = process.env.API_URL || "http://127.0.0.1:8000";
const WEB = "http://localhost:5173";
const SAMPLE = path.join(ROOT, "samples", "experiment_data.xlsx");
const USER = "demo2026";
const PASS = "doculab" + "-demo-" + "2026";

let cookie = "";

function dir(p) {
  fs.mkdirSync(p, { recursive: true });
}

async function api(p, options = {}) {
  const headers = { ...(options.headers || {}), Cookie: cookie };
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
  }
  const res = await fetch(API + p, { ...options, headers });
  const setCookie = res.headers.getSetCookie ? res.headers.getSetCookie() : [];
  for (const c of setCookie) {
    const pair = c.split(";")[0];
    if (pair.startsWith("doculab_token=")) cookie = pair;
  }
  const text = await res.text();
  let body = null;
  try { body = JSON.parse(text); } catch { body = { raw: text }; }
  return { status: res.status, body, raw: text };
}

async function login() {
  const email = `${USER}@doculab.test`;
  let res = await api("/api/v1/auth/login", { method: "POST", json: { email, password: PASS } });
  if (res.status !== 200) {
    res = await api("/api/v1/auth/register", {
      method: "POST",
      json: { email, password: PASS },
    });
    res = await api("/api/v1/auth/login", { method: "POST", json: { email, password: PASS } });
  }
  if (res.status !== 200) throw new Error("login failed: " + res.raw.slice(0, 200));
}

async function uploadSample() {
  const data = fs.readFileSync(SAMPLE);
  const form = new FormData();
  form.append("file", new Blob([data], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }), "experiment_data.xlsx");
  const res = await api("/api/v1/files/upload", { method: "POST", body: form });
  if (res.status !== 200) throw new Error("upload failed: " + res.raw.slice(0, 300));
  return res.body.data.id;
}

async function pollJob(jobId) {
  for (let i = 0; i < 120; i += 1) {
    const res = await api(`/api/v1/jobs/${jobId}`);
    const job = res.body.data;
    if (["SUCCEEDED", "FAILED", "CANCELLED"].includes(job.status)) return job;
    await new Promise((r) => setTimeout(r, 700));
  }
  throw new Error("job timeout " + jobId);
}

async function downloadFile(fileId, target) {
  const res = await fetch(`${API}/api/v1/files/${fileId}/download`, { headers: { Cookie: cookie } });
  const buf = Buffer.from(await res.arrayBuffer());
  fs.writeFileSync(target, buf);
  return buf;
}

const CHARTS = [
  {
    key: "bar-nature",
    name: "V1.1 柱状图 Nature",
    sheet: "月度能耗",
    spec: {
      chart_type: "bar", x_field: "月份", y_fields: ["教学楼", "宿舍区"],
      theme_id: "nature", width_in: 3.5, height_in: 2.7, dpi: 300,
      title: "Monthly energy consumption", x_label: "Month", y_label: "Energy (kWh)",
      error_bars: true, error_type: "sem",
      significance_pairs: [{ group1: "1月", group2: "6月" }], sig_style: "stars",
      legend_loc: "above", legend_ncol: 2,
    },
  },
  {
    key: "line-biomedical",
    name: "V1.1 折线图 Biomedical",
    sheet: "时序对比",
    spec: {
      chart_type: "line", x_field: "日期", y_fields: ["实测能耗", "预测能耗"],
      theme_id: "biomedical", width_in: 7.2, height_in: 4.2, dpi: 300,
      title: "Measured vs predicted energy", x_label: "Date", y_label: "kWh",
      legend_loc: "below", legend_ncol: 2, x_rotation: 45, grid_axis: "y",
    },
  },
  {
    key: "scatter-cs",
    name: "V1.1 散点图 CS",
    sheet: "温度散点",
    spec: {
      chart_type: "scatter", x_field: "温度", y_fields: ["能耗"], group_field: "建筑类型",
      theme_id: "cs", width_in: 3.5, height_in: 2.7, dpi: 300,
      title: "Temperature vs energy", x_label: "Temperature (°C)", y_label: "Energy (kWh)",
      point_size: 22, point_alpha: 0.8, legend_loc: "upper right",
    },
  },
  {
    key: "box-engineering",
    name: "V1.1 箱线图 Engineering",
    sheet: "分组实验",
    spec: {
      chart_type: "box", y_fields: ["测量值"], group_field: "组别",
      theme_id: "engineering", width_in: 3.5, height_in: 2.7, dpi: 300,
      title: "Grouped measurements", y_label: "Measured value",
    },
  },
  {
    key: "heatmap-nature",
    name: "V1.1 热力图 Nature",
    sheet: "指标矩阵",
    spec: {
      chart_type: "heatmap", x_field: "样本", y_fields: ["指标A", "指标B", "指标C", "指标D", "指标E", "指标F"],
      theme_id: "nature", width_in: 4.5, height_in: 3.6, dpi: 300,
      title: "Indicator matrix", heatmap_cmap: "viridis", heatmap_annotate: true,
    },
  },
  {
    key: "roc-colorblind",
    name: "V1.1 ROC Colorblind",
    sheet: "分类评估",
    spec: {
      chart_type: "roc", x_field: "真值", y_fields: ["预测概率"], group_field: "模型",
      theme_id: "colorblind", width_in: 3.5, height_in: 3.2, dpi: 300,
      title: "ROC curves", legend_loc: "lower right",
    },
  },
  {
    key: "multi-2x2",
    name: "V1.1 2×2 多面板",
    sheet: "月度能耗",
    spec: {
      chart_type: "multi", panel_layout: "2x2", panel_letters: true, share_axes: false,
      theme_id: "cs", width_in: 7.2, height_in: 5.2, dpi: 300,
      title: "Multi-panel figure", legend_loc: "below", legend_ncol: 3,
      panels: [
        { chart_type: "bar", x_field: "月份", y_fields: ["教学楼"], title: "A. Monthly" },
        { chart_type: "violin", y_fields: ["教学楼", "宿舍区", "实验楼"], title: "B. Distribution" },
        { chart_type: "line", x_field: "月份", y_fields: ["宿舍区", "实验楼"], title: "C. Trend" },
        { chart_type: "correlation", y_fields: ["教学楼", "宿舍区", "实验楼"], title: "D. Correlation" },
      ],
    },
  },
];

const EXTRA_CHARTS = [
  { key: "violin-engineering", sheet: "分组实验", spec: { chart_type: "violin", y_fields: ["测量值"], group_field: "组别", theme_id: "engineering", title: "Violin" } },
  { key: "errorbar-academic", sheet: "分组实验", spec: { chart_type: "errorbar", x_field: "组别", y_fields: ["测量值"], error_type: "ci95", data_labels: true, theme_id: "nature", title: "Error bars" } },
  { key: "correlation-nature", sheet: "月度能耗", spec: { chart_type: "correlation", y_fields: ["教学楼", "宿舍区", "实验楼"], theme_id: "nature", title: "Correlation" } },
  { key: "pr-colorblind", sheet: "分类评估", spec: { chart_type: "pr", x_field: "真值", y_fields: ["预测概率"], theme_id: "colorblind", title: "PR curve" } },
  { key: "confusion-engineering", sheet: "混淆矩阵", spec: { chart_type: "confusion", x_field: "真实类别", y_fields: ["预测类别"], theme_id: "engineering", title: "Confusion matrix" } },
  { key: "survival-biomedical", sheet: "生存分析", spec: { chart_type: "survival", x_field: "时间", y_fields: ["事件"], group_field: "分组", theme_id: "biomedical", title: "Kaplan–Meier" } },
];

async function generateChart(fileId, item) {
  const spec = {
    chart_name: item.name || `V1.1 扩展 ${item.key}`,
    source_sheet: item.sheet,
    width_in: 3.5,
    height_in: 2.7,
    dpi: 300,
    theme_id: "nature",
    ...item.spec,
  };
  const created = await api("/api/v1/charts/generate", { method: "POST", json: { source_file_id: fileId, spec } });
  if (created.status !== 200) throw new Error(`${item.key} create failed: ${created.raw.slice(0, 300)}`);
  const job = await pollJob(created.body.data.job.id);
  if (job.status !== "SUCCEEDED") throw new Error(`${item.key} failed: ${job.error_message}`);
  const res = job.result_data;
  dir(path.join(OUT, "charts"));
  for (const [fmt, key] of [["svg", "svg_file_id"], ["png", "png_file_id"], ["pdf", "pdf_file_id"], ["tiff", "tiff_file_id"]]) {
    await downloadFile(res[key], path.join(OUT, "charts", `${item.key}.${fmt}`));
  }
  console.log("chart ok:", item.key, "warnings:", (res.warnings || []).length);
  return { ...item, chartId: res.chart_id };
}

async function main() {
  dir(OUT);
  dir(path.join(OUT, "charts"));
  dir(path.join(OUT, "flowcharts"));
  dir(path.join(OUT, "screenshots"));

  let generated = [];
  let extras = [];
  const skipGen = process.env.SKIP_GEN === "1";
  if (skipGen) {
    const saved = JSON.parse(fs.readFileSync(path.join(OUT, "generated.json"), "utf-8"));
    generated = saved.charts;
    extras = saved.extras;
  } else {
  await login();
  const fileId = await uploadSample();
  const existing = (await api("/api/v1/charts")).body.data || [];
  const byName = new Map(existing.map((c) => [c.chart_name, c]));
  const artifactsReady = (key) => ["svg", "png", "pdf", "tiff"].every((f) => fs.existsSync(path.join(OUT, "charts", key + "." + f)));
  const ensureChart = async (item) => {
    const found = byName.get(item.name || `V1.1 扩展 ${item.key}`);
    if (found && artifactsReady(item.key)) {
      console.log("chart reused:", item.key);
      return { ...item, chartId: found.id };
    }
    return generateChart(fileId, item);
  };
  for (const item of CHARTS) generated.push(await ensureChart(item));
  for (const item of EXTRA_CHARTS) extras.push(await ensureChart(item));
  }

  const browser = await chromium.launch({
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
    headless: true,
    args: ["--force-device-scale-factor=1", "--font-render-hinting=none"],
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.setDefaultTimeout(20000);

  await page.goto(WEB + "/login?redirect=/charts", { waitUntil: "networkidle" });
  await page.fill('input[placeholder="name@university.edu"]', `${USER}@doculab.test`);
  await page.fill('input[placeholder="输入密码"]', PASS);
  await page.click('button:has-text("登录")');
  await page.waitForURL("**/charts", { timeout: 30000 });
  await page.waitForTimeout(2000);

  for (const item of generated) {
    await page.locator(".dl-list-item", { hasText: item.name }).first().click();
    await page.waitForFunction(() => {
      const img = document.querySelector(".figure-stage img");
      return img && img.complete && img.naturalWidth > 0;
    }, { timeout: 30000 });
    await page.evaluate(() => {
      window.scrollTo(0, 0);
      const content = document.querySelector(".content");
      if (content) content.scrollTop = 0;
      document.querySelectorAll(".el-message").forEach((el) => el.remove());
    });
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(OUT, "screenshots", `chart-${item.key}.png`) });
    console.log("screenshot chart:", item.key);
  }

  const templates = [
    { name: "科研技术路线图", key: "research-route" },
    { name: "AI 系统架构图", key: "ai-architecture" },
    { name: "算法执行流程图", key: "algorithm-flow" },
    { name: "数据处理流程图", key: "data-pipeline" },
  ];

  await page.goto(WEB + "/diagrams", { waitUntil: "networkidle" });
  await page.waitForTimeout(1200);

  for (const tpl of templates) {
    const item = page.locator(".template-item", { hasText: tpl.name }).first();
    await item.click();
    const confirm = page.locator(".el-message-box__btns button", { hasText: "确定" });
    if (await confirm.count()) {
      await confirm.first().click();
    }
    await page.waitForTimeout(900);
    await page.locator("button", { hasText: "专注模式" }).first().click();
    await page.waitForTimeout(500);
    await page.locator("button", { hasText: "适应画布" }).first().click();
    await page.waitForTimeout(500);
    await page.mouse.click(640, 800);
    await page.waitForTimeout(200);
    await page.evaluate(() => {
      document.querySelectorAll(".vue-flow__node.selected, .vue-flow__edge.selected").forEach((n) => n.classList.remove("selected"));
    });
    await page.evaluate(() => {
      window.scrollTo(0, 0);
      const content = document.querySelector(".content");
      if (content) content.scrollTop = 0;
      document.querySelectorAll(".el-message").forEach((el) => el.remove());
    });
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(OUT, "screenshots", `flowchart-${tpl.key}.png`) });
    console.log("screenshot flowchart:", tpl.key);

    for (const [label, ext] of [["SVG（矢量）", "svg"], ["PNG（2×）", "png"], ["PDF（矢量）", "pdf"]]) {
      await page.locator("button", { hasText: "导出" }).first().click();
      const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 20000 }),
        page.locator(".el-dropdown-menu__item", { hasText: label }).click(),
      ]);
      await download.saveAs(path.join(OUT, "flowcharts", `${tpl.key}.${ext}`));
      console.log("exported:", tpl.key, ext);
      await page.waitForTimeout(400);
    }
    await page.locator("button", { hasText: "退出专注" }).first().click();
    await page.waitForTimeout(400);
  }

  // full editor view (side panels visible) for the report
  await page.goto(WEB + "/diagrams", { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  const fullTpl = page.locator(".template-item", { hasText: "科研技术路线图" }).first();
  await fullTpl.click();
  const okBtn = page.locator(".el-message-box__btns button", { hasText: "确定" });
  if (await okBtn.count()) await okBtn.first().click();
  await page.waitForTimeout(1000);
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    const content = document.querySelector(".content");
    if (content) content.scrollTop = 0;
    document.querySelectorAll(".el-message").forEach((el) => el.remove());
    document.querySelectorAll(".vue-flow__node.selected, .vue-flow__edge.selected").forEach((n) => n.classList.remove("selected"));
  });
  await page.screenshot({ path: path.join(OUT, "screenshots", "flowchart-editor-full.png") });
  console.log("screenshot flowchart: editor-full");

  await browser.close();
  fs.writeFileSync(
    path.join(OUT, "generated.json"),
    JSON.stringify({ charts: generated, extras }, null, 2),
    "utf-8",
  );
  console.log("visual acceptance artifacts written to", OUT);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});