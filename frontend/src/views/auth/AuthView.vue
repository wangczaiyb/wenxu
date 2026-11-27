<template>
  <div class="auth-page">
    <header class="auth-header">
      <router-link to="/" class="auth-brand" aria-label="文序 Wenxu 产品首页">
        <img src="/branding/wenxu-logo.png" alt="文序 Wenxu" />
      </router-link>
      <router-link :to="authLink('/login')" class="header-link">{{ mode === "login" ? "创建账号" : "返回登录" }}</router-link>
    </header>

    <main class="auth-main">
      <aside class="auth-story" aria-label="产品介绍">
        <div class="story-orbit orbit-one" aria-hidden="true"></div>
        <div class="story-orbit orbit-two" aria-hidden="true"></div>
        <div class="story-content">
          <span class="story-kicker">WENXU · RESEARCH, WELL EXPRESSED</span>
          <h1>让文档有序，<br />让研究清晰。</h1>
          <p>文序将论文文档、科研绘图与技术流程图，整合在同一个清晰、可靠的工作空间中。</p>
          <div class="story-preview" aria-label="文序产品界面示例">
            <div class="preview-top"><span class="preview-dot"></span><span>research_figure_01</span><span>示例</span></div>
            <div class="preview-body">
              <div class="preview-copy">
                <span class="copy-line long"></span><span class="copy-line"></span><span class="copy-line short"></span>
                <div class="preview-rule"><span>标题</span><strong>思源黑体 · 三号</strong><i>已规范</i></div>
                <div class="preview-rule"><span>行距</span><strong>1.5 倍</strong><i>已规范</i></div>
              </div>
              <div class="preview-chart">
                <svg viewBox="0 0 240 150" role="img" aria-label="示例科研折线图">
                  <path class="grid-line" d="M20 25H220M20 60H220M20 95H220M20 130H220" />
                  <path class="area" d="M20 112C48 104 52 68 82 76S126 44 146 58 184 80 220 30V130H20Z" />
                  <path class="line" d="M20 112C48 104 52 68 82 76S126 44 146 58 184 80 220 30" />
                  <circle cx="82" cy="76" r="4" /><circle cx="146" cy="58" r="4" /><circle cx="220" cy="30" r="4" />
                </svg>
                <span>Figure 02 · Treatment response</span>
              </div>
            </div>
          </div>
          <div class="story-points"><span>格式有据可循</span><span>图表面向出版</span><span>流程清晰可控</span></div>
        </div>
      </aside>

      <section class="auth-panel" aria-labelledby="auth-title">
        <div class="auth-form-wrap">
          <div v-if="mode === 'login'" class="form-heading">
            <span class="form-kicker">WELCOME BACK</span>
            <h2 id="auth-title">欢迎回到文序</h2>
            <p>登录，继续你的文档与科研工作。</p>
          </div>

          <div v-else-if="mode === 'register'" class="form-heading">
            <span class="form-kicker">START WITH WENXU</span>
            <h2 id="auth-title">创建你的文序账号</h2>
            <p>使用邮箱和密码，开始整理文档与呈现研究。</p>
          </div>

          <div v-else-if="mode === 'forgot-password'" class="form-heading">
            <span class="form-kicker">ACCOUNT RECOVERY</span>
            <h2 id="auth-title">找回密码</h2>
            <p>我们会向你的注册邮箱发送一次性验证码。</p>
          </div>

          <div v-else class="form-heading">
            <span class="form-kicker">NEW PASSWORD</span>
            <h2 id="auth-title">设置新密码</h2>
            <p>验证邮箱后设置新密码，旧会话将全部失效。</p>
          </div>

          <div v-if="message" class="auth-notice" :class="messageType" role="status">
            <el-icon :size="18" aria-hidden="true"><CircleCheckFilled v-if="messageType === 'success'" /><Warning /></el-icon>
            <span>{{ message }}</span>
          </div>
          <div v-if="errorMessage" class="auth-error" role="alert">
            <el-icon :size="18" aria-hidden="true"><Warning /></el-icon>
            <span>{{ errorMessage }}</span>
          </div>

          <div v-if="(mode === 'forgot-password' || mode === 'reset-password') && mailConfigured === false" class="auth-notice error" role="alert">
            <el-icon :size="18" aria-hidden="true"><Warning /></el-icon>
            <span>邮件服务未配置或当前不可用，暂无法自助找回密码。请联系管理员配置 SMTP；注册和登录不受影响。</span>
          </div>

          <form v-if="mode === 'login'" class="auth-form" @submit.prevent="submitLogin">
            <label class="field">
              <span class="field-label">邮箱</span>
              <el-input v-model="form.email" type="email" autocomplete="email" placeholder="name@university.edu" size="large" :disabled="busy" required />
            </label>
            <label class="field">
              <span class="field-label-row"><span class="field-label">密码</span><router-link v-if="mailConfigured" :to="authLink('/forgot-password')">忘记密码？</router-link><span v-else class="recovery-unavailable" :title="mailConfigured === false ? '管理员尚未配置可用邮件服务' : '正在检查找回密码服务'">{{ mailConfigured === false ? "忘记密码？（邮件服务未配置）" : "忘记密码？" }}</span></span>
              <el-input v-model="form.password" :type="showPassword ? 'text' : 'password'" autocomplete="current-password" placeholder="输入密码" size="large" :disabled="busy" required>
                <template #suffix>
                  <button class="password-toggle" type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword">
                    <el-icon aria-hidden="true"><Hide v-if="showPassword" /><View v-else /></el-icon>
                  </button>
                </template>
              </el-input>
            </label>
            <button class="primary-button" type="submit" :disabled="busy"><span v-if="busy" class="button-spinner" aria-hidden="true"></span>{{ busy ? "正在登录" : "登录" }}<el-icon v-if="!busy" aria-hidden="true"><ArrowRight /></el-icon></button>
          </form>

          <form v-else-if="mode === 'register'" class="auth-form" @submit.prevent="submitRegister">
            <label class="field">
              <span class="field-label">邮箱</span>
              <el-input v-model="form.email" type="email" autocomplete="email" placeholder="name@university.edu" size="large" :disabled="busy" required />
            </label>
            <label class="field">
              <span class="field-label-row"><span class="field-label">密码</span><span class="field-help-inline">至少 8 位</span></span>
              <el-input v-model="form.password" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" minlength="8" maxlength="128" placeholder="设置一个安全密码" size="large" :disabled="busy" required>
                <template #suffix>
                  <button class="password-toggle" type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword"><el-icon aria-hidden="true"><Hide v-if="showPassword" /><View v-else /></el-icon></button>
                </template>
              </el-input>
            </label>
            <label class="field">
              <span class="field-label">确认密码</span>
              <el-input v-model="form.confirmPassword" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" minlength="8" maxlength="128" placeholder="再次输入密码" size="large" :disabled="busy" required />
            </label>
            <button class="primary-button" type="submit" :disabled="busy"><span v-if="busy" class="button-spinner" aria-hidden="true"></span>{{ busy ? "正在创建账号" : "注册并开始使用" }}<el-icon v-if="!busy" aria-hidden="true"><ArrowRight /></el-icon></button>
            <p class="form-meta">邮箱用于登录与账号恢复，密码由服务端加密保存。</p>
          </form>

          <form v-else-if="mode === 'forgot-password' && mailConfigured === true && !message" class="auth-form" @submit.prevent="requestResetCode">
            <label class="field">
              <span class="field-label">注册邮箱</span>
              <el-input v-model="form.email" type="email" autocomplete="email" placeholder="name@university.edu" size="large" :disabled="busy" required />
            </label>
            <button class="primary-button" type="submit" :disabled="busy"><span v-if="busy" class="button-spinner" aria-hidden="true"></span>{{ busy ? "正在发送" : "发送重置验证码" }}<el-icon v-if="!busy" aria-hidden="true"><ArrowRight /></el-icon></button>
          </form>

          <div v-else-if="mode === 'forgot-password'" class="success-actions">
            <button class="primary-button" type="button" @click="goToReset">设置新密码<el-icon aria-hidden="true"><ArrowRight /></el-icon></button>
            <button class="text-button" type="button" @click="message = ''">重新发送</button>
          </div>

          <form v-else-if="mode === 'reset-password' && mailConfigured === true && !resetDone" class="auth-form" @submit.prevent="submitReset">
            <label class="field">
              <span class="field-label">注册邮箱</span>
              <el-input v-model="form.email" type="email" autocomplete="email" placeholder="name@university.edu" size="large" :disabled="busy" required />
            </label>
            <label class="field">
              <span class="field-label">邮箱验证码</span>
              <el-input v-model="form.code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" placeholder="输入邮件中的 6 位验证码" size="large" :disabled="busy" required />
            </label>
            <label class="field">
              <span class="field-label">新密码</span>
              <el-input v-model="form.password" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" minlength="8" maxlength="128" placeholder="至少 8 位" size="large" :disabled="busy" required>
                <template #suffix><button class="password-toggle" type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword"><el-icon aria-hidden="true"><Hide v-if="showPassword" /><View v-else /></el-icon></button></template>
              </el-input>
            </label>
            <label class="field">
              <span class="field-label">确认新密码</span>
              <el-input v-model="form.confirmPassword" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" minlength="8" maxlength="128" placeholder="再次输入新密码" size="large" :disabled="busy" required />
            </label>
            <button class="primary-button" type="submit" :disabled="busy"><span v-if="busy" class="button-spinner" aria-hidden="true"></span>{{ busy ? "正在更新密码" : "更新密码" }}<el-icon v-if="!busy" aria-hidden="true"><ArrowRight /></el-icon></button>
            <button class="text-button" type="button" :disabled="busy" @click="requestResetCode"><el-icon aria-hidden="true"><RefreshLeft /></el-icon>重新发送验证码</button>
          </form>

          <div v-else-if="mode === 'reset-password'" class="success-actions">
            <button class="primary-button" type="button" @click="router.push(authLink('/login'))">返回登录<el-icon aria-hidden="true"><ArrowRight /></el-icon></button>
          </div>

          <p v-if="mode === 'login' || mode === 'register'" class="auth-switch">
            {{ mode === "login" ? "还没有账号？" : "已有账号？" }}
            <router-link :to="authLink(mode === 'login' ? '/register' : '/login')">{{ mode === "login" ? "免费注册" : "直接登录" }}</router-link>
          </p>
        </div>
        <footer class="auth-footer"><span>© {{ currentYear }} 文序 Wenxu</span><router-link to="/">产品首页</router-link><span>账号数据由服务端安全保存</span></footer>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import axios from "axios";
