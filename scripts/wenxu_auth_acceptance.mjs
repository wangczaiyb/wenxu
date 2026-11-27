import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("../frontend/node_modules/playwright-core");
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUT = path.join(ROOT, "docs", "screenshots", "wenxu");
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
});
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await context.newPage();
const errors = [];
page.on("pageerror", (error) => errors.push(error.message));
page.on("console", (message) => {
  if (message.type() === "error") errors.push(message.text());
  if (message.text().startsWith("route-hook")) console.log(message.text());
});

await page.route("http://localhost:5173/api/**", async (route) => {
  const response = await route.fetch({ url: route.request().url().replace("localhost:5173", "127.0.0.1:8001") });
  await route.fulfill({ response });
});
await page.route("http://localhost:5173/health", async (route) => {
  const response = await route.fetch({ url: "http://127.0.0.1:8001/health" });
  await route.fulfill({ response });
});

const results = {};
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
results.homeTitle = await page.title();
await page.screenshot({ path: path.join(OUT, "01-home-1440.png") });

await page.setViewportSize({ width: 390, height: 844 });
await page.goto("http://localhost:5173/register", { waitUntil: "networkidle" });
results.registerMobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
await page.screenshot({ path: path.join(OUT, "02-register-390.png"), fullPage: true });

await page.setViewportSize({ width: 1440, height: 900 });
const email = `wenxu.user.${Date.now()}@test.com`;
await page.goto("http://localhost:5173/register", { waitUntil: "networkidle" });
results.registerTitle = await page.title();
await page.screenshot({ path: path.join(OUT, "03-register-1440.png") });
await page.getByPlaceholder("name@university.edu").fill(email);
await page.getByPlaceholder("设置一个安全密码").fill("wenxu-secret-123");
await page.getByPlaceholder("再次输入密码").fill("wenxu-secret-123");
await page.getByRole("button", { name: "注册并开始使用" }).click();
await page.waitForURL("**/dashboard");
await page.waitForTimeout(500);
results.registeredUrl = page.url();
results.dashboardTitle = await page.title();
results.routerSourceHasSuffix = await page.evaluate(async () => (await (await fetch("/src/router/index.ts")).text()).includes('"工作台 · 文序"'));
const cookie = (await context.cookies()).find((item) => item.name === "doculab_token");
results.cookie = cookie && { name: cookie.name, httpOnly: cookie.httpOnly, secure: cookie.secure, sameSite: cookie.sameSite, path: cookie.path };
results.me = await page.evaluate(async () => (await fetch("/api/v1/auth/me")).json());

await page.getByRole("button", { name: "打开账号菜单" }).click();
await page.getByRole("menuitem", { name: "退出登录" }).click();
await page.getByRole("button", { name: "退出登录" }).click();
await page.waitForURL("**/login");
await page.waitForTimeout(500);
results.loginTitle = await page.title();
results.recoveryDisabled = await page.locator(".recovery-unavailable").innerText();
await page.screenshot({ path: path.join(OUT, "04-login-1440.png") });
await page.getByPlaceholder("name@university.edu").fill(email);
await page.getByPlaceholder("输入密码").fill("wenxu-secret-123");
await page.getByRole("button", { name: "登录", exact: true }).click();
await page.waitForURL("**/dashboard");
results.reloginUrl = page.url();
results.errors = errors;
fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 2));
console.log(JSON.stringify(results, null, 2));
await browser.close();
