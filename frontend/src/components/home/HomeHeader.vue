<template>
  <header class="site-header" :class="{ 'is-compact': isScrolled }">
    <div class="nav-shell">
      <a class="brand" href="#top" aria-label="文序 Wenxu 首页" @click="closeMenu">
        <BrandMark />
        <span class="brand-name">文序</span>
      </a>

      <nav class="desktop-nav" aria-label="主导航">
        <a href="#capabilities">产品能力</a>
        <a href="#workflow">工作流程</a>
        <a href="#preview">产品预览</a>
        <a v-if="SHOWCASE_ONLY" href="/showcase">公开演示</a>
      </nav>

      <div class="desktop-actions">
        <a v-if="!SHOWCASE_ONLY && !BROWSER_RUNTIME" class="login-link" href="/login">登录</a>
        <a class="nav-primary" :href="SHOWCASE_ONLY ? '/showcase' : primaryHref">
          {{ SHOWCASE_ONLY ? "立即体验演示" : BROWSER_RUNTIME ? "进入工作台" : auth.isLoggedIn ? "进入工作台" : "开始使用" }}
          <svg viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path d="M3.5 8h9m-3.5-3.5L12 8l-3 3.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </a>
      </div>

      <button
        ref="menuButtonRef"
        class="menu-toggle"
        type="button"
        :aria-label="mobileOpen ? '关闭导航菜单' : '打开导航菜单'"
        :aria-expanded="mobileOpen"
        aria-controls="home-mobile-nav"
        @click="mobileOpen = !mobileOpen"
      >
        <span></span>
        <span></span>
      </button>
    </div>

    <nav v-if="mobileOpen" id="home-mobile-nav" class="mobile-nav" aria-label="移动端导航" @click="closeMenu">
      <a href="#capabilities">产品能力</a>
      <a href="#workflow">工作流程</a>
      <a href="#preview">产品预览</a>
      <a v-if="SHOWCASE_ONLY" href="/showcase">公开演示</a>
      <div class="mobile-actions">
        <a v-if="!SHOWCASE_ONLY && !BROWSER_RUNTIME" class="mobile-login" href="/login">登录</a>
        <a class="nav-primary" :href="SHOWCASE_ONLY ? '/showcase' : primaryHref">{{ SHOWCASE_ONLY ? "立即体验演示" : BROWSER_RUNTIME ? "进入工作台" : auth.isLoggedIn ? "进入工作台" : "注册 / 开始使用" }}</a>
      </div>
    </nav>
  </header>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useAuthStore } from "@/stores/auth";
import BrandMark from "./BrandMark.vue";
import { SHOWCASE_ONLY } from "@/config/site";
import { BROWSER_RUNTIME } from "@/config/runtime";

const auth = useAuthStore();
const isScrolled = ref(false);
const mobileOpen = ref(false);
const menuButtonRef = ref<HTMLButtonElement | null>(null);
const primaryHref = computed(() => (BROWSER_RUNTIME ? "/dashboard" : auth.isLoggedIn ? "/dashboard" : "/register"));

function updateScrollState() {
  isScrolled.value = window.scrollY > 16;
}

function closeMenu() {
  mobileOpen.value = false;
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === "Escape" && mobileOpen.value) {
    closeMenu();
    void nextTick(() => menuButtonRef.value?.focus());
  }
}

function handleResize() {
  if (window.innerWidth > 860) closeMenu();
}

onMounted(() => {
  updateScrollState();
  window.addEventListener("scroll", updateScrollState, { passive: true });
  window.addEventListener("resize", handleResize, { passive: true });
  window.addEventListener("keydown", handleKeydown);
});

onBeforeUnmount(() => {
  window.removeEventListener("scroll", updateScrollState);
  window.removeEventListener("resize", handleResize);
  window.removeEventListener("keydown", handleKeydown);
});
</script>

<style scoped>
.site-header {
  position: fixed;
  z-index: var(--dl-z-sticky);
  inset: 0 0 auto;
  height: 76px;
  border-bottom: 1px solid transparent;
  background: color-mix(in srgb, var(--dl-bg) 78%, transparent);
  -webkit-backdrop-filter: blur(18px) saturate(150%);
  backdrop-filter: blur(18px) saturate(150%);
  transition: height var(--dl-motion-normal) var(--dl-ease), background var(--dl-motion-normal), border-color var(--dl-motion-normal), box-shadow var(--dl-motion-normal);
}

.site-header.is-compact {
  height: 64px;
  border-bottom-color: color-mix(in srgb, var(--dl-border) 75%, transparent);
  background: color-mix(in srgb, var(--dl-card) 84%, transparent);
  box-shadow: 0 8px 28px color-mix(in srgb, var(--dl-text) 5%, transparent);
}