import { authApi } from "@/api";
import { safeRedirect } from "@/router";
import { useAuthStore } from "@/stores/auth";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const mode = computed(() => String(route.name || "login"));
const form = ref({ email: "", code: "", password: "", confirmPassword: "" });
const busy = ref(false);
const errorMessage = ref("");
const message = ref("");
const messageType = ref<"success" | "error">("success");
const showPassword = ref(false);
const resetDone = ref(false);
const mailConfigured = ref<boolean | null>(null);
const currentYear = new Date().getFullYear();

const displayEmail = computed(() => form.value.email.trim().toLowerCase());

function authLink(path: string) {
  const redirect = safeRedirect(route.query.redirect, "");
  return { path, query: redirect ? { redirect } : {} };
}

function errorText(error: unknown) {
  const apiError = error as { response?: { data?: { message?: string } }; message?: string };
  return apiError.response?.data?.message || apiError.message || "操作失败，请稍后重试";
}

function clearFeedback() {
  errorMessage.value = "";
}

async function sendCode() {
  busy.value = true;
  clearFeedback();
  try {
    await authApi.sendCode(displayEmail.value);
    message.value = "验证码已发送，请查收邮箱。验证码 10 分钟内有效。";
    messageType.value = "success";
    return true;
  } catch (error) {
    errorMessage.value = errorText(error);
    if (errorMessage.value.includes("邮件服务未配置")) {
      errorMessage.value += " 管理员需在服务端配置 SMTP_HOST、SMTP_PORT、SMTP_FROM_EMAIL，并按需配置 SMTP_USERNAME、SMTP_PASSWORD 与 SMTP_USE_TLS。";
    }
    return false;
  } finally {
    busy.value = false;
  }
}

