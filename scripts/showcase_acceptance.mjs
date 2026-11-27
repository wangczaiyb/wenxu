import { createRequire } from "node:module";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium: browserChromium } = require("../frontend/node_modules/playwright-core");

const WEB = process.env.WEB_URL || "http://127.0.0.1:4173";
const OUT = path.resolve("docs/screenshots/showcase");
await mkdir(path.join(OUT, "downloads"), { recursive: true });

const browser = await browserChromium.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--force-device-scale-factor=1", "--font-render-hinting=none"],
});
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true, deviceScaleFactor: 1 });
await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: WEB });
const page = await context.newPage();
page.setDefaultTimeout(20000);
const errors = [];
const privateRequests = [];
page.on("pageerror", (error) => errors.push(error.message));
page.on("request", (request) => {
  const url = request.url();
  if (/localhost:8000|127\.0\.0\.1:8000|\/api\/v1|\/health(?:\?|$)/.test(url)) privateRequests.push(url);
});
const checks = [];
function check(name, condition, detail = "") {
  checks.push({ name, passed: Boolean(condition), detail });
  if (!condition) throw new Error(`${name} failed${detail ? `: ${detail}` : ""}`);
}
async function shot(name) {
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(OUT, name), fullPage: false });
}
async function saveDownload(download, name) {
  await download.saveAs(path.join(OUT, "downloads", name));
}

await page.goto(`${WEB}/`, { waitUntil: "networkidle" });
check("homepage title", (await page.title()).includes("文序"));
check("homepage demo CTA", await page.getByRole("link", { name: "立即体验演示" }).first().isVisible());
check("homepage has no login link in showcase build", await page.getByRole("link", { name: "登录", exact: true }).count() === 0);
await shot("01-home-1440.png");

await page.getByRole("link", { name: "立即体验演示" }).first().click();
await page.waitForURL("**/showcase");
check("showcase opens without login", page.url().endsWith("/showcase"));
await shot("02-showcase-1440.png");

await page.goto(`${WEB}/showcase/figures`, { waitUntil: "networkidle" });
await page.getByRole("button", { name: "主图 + 侧栏" }).click();
await page.getByRole("button", { name: /期刊紫/ }).click();
await page.getByLabel("配图提示词").fill("公开演示提示词：合成数据三面板配图，统一配色并突出趋势。");
await page.getByRole("button", { name: "复制提示词" }).click();
check("prompt copied", (await page.evaluate(() => navigator.clipboard.readText())).includes("公开演示提示词"));
const svgDownload = page.waitForEvent("download");
await page.getByRole("button", { name: "导出 SVG" }).click();
await saveDownload(await svgDownload, "wenxu-figure-demo.svg");
const pngDownload = page.waitForEvent("download");
await page.getByRole("button", { name: "导出 PNG" }).click();
await saveDownload(await pngDownload, "wenxu-figure-demo.png");
await shot("03-figures-1440.png");

await page.goto(`${WEB}/showcase/diagrams`, { waitUntil: "networkidle" });
await page.locator(".vue-flow__node").first().waitFor();
check("diagram initial nodes", await page.locator(".vue-flow__node").count() === 5);
await page.locator(".vue-flow__node").first().click();
await page.getByPlaceholder("点击画布中的节点").fill("研究问题（已修改）");
await page.getByRole("button", { name: "添加节点" }).click();
check("diagram add node", await page.locator(".vue-flow__node").count() === 6);
await page.getByRole("button", { name: "连线模式" }).click();
await page.locator(".vue-flow__node").nth(0).click();
await page.locator(".vue-flow__node").nth(5).click();
check("diagram add connection", await page.locator(".vue-flow__edge").count() === 5);
const flowSvg = page.waitForEvent("download");
await page.getByRole("button", { name: "导出 SVG" }).click();
await saveDownload(await flowSvg, "wenxu-flow-demo.svg");
const flowPng = page.waitForEvent("download");
await page.getByRole("button", { name: "导出 PNG" }).click();
await saveDownload(await flowPng, "wenxu-flow-demo.png");
await page.reload({ waitUntil: "networkidle" });
await page.locator(".vue-flow__node").first().waitFor();
check("diagram local persistence", (await page.locator(".vue-flow__node").first().textContent()).includes("已修改"));
await shot("04-diagrams-1440.png");

await page.goto(`${WEB}/showcase/charts`, { waitUntil: "networkidle" });
await page.locator(".chart-canvas canvas").waitFor();
await page.getByRole("button", { name: "柱状" }).click();
await page.getByRole("button", { name: /生态绿/ }).count().catch(() => 0);
await page.locator("select").first().selectOption("green");
const chartDownload = page.waitForEvent("download");
await page.getByRole("button", { name: "下载交互预览 PNG" }).click();
await saveDownload(await chartDownload, "wenxu-chart-interactive-demo.png");
await shot("05-charts-1440.png");
for (const file of ["wenxu-chart-sample.svg", "wenxu-chart-sample.png", "wenxu-chart-sample.pdf"]) {
  const response = await context.request.get(`${WEB}/showcase/downloads/${file}`);
  check(`sample download ${file}`, response.ok());
}

await page.goto(`${WEB}/showcase/documents`, { waitUntil: "networkidle" });
await page.getByRole("tab", { name: /格式差异/ }).click();
check("document diff items", await page.locator(".diff-list article").count() === 6);
await page.getByRole("tab", { name: /规范化结果/ }).click();
for (const file of ["wenxu-document-before.docx", "wenxu-document-after.docx", "wenxu-format-diff.csv"]) {
  const response = await context.request.get(`${WEB}/showcase/downloads/${file}`);
  check(`sample download ${file}`, response.ok());
}
await shot("06-documents-1440.png");

await page.goto(`${WEB}/showcase/diagrams`, { waitUntil: "networkidle" });
await page.reload({ waitUntil: "networkidle" });
check("deep route refresh", await page.locator(".flow-canvas").isVisible());
check("no private backend requests", privateRequests.length === 0, privateRequests.join(", "));
check("no browser runtime errors", errors.length === 0, errors.join("; "));

const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, acceptDownloads: true });
const mobilePage = await mobile.newPage();
await mobilePage.goto(`${WEB}/showcase`, { waitUntil: "networkidle" });
check("mobile no horizontal overflow", await mobilePage.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
await mobilePage.screenshot({ path: path.join(OUT, "07-showcase-390.png") });
await mobilePage.goto(`${WEB}/showcase/figures`, { waitUntil: "networkidle" });
check("mobile figures no horizontal overflow", await mobilePage.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
await mobilePage.screenshot({ path: path.join(OUT, "08-figures-390.png") });
await mobile.close();

await writeFile(path.join(OUT, "results.json"), JSON.stringify({ web: WEB, checks, privateRequests, errors }, null, 2));
console.log(JSON.stringify({ checks: checks.length, passed: checks.filter((item) => item.passed).length, privateRequests, errors }, null, 2));
await browser.close();
