import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { SHOWCASE_ONLY } from "@/config/site";
import { BROWSER_RUNTIME } from "@/config/runtime";
import { resolveInternalRedirect } from "./redirect";

const authRoutes = SHOWCASE_ONLY || BROWSER_RUNTIME ? [] : [
  { path: "/login", name: "login", component: () => import("@/views/auth/AuthView.vue"), meta: { guestOnly: true } },
  { path: "/register", name: "register", component: () => import("@/views/auth/AuthView.vue"), meta: { guestOnly: true } },
  { path: "/forgot-password", name: "forgot-password", component: () => import("@/views/auth/AuthView.vue"), meta: { guestOnly: true } },
  { path: "/reset-password", name: "reset-password", component: () => import("@/views/auth/AuthView.vue"), meta: { guestOnly: true } },
];

const showcaseRoutes = BROWSER_RUNTIME ? [] : [
  {
    path: "/showcase",
    component: () => import("@/components/showcase/ShowcaseLayout.vue"),
    meta: { public: true },
    children: [
      { path: "", name: "showcase", component: () => import("@/views/showcase/ShowcaseHomeView.vue"), meta: { public: true } },
      { path: "figures", name: "showcase-figures", component: () => import("@/views/showcase/ShowcaseFiguresView.vue"), meta: { public: true } },
      { path: "diagrams", name: "showcase-diagrams", component: () => import("@/views/showcase/ShowcaseDiagramsView.vue"), meta: { public: true } },
      { path: "charts", name: "showcase-charts", component: () => import("@/views/showcase/ShowcaseChartsView.vue"), meta: { public: true } },
      { path: "documents", name: "showcase-documents", component: () => import("@/views/showcase/ShowcaseDocumentsView.vue"), meta: { public: true } },
    ],
  },
];

const workspaceRoutes = SHOWCASE_ONLY ? [] : [
  {
    path: "/",
    component: () => import("@/layouts/AppLayout.vue"),
    children: [
      { path: "dashboard", name: "dashboard", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserDashboardView.vue") : () => import("@/views/dashboard/DashboardView.vue"), meta: { requiresAuth: true } },
      { path: "projects", name: "projects", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserProjectsView.vue") : () => import("@/views/projects/ProjectsView.vue"), meta: { requiresAuth: true } },
      { path: "documents", name: "documents", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserDocumentWorkbenchView.vue") : () => import("@/views/document/DocumentWorkbenchView.vue"), meta: { requiresAuth: true } },
      { path: "templates", name: "templates", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserTemplatesView.vue") : () => import("@/views/templates/TemplatesView.vue"), meta: { requiresAuth: true } },
      { path: "charts", name: "charts", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserChartWorkbenchView.vue") : () => import("@/views/chart/ChartWorkbenchView.vue"), meta: { requiresAuth: true } },
      { path: "figures", name: "figures", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserFigureStudioView.vue") : () => import("@/views/figure/FigureStudioView.vue"), meta: { requiresAuth: true } },
      { path: "tables", name: "tables", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserTablesView.vue") : () => import("@/views/table/TablesView.vue"), meta: { requiresAuth: true } },
      { path: "data-analysis", name: "data-analysis", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserDataAnalysisView.vue") : () => import("@/views/data-analysis/DataAnalysisView.vue"), meta: { requiresAuth: true } },
      { path: "diagrams", name: "diagrams", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserDiagramsView.vue") : () => import("@/views/diagrams/DiagramsView.vue"), meta: { requiresAuth: true } },
      { path: "assistant", name: "assistant", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserAssistantView.vue") : () => import("@/views/agent/AssistantView.vue"), meta: { requiresAuth: true } },
      { path: "settings", name: "settings", component: BROWSER_RUNTIME ? () => import("@/views/browser/BrowserSettingsView.vue") : () => import("@/views/settings/SettingsView.vue"), meta: { requiresAuth: true } },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: () => import("@/views/home/HomeView.vue"), meta: { public: true } },
    ...showcaseRoutes,
    ...authRoutes,
    ...workspaceRoutes,
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});

export function safeRedirect(value: unknown, fallback = "/dashboard") {
  return resolveInternalRedirect(value, fallback, window.location.origin);
}

router.beforeEach(async (to) => {
  if (to.meta.public) return true;
  if (SHOWCASE_ONLY) return { name: "showcase" };
  if (BROWSER_RUNTIME) return true;
  const auth = useAuthStore();
  if (!auth.loaded) await auth.fetchMe();
  if (to.meta.requiresAuth && !auth.isLoggedIn) return { name: "login", query: { redirect: to.fullPath } };
  if (to.meta.guestOnly && auth.isLoggedIn) return safeRedirect(to.query.redirect);
  return true;
});

window.addEventListener("doculab:unauthorized", () => {
  if (BROWSER_RUNTIME) return;
  const auth = useAuthStore();
  if (!auth.isLoggedIn) return;
  auth.clear();
  const current = router.currentRoute.value;
  if (current.meta.requiresAuth) void router.replace({ name: "login", query: { redirect: current.fullPath } });
});

const pageTitles: Record<string, string> = {
  home: "文序｜文档与科研视觉工作台", showcase: "公开演示中心 · 文序",
  "showcase-figures": "论文配图演示 · 文序", "showcase-diagrams": "流程图演示 · 文序",
  "showcase-charts": "科研绘图演示 · 文序", "showcase-documents": "文档规范化案例 · 文序",
  login: "登录 · 文序", register: "注册 · 文序", "forgot-password": "找回密码 · 文序", "reset-password": "重置密码 · 文序",
  dashboard: "工作台 · 文序", projects: "项目管理 · 文序", documents: "文档工作台 · 文序", templates: "模板中心 · 文序",
  charts: "科研绘图 · 文序", figures: "论文配图 · 文序", tables: "三线表 · 文序", "data-analysis": "数据分析 · 文序",
  diagrams: "流程图 · 文序", assistant: "AI 助手 · 文序", settings: "设置 · 文序",
};

router.afterEach((to) => { document.title = pageTitles[String(to.name)] || "工作台 · 文序"; });
export default router;
