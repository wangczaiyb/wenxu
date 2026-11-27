<template>
  <div class="dl-page">
    <PageHeader title="设置" description="配置本机 AI 文本模型、管理账号信息并检查服务状态" />

    <div class="dl-grid-2">
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">账号信息</div>
          <div class="dl-kv">
            <span class="k">用户名</span><span class="v">{{ auth.user?.username }}</span>
            <span class="k">邮箱</span><span class="v">{{ auth.user?.email }}</span>
            <span class="k">邮箱验证</span><span class="v"><el-tag size="small" :type="auth.user?.email_verified === false ? 'info' : 'success'">{{ auth.user?.email_verified === false ? "未验证" : "已验证" }}</el-tag><small class="field-hint">不影响登录；仅用于记录邮箱验证历史</small></span>
            <span class="k">用户 ID</span><span class="v dl-mono">{{ auth.user?.id }}</span>
            <span class="k">注册时间</span><span class="v">{{ formatTime(auth.user?.created_at) }}</span>
          </div>
          <el-alert
            v-if="health?.demo_mode"
            title="当前为免登录演示模式"
            description="系统自动使用演示账号，无需登录。生产环境可在 .env 中设置 DEMO_MODE=false 以恢复登录认证。"
            type="info"
            :closable="false"
            show-icon
            style="margin-top: 12px"
          />
        </div>

        <div class="dl-card">
          <div class="dl-card-title">
            服务健康
            <el-button size="small" text @click="checkHealth" :loading="healthLoading">重新检测</el-button>
          </div>
          <EmptyState v-if="!health" text="点击「重新检测」查看真实服务状态" />
          <div v-else class="dl-kv">
            <span class="k">服务状态</span>
            <span class="v">
              <el-tag size="small" :type="health.status === 'ok' ? 'success' : 'danger'">{{ health.status }}</el-tag>
            </span>
            <span class="k">数据库</span>
            <span class="v">
              <el-tag size="small" :type="health.database === 'ok' ? 'success' : 'danger'">{{ health.database }}</el-tag>
            </span>
            <span class="k">文件存储</span>
            <span class="v">
              <el-tag size="small" :type="health.storage === 'ok' ? 'success' : 'danger'">{{ health.storage }}</el-tag>
            </span>
            <span class="k">任务执行器</span><span class="v">{{ health.worker }}</span>
            <span class="k">邮件服务</span><span class="v"><el-tag size="small" :type="health.mail_configured ? 'success' : 'info'">{{ health.mail_configured ? "已配置" : "未配置" }}</el-tag></span>
            <span class="k">版本</span><span class="v">{{ health.version }}</span>
            <span class="k">AI 模型</span>
            <span class="v">{{ health.llm_configured ? "已配置" : "未配置" }}</span>
          </div>
        </div>
      </div>

      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            AI 文本模型配置
            <el-button size="small" text @click="refreshConfig" :disabled="working">重新读取</el-button>
          </div>
          <el-alert
            :title="llm?.configured ? '已启用 AI 文本模型' : 'AI 文本模型尚未启用'"
            :description="llm?.notice"
            :type="llm?.configured ? 'success' : 'warning'"
            :closable="false"
            show-icon
          />
          <el-alert v-if="configError" :title="configError" type="error" :closable="false" style="margin-top:12px"/>
          <el-form class="model-form" label-position="top" :disabled="working || !llm" @submit.prevent>
            <el-form-item label="启用 AI 文本模型"><el-switch v-model="form.enabled" aria-label="启用 AI 文本模型"/><span class="switch-hint">本机实例共享，保存后立即生效</span></el-form-item>
            <el-form-item label="接口协议"><el-input model-value="OpenAI 兼容 · Chat Completions" disabled/></el-form-item>
            <el-form-item label="接口基础地址（Base URL）"><el-input v-model="form.base_url" placeholder="https://your-provider.example/v1" aria-label="接口基础地址" maxlength="500"/><div class="field-hint">填写服务商提供的基础地址，不含 /chat/completions；也支持本机 HTTP 接口。</div></el-form-item>
            <el-form-item label="模型名称（Model ID）"><el-input v-model="form.model" placeholder="输入服务商提供的模型 ID" aria-label="模型名称" maxlength="200"/></el-form-item>
            <el-form-item label="API Key"><el-input v-model="form.api_key" type="password" show-password autocomplete="new-password" :placeholder="llm?.has_api_key ? '已保存密钥；留空沿用，输入新值替换' : '输入 API Key，仅提交给本机后端'" aria-label="API Key" maxlength="4096" :disabled="form.clear_api_key"/><div class="field-hint">{{ llm?.has_api_key ? '服务端已保存密钥，无法回显。更换接口地址时请重新输入对应密钥。' : '密钥不会写入浏览器缓存，也不会通过配置查询返回。' }}</div></el-form-item>
            <el-checkbox v-model="form.clear_api_key" :disabled="!llm?.has_api_key || !!form.api_key">清除已保存密钥（需先停用 AI）</el-checkbox>
            <div class="model-actions"><el-button type="primary" :loading="saving" :disabled="working || !llm" @click="saveLlm">保存配置</el-button><el-button :loading="testing" :disabled="working || !canTest" @click="testLlm">测试连接</el-button><el-tag v-if="dirty" type="warning" size="small">有未保存修改</el-tag></div>
          </el-form>
          <el-alert v-if="connectionResult" :title="connectionResult" :type="connectionOk?'success':'error'" :closable="false" show-icon/>
          <div class="dl-muted model-note">测试会向当前填写的接口发送一条简短测试消息，可能计入服务商用量；测试不会保存配置。密钥仅保存在服务端。该设置用于论文内容分析和 AI 建议，图片生成模型尚未接入。本地矢量与数据绘图无需配置模型。</div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">关于文序</div>
          <div class="dl-kv">
            <span class="k">产品</span><span class="v">文序 Wenxu · Competition MVP 1.0</span>
            <span class="k">前端</span><span class="v">Vue 3 · TypeScript · Vite · Element Plus · Pinia · ECharts · Vue Flow</span>
            <span class="k">后端</span><span class="v">FastAPI · SQLAlchemy 2 · Alembic · SQLite / PostgreSQL</span>
            <span class="k">文档引擎</span><span class="v">python-docx + lxml 直接操作 OOXML 节点</span>
            <span class="k">数据与图表</span><span class="v">Pandas · NumPy · SciPy · Matplotlib（SVG / 300 DPI PNG）</span>
          </div>
          <el-divider style="margin: 12px 0" />
          <div class="dl-label">已知限制</div>
          <div class="dl-muted" style="line-height: 1.8">
            · 当前环境未安装 LibreOffice，文档预览为结构化预览，不伪造分页渲染<br />
            · 含复杂公式 / 域代码的段落不会被自动修改格式（会明确跳过并记录）<br />
            · AI 助手的自然语言规划在未配置模型时使用确定性规则，覆盖常见意图
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { onBeforeRouteLeave } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import axios from "axios";
import { settingsApi } from "@/api/settings";
import { formatTime } from "@/api/http";
import type { LlmSettings, LlmSettingsInput } from "@/types";
import { useAuthStore } from "@/stores/auth";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

