import { createRequire } from "node:module";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require("../frontend/node_modules/playwright-core");
const JSZip = require("../frontend/node_modules/jszip");
const WEB = process.env.WEB_URL || "http://127.0.0.1:4173";
const PROJECT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = path.join(PROJECT_ROOT, "docs/verification-artifacts/browser-acceptance");
const INPUT = path.join(PROJECT_ROOT, "frontend/tests/fixtures/browser");
const DOWNLOADS = path.join(ROOT, "downloads");
const SHOTS = path.join(ROOT, "screenshots");
await mkdir(DOWNLOADS, { recursive: true });
await mkdir(SHOTS, { recursive: true });

const browser = await chromium.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--force-device-scale-factor=1"] });
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true, deviceScaleFactor: 1 });
const page = await context.newPage();
page.setDefaultTimeout(30000);
page.on("dialog", (dialog) => void dialog.accept());
const checks = [];
const errors = [];
const privateRequests = [];
const requestHosts = new Set();
const storageWrites = [];
page.on("pageerror", (error) => errors.push(error.message));
page.on("console", (message) => { if (message.type() === "error") errors.push(message.text()); });
page.on("request", (request) => {
  const url = request.url();
  if (url.startsWith("http")) requestHosts.add(new URL(url).host);
  if (/localhost:8000|127\.0\.0\.1:8000|\/api\/v1|\/health(?:\?|$)/.test(url)) privateRequests.push(url);
});
await context.exposeFunction("__reportStorageWrite", (entry) => storageWrites.push(entry));
await context.addInitScript(() => {
  for (const method of ["setItem", "removeItem", "clear"]) {
    const original = Storage.prototype[method];
    Storage.prototype[method] = function (...args) {
      void window.__reportStorageWrite?.({ method, args: args.map(String), url: location.href });
      return original.apply(this, args);
    };
  }
});

function check(name, condition, detail = "") {
  const passed = Boolean(condition);
  checks.push({ name, passed, detail });
  if (!passed) throw new Error(`${name} failed${detail ? `: ${detail}` : ""}`);
}
async function shot(name) { await page.screenshot({ path: path.join(SHOTS, name), fullPage: false }); }
async function saveDownload(download, name) { const target = path.join(DOWNLOADS, name); await download.saveAs(target); return target; }
async function exportButton(name, fileName) { const pending = page.waitForEvent("download"); await page.getByRole("button", { name, exact: true }).click(); return saveDownload(await pending, fileName); }
async function chooseSelect(selector, label) {
  await page.locator(selector).click();
  await page.getByRole("option", { name: label, exact: true }).click();
}
async function navigateModule(label, path) {
  await page.locator(".sidebar").getByRole("link", { name: label, exact: true }).click();
  const discardChanges = page.getByRole("button", { name: "放弃修改", exact: true });
  if (await discardChanges.isVisible()) await discardChanges.click();
  await page.waitForURL(`**${path}`);
}
function pngDimensions(buffer) {
  check("PNG signature", buffer.subarray(1, 4).toString() === "PNG");
  return { width: buffer.readUInt32BE(16), height: buffer.readUInt32BE(20) };
}