async function requestResetCode() {
  await sendCode();
}

async function submitLogin() {
  busy.value = true;
  clearFeedback();
  try {
    await auth.login(displayEmail.value, form.value.password);
    await router.replace(safeRedirect(route.query.redirect));
  } catch (error) {
    errorMessage.value = errorText(error);
  } finally {
    busy.value = false;
  }
}

async function submitRegister() {
  busy.value = true;
  clearFeedback();
  if (form.value.password !== form.value.confirmPassword) {
    errorMessage.value = "两次输入的密码不一致";
    busy.value = false;
    return;
  }
  try {
    await auth.register(displayEmail.value, form.value.password);
    await router.replace(safeRedirect(route.query.redirect));
  } catch (error) {
    errorMessage.value = errorText(error);
  } finally {
    busy.value = false;
  }
}

async function submitReset() {
  errorMessage.value = "";
  if (form.value.password !== form.value.confirmPassword) {
    errorMessage.value = "两次输入的密码不一致";
    return;
  }
  busy.value = true;
  try {
    await authApi.resetPassword(displayEmail.value, form.value.code, form.value.password);
    resetDone.value = true;
    message.value = "密码已更新。所有旧会话已退出，请使用新密码登录。";
    messageType.value = "success";
    form.value.password = "";
    form.value.confirmPassword = "";
    form.value.code = "";
  } catch (error) {
    errorMessage.value = errorText(error);
  } finally {
    busy.value = false;
  }
}

