<template>
  <div class="dl-page">
    <PageHeader title="格式模板" description="浏览器评审版提供可编辑的本地规则预设，不代表任何学校官方规范" />
    <div class="template-grid"><div v-for="template in templates" :key="template.id" class="dl-card template-card"><div class="dl-card-title">{{ template.name }}</div><p>{{ template.description }}</p><pre>{{ JSON.stringify(template.rules,null,2) }}</pre><el-button @click="copyRules(template)">复制规则 JSON</el-button></div></div>
  </div>
</template>
<script setup lang="ts">
import { ElMessage } from "element-plus";
import PageHeader from "@/components/common/PageHeader.vue";
const templates=[
  {id:"body",name:"通用正文",description:"宋体 / Times New Roman，小四，1.5 倍行距，首行缩进 2 字符。",rules:{styles:{body:{font:{east_asia:"宋体",latin:"Times New Roman",size_pt:12},paragraph:{line_spacing_multiple:1.5,first_line_indent_chars:2}}}}},
  {id:"heading",name:"层级标题",description:"黑体标题，段前段后间距，适合结构化论文初稿。",rules:{styles:{heading_1:{font:{east_asia:"黑体",latin:"Arial",size_pt:16,bold:true},paragraph:{before_pt:18,after_pt:8}},heading_2:{font:{east_asia:"黑体",latin:"Arial",size_pt:14,bold:true},paragraph:{before_pt:12,after_pt:6}}}}},
  {id:"caption",name:"图表题注",description:"五号字，居中，段前段后 6 pt。",rules:{styles:{caption:{font:{east_asia:"宋体",latin:"Times New Roman",size_pt:10.5},paragraph:{alignment:"center",before_pt:6,after_pt:6}}}}},
];
async function copyRules(template:any){try{await navigator.clipboard.writeText(JSON.stringify(template.rules,null,2));ElMessage.success("规则 JSON 已复制，可粘贴到文档工作台继续调整");}catch{ElMessage.warning("浏览器未授予剪贴板权限，请手动复制");}}
</script>
<style scoped>.template-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.template-card p{color:var(--dl-text-secondary);font-size:12px;line-height:1.7}.template-card pre{max-height:250px;overflow:auto;padding:12px;background:#f6f7f9;border-radius:8px;font-size:11px;line-height:1.6}@media(max-width:900px){.template-grid{grid-template-columns:1fr}}</style>