try {
  await page.goto(`${WEB}/`, { waitUntil: "networkidle" });
  check("homepage primary CTA", await page.getByRole("link", { name: "进入工作台", exact: true }).first().isVisible());
  check("homepage has no login", await page.getByRole("link", { name: "登录", exact: true }).count() === 0);
  await shot("01-home-1440.png");
  await page.getByRole("link", { name: "进入工作台", exact: true }).first().click();
  await page.waitForURL("**/dashboard");
  check("direct anonymous workbench", page.url().endsWith("/dashboard"));
  await page.getByText("文件在浏览器本地处理，刷新后清空；请及时下载结果。", { exact: true }).waitFor();
  check("privacy notice", await page.getByText("文件在浏览器本地处理，刷新后清空；请及时下载结果。", { exact: true }).isVisible());
  for (const module of ["文档工作台", "科研绘图", "论文配图", "流程图", "数据分析", "三线表"]) check(`module ${module}`, await page.getByRole("button", { name: new RegExp(module) }).count() > 0);
  await shot("02-dashboard-1440.png");

  await page.locator('input[type="file"]').setInputFiles([path.join(INPUT, "judge-a.csv"), path.join(INPUT, "judge-b.csv"), path.join(INPUT, "judge.xlsx")]);
  await page.getByText("已在本地读取 3 份文件", { exact: true }).waitFor();
  check("three files in session", await page.locator(".session-row").count() === 3);

  await navigateModule("科研绘图", "/charts");
  await page.locator(".file-item").filter({ hasText: "judge-a.csv" }).click();
  await page.locator(".chart-preview canvas").waitFor();
  check("CSV A real fields", await page.getByText("temperature", { exact: true }).count() > 0);
  await page.locator("#chart-title").fill("JUDGE A CHANGED INPUT");
  const svgA = await exportButton("导出 SVG", "judge-a-chart.svg");
  const svgAText = await readFile(svgA, "utf8");
  check("SVG A vector", svgAText.includes("<svg") && svgAText.includes("<path") && svgAText.includes("JUDGE A CHANGED INPUT"));
  await page.locator(".el-select").filter({ has: page.getByRole("combobox", { name: "导出 DPI", exact: true }) }).click();
  await page.getByRole("option", { name: "150 DPI", exact: true }).click();
  const pngA = await exportButton("导出 PNG", "judge-a-chart.png");
  const pngABuffer = await readFile(pngA);
  const pngASize = pngDimensions(pngABuffer);
  check("PNG A actual dimensions", pngASize.width === 1500 && pngASize.height === 844, JSON.stringify(pngASize));
  await shot("03-chart-csv-a-1440.png");

  await page.locator(".file-item").filter({ hasText: "judge-b.csv" }).click();
  await page.locator("#chart-title").fill("JUDGE B DIFFERENT INPUT");
  await chooseSelect("#chart-x", /week/);
  const svgB = await exportButton("导出 SVG", "judge-b-chart.svg");
  const svgBText = await readFile(svgB, "utf8");
  check("changed input changes SVG", svgBText !== svgAText && svgBText.includes("JUDGE B DIFFERENT INPUT") && svgBText.includes("week") && svgBText.includes("signal"));
  for (const type of ["折线图", "散点图", "箱线图", "热力图"]) {
    await page.getByText(type, { exact: true }).click();
    await page.waitForTimeout(150);
    check(`${type} renders`, await page.locator(".chart-preview canvas").count() === 1);
  }
  await page.locator(".file-item").filter({ hasText: "judge.xlsx" }).click();
  await page.getByText("Experiment", { exact: true }).first().waitFor();
  check("XLSX parsed", await page.getByText("sample", { exact: true }).count() > 0 && await page.getByText("S3", { exact: true }).count() > 0);

  await navigateModule("数据分析", "/data-analysis");
  await page.locator(".file-item").filter({ hasText: "judge-a.csv" }).click();
  await page.locator(".dl-card-title").filter({ hasText: "数值描述统计" }).first().waitFor();
  check("real descriptive statistics", await page.getByText("样本 SD", { exact: true }).isVisible());
  check("real Pearson matrix", await page.locator(".dl-card-title").filter({ hasText: "Pearson 相关矩阵" }).first().isVisible());
  const reportDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "下载 CSV 报告", exact: true }).click();
  const report = await saveDownload(await reportDownload, "judge-a-statistics.csv");
  check("statistics report nonempty", (await readFile(report, "utf8")).includes("temperature"));
  await shot("04-data-analysis-1440.png");

  await navigateModule("文档工作台", "/documents");
  await page.locator('input[type="file"]').setInputFiles(path.join(INPUT, "judge.docx"));
  await page.getByText("Judge supplied research document", { exact: false }).first().waitFor();
  check("DOCX structure text", await page.getByText("This document is created independently", { exact: false }).count() > 0);
  check("DOCX image and table counts", await page.locator(".compact-stats .value").nth(2).textContent() === "1" && await page.locator(".compact-stats .value").nth(3).textContent() === "1");
  await page.getByRole("tab", { name: "格式处理", exact: true }).click();
  const fontSize = page.locator("label.field").filter({ hasText: "字号" }).locator("input");
  await fontSize.fill("14");
  await fontSize.blur();
  check("DOCX font size control updated", await fontSize.inputValue() === "14");
  await page.getByRole("button", { name: "执行本地格式处理", exact: true }).click();
  await page.getByText("文本保持", { exact: true }).waitFor();
  const docxDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "下载新 DOCX", exact: true }).click();
  const docxOut = await saveDownload(await docxDownload, "judge-formatted.docx");
  const docxBuffer = await readFile(docxOut);
  check("DOCX download valid ZIP", docxBuffer.subarray(0, 2).toString() === "PK" && docxBuffer.length > 10000);
  const sourceZip = await JSZip.loadAsync(await readFile(path.join(INPUT, "judge.docx")));
  const outputZip = await JSZip.loadAsync(docxBuffer);
  const sourceParts = Object.keys(sourceZip.files).filter((name) => !sourceZip.files[name].dir);
  const protectedParts = sourceParts.filter((name) => name !== "word/document.xml");
  check("DOCX preserves every original part", sourceParts.every((name) => Boolean(outputZip.file(name))));
  const protectedIdentical = await Promise.all(protectedParts.map(async (name) => (await sourceZip.file(name).async("nodebuffer")).equals(await outputZip.file(name).async("nodebuffer"))));
  check("DOCX images headers fields relationships unchanged", protectedIdentical.every(Boolean));
  const formattedXml = await outputZip.file("word/document.xml").async("string");
  const sourceXml = await sourceZip.file("word/document.xml").async("string");
  check("DOCX applies requested 14pt formatting", formattedXml.includes('w:sz w:val="28"'));
  check("DOCX text remains intact", formattedXml.replace(/<[^>]+>/g, "").trim() === sourceXml.replace(/<[^>]+>/g, "").trim());
  await shot("05-document-1440.png");

  await navigateModule("三线表", "/tables");
  await page.locator(".file-item,.dl-list-item").filter({ hasText: "judge.xlsx" }).first().click();
  const cell = page.getByLabel("第 2 行第 2 列", { exact: true });
  await cell.waitFor();
  await cell.fill("EDITED_BY_JUDGE");
  const tableCsvDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出 CSV", exact: true }).click();
  const tableCsv = await saveDownload(await tableCsvDownload, "judge-three-line.csv");
  check("table edit exported", (await readFile(tableCsv, "utf8")).includes("EDITED_BY_JUDGE"));
  const tableDocxDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "生成并下载三线表 DOCX", exact: true }).click();
  const tableDocx = await saveDownload(await tableDocxDownload, "judge-three-line.docx");
  check("three-line DOCX valid ZIP", (await readFile(tableDocx)).subarray(0, 2).toString() === "PK");
  const tableZip = await JSZip.loadAsync(await readFile(tableDocx));
  const tableXml = await tableZip.file("word/document.xml").async("string");
  check("three-line DOCX real borders", /<w:top[^>]*w:val="single"/.test(tableXml) && /<w:bottom[^>]*w:val="single"/.test(tableXml) && /<w:insideH[^>]*w:val="nil"/.test(tableXml) && tableXml.includes("EDITED_BY_JUDGE"));
  await shot("06-three-line-table-1440.png");

  await navigateModule("论文配图", "/figures");
  const method = "数据采集：从评委提供的实验表格读取原始观测\n特征清洗：保留缺失标记并移除无效行\n模型估计：使用用户选择的字段训练回归模型\n结果输出：生成可下载的系数与诊断图";
  await page.locator("textarea").first().fill(method);
  await page.getByRole("button", { name: "解析内容并生成", exact: true }).click();
  await page.locator(".figure-preview img").waitFor();
  check("new method creates modules", await page.locator(".module-row").count() === 4);
  const firstModule = page.locator(".module-row input").first();
  await firstModule.fill("评委自定义模块");
  const [figureSvgPath] = await Promise.all([
    page.waitForEvent("download", { timeout: 10000 }).then((download) => saveDownload(download, "judge-figure.svg")),
    (async () => {
      await page.getByRole("button", { name: "导出图形", exact: true }).click();
      await page.getByRole("menuitem", { name: "SVG 矢量", exact: true }).click();
    })(),
  ]);
  check("figure SVG uses user module", (await readFile(figureSvgPath, "utf8")).includes("评委自定义模块"));
  const [figurePngPath] = await Promise.all([
    page.waitForEvent("download", { timeout: 10000 }).then((download) => saveDownload(download, "judge-figure.png")),
    (async () => {
      await page.getByRole("button", { name: "导出图形", exact: true }).click();
      await page.getByRole("menuitem", { name: "PNG 位图", exact: true }).click();
    })(),
  ]);
  const figurePngSize = pngDimensions(await readFile(figurePngPath));
  check("figure PNG actual print dimensions", figurePngSize.width === 2126 && figurePngSize.height === 1196, JSON.stringify(figurePngSize));
  const promptDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "下载 TXT", exact: true }).click();
  const promptPath = await saveDownload(await promptDownload, "judge-figure-prompt.txt");
  check("figure prompt uses user text", (await readFile(promptPath, "utf8")).includes("从评委提供的实验表格"));
  await shot("07-figure-1440.png");
  await page.getByRole("button", { name: "进入节点编辑器", exact: true }).click();
  await page.waitForURL("**/diagrams?id=*");
  await page.locator(".vue-flow__node").first().waitFor();
  check("figure enters editable graph", await page.locator(".vue-flow__node").count() === 4);

  const initialNodes = await page.locator(".vue-flow__node").count();
  await page.locator(".palette-item").first().click();
  check("diagram add node", await page.locator(".vue-flow__node").count() === initialNodes + 1);
  await page.getByRole("button", { name: "自动布局", exact: true }).click();
  await page.getByRole("button", { name: "↶", exact: true }).click();
  await page.getByRole("button", { name: "↷", exact: true }).click();
  const diagramJsonDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出项目", exact: true }).click();
  const diagramJson = await saveDownload(await diagramJsonDownload, "judge-flowchart.json");
  const project = JSON.parse(await readFile(diagramJson, "utf8"));
  check("diagram JSON complete", project.nodes.length === initialNodes + 1 && Array.isArray(project.edges));
  check("diagram JSON contains user module", JSON.stringify(project.nodes).includes("评委自定义模块"));
  await page.locator('input[type="file"][accept*="json"]').setInputFiles(diagramJson);
  const discardChanges = page.getByRole("button", { name: "放弃修改", exact: true });
  if (await discardChanges.isVisible()) await discardChanges.click();
  await page.locator(".vue-flow__node").nth(initialNodes).waitFor();
  check("diagram JSON round trip", await page.locator(".vue-flow__node").count() === initialNodes + 1);
  const diagramSvgDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出图像", exact: true }).click();
  await page.getByText("SVG（矢量）", { exact: true }).click();
  const diagramSvg = await saveDownload(await diagramSvgDownload, "judge-flowchart.svg");
  check("diagram SVG vector", (await readFile(diagramSvg, "utf8")).includes("<svg"));
  const [diagramPngPath] = await Promise.all([
    page.waitForEvent("download", { timeout: 10000 }).then((download) => saveDownload(download, "judge-flowchart.png")),
    (async () => {
      await page.getByRole("button", { name: "导出图像", exact: true }).click();
      await page.getByRole("menuitem", { name: /PNG（/ }).click();
    })(),
  ]);
  const diagramPngSize = pngDimensions(await readFile(diagramPngPath));
  check("diagram PNG actual pixels", diagramPngSize.width > 500 && diagramPngSize.height > 300, JSON.stringify(diagramPngSize));
  await shot("08-flowchart-1440.png");

  await navigateModule("工作台", "/dashboard");
  await page.reload({ waitUntil: "networkidle" });
  check("refresh clears files", await page.locator(".session-row").count() === 0);
  check("refresh clears tasks", await page.getByText("暂无处理任务", { exact: true }).isVisible());
  await check("no web storage writes", storageWrites.length === 0, JSON.stringify(storageWrites));
  check("no private backend requests", privateRequests.length === 0, privateRequests.join(", "));
  check("only static site host requested", [...requestHosts].every((host) => host === new URL(WEB).host), [...requestHosts].join(", "));
  check("no runtime errors", errors.length === 0, errors.join(" | "));
  const isolatedContext = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const isolatedPage = await isolatedContext.newPage();
  await isolatedPage.goto(`${WEB}/dashboard`, { waitUntil: "networkidle" });
  check("independent judge session isolated", await isolatedPage.locator(".session-row").count() === 0);
  await isolatedContext.close();
  await shot("09-dashboard-after-refresh-1440.png");
} catch (error) {
  checks.push({ name: "acceptance run", passed: false, detail: error instanceof Error ? error.message : String(error) });
  await shot("failure-1440.png");
} finally {
  await writeFile(path.join(ROOT, "results.json"), JSON.stringify({ web: WEB, checks, errors, privateRequests, storageWrites, requestHosts: [...requestHosts] }, null, 2));
  await browser.close();
}

const failed = checks.filter((item) => !item.passed);
console.log(JSON.stringify({ passed: checks.length - failed.length, total: checks.length, failed, errors, privateRequests, storageWrites, requestHosts: [...requestHosts] }, null, 2));
if (failed.length) process.exitCode = 1;