function goToReset() {
  void router.push({ name: "reset-password", query: { email: displayEmail.value } });
}

watch(
  () => route.name,
  (name) => {
    resetDone.value = false;
    message.value = "";
    errorMessage.value = "";
    showPassword.value = false;
    form.value = { email: String(route.query.email || ""), code: "", password: "", confirmPassword: "" };
    if (name === "login" && route.query.reset === "1") {
      message.value = "密码已重置，请使用新密码登录。";
      messageType.value = "success";
    }
  },
  { immediate: true },
);

onMounted(async () => {
  try {
    const response = await axios.get("/health");
    mailConfigured.value = Boolean(response.data?.mail_configured);
  } catch {
    mailConfigured.value = false;
  }
});

onBeforeUnmount(() => {
  form.value.password = "";
  form.value.confirmPassword = "";
});
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  min-height: 100dvh;
  background: #fff;
  color: var(--dl-text);
}

.auth-header {
  position: absolute;
  inset: 0 0 auto;
  z-index: 2;
  height: 80px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 40px;
}

.auth-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--dl-text);
  text-decoration: none;
  font-size: 19px;
  font-weight: 650;
  letter-spacing: -0.03em;
}

.auth-brand img {
  display: block;
  width: auto;
  height: 36px;
}

.recovery-unavailable {
  color: var(--dl-text-tertiary);
  font-size: 12px;
  cursor: default;
}

.header-link {
  min-height: 40px;
  display: inline-flex;
  align-items: center;
  color: var(--dl-primary);
  font-size: 14px;
  font-weight: 550;
  text-decoration: none;
}

.auth-main {
  min-height: 100vh;
  min-height: 100dvh;
  display: grid;
  grid-template-columns: minmax(460px, 1.08fr) minmax(480px, 0.92fr);
}

.auth-story {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  padding: 120px clamp(40px, 6vw, 96px) 64px;
  background: radial-gradient(circle at 20% 15%, rgba(109, 184, 232, 0.24), transparent 42%), radial-gradient(circle at 85% 90%, rgba(61, 137, 133, 0.15), transparent 40%), #f3f6f8;
  border-right: 1px solid rgba(29, 29, 31, 0.06);
}

.story-orbit {
  position: absolute;
  border: 1px solid rgba(0, 102, 204, 0.1);
  border-radius: 50%;
  pointer-events: none;
}

.orbit-one { width: 560px; height: 560px; top: -270px; right: -190px; }
.orbit-two { width: 420px; height: 420px; bottom: -300px; left: -180px; }