const auth = useAuthStore();
const llm = ref<LlmSettings | null>(null);
const form = reactive<LlmSettingsInput>({enabled:true,provider:"openai_compatible",base_url:"",model:"",api_key:"",clear_api_key:false});
const configError=ref(""), saving=ref(false), testing=ref(false), loading=ref(false), savedFingerprint=ref("");
const connectionResult=ref(""),connectionOk=ref(false);
const fingerprint=()=>JSON.stringify(form);
const working=computed(()=>saving.value||testing.value||loading.value);
const dirty=computed(()=>!!llm.value&&fingerprint()!==savedFingerprint.value);
const canTest=computed(()=>form.enabled&&!!form.base_url.trim()&&!!form.model.trim()&&!form.clear_api_key&&!!(form.api_key||(llm.value?.has_api_key&&form.base_url.trim().replace(/\/$/,"")===llm.value.base_url)));
const health = ref<any>(null);
const healthLoading = ref(false);

async function loadLlm() {
  loading.value=true;configError.value="";
  try{applyConfig(await settingsApi.getLlm());}catch{configError.value="无法读取本机模型设置，请确认后端已更新，并在运行文序的电脑上访问。";}finally{loading.value=false;}
}

function applyConfig(value:LlmSettings){llm.value=value;Object.assign(form,{enabled:value.enabled,provider:"openai_compatible",base_url:value.base_url,model:value.model,api_key:"",clear_api_key:false});savedFingerprint.value=fingerprint();connectionResult.value="";}
async function confirmDiscard(){if(!dirty.value)return true;try{await ElMessageBox.confirm("模型配置有未保存修改，是否放弃？","未保存配置",{confirmButtonText:"放弃修改",cancelButtonText:"继续编辑",type:"warning"});return true;}catch{return false;}}
async function refreshConfig(){if(await confirmDiscard())await loadLlm();}
async function saveLlm(){saving.value=true;try{const result=await settingsApi.saveLlm({...form});applyConfig(result);window.dispatchEvent(new Event("doculab:llm-changed"));await checkHealth();ElMessage.success("模型配置已保存并立即生效");}catch{/* API interceptor displays a sanitized error. */}finally{saving.value=false;}}
async function testLlm(){testing.value=true;connectionResult.value="";try{const result=await settingsApi.testLlm({...form});connectionOk.value=true;connectionResult.value=`${result.message} 耗时 ${result.latency_ms} ms。`;}catch(error:any){connectionOk.value=false;connectionResult.value=error?.response?.data?.message||"连接测试失败，请检查地址、密钥和模型名称。";}finally{testing.value=false;}}
watch(form,()=>{connectionResult.value="";});
function beforeUnload(event:BeforeUnloadEvent){if(dirty.value){event.preventDefault();event.returnValue="";}}
onBeforeRouteLeave(confirmDiscard);
onBeforeUnmount(()=>{form.api_key="";window.removeEventListener("beforeunload",beforeUnload);});

async function checkHealth() {
  healthLoading.value = true;
  try {
    const resp = await axios.get("/health");
    health.value = resp.data;
  } finally {
    healthLoading.value = false;
  }
}


onMounted(async () => {
  window.addEventListener("beforeunload",beforeUnload);
  await Promise.allSettled([loadLlm(), checkHealth()]);
});
</script>

<style scoped>
.model-form{margin-top:24px}.model-form :deep(.el-form-item){margin-bottom:20px}.model-form :deep(.el-form-item__label){font-weight:550}.field-hint{font-size:12px;color:var(--dl-text-secondary);line-height:1.7;margin-top:7px}.switch-hint{font-size:12px;color:var(--dl-text-secondary);margin-left:12px}.model-actions{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:24px 0 16px}.model-note{margin-top:16px;font-size:12px;line-height:1.85}.model-form :deep(.el-input__inner),.model-form :deep(.el-switch){font-size:14px}
@media(max-width:640px){.switch-hint{display:block;margin:8px 0 0}.model-actions .el-button{flex:1;min-width:120px}}
</style>
