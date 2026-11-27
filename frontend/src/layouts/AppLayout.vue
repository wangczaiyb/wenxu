<template>
  <div class="layout">
    <aside class="sidebar" aria-label="主导航">
      <router-link to="/dashboard" class="brand" aria-label="文序 Wenxu 工作台">
        <BrandMark />
        <span class="brand-copy"><strong>文序</strong><small>Wenxu · 文档与科研视觉</small></span>
      </router-link>
      <nav class="nav">
        <span class="nav-label">工作空间</span>
        <router-link v-for="item in primaryNav" :key="item.path" :to="item.path" class="nav-item" :aria-current="route.path === item.path ? 'page' : undefined">
          <el-icon :size="18" aria-hidden="true"><component :is="item.icon" /></el-icon><span>{{ item.label }}</span>
        </router-link>
        <span class="nav-label tools-label">研究工具</span>
        <router-link v-for="item in toolNav" :key="item.path" :to="item.path" class="nav-item" :aria-current="route.path === item.path ? 'page' : undefined">
          <el-icon :size="18" aria-hidden="true"><component :is="item.icon" /></el-icon><span>{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="sidebar-foot">
        <router-link v-if="BROWSER_RUNTIME" to="/settings" class="llm-status on">
          <span class="status-dot" aria-hidden="true"></span><span>浏览器本地处理</span><el-icon :size="14" aria-hidden="true"><ArrowRight /></el-icon>
        </router-link>
        <router-link v-else to="/settings" class="llm-status" :class="{ on: llmConfigured }">
          <span class="status-dot" aria-hidden="true"></span><span>{{ llmConfigured ? "AI 模型已配置" : "AI 模型未配置" }}</span><el-icon :size="14" aria-hidden="true"><ArrowRight /></el-icon>
        </router-link>
        <p>{{ BROWSER_RUNTIME ? "文件不上传，刷新后清空" : "确定性文档与图表引擎始终可用" }}</p>
      </div>
    </aside>

    <el-drawer v-model="mobileNavOpen" direction="ltr" size="272px" :with-header="false" class="mobile-nav-drawer" aria-label="移动端主导航">
      <div class="mobile-nav">
        <router-link to="/dashboard" class="brand" @click="mobileNavOpen = false">
          <BrandMark />
          <span class="brand-copy"><strong>文序</strong><small>Wenxu · 文档与科研视觉</small></span>
        </router-link>
        <nav class="nav" aria-label="移动端导航">
          <router-link v-for="item in allNav" :key="item.path" :to="item.path" class="nav-item" @click="mobileNavOpen = false">
            <el-icon :size="18" aria-hidden="true"><component :is="item.icon" /></el-icon><span>{{ item.label }}</span>
          </router-link>
        </nav>
      </div>
    </el-drawer>

    <div class="main">
      <header class="topbar">
        <div class="topbar-left">
          <el-button class="mobile-menu" text :aria-label="mobileNavOpen ? '关闭导航' : '打开导航'" :aria-expanded="mobileNavOpen" @click="mobileNavOpen = true"><el-icon :size="20"><Menu /></el-icon></el-button>
          <div class="crumb"><span class="crumb-dim">文序</span><span class="crumb-sep" aria-hidden="true">/</span><span>{{ currentTitle }}</span></div>
        </div>
        <div v-if="BROWSER_RUNTIME" class="top-actions">
          <el-tag type="success" effect="plain">本地模式 · 无需登录</el-tag>
          <el-button text @click="router.push('/settings')"><el-icon style="margin-right:4px"><Setting /></el-icon>设置</el-button>
        </div>
        <div v-else class="top-actions">
          <el-tooltip content="检查服务状态" placement="bottom">
            <el-button class="icon-button" text circle :aria-label="healthLoading ? '正在检查服务状态' : '检查服务状态'" :loading="healthLoading" @click="checkHealth"><el-icon><Connection /></el-icon></el-button>
          </el-tooltip>
          <span class="topbar-divider" aria-hidden="true"></span>
          <el-dropdown trigger="click" @command="onCommand">
            <button class="user-chip" type="button" aria-label="打开账号菜单">
              <el-avatar :size="30" class="avatar">{{ initials }}</el-avatar>
              <span class="user-copy"><strong>{{ auth.user?.username || "用户" }}</strong><small>{{ auth.user?.email }}</small></span>
              <el-icon :size="14" aria-hidden="true"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="settings"><el-icon><Setting /></el-icon>账号与设置</el-dropdown-item>
                <el-dropdown-item command="home"><el-icon><HomeFilled /></el-icon>产品首页</el-dropdown-item>
                <li class="menu-divider" role="separator"></li>
                <el-dropdown-item command="logout"><el-icon><SwitchButton /></el-icon>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>
      <main class="content"><router-view /></main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import axios from "axios";
import { useAuthStore } from "@/stores/auth";
import BrandMark from "@/components/home/BrandMark.vue";
import { BROWSER_RUNTIME } from "@/config/runtime";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const llmConfigured = ref(false);
const healthLoading = ref(false);
const mobileNavOpen = ref(false);

const primaryNav = [
  { path: "/dashboard", label: "工作台", icon: "Odometer" },
  { path: "/projects", label: "项目管理", icon: "Folder" },
  { path: "/documents", label: "文档工作台", icon: "Document" },
  { path: "/templates", label: "模板中心", icon: "Files" },
];
const toolNav = [
  { path: "/charts", label: "科研绘图", icon: "TrendCharts" },
  { path: "/figures", label: "论文配图", icon: "Picture" },
  { path: "/tables", label: "三线表", icon: "Grid" },
  { path: "/data-analysis", label: "数据分析", icon: "DataAnalysis" },
  { path: "/diagrams", label: "流程图", icon: "Share" },
  { path: "/assistant", label: "AI 助手", icon: "MagicStick" },
  { path: "/settings", label: "设置", icon: "Setting" },
];
const allNav = [...primaryNav, ...toolNav];

const titleMap: Record<string, string> = Object.fromEntries(allNav.map((item) => [item.path, item.label]));
const currentTitle = computed(() => titleMap[route.path] || "文序");
const initials = computed(() => (auth.user?.username || "U").slice(0, 1).toUpperCase());

async function checkHealth() {
  if (BROWSER_RUNTIME) {
    ElMessage.success("浏览器本地处理正常；文件不上传，刷新后清空");
    return;
  }
  healthLoading.value = true;
  try {
    const resp = await axios.get("/health");
    const data = resp.data;
    ElMessage({
      type: data.status === "ok" ? "success" : "warning",
      message: `服务 ${data.status} · 数据库 ${data.database} · 存储 ${data.storage}`,
    });
  } catch {
    ElMessage.error("健康检查失败：后端服务不可达");
  } finally {
    healthLoading.value = false;
  }
}

async function onCommand(command: string) {
  if (command === "settings") await router.push("/settings");
  if (command === "home") await router.push("/");
  if (command === "logout") {
    try {
      await ElMessageBox.confirm("退出后将需要重新登录，未保存的页面内容请先保存。", "退出文序？", {
        confirmButtonText: "退出登录",
        cancelButtonText: "继续使用",
        type: "warning",
        confirmButtonClass: "el-button--danger",
      });
    } catch {
      return;
    }
    try {
      await auth.logout();
    } catch {
      // The local session is cleared even when the server is unreachable.
    } finally {
      await router.replace({ name: "login" });
    }
  }
}

async function loadLlmStatus() {
  if (BROWSER_RUNTIME) return;
  try {
    const resp = await axios.get("/api/v1/agents/status");
    llmConfigured.value = Boolean(resp.data?.data?.configured);
  } catch {
    llmConfigured.value = false;
  }
}

onMounted(() => {
  void loadLlmStatus();
  window.addEventListener("doculab:llm-changed", loadLlmStatus);
});
onBeforeUnmount(() => window.removeEventListener("doculab:llm-changed", loadLlmStatus));
</script>

<style scoped>
.layout { display: flex; height: 100vh; height: 100dvh; overflow: hidden; background: var(--dl-bg); }
.sidebar { width: 232px; flex: none; display: flex; flex-direction: column; padding: 20px 12px 16px; background: rgba(250, 250, 252, 0.96); border-right: 1px solid var(--dl-border); }
.brand { display: flex; align-items: center; gap: 11px; min-height: 44px; padding: 0 10px; color: var(--dl-text); text-decoration: none; }
.brand-copy { display: flex; flex-direction: column; min-width: 0; }
.brand-copy strong { font-size: 17px; font-weight: 650; letter-spacing: -0.03em; }
.brand-copy small { margin-top: 1px; color: var(--dl-text-secondary); font-size: 10px; white-space: nowrap; }
.nav { display: flex; flex: 1; flex-direction: column; gap: 3px; margin-top: 24px; overflow: auto; scrollbar-width: thin; }
.nav-label { padding: 0 12px 7px; color: var(--dl-text-tertiary); font-size: 10px; font-weight: 600; letter-spacing: 0.08em; }
.tools-label { margin-top: 18px; }
.nav-item { position: relative; display: flex; align-items: center; gap: 11px; min-height: 40px; padding: 0 12px; border-radius: 9px; color: #55555e; font-size: 13px; font-weight: 450; text-decoration: none; transition: background-color 160ms, color 160ms; }
.nav-item .el-icon { flex: none; color: #6f6f79; }
.nav-item:hover { background: #eeeef2; color: var(--dl-text); }
.nav-item.router-link-active { background: #e7f1fb; color: #005bbf; font-weight: 600; }
.nav-item.router-link-active .el-icon { color: #005bbf; }
.nav-item.router-link-active::before { content: ""; position: absolute; left: 0; width: 3px; height: 18px; border-radius: 0 3px 3px 0; background: var(--dl-primary); }
.sidebar-foot { margin-top: 16px; padding: 14px 10px 2px; border-top: 1px solid var(--dl-border); }
.llm-status { display: flex; align-items: center; gap: 8px; min-height: 32px; color: var(--dl-warning); font-size: 11px; text-decoration: none; }
.llm-status .el-icon { margin-left: auto; }
.llm-status.on { color: var(--dl-success); }
.status-dot { width: 7px; height: 7px; flex: none; border-radius: 50%; background: currentColor; box-shadow: 0 0 0 3px rgba(167, 101, 8, 0.09); }
.llm-status.on .status-dot { box-shadow: 0 0 0 3px rgba(23, 131, 79, 0.1); }
.sidebar-foot p { margin: 5px 0 0 15px; color: var(--dl-text-tertiary); font-size: 10px; line-height: 1.5; }
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; overflow: hidden; }
.topbar { height: 64px; flex: none; display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 0 24px; background: rgba(255,255,255,.88); border-bottom: 1px solid var(--dl-border); backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); }
.topbar-left, .top-actions { display: flex; align-items: center; }
.topbar-left { min-width: 0; gap: 8px; }
.top-actions { gap: 10px; flex: none; }
.crumb { min-width: 0; overflow: hidden; color: var(--dl-text); font-size: 13px; font-weight: 600; white-space: nowrap; text-overflow: ellipsis; }
.crumb-dim { color: var(--dl-text-secondary); font-weight: 450; }
.crumb-sep { margin: 0 9px; color: #b0b0b8; font-weight: 400; }
.topbar-divider { width: 1px; height: 24px; background: var(--dl-border); }
.icon-button { color: var(--dl-text-secondary); }
.user-chip { display: flex; align-items: center; gap: 9px; min-height: 44px; max-width: 260px; padding: 4px 6px 4px 8px; border: 0; border-radius: 10px; background: transparent; color: var(--dl-text); font: inherit; cursor: pointer; }
.user-chip:hover, .user-chip:focus-visible { background: var(--dl-bg); }
.avatar { flex: none; background: #e7f1fb; color: #005bbf; font-weight: 650; }
.user-copy { display: flex; flex-direction: column; min-width: 0; text-align: left; }
.user-copy strong { overflow: hidden; font-size: 12px; font-weight: 600; text-overflow: ellipsis; white-space: nowrap; }
.user-copy small { max-width: 170px; overflow: hidden; margin-top: 1px; color: var(--dl-text-secondary); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.mobile-menu { display: none; }
.menu-divider { height: 1px; margin: 5px 0; background: var(--dl-border-subtle); }
.content { flex: 1; min-height: 0; overflow: auto; padding: 24px; }
.mobile-nav-drawer :deep(.el-drawer__body) { padding: 0; }
.mobile-nav { display: flex; flex-direction: column; height: 100%; padding: 20px 12px; background: #fafafc; }
.mobile-nav .nav { margin-top: 20px; }

@media (min-width: 1920px) {
  .content { max-width: 1760px; width: 100%; margin: 0 auto; padding: 32px; }
}

@media (max-width: 1024px) {
  .sidebar { width: 208px; }
  .brand-copy small { display: none; }
  .content { padding: 20px; }
  .user-copy small { max-width: 130px; }
}

@media (max-width: 768px) {
  .sidebar { display: none; }
  .mobile-menu { display: inline-flex; }
  .topbar { height: 58px; padding: 0 12px; gap: 8px; }
  .crumb-dim, .crumb-sep { display: none; }
  .user-copy { display: none; }
  .user-chip { max-width: none; gap: 5px; padding-inline: 4px; }
  .topbar-divider { display: none; }
  .top-actions { gap: 2px; }
  .content { padding: 16px; }
}
</style>