.story-content { position: relative; width: min(100%, 620px); }
.story-kicker, .form-kicker {
  color: var(--dl-primary);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.story-content h1 {
  margin: 20px 0;
  font-size: clamp(40px, 4.2vw, 64px);
  line-height: 1.12;
  letter-spacing: -0.055em;
  font-weight: 650;
}

.story-content > p {
  max-width: 500px;
  margin: 0;
  color: var(--dl-text-secondary);
  font-size: 17px;
  line-height: 1.8;
}

.story-preview {
  margin-top: 48px;
  border: 1px solid rgba(29, 29, 31, 0.1);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 28px 60px rgba(29, 29, 31, 0.12);
  overflow: hidden;
  transform: perspective(1100px) rotateY(-4deg) rotateX(2deg);
}

.preview-top {
  height: 42px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 16px;
  border-bottom: 1px solid var(--dl-border-subtle);
  color: var(--dl-text-secondary);
  font-size: 11px;
}

.preview-top span:last-child { margin-left: auto; color: var(--dl-text-tertiary); }
.preview-dot { width: 7px; height: 7px; border-radius: 50%; background: #35a16a; }
.preview-body { display: grid; grid-template-columns: 1fr 1.05fr; min-height: 230px; }
.preview-copy { padding: 28px 20px; border-right: 1px solid var(--dl-border-subtle); }
.copy-line { display: block; width: 70%; height: 6px; margin-bottom: 10px; border-radius: 4px; background: #e7e9ed; }
.copy-line.long { width: 90%; height: 9px; margin-bottom: 16px; background: #cfd5dc; }
.copy-line.short { width: 48%; }
.preview-rule { display: grid; grid-template-columns: 32px 1fr auto; gap: 6px; align-items: center; margin-top: 17px; font-size: 10px; color: var(--dl-text-secondary); }
.preview-rule strong { color: var(--dl-text); font-weight: 500; }
.preview-rule i { color: var(--dl-success); font-style: normal; }
.preview-chart { display: flex; flex-direction: column; justify-content: center; padding: 20px; }
.preview-chart svg { width: 100%; overflow: visible; }
.preview-chart .grid-line { fill: none; stroke: #e6e9ed; stroke-width: 1; }
.preview-chart .area { fill: rgba(0, 102, 204, 0.09); }
.preview-chart .line { fill: none; stroke: var(--dl-primary); stroke-width: 3; stroke-linecap: round; }
.preview-chart circle { fill: #fff; stroke: var(--dl-primary); stroke-width: 2; }
.preview-chart > span { margin-top: 12px; color: var(--dl-text-secondary); font-size: 10px; text-align: center; }
.story-points { display: flex; flex-wrap: wrap; gap: 20px; margin-top: 28px; color: var(--dl-text-secondary); font-size: 12px; }
.story-points span::before { content: ""; display: inline-block; width: 5px; height: 5px; margin-right: 8px; border-radius: 50%; background: var(--dl-primary); vertical-align: 2px; }

.auth-panel {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 120px clamp(32px, 6vw, 88px) 28px;
  background: #fff;
}

.auth-form-wrap { width: min(100%, 400px); margin: auto; padding: 24px 0 48px; }
.form-heading { margin-bottom: 30px; }
.form-heading h2 { margin: 12px 0 10px; color: var(--dl-text); font-size: 32px; line-height: 1.2; letter-spacing: -0.04em; font-weight: 650; }
.form-heading p { margin: 0; color: var(--dl-text-secondary); font-size: 14px; line-height: 1.7; overflow-wrap: anywhere; }
.auth-form { display: flex; flex-direction: column; gap: 20px; }
.field { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.field-label, .field-label-row { color: #3f3f46; font-size: 13px; font-weight: 550; }
.field-label-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.field-label-row a { color: var(--dl-primary); font-size: 12px; font-weight: 500; text-decoration: none; }
.field-help, .field-help-inline { color: var(--dl-text-secondary); font-size: 12px; line-height: 1.6; }
.field :deep(.el-input__wrapper) { min-height: 46px; border-radius: 10px; background: #fff; }
.field :deep(.el-input__inner) { font-size: 14px; }
.password-toggle { width: 32px; height: 36px; display: grid; place-items: center; padding: 0; border: 0; background: transparent; color: var(--dl-text-secondary); cursor: pointer; border-radius: 6px; }
.password-toggle:hover { background: var(--dl-bg); color: var(--dl-text); }
.primary-button, .secondary-button {
  min-height: 46px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 0 18px;
  border-radius: 10px;
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: transform 160ms, background-color 160ms, box-shadow 160ms, border-color 160ms;
}
.primary-button { border: 1px solid var(--dl-primary); background: var(--dl-primary); color: #fff; box-shadow: 0 5px 14px rgba(0, 102, 204, 0.16); }
.primary-button:hover:not(:disabled) { background: #0071e0; border-color: #0071e0; box-shadow: 0 7px 18px rgba(0, 102, 204, 0.22); transform: translateY(-1px); }
.primary-button:active:not(:disabled), .secondary-button:active:not(:disabled) { transform: scale(0.98); }
.primary-button:disabled, .secondary-button:disabled { opacity: 0.55; cursor: not-allowed; }
.secondary-button { border: 1px solid var(--dl-border); background: #fff; color: var(--dl-text); }
.secondary-button:hover:not(:disabled) { border-color: #b9b9c1; background: var(--dl-bg); }
.button-spinner { width: 16px; height: 16px; border: 2px solid rgba(255,255,255,.4); border-top-color: #fff; border-radius: 50%; animation: spin .7s linear infinite; }
.text-button { min-height: 40px; align-self: center; display: inline-flex; align-items: center; justify-content: center; gap: 6px; border: 0; background: transparent; color: var(--dl-text-secondary); font: inherit; font-size: 13px; cursor: pointer; border-radius: 8px; }
.text-button:hover { color: var(--dl-primary); background: var(--dl-bg); }
.form-meta { margin: -4px 0 0; color: var(--dl-text-tertiary); font-size: 11px; line-height: 1.7; text-align: center; }
.auth-switch { margin: 28px 0 0; color: var(--dl-text-secondary); font-size: 13px; text-align: center; }
.auth-switch a { margin-left: 4px; color: var(--dl-primary); font-weight: 600; text-decoration: none; }
.auth-notice, .auth-error { display: flex; align-items: flex-start; gap: 10px; margin: -8px 0 22px; padding: 12px 14px; border-radius: 10px; font-size: 13px; line-height: 1.6; }
.auth-notice { color: #126a40; background: #eef8f2; border: 1px solid #d5ecdf; }
.auth-notice.error { color: #a52a2a; background: #fff2f2; border-color: #f3d4d4; }
.auth-error { color: #a52a2a; background: #fff2f2; border: 1px solid #f3d4d4; }
.auth-notice .el-icon, .auth-error .el-icon { flex: none; margin-top: 1px; }
.success-actions { display: flex; flex-direction: column; gap: 8px; }
.auth-footer { display: flex; flex-wrap: wrap; align-items: center; gap: 16px; color: var(--dl-text-tertiary); font-size: 11px; }
.auth-footer a { margin-left: auto; color: var(--dl-text-secondary); text-decoration: none; }
.auth-footer span:last-child { width: 100%; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 1024px) {
  .auth-main { grid-template-columns: minmax(360px, .9fr) minmax(420px, 1.1fr); }
  .auth-story { padding-inline: 40px; }
  .story-preview { transform: none; }
  .preview-body { grid-template-columns: 1fr; }
  .preview-copy { display: none; }
  .story-content h1 { font-size: 44px; }
}

@media (max-width: 768px) {
  .auth-header { position: relative; height: 68px; padding: 0 20px; border-bottom: 1px solid var(--dl-border-subtle); background: #fff; }
  .auth-main { display: block; min-height: calc(100dvh - 68px); }
  .auth-story { display: none; }
  .auth-panel { min-height: calc(100dvh - 68px); padding: 36px 24px 24px; }
  .auth-form-wrap { padding: 12px 0 40px; }
  .form-heading h2 { font-size: 29px; }
  .primary-button, .secondary-button { min-height: 46px; }
  .header-link { min-width: 44px; min-height: 44px; justify-content: flex-end; }
  .password-toggle { width: 44px; height: 42px; }
  .text-button { min-height: 44px; }
}

@media (max-width: 390px) {
  .auth-panel { padding-inline: 20px; }
  .auth-footer { gap: 10px; }
}
</style>