.nav-shell {
  width: min(100% - 64px, 1280px);
  height: 100%;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--dl-space-8);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  color: var(--dl-text);
  text-decoration: none;
}

.brand-name {
  font-size: 19px;
  line-height: 1;
  font-weight: 680;
  letter-spacing: -0.045em;
}

.desktop-nav {
  display: flex;
  align-items: center;
  gap: 30px;
  margin-left: auto;
  margin-right: 10px;
}

.desktop-nav a,
.login-link {
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  color: var(--dl-text-secondary);
  font-size: var(--dl-text-sm);
  font-weight: 520;
  text-decoration: none;
  transition: color var(--dl-motion-fast);
}

.desktop-nav a:hover,
.login-link:hover {
  color: var(--dl-primary);
}

.desktop-actions {
  display: flex;
  align-items: center;
  gap: 20px;
}

.login-link {
  padding: 0 4px;
}

.nav-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 40px;
  padding: 0 17px;
  border: 1px solid var(--dl-primary);
  border-radius: var(--dl-radius-sm);
  color: var(--dl-card);
  background: var(--dl-primary);
  box-shadow: 0 7px 18px color-mix(in srgb, var(--dl-primary) 16%, transparent);
  font-size: var(--dl-text-sm);
  font-weight: 600;
  text-decoration: none;
  transition: background var(--dl-motion-fast), border-color var(--dl-motion-fast), transform var(--dl-motion-fast) var(--dl-ease), box-shadow var(--dl-motion-fast);
}

.nav-primary svg {
  width: 16px;
  height: 16px;
}

.nav-primary:hover {
  border-color: color-mix(in srgb, var(--dl-primary) 86%, var(--dl-text));
  background: color-mix(in srgb, var(--dl-primary) 86%, var(--dl-text));
  box-shadow: 0 9px 22px color-mix(in srgb, var(--dl-primary) 22%, transparent);
  transform: translateY(-1px);
}

.nav-primary:active {
  transform: translateY(0);
}

.menu-toggle,
.mobile-nav {
  display: none;
}

@media (max-width: 860px) {
  .nav-shell {
    width: min(100% - 36px, 720px);
  }

  .desktop-nav,
  .desktop-actions {
    display: none;
  }

  .menu-toggle {
    width: 44px;
    height: 44px;
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 0;
    border: 1px solid var(--dl-border);
    border-radius: var(--dl-radius-sm);
    color: var(--dl-text);
    background: color-mix(in srgb, var(--dl-card) 72%, transparent);
    cursor: pointer;
  }

  .menu-toggle span {
    width: 18px;
    height: 1.5px;
    border-radius: 2px;
    background: currentColor;
    transition: transform var(--dl-motion-fast) var(--dl-ease);
  }

  .menu-toggle[aria-expanded="true"] span:first-child {
    transform: translateY(3.75px) rotate(45deg);
  }

  .menu-toggle[aria-expanded="true"] span:last-child {
    transform: translateY(-3.75px) rotate(-45deg);
  }

  .mobile-nav {
    display: flex;
    flex-direction: column;
    gap: 2px;
    width: min(100% - 36px, 720px);
    max-height: calc(100dvh - 76px);
    margin: 0 auto;
    padding: 14px;
    overflow-y: auto;
    border: 1px solid var(--dl-border);
    border-radius: 0 0 var(--dl-radius-lg) var(--dl-radius-lg);
    background: color-mix(in srgb, var(--dl-card) 96%, transparent);
    box-shadow: var(--dl-shadow-md);
    -webkit-backdrop-filter: blur(20px);
    backdrop-filter: blur(20px);
  }

  .mobile-nav > a {
    display: flex;
    align-items: center;
    min-height: 46px;
    padding: 0 12px;
    border-radius: var(--dl-radius-sm);
    color: var(--dl-text);
    font-size: var(--dl-text-base);
    text-decoration: none;
  }

  .mobile-nav > a:hover {
    color: var(--dl-primary);
    background: var(--dl-state-hover);
  }

  .mobile-actions {
    display: grid;
    grid-template-columns: 0.8fr 1.4fr;
    gap: 10px;
    margin-top: 10px;
    padding-top: 14px;
    border-top: 1px solid var(--dl-border-subtle);
  }

  .mobile-login,
  .mobile-actions .nav-primary {
    min-height: 44px;
  }

  .mobile-login {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: 1px solid var(--dl-border);
    border-radius: var(--dl-radius-sm);
    color: var(--dl-text);
    font-size: var(--dl-text-sm);
    font-weight: 600;
    text-decoration: none;
  }
}

@media (max-width: 480px) {
  .nav-shell,
  .mobile-nav {
    width: calc(100% - 28px);
  }
}
</style>
