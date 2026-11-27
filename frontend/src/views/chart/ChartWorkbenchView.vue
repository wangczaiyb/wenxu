<template>
  <div class="dl-page">
    <PageHeader title="科研绘图" description="专业科学设计系统 · 13 种图表 · 多面板排版 · SVG / PDF 矢量与 300/600 DPI 位图导出">
      <template #actions>
        <el-button @click="newChart">新建图表</el-button>
        <el-dropdown :disabled="!previewChartId" @command="exportChart">
          <el-button :disabled="!previewChartId">
            <el-icon style="margin-right: 4px"><Download /></el-icon>导出
            <el-icon style="margin-left: 4px"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="svg">SVG（矢量）</el-dropdown-item>
              <el-dropdown-item command="pdf">PDF（矢量）</el-dropdown-item>
              <el-dropdown-item command="png">PNG（{{ renderedSpec?.dpi }} DPI，已生成版本）</el-dropdown-item>
              <el-dropdown-item command="tiff">TIFF（{{ renderedSpec?.dpi }} DPI，已生成版本）</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button type="primary" :loading="generating" :disabled="!selectedFile || !profile" @click="generate">
          {{ editingId ? "更新图表" : "生成图表" }}
        </el-button>
      </template>
    </PageHeader>

    <div class="chart-workbench">
      <!-- ============ left ============ -->
      <aside class="dl-col left-col">
        <div class="dl-card">
          <div class="dl-card-title">
            数据源
            <FileUploadButton label="上传" accept=".csv,.xlsx" size="small" @uploaded="onUploaded" />
          </div>
          <EmptyState v-if="!dataFiles.length" text="暂无数据文件" hint="上传 CSV / XLSX" />
          <div v-else class="dl-col" style="gap: 6px; max-height: 22vh; overflow: auto">
            <div
              v-for="f in dataFiles"
              :key="f.id"
              class="dl-list-item"
              :class="{ active: selectedFile?.id === f.id }"
              @click="selectDataFile(f)"
            >
              <div class="name">{{ f.original_name }}</div>
              <div class="meta">{{ formatBytes(f.file_size) }} · {{ formatTime(f.created_at) }}</div>
            </div>
          </div>
          <div v-if="selectedFile" class="dl-muted" style="margin-top: 8px; overflow-wrap:anywhere">当前来源：{{ selectedFile.original_name }} · {{ selectedFile.id.slice(0, 8) }}</div>
          <div v-if="profile" style="margin-top: 10px">
            <span class="dl-label">工作表</span>
            <el-select v-model="activeSheet" size="small" style="width: 100%" @change="switchSheet">
              <el-option v-for="s in profile.sheet_names" :key="s" :label="s" :value="s" />
            </el-select>
            <div class="dl-muted" style="margin-top: 6px">
              {{ profile.row_count }} 行 × {{ profile.col_count }} 列 · 缺失 {{ profile.total_missing }}
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">图表类型</div>
          <div v-for="group in typeGroups" :key="group.name" class="type-group">
            <div class="type-group-title">{{ group.name }}</div>
            <div class="type-grid">
              <div
                v-for="t in group.items"
                :key="t.value"
                class="type-card"
                :class="{ active: spec.chart_type === t.value }"
                :title="t.description"
                @click="switchType(t.value)"
              >
                <el-icon :size="18"><component :is="t.icon" /></el-icon>
                <div class="tname">{{ t.label }}</div>
              </div>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">
            {{ spec.chart_type === "multi" ? "子图列表" : "图层" }}
            <span class="dl-muted">{{ spec.chart_type === "multi" ? `${spec.panels.length} 个子图` : `${spec.y_fields.length} 个系列` }}</span>
          </div>
          <template v-if="spec.chart_type === 'multi'">
            <EmptyState v-if="!spec.panels.length" text="未配置子图" />
            <div v-for="(p, idx) in spec.panels" :key="idx" class="layer-row" @click="openPanelTab(idx)">
              <span class="layer-badge">{{ "ABCD"[idx] }}</span>
              <span class="layer-name">{{ p.title || typeLabel(p.chart_type) }}</span>
              <el-icon class="layer-arrow"><ArrowRight /></el-icon>
            </div>
          </template>
          <template v-else>
            <EmptyState v-if="!spec.y_fields.length" text="尚未选择 Y 轴字段" />
            <div v-for="(f, idx) in spec.y_fields" :key="f + idx" class="layer-row">
              <span class="layer-swatch" :style="{ background: seriesColor(idx) }" />
              <span class="layer-name">{{ f }}</span>
              <el-icon class="layer-remove" @click="removeLayer(idx)"><Close /></el-icon>
            </div>
          </template>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">
            已保存图表
            <el-button size="small" text @click="loadCharts">刷新</el-button>
          </div>
          <EmptyState v-if="!charts.length" text="暂无图表" />
          <div v-else class="dl-col" style="gap: 6px; max-height: 26vh; overflow: auto">
            <div
              v-for="c in charts"
              :key="c.id"
              class="dl-list-item"
              :class="{ active: previewChartId === c.id }"
              @click="openChart(c)"
            >
              <div class="name">{{ c.chart_name }}</div>
              <div class="meta">{{ typeLabel(c.chart_type) }} · {{ c.chart_config?.width_in }}×{{ c.chart_config?.height_in }} in</div>
              <div class="saved-actions">
                <el-button size="small" text type="primary" @click.stop="quickExport(c, 'svg')">SVG</el-button>
                <el-button size="small" text type="primary" @click.stop="quickExport(c, 'png')">PNG</el-button>
                <el-button size="small" text type="danger" @click.stop="removeChart(c)">删除</el-button>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <!-- ============ center ============ -->
      <main class="dl-col center-col">
        <div class="dl-card figure-card">
          <div class="figure-head">
            <el-input v-model="spec.chart_name" placeholder="图表名称" class="name-input" />
            <el-input v-model="spec.title" placeholder="图内标题（可选）" class="title-input" />
            <span class="meta-chip">{{ typeLabel(spec.chart_type) }}</span>
            <span class="meta-chip">{{ spec.width_in }}×{{ spec.height_in }} in</span>
            <span class="meta-chip">{{ spec.dpi }} DPI</span>
          </div>

          <ChartPreview :src="previewSrc" :hint="previewHint" />

          <el-alert v-if="hasDraftChanges" title="参数或数据源尚未更新。预览和导出保留上次生成版本，点击「更新图表」应用当前设置。" type="warning" :closable="false" show-icon style="margin-top: 10px" />
          <el-alert v-if="profileError" :title="profileError" type="error" :closable="false" style="margin-top: 10px" />

          <div class="figure-foot">
            <div v-if="lastWarnings.length" class="warn-list">
              <el-alert v-for="(w, i) in lastWarnings" :key="i" :title="w" type="warning" :closable="false" show-icon />
            </div>
            <div v-else class="dl-muted">
              {{ previewChartId ? "预览与导出使用同一渲染管线；修改参数后点击右上角「更新图表」重新渲染。" : "选择数据与图表类型后生成；所有参数修改都会进入真实渲染。" }}
            </div>
          </div>

          <details v-if="Object.keys(renderMetadata).length" class="render-metadata">
            <summary>已生成版本的统计与溯源</summary>
            <div class="dl-muted" style="margin:8px 0">有效行 {{ renderMetadata.valid_rows ?? '—' }} / {{ renderMetadata.source_rows ?? renderMetadata.input_rows ?? renderMetadata.data_rows ?? '—' }} · 数据指纹 {{ renderMetadata.source_sha256?.slice(0, 12) || '—' }}</div>
            <el-table v-if="significanceResults.length" :data="significanceResults" size="small" max-height="220">
              <el-table-column prop="panel" label="面板" width="65" />
              <el-table-column prop="y_field" label="字段" min-width="85" />
              <el-table-column label="比较" min-width="95"><template #default="{ row }">{{ row.group1 }} / {{ row.group2 }}</template></el-table-column>
              <el-table-column label="N" width="70"><template #default="{ row }">{{ row.n1 }} / {{ row.n2 }}</template></el-table-column>
              <el-table-column label="原始 p" min-width="95"><template #default="{ row }">{{ formatP(row.p_raw) }}</template></el-table-column>
              <el-table-column label="校正 p" min-width="95"><template #default="{ row }">{{ formatP(row.p_adjusted) }}</template></el-table-column>
              <el-table-column prop="p_adjust" label="校正方法" min-width="90" />
            </el-table>
            <div v-for="metric in renderMetadata.classification_metrics || []" :key="metric.group || 'overall'" class="dl-muted">{{ metric.group || '全部样本' }} · N={{ metric.n }} · 正类={{ metric.positive_label }} · {{ metric.auc != null ? `AUC=${formatP(metric.auc)}` : `AP=${formatP(metric.ap)}` }}</div>
          </details>
          <JobProgress v-if="currentJob" :job="currentJob" type-label="科研图表渲染" style="margin-top: 10px" />
        </div>

        <div v-if="profile" class="dl-card">
          <div class="dl-card-title">
            字段与数据预览
            <span class="dl-muted">{{ profile.active_sheet }}</span>
          </div>
          <div class="field-chips">
            <div v-for="f in profile.fields" :key="f.name" class="field-chip">
              <span class="fname">{{ f.name }}</span>
              <el-tag size="small" :type="f.dtype === 'numeric' ? 'success' : f.dtype === 'datetime' ? 'warning' : 'info'" effect="plain">
                {{ f.dtype === "numeric" ? "数值" : f.dtype === "datetime" ? "日期" : "文本" }}
              </el-tag>
              <span v-if="f.missing" class="missing">{{ f.missing }} 缺失</span>
            </div>
          </div>
          <el-table :data="previewRows" size="small" max-height="200" stripe style="margin-top: 10px">
            <el-table-column v-for="c in profile.preview_columns" :key="c" :prop="c" :label="c" min-width="90" show-overflow-tooltip />
          </el-table>
        </div>
      </main>

      <!-- ============ right ============ -->
      <aside class="dl-col right-col">
        <div class="dl-card property-card">
          <el-tabs v-model="propTab">
            <!-- data mapping -->
            <el-tab-pane label="数据" name="data">
              <el-form label-position="top" size="small">
                <template v-if="spec.chart_type !== 'multi'">
                  <el-form-item v-if="meta.xLabel" :label="meta.xLabel">
                    <el-select v-model="spec.x_field" clearable filterable style="width: 100%" placeholder="选择字段">
                      <el-option v-for="f in xOptions" :key="f" :label="f" :value="f" />
                    </el-select>
                  </el-form-item>
                  <el-form-item v-if="meta.yMode === 'multi'" :label="meta.yLabel">
                    <el-select v-model="spec.y_fields" multiple filterable style="width: 100%" placeholder="选择数值字段">
                      <el-option v-for="f in yOptions" :key="f" :label="f" :value="f" />
                    </el-select>
                  </el-form-item>
                  <el-form-item v-else-if="meta.yMode === 'single'" :label="meta.yLabel">
                    <el-select v-model="singleY" filterable style="width: 100%" placeholder="选择字段">
                      <el-option v-for="f in yOptions" :key="f" :label="f" :value="f" />
                    </el-select>
                  </el-form-item>
                  <el-form-item v-if="['roc', 'pr'].includes(spec.chart_type)" label="正类标签">
                    <el-input v-model="spec.positive_label" clearable placeholder="0/1 默认正类为1；文本标签须明确填写" @change="spec.positive_label = spec.positive_label?.trim() || null" />
                    <div class="hint-box">每个模型分组都需要同时包含正类和负类。文本标签按填写的精确值识别正类。</div>
                  </el-form-item>
                  <el-form-item v-if="meta.showGroup" label="分组字段（可选）">
                    <el-select v-model="spec.group_field" clearable filterable style="width: 100%">
                      <el-option v-for="f in fieldNames" :key="f" :label="f" :value="f" />
                    </el-select>
                  </el-form-item>

                  <template v-if="spec.chart_type === 'bar'">
                    <el-form-item label="柱状模式">
                      <el-radio-group v-model="spec.bar_mode">
                        <el-radio-button value="grouped">分组</el-radio-button>
                        <el-radio-button value="stacked">堆叠</el-radio-button>
                      </el-radio-group>
                    </el-form-item>
                  </template>
                  <template v-if="['bar', 'line', 'scatter', 'heatmap', 'correlation', 'confusion'].includes(spec.chart_type)">
                    <el-form-item v-if="['bar', 'line', 'scatter'].includes(spec.chart_type)" label="数据点标记">
                      <el-switch v-model="spec.line_marker" />
                    </el-form-item>
                    <el-form-item v-if="['scatter'].includes(spec.chart_type)" label="点大小">
                      <el-input-number v-model="spec.point_size" :min="1" :max="800" style="width: 100%" />
                    </el-form-item>
                    <el-form-item v-if="['scatter'].includes(spec.chart_type)" label="透明度">
                      <el-input-number v-model="spec.point_alpha" :min="0.05" :max="1" :step="0.05" style="width: 100%" />
                    </el-form-item>
                    <el-form-item v-if="['heatmap', 'correlation', 'confusion'].includes(spec.chart_type)" label="数值标注">
                      <el-switch v-model="spec.heatmap_annotate" />
                    </el-form-item>
                    <el-form-item v-if="['heatmap', 'correlation', 'confusion'].includes(spec.chart_type)" label="色带（cmap）">
                      <el-select v-model="spec.heatmap_cmap" clearable style="width: 100%">
                        <el-option v-for="c in CMAPS" :key="c" :label="c" :value="c" />
                      </el-select>
                    </el-form-item>
                    <el-form-item v-if="spec.chart_type === 'box'" label="显示离群点">
                      <el-switch v-model="spec.box_show_outliers" />
                    </el-form-item>
                  </template>
                  <div v-if="['bar', 'line', 'scatter', 'box', 'heatmap', 'violin', 'errorbar', 'correlation', 'roc', 'pr', 'confusion'].includes(spec.chart_type)" class="hint-box">
                    {{ meta.description }}
                  </div>
                </template>
                <template v-else>
                  <div class="hint-box">在「子图」标签中配置每个面板的类型、字段与标题，A/B/C/D 字母自动标注。</div>
                </template>
              </el-form>
            </el-tab-pane>

            <!-- appearance -->
            <el-tab-pane label="外观" name="look">
              <el-form label-position="top" size="small">
                <el-form-item label="视觉主题">
                  <el-select v-model="spec.theme_id" style="width: 100%">
                    <el-option v-for="t in themes" :key="t.id" :label="t.name" :value="t.id" />
                  </el-select>
                </el-form-item>
                <div class="theme-swatches">
                  <span v-for="(c, i) in activeThemePalette" :key="i" :style="{ background: c }" :title="c" />
                </div>
                <div class="form-grid">
                  <el-form-item label="标题字号">
                    <el-input-number v-model="spec.title_size" :min="5" :max="40" :step="0.5" placeholder="主题默认" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="轴标签字号">
                    <el-input-number v-model="spec.axis_label_size" :min="5" :max="30" :step="0.5" placeholder="主题默认" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="刻度字号">
                    <el-input-number v-model="spec.tick_label_size" :min="4" :max="24" :step="0.5" placeholder="主题默认" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="图例字号">
                    <el-input-number v-model="spec.legend_fontsize" :min="4" :max="24" :step="0.5" placeholder="主题默认" style="width: 100%" />
                  </el-form-item>
                </div>
                <div class="hint-box">字号单位为 pt，随物理尺寸与 DPI 一起决定论文排版比例。</div>
              </el-form>
            </el-tab-pane>

            <!-- axes -->
            <el-tab-pane label="坐标轴" name="axes">
              <el-form label-position="top" size="small">
                <div class="form-grid">
                  <el-form-item label="X 轴标题">
                    <el-input v-model="spec.x_label" placeholder="自动使用字段名" />
                  </el-form-item>
                  <el-form-item label="Y 轴标题">
                    <el-input v-model="spec.y_label" placeholder="自动使用字段名" />
                  </el-form-item>
                  <el-form-item label="X 刻度旋转（°）">
                    <el-input-number v-model="spec.x_rotation" :min="-90" :max="90" :step="5" placeholder="自动" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="刻度方向">
                    <el-select v-model="spec.tick_direction" style="width: 100%">
                      <el-option label="向外" value="out" />
                      <el-option label="向内" value="in" />
                      <el-option label="双向" value="inout" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="X 范围（min / max）">
                    <div class="range-row">
                      <el-input-number v-model="spec.x_range[0]" :controls="false" placeholder="min" />
                      <el-input-number v-model="spec.x_range[1]" :controls="false" placeholder="max" />
                    </div>
                  </el-form-item>
                  <el-form-item label="Y 范围（min / max）">
                    <div class="range-row">
                      <el-input-number v-model="spec.y_range[0]" :controls="false" placeholder="min" />
                      <el-input-number v-model="spec.y_range[1]" :controls="false" placeholder="max" />
                    </div>
                  </el-form-item>
                  <el-form-item label="X 数值格式">
                    <el-input v-model="spec.x_format" placeholder="如 %.1f 或 {:.2f}" />
                  </el-form-item>
                  <el-form-item label="Y 数值格式">
                    <el-input v-model="spec.y_format" placeholder="如 %.0f" />
                  </el-form-item>
                  <el-form-item label="轴线粗细">
                    <el-input-number v-model="spec.axis_linewidth" :min="0.2" :max="6" :step="0.1" placeholder="主题默认" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="刻度长度">
                    <el-input-number v-model="spec.tick_length" :min="0" :max="20" :step="0.5" placeholder="主题默认" style="width: 100%" />
                  </el-form-item>
                </div>
                <div class="switch-grid">
                  <label><el-switch v-model="spec.show_left_spine" size="small" /> 左轴线</label>
                  <label><el-switch v-model="spec.show_bottom_spine" size="small" /> 下轴线</label>
                  <label><el-switch v-model="spec.show_top_spine" size="small" /> 上轴线</label>
                  <label><el-switch v-model="spec.show_right_spine" size="small" /> 右轴线</label>
                </div>
                <div class="form-grid" style="margin-top: 8px">
                  <el-form-item label="网格线">
                    <el-select v-model="spec.grid_axis" style="width: 100%">
                      <el-option label="双向" value="both" />
                      <el-option label="仅水平" value="y" />
                      <el-option label="仅垂直" value="x" />
                      <el-option label="不显示" value="none" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="显示网格">
                    <el-switch v-model="spec.grid_show" />
                  </el-form-item>
                </div>
              </el-form>
            </el-tab-pane>

            <!-- legend -->
            <el-tab-pane label="图例" name="legend">
              <el-form label-position="top" size="small">
                <el-form-item label="显示图例">
                  <el-switch v-model="spec.legend_show" />
                </el-form-item>
                <div class="form-grid">
                  <el-form-item label="位置">
                    <el-select v-model="spec.legend_loc" style="width: 100%">
                      <el-option v-for="l in LEGEND_LOCATIONS" :key="l.value" :label="l.label" :value="l.value" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="列数">
                    <el-input-number v-model="spec.legend_ncol" :min="1" :max="8" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="符号缩放">
                    <el-input-number v-model="spec.legend_marker_scale" :min="0.2" :max="5" :step="0.1" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="行间距">
                    <el-input-number v-model="spec.legend_labelspacing" :min="0" :max="3" :step="0.1" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="列间距">
                    <el-input-number v-model="spec.legend_columnspacing" :min="0" :max="5" :step="0.1" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="边框">
                    <el-switch v-model="spec.legend_frame" />
                  </el-form-item>
                </div>
                <el-form-item label="图例标题">
                  <el-input v-model="spec.legend_title" placeholder="可选" />
                </el-form-item>
              </el-form>
            </el-tab-pane>

            <!-- statistics -->
            <el-tab-pane label="统计" name="stats">
              <el-form label-position="top" size="small">
                <div class="form-grid">
                  <el-form-item label="误差线">
                    <el-switch v-model="spec.error_bars" />
                  </el-form-item>
                  <el-form-item label="误差类型">
                    <el-select v-model="spec.error_type" style="width: 100%">
                      <el-option label="标准差 SD" value="sd" />
                      <el-option label="标准误 SEM" value="sem" />
                      <el-option label="95% CI（Student t）" value="ci95" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="样本量 n">
                    <el-switch v-model="spec.show_n" />
                  </el-form-item>
                  <el-form-item label="数据标签">
                    <el-switch v-model="spec.data_labels" />
                  </el-form-item>
                  <el-form-item label="柱顶数值">
                    <el-switch v-model="spec.bar_labels" />
                  </el-form-item>
                  <el-form-item label="显著性标记样式">
                    <el-select v-model="spec.sig_style" style="width: 100%">
                      <el-option label="星号 * / ** / ***" value="stars" />
                      <el-option label="p 值" value="value" />
                    </el-select>
                  </el-form-item>
                </div>
                <div class="form-grid">
                  <el-form-item label="显著性目标字段">
                    <el-select v-model="spec.significance_y_field" clearable placeholder="默认第一 Y 系列" style="width:100%" @change="spec.significance_y_field = spec.significance_y_field || null">
                      <el-option v-for="f in spec.y_fields.length ? spec.y_fields : numericFieldNames" :key="f" :label="f" :value="f" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="多重比较校正">
                    <el-select v-model="spec.p_adjust" style="width:100%">
                      <el-option label="不校正" value="none" />
                      <el-option label="Bonferroni" value="bonferroni" />
                      <el-option label="Holm" value="holm" />
                      <el-option label="Benjamini–Hochberg FDR" value="fdr_bh" />
                    </el-select>
                  </el-form-item>
                </div>
                <el-form-item label="显著性比较（双侧 Welch t 检验）">
                  <div v-for="(p, idx) in spec.significance_pairs" :key="idx" class="sig-row">
                    <el-input v-model="p.group1" placeholder="分组 1" size="small" />
                    <el-input v-model="p.group2" placeholder="分组 2" size="small" />
                    <el-button text type="danger" size="small" @click="spec.significance_pairs.splice(idx, 1)">移除</el-button>
                  </div>
                  <el-button size="small" :disabled="spec.significance_pairs.length >= 6" @click="spec.significance_pairs.push({ group1: '', group2: '' })">添加比较</el-button>
                  <div class="hint-box" style="margin-top: 6px">
                    仅对柱状图生效，最多6组比较；分组名与 X 轴分类一致。使用独立样本、双侧 Welch t 检验；95% CI 使用 Student t 区间。标注使用所选校正后的 p 值，原始 p、校正 p 和有效样本数保存在生成记录。
                  </div>
                </el-form-item>
              </el-form>
            </el-tab-pane>

            <!-- size / export -->
            <el-tab-pane label="尺寸导出" name="size">
              <el-form label-position="top" size="small">
                <el-form-item label="物理尺寸">
                  <el-radio-group v-model="sizePreset" @change="applySizePreset">
                    <el-radio-button v-for="p in SIZE_PRESETS" :key="p.key" :value="p.key">{{ p.label }}</el-radio-button>
                    <el-radio-button value="custom">自定义</el-radio-button>
                  </el-radio-group>
                </el-form-item>
                <div class="form-grid">
                  <el-form-item label="宽度（英寸）">
                    <el-input-number v-model="spec.width_in" :min="2" :max="30" :step="0.1" style="width: 100%" @change="sizePreset = 'custom'" />
                  </el-form-item>
                  <el-form-item label="高度（英寸）">
                    <el-input-number v-model="spec.height_in" :min="1.2" :max="30" :step="0.1" style="width: 100%" @change="sizePreset = 'custom'" />
                  </el-form-item>
                  <el-form-item label="DPI（位图）">
                    <el-select v-model="spec.dpi" style="width: 100%">
                      <el-option :value="300" label="300 DPI（投稿常用）" />
                      <el-option :value="600" label="600 DPI（印刷级）" />
                      <el-option :value="150" label="150 DPI（屏幕预览）" />
                    </el-select>
                  </el-form-item>
                </div>
                <el-form-item label="SVG 字体可移植性">
                  <el-switch v-model="spec.svg_text_as_path" active-text="文字转路径" inactive-text="可编辑文字" />
                  <div class="hint-box">转路径避免在其他电脑替换字体；关闭时保留可编辑文字，需要接收方安装相同字体。</div>
                </el-form-item>
                <div class="hint-box">SVG / PDF 使用矢量图形；PNG / TIFF 按已生成版本的 DPI 输出。修改参数后需更新图表。</div>
                <div class="dl-label" style="margin-top: 12px">导出当前图表</div>
                <div class="export-grid">
                  <el-button :disabled="!previewChartId" @click="exportChart('svg')">SVG</el-button>
                  <el-button :disabled="!previewChartId" @click="exportChart('pdf')">PDF</el-button>
                  <el-button :disabled="!previewChartId" @click="exportChart('png')">PNG</el-button>
                  <el-button :disabled="!previewChartId" @click="exportChart('tiff')">TIFF</el-button>
                </div>
              </el-form>
            </el-tab-pane>

            <!-- multi panels -->
            <el-tab-pane label="子图" name="panels">
              <div v-if="spec.chart_type !== 'multi'" class="hint-box">
                选择「多面板组合」后可配置 A/B、A/B/C、2×2 等布局。
              </div>
              <template v-else>
                <el-form label-position="top" size="small">
                  <div class="form-grid">
                    <el-form-item label="布局">
                      <el-select v-model="spec.panel_layout" style="width: 100%">
                        <el-option label="自动" value="auto" />
                        <el-option label="1×2（A/B）" value="1x2" />
                        <el-option label="1×3（A/B/C）" value="1x3" />
                        <el-option label="2×2" value="2x2" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="面板字母">
                      <el-switch v-model="spec.panel_letters" />
                    </el-form-item>
                    <el-form-item label="共享坐标轴">
                      <el-switch v-model="spec.share_axes" />
                    </el-form-item>
                  </div>
                </el-form>
                <div v-for="(p, idx) in spec.panels" :key="idx" class="panel-card" :class="{ active: activePanel === idx }" @click="activePanel = idx">
                  <div class="panel-head">
                    <span class="layer-badge">{{ "ABCD"[idx] }}</span>
                    <span class="dl-muted">子图 {{ idx + 1 }}</span>
                    <el-button text type="danger" size="small" @click.stop="spec.panels.splice(idx, 1)">删除</el-button>
                  </div>
                  <el-form label-position="top" size="small">
                  <div class="form-grid">
                    <el-form-item label="面板数据源" class="panel-full-width">
                      <el-select v-model="p.source_file_id" clearable filterable placeholder="继承主图数据源" style="width:100%" @change="p.source_sheet = null">
                        <el-option label="继承主图数据源" value="" />
                        <el-option v-for="file in dataFiles" :key="file.id" :value="file.id" :label="`${file.original_name} · ${file.id.slice(0, 8)}`" />
                      </el-select>
                    </el-form-item>
                    <el-form-item v-if="panelProfile(p)?.sheet_names.length" label="面板工作表" class="panel-full-width">
                      <el-select v-model="p.source_sheet" clearable placeholder="继承主图工作表 / 独立文件首表" style="width:100%">
                        <el-option label="默认工作表（继承 / 首表）" value="" />
                        <el-option v-for="sheet in panelProfile(p)?.sheet_names || []" :key="sheet" :value="sheet" :label="sheet" />
                      </el-select>
                    </el-form-item>
                    <div class="panel-full-width dl-muted">{{ panelState(p).loading ? '正在读取面板数据…' : panelProfile(p) ? `${panelProfile(p)?.row_count} 行 · ${panelProfile(p)?.active_sheet || 'CSV'}` : '请先选择有效数据源' }}</div>
                    <el-alert v-if="panelState(p).error" class="panel-full-width" :title="panelState(p).error" type="error" :closable="false" />
                    <el-form-item label="类型">
                      <el-select v-model="p.chart_type" size="small" style="width: 100%">
                        <el-option v-for="t in PANEL_TYPES" :key="t.value" :label="t.label" :value="t.value" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="面板标题">
                      <el-input v-model="p.title" size="small" placeholder="可选" />
                    </el-form-item>
                    <el-form-item label="X 字段">
                      <el-select v-model="p.x_field" clearable filterable size="small" style="width: 100%">
                        <el-option v-for="f in panelFieldNames(p)" :key="f" :label="f" :value="f" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="Y 字段">
                      <el-select v-model="p.y_fields" multiple filterable size="small" style="width: 100%">
                        <el-option v-for="f in panelNumericFields(p)" :key="f" :label="f" :value="f" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="分组字段">
                      <el-select v-model="p.group_field" clearable filterable size="small" style="width: 100%">
                        <el-option v-for="f in panelFieldNames(p)" :key="f" :label="f" :value="f" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="X 轴名称">
                      <el-checkbox :model-value="p.x_label == null" @change="p.x_label = $event ? null : ''">继承主图</el-checkbox>
                      <el-input v-model="p.x_label" :disabled="p.x_label == null" placeholder="留空使用字段名" size="small" />
                    </el-form-item>
                    <el-form-item label="Y 轴名称">
                      <el-checkbox :model-value="p.y_label == null" @change="p.y_label = $event ? null : ''">继承主图</el-checkbox>
                      <el-input v-model="p.y_label" :disabled="p.y_label == null" placeholder="留空使用字段名" size="small" />
                    </el-form-item>
                    <el-form-item v-for="axis in ['x', 'y']" :key="axis" :label="`${axis.toUpperCase()} 轴范围`">
                      <el-select :model-value="panelRangeMode(p, axis)" size="small" style="width:100%" @change="setPanelRangeMode(p, axis, $event)">
                        <el-option label="继承主图" value="inherit" />
                        <el-option label="自动范围" value="auto" />
                        <el-option label="独立范围" value="custom" />
                      </el-select>
                      <div v-if="panelRangeMode(p, axis) === 'custom'" class="panel-range-inputs">
                        <el-input-number v-model="p[`${axis}_range`][0]" :controls="false" size="small" placeholder="最小值" />
                        <span>—</span>
                        <el-input-number v-model="p[`${axis}_range`][1]" :controls="false" size="small" placeholder="最大值" />
                      </div>
                    </el-form-item>
                    <el-form-item label="面板图例系列">
                      <el-select :model-value="p.legend_show == null ? 'inherit' : p.legend_show ? 'show' : 'hide'" size="small" style="width:100%" @change="p.legend_show = $event === 'inherit' ? null : $event === 'show'">
                        <el-option label="继承主图" value="inherit" />
                        <el-option label="包含于图例" value="show" />
                        <el-option label="从图例隐藏" value="hide" />
                      </el-select>
                    </el-form-item>
                  </div>
                  </el-form>
                </div>
                <el-button size="small" :disabled="spec.panels.length >= 4" @click="addPanel">添加子图</el-button>
              </template>
            </el-tab-pane>
          </el-tabs>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, reactive, ref, watch } from "vue";
import { onBeforeRouteLeave } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { chartApi, fileApi } from "@/api";
import { downloadFile, formatBytes, formatTime, pollJob, previewUrl } from "@/api/http";
import type { ChartInfo, FileItem, JobInfo, ProfileResult, ThemeInfo } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import FileUploadButton from "@/components/common/FileUploadButton.vue";
import JobProgress from "@/components/common/JobProgress.vue";
import ChartPreview from "@/components/chart/ChartPreview.vue";
import {
  CHART_TYPES,
  CMAPS,
  LEGEND_LOCATIONS,
  PANEL_TYPES,
  SIZE_PRESETS,
  autoConfigure,
  chartTypeMeta,
  defaultSpec,
  numericFieldsOf,
} from "@/utils/chartTypes";

const dataFiles = ref<FileItem[]>([]);
const selectedFile = ref<FileItem | null>(null);
const profile = ref<ProfileResult | null>(null);
const activeSheet = ref("");
const themes = ref<ThemeInfo[]>([]);
const charts = ref<ChartInfo[]>([]);
const currentJob = ref<JobInfo | null>(null);
const generating = ref(false);
const editingId = ref("");
const previewChartId = ref("");
const previewTs = ref(Date.now());
const lastWarnings = ref<string[]>([]);
const renderMetadata = ref<Record<string, any>>({});
const significanceResults = computed(() => [
  ...(renderMetadata.value.significance || []).map((item: Record<string, any>) => ({ ...item, panel: "主图" })),
  ...(renderMetadata.value.panels || []).flatMap((panel: Record<string, any>) => (panel.significance || []).map((item: Record<string, any>) => ({ ...item, panel: panel.panel_letter }))),
]);
function formatP(value: unknown) { return typeof value === "number" && Number.isFinite(value) ? value < 0.0001 ? value.toExponential(3) : Number(value.toPrecision(5)).toString() : "—"; }
const renderedSpec = ref<Record<string, any> | null>(null);
const renderedFingerprint = ref("");
const profileError = ref("");
let selectionEpoch = 0;
const hasDraftChanges = computed(() => Boolean(previewChartId.value && renderedFingerprint.value !== draftFingerprint()));
function draftFingerprint() { return JSON.stringify({ file: selectedFile.value?.id || "", spec: buildSpec() }); }
async function confirmChartDiscard() {
  if (!hasDraftChanges.value) return true;
  try { await ElMessageBox.confirm("当前参数或数据源尚未生成，继续将放弃这些设置。已生成图表会保留。", "未更新的图表设置", { type: "warning", confirmButtonText: "放弃设置", cancelButtonText: "继续编辑" }); return true; }
  catch { return false; }
}
function beforeChartUnload(event: BeforeUnloadEvent) { if (hasDraftChanges.value) { event.preventDefault(); event.returnValue = ""; } }
onBeforeRouteLeave(() => confirmChartDiscard());
onBeforeUnmount(() => { selectionEpoch++; window.removeEventListener("beforeunload", beforeChartUnload); });
const propTab = ref("data");
const activePanel = ref(0);
const sizePreset = ref("single");

const spec = reactive<any>(defaultSpec());
watch(() => spec.y_fields, (fields: string[]) => {
  if (spec.significance_y_field && !fields.includes(spec.significance_y_field)) spec.significance_y_field = null;
}, { deep: true });
interface PanelProfileState { key: string; epoch: number; loading: boolean; error: string; profile: ProfileResult | null; resetFields: boolean; }
const panelStates = reactive(new Map<object, PanelProfileState>());
const panelProfileCache = new Map<string, ProfileResult>();
const panelProfileRequests = new Map<string, Promise<ProfileResult>>();
function panelState(panel: any): PanelProfileState {
  let state = panelStates.get(panel);
  if (!state) { state = { key: "", epoch: 0, loading: false, error: "", profile: null, resetFields: false }; panelStates.set(panel, state); }
  return state;
}
function panelProfile(panel: any) { return panelState(panel).profile; }
function panelFieldNames(panel: any) { return panelProfile(panel)?.fields.map((f) => f.name) || []; }
function panelNumericFields(panel: any) { return numericFieldsOf(panelProfile(panel)?.fields || []); }
function panelRangeMode(panel: any, axis: string) {
  const range = panel[`${axis}_range`];
  return range == null ? "inherit" : range.length === 0 ? "auto" : "custom";
}
function setPanelRangeMode(panel: any, axis: string, mode: string) {
  panel[`${axis}_range`] = mode === "inherit" ? null : mode === "auto" ? [] : [0, 1];
}
function configurePanelFields(panel: any, data: ProfileResult, reset: boolean) {
  const fields = new Set(data.fields.map((f) => f.name));
  const numeric = new Set(numericFieldsOf(data.fields));
  if (reset || !panel.y_fields?.length || panel.y_fields.some((f: string) => !numeric.has(f)) || (panel.x_field && !fields.has(panel.x_field))) {
    panel.x_field = null; panel.y_fields = []; panel.group_field = null;
    autoConfigure(panel, data);
  }
  if (panel.group_field && !fields.has(panel.group_field)) panel.group_field = null;
}
async function loadPanelProfile(panel: any) {
  const state = panelState(panel);
  const sourceId = panel.source_file_id || selectedFile.value?.id;
  const inherited = !panel.source_file_id && !panel.source_sheet;
  const sheet = panel.source_sheet || (panel.source_file_id ? undefined : activeSheet.value || undefined);
  if (!sourceId) { state.profile = null; state.loading = false; state.error = ""; return; }
  const key = `${sourceId}:${sheet || ""}:${panel.chart_type}`;
  if (state.key && state.key !== key) state.resetFields = true;
  state.key = key;
  const epoch = ++state.epoch;
  if (inherited) {
    state.profile = profile.value;
    state.loading = Boolean(sourceId && !profile.value && !profileError.value);
    state.error = profileError.value;
    if (profile.value) { configurePanelFields(panel, profile.value, state.resetFields); state.resetFields = false; }
    return;
  }
  if (!sourceId) { state.profile = null; state.loading = false; state.error = "请先选择主图或面板数据源"; return; }
  state.loading = true; state.error = ""; state.profile = null;
  const cacheKey = JSON.stringify([sourceId, sheet || null]);
  try {
    let data = panelProfileCache.get(cacheKey);
    if (!data) {
      let request = panelProfileRequests.get(cacheKey);
      if (!request) {
        request = chartApi.profile(sourceId, sheet);
        panelProfileRequests.set(cacheKey, request);
        void request.finally(() => panelProfileRequests.delete(cacheKey)).catch(() => undefined);
      }
      data = await request;
      panelProfileCache.set(cacheKey, data);
    }
    if (epoch !== state.epoch || !spec.panels.includes(panel)) return;
    state.profile = data;
    configurePanelFields(panel, data, state.resetFields);
    state.resetFields = false;
  } catch {
    if (epoch === state.epoch) state.error = "面板数据读取失败，请选择有效的文件和工作表";
  } finally { if (epoch === state.epoch) state.loading = false; }
}
watch(() => [spec.chart_type, selectedFile.value?.id, activeSheet.value, profile.value, profileError.value,
  ...(spec.panels || []).map((p: any) => [p, p.source_file_id, p.source_sheet, p.chart_type])], () => {
  if (spec.chart_type === "multi") (spec.panels || []).forEach((p: any) => void loadPanelProfile(p));
});


const meta = computed(() => chartTypeMeta(spec.chart_type));
const fieldNames = computed(() => profile.value?.fields.map((f) => f.name) || []);
const numericFieldNames = computed(() => numericFieldsOf(profile.value?.fields || []));
const xOptions = computed(() => fieldNames.value);
const yOptions = computed(() => (meta.value.numericY ? numericFieldNames.value : fieldNames.value));
const typeGroups = computed(() => {
  const groups = ["基础图表", "科研统计", "多面板"];
  return groups.map((name) => ({ name, items: CHART_TYPES.filter((t) => t.group === name) }));
});
const previewSrc = computed(() => (previewChartId.value ? previewUrl(previewChartId.value, previewTs.value) : ""));
const previewHint = computed(() =>
  previewChartId.value
    ? `${typeLabel(renderedSpec.value?.chart_type || spec.chart_type)} · ${renderedSpec.value?.width_in}×${renderedSpec.value?.height_in} in · ${renderedSpec.value?.dpi} DPI（已生成）`
    : "尚未生成图表",
);
const activeThemePalette = computed(() => {
  const t = themes.value.find((x) => x.id === spec.theme_id);
  return (t?.config?.palette || ["#3B6E8F", "#7FA8A0", "#C7A17A", "#9A7FB3", "#C95B5B"]).slice(0, 8);
});
const singleY = computed({
  get: () => spec.y_fields[0] || "",
  set: (v: string) => (spec.y_fields = v ? [v] : []),
});
const previewRows = computed(() => {
  if (!profile.value) return [];
  return profile.value.preview_rows.map((row) => {
    const obj: Record<string, any> = {};
    profile.value!.preview_columns.forEach((c, i) => (obj[c] = row[i]));
    return obj;
  });
});

function typeLabel(t: string) {
  return CHART_TYPES.find((x) => x.value === t)?.label || t;
}

function seriesColor(idx: number) {
  return activeThemePalette.value[idx % activeThemePalette.value.length];
}

function openPanelTab(idx: number) {
  activePanel.value = idx;
  propTab.value = "panels";
}

function removeLayer(idx: number) {
  spec.y_fields.splice(idx, 1);
}

function addPanel() {
  spec.panels.push({
    chart_type: "bar",
    source_file_id: null, source_sheet: null, x_label: null, y_label: null, x_range: null, y_range: null, legend_show: null,
    x_field: fieldNames.value[0] || null,
    y_fields: numericFieldNames.value.slice(0, 1),
    group_field: null,
    title: "",
  });
  activePanel.value = spec.panels.length - 1;
}

function applySizePreset(key: string) {
  const preset = SIZE_PRESETS.find((p) => p.key === key);
  if (!preset) return;
  spec.width_in = preset.width;
  spec.height_in = preset.height;
}

function switchType(type: string) {
  spec.chart_type = type;
  if (type === "multi") {
    if (!spec.panels.length) {
      spec.panels = [
        { chart_type: "bar", x_field: null, y_fields: [], group_field: null, title: "" },
        { chart_type: "line", x_field: null, y_fields: [], group_field: null, title: "" },
      ];
    }
    propTab.value = "panels";
  }
  if (profile.value) autoConfigure(spec, profile.value);
}

async function loadFiles() {
  const all = await fileApi.list();
  dataFiles.value = all
    .filter((f) => /\.(csv|xlsx)$/i.test(f.original_name))
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
  if (!selectedFile.value && dataFiles.value.length) await selectDataFile(dataFiles.value[0]);
}

async function onUploaded(f: FileItem) {
  await loadFiles();
  const found = dataFiles.value.find((x) => x.id === f.id);
  if (found) await selectDataFile(found);
}

async function selectDataFile(f: FileItem) {
  const epoch = ++selectionEpoch;
  selectedFile.value = f;
  profile.value = null;
  profileError.value = "";
  activeSheet.value = "";
  try {
    const loaded = await chartApi.profile(f.id);
    if (epoch !== selectionEpoch) return;
    profile.value = loaded;
    activeSheet.value = loaded.active_sheet || "";
    spec.source_sheet = loaded.active_sheet;
    autoConfigure(spec, loaded);
  } catch {
    if (epoch === selectionEpoch) profileError.value = "数据文件无法解析，请检查数据或选择其他文件。已有图表预览仍保留。";
  }
}

async function switchSheet(sheet: string) {
  if (!selectedFile.value) return;
  const epoch = ++selectionEpoch;
  const sourceId = selectedFile.value.id;
  profile.value = null;
  profileError.value = "";
  try {
    const loaded = await chartApi.profile(sourceId, sheet);
    if (epoch !== selectionEpoch) return;
    profile.value = loaded;
    spec.source_sheet = sheet;
    activeSheet.value = sheet;
    autoConfigure(spec, loaded);
  } catch {
    if (epoch === selectionEpoch) profileError.value = "工作表无法解析，请选择其他工作表。";
  }
}

function buildSpec() {
  const s: any = JSON.parse(JSON.stringify(spec));
  s.source_sheet = activeSheet.value || null;
  const cleanRange = (r: any[]) => (r && r[0] !== null && r[1] !== null ? [Number(r[0]), Number(r[1])] : null);
  s.x_range = cleanRange(spec.x_range);
  s.y_range = cleanRange(spec.y_range);
  s.significance_pairs = (spec.significance_pairs || []).filter((p: any) => p.group1 && p.group2);
  if (s.chart_type !== "multi") {
    delete s.panels;
  } else {
    for (const p of s.panels) {
      p.y_fields = p.y_fields || [];
      p.source_file_id = p.source_file_id || null;
      p.source_sheet = p.source_sheet || null;
    }
  }
  return s;
}

function clientValidate() {
  const s = buildSpec();
  if (s.chart_type === "multi") {
    if (!s.panels.length) return "至少配置一个子图";
    const capacity: Record<string, number> = { "1x2": 2, "1x3": 3, "2x2": 4 };
    if (capacity[s.panel_layout] && s.panels.length > capacity[s.panel_layout]) return "子图数量超过所选布局容量";
    if (spec.panels.some((p: any) => panelState(p).loading)) return "面板数据正在读取，请稍候";
    if (spec.panels.some((p: any) => panelState(p).error || !panelProfile(p))) return "请修复各面板的数据源设置";
    for (const panel of s.panels) {
      for (const axis of ["x_range", "y_range"]) {
        const range = panel[axis];
        if (range != null && range.length && (range.length !== 2 || range.some((v: any) => typeof v !== "number" || !Number.isFinite(v)) || range[0] >= range[1])) return "面板坐标范围需满足最小值 < 最大值";
      }
    }
    if (s.panels.some((p: any) => !p.y_fields.length && p.chart_type !== "heatmap")) return "每个子图至少选择一个 Y 字段";
    return "";
  }
  if (meta.value.yMode !== "none" && !s.y_fields.length) return "请至少选择一个 Y 轴字段";
  if (["roc", "pr", "confusion", "survival"].includes(s.chart_type) && !s.x_field) return "请选择真值 / 时间字段";
  if (s.chart_type === "scatter" && !s.x_field) return "散点图需要选择 X 字段";
  if (s.chart_type === "correlation" && s.y_fields.length < 2) return "相关性矩阵至少需要两个数值字段";
  if (s.chart_type === "heatmap" && (!s.y_fields || !s.y_fields.length)) return "热力图请选择数值列";
  return "";
}

async function generate() {
  if (!selectedFile.value || !profile.value || generating.value) return;
  const invalid = clientValidate();
  if (invalid) { ElMessage.warning(invalid); return; }
  const epoch = selectionEpoch;
  const sourceId = selectedFile.value.id;
  const chartId = editingId.value;
  const payload = buildSpec();
  const fingerprint = JSON.stringify({ file: sourceId, spec: payload });
  generating.value = true;
  currentJob.value = { id: "", status: "QUEUED", progress: 0 } as JobInfo;
  try {
    const job = chartId
      ? (await chartApi.update(chartId, payload, sourceId)).job
      : (await chartApi.generate({ source_file_id: sourceId, spec: payload })).job;
    if (epoch === selectionEpoch) currentJob.value = job;
    const done = await pollJob(job.id, (j) => { if (epoch === selectionEpoch) currentJob.value = j; });
    await loadCharts();
    if (epoch !== selectionEpoch) return;
    if (done.status !== "SUCCEEDED") { ElMessage.error(done.error_message || "图表渲染失败"); return; }
    editingId.value = done.result_data.chart_id;
    previewChartId.value = done.result_data.chart_id;
    previewTs.value = Date.now();
    renderedSpec.value = payload;
    renderedFingerprint.value = fingerprint;
    lastWarnings.value = done.result_data.warnings || [];
    renderMetadata.value = done.result_data.render_metadata || {};
    ElMessage.success("图表已生成");
  } finally { generating.value = false; }
}

async function openChart(c: ChartInfo) {
  if (!await confirmChartDiscard()) return;
  const epoch = ++selectionEpoch;
  panelStates.clear();
  editingId.value = c.id;
  previewChartId.value = c.id;
  previewTs.value = Date.now();
  lastWarnings.value = c.render_warnings || [];
  renderMetadata.value = c.render_metadata || {};
  profile.value = null;
  selectedFile.value = null;
  profileError.value = "";
  const conf = JSON.parse(JSON.stringify(c.chart_config || {}));
  Object.assign(spec, defaultSpec(c.theme_id || "nature"), conf, {
    x_range: conf.x_range || [null, null], y_range: conf.y_range || [null, null],
  });
  renderedSpec.value = conf;
  activeSheet.value = conf.source_sheet || "";
  renderedFingerprint.value = JSON.stringify({ file: c.source_file_id, spec: buildSpec() });
  try {
    const source = dataFiles.value.find((f) => f.id === c.source_file_id) || await fileApi.get(c.source_file_id);
    if (epoch !== selectionEpoch) return;
    selectedFile.value = source;
    const loaded = await chartApi.profile(source.id, conf.source_sheet || undefined);
    if (epoch !== selectionEpoch) return;
    profile.value = loaded;
    activeSheet.value = loaded.active_sheet || "";
  } catch {
    if (epoch === selectionEpoch) profileError.value = "原数据暂不可用；可查看和导出已生成版本，或重新选择数据源。";
  }
}

async function newChart() {
  if (!await confirmChartDiscard()) return;
  selectionEpoch++;
  panelStates.clear();
  renderedSpec.value = null;
  renderedFingerprint.value = "";
  renderMetadata.value = {};
  currentJob.value = null;
  editingId.value = "";
  previewChartId.value = "";
  lastWarnings.value = [];
  const keepSheet = activeSheet.value;
  Object.assign(spec, defaultSpec());
  spec.source_sheet = keepSheet || null;
  if (profile.value) autoConfigure(spec, profile.value);
  propTab.value = "data";
}

async function loadCharts() {
  charts.value = await chartApi.list();
}

async function exportChart(format: "svg" | "png" | "pdf" | "tiff") {
  if (!previewChartId.value) return;
  const res = await chartApi.exportFile(previewChartId.value, format);
  await downloadFile(res.file_id, res.file_name);
  ElMessage.success(`${format.toUpperCase()} 已开始下载`);
}

async function quickExport(c: ChartInfo, format: "svg" | "png") {
  const res = await chartApi.exportFile(c.id, format);
  await downloadFile(res.file_id, res.file_name);
}

async function removeChart(c: ChartInfo) {
  try {
    await ElMessageBox.confirm(`确认删除图表「${c.chart_name}」？对应导出文件会一并删除。`, "删除图表", { type: "warning" });
  } catch {
    return;
  }
  await chartApi.remove(c.id);
  if (previewChartId.value === c.id) {
    previewChartId.value = "";
    editingId.value = "";
    renderedSpec.value = null;
    renderedFingerprint.value = "";
    renderMetadata.value = {};
  }
  ElMessage.success("图表已删除");
  await loadCharts();
}

async function loadThemes() {
  themes.value = await chartApi.themes();
  if (!themes.value.find((t) => t.id === spec.theme_id)) {
    spec.theme_id = themes.value[0]?.id || "nature";
  }
}

onMounted(async () => {
  window.addEventListener("beforeunload", beforeChartUnload);
  await Promise.allSettled([loadFiles(), loadCharts(), loadThemes()]);
});
</script>

<style scoped>
.chart-workbench {
  display: grid;
  grid-template-columns: 220px minmax(320px, 1fr) 310px;
  gap: 12px;
  align-items: start;
}
.left-col, .right-col { position: sticky; top: 0; max-height: calc(100vh - 160px); overflow: auto; }
@media (max-width: 1250px) {
  .chart-workbench { grid-template-columns: 180px minmax(280px, 1fr) 280px; gap: 8px; }
}
@media (max-width: 1050px) {
  .chart-workbench { grid-template-columns: minmax(0, 1fr); }
  .left-col, .right-col { position: static; max-height: none; }
  .center-col { order: -1; }
}

.type-group + .type-group {
  margin-top: 8px;
}

.type-group-title {
  font-size: 11px;
  color: var(--dl-text-secondary);
  margin: 6px 0 4px;
}

.type-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
}

.type-card {
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 8px 4px;
  text-align: center;
  cursor: pointer;
  color: var(--dl-text-secondary);
  transition: border-color var(--dl-motion-fast), background-color var(--dl-motion-fast), color var(--dl-motion-fast), transform var(--dl-motion-fast);
}

.type-card:hover {
  border-color: var(--el-color-primary-light-5);
}

.type-card:active { transform: scale(0.97); }
.type-card:focus-visible { outline: 3px solid var(--dl-state-focus); outline-offset: 2px; }

.type-card.active {
  border-color: var(--dl-primary);
  background: var(--dl-state-hover);
  color: var(--dl-primary);
}

.type-card .tname {
  font-size: 11px;
  margin-top: 3px;
  color: var(--dl-dark);
  white-space: nowrap;
}

.layer-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 4px;
  border-bottom: 1px dashed var(--dl-border);
  font-size: 12px;
}

.layer-row:last-child {
  border-bottom: none;
}

.layer-swatch {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  flex: none;
}

.layer-badge {
  width: 20px;
  height: 20px;
  border-radius: 5px;
  background: var(--dl-primary);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
}

.layer-name {
  flex: 1;
  word-break: break-all;
}

.layer-remove {
  cursor: pointer;
  color: var(--dl-text-secondary);
}

.layer-remove:hover {
  color: var(--dl-danger);
}

.layer-arrow {
  color: var(--dl-text-secondary);
}

.saved-actions {
  display: flex;
  gap: 2px;
  margin-top: 2px;
}

.figure-card {
  padding: 12px;
}

.figure-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}

.name-input {
  width: 200px;
  max-width: 100%;
}

.title-input {
  width: 220px;
  max-width: 100%;
}

.meta-chip {
  font-size: 11px;
  color: var(--dl-text-secondary);
  background: var(--dl-bg);
  border: 1px solid var(--dl-border);
  padding: 3px 8px;
  border-radius: 999px;
}

.figure-foot {
  margin-top: 10px;
}

.warn-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.field-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 5px 8px;
  font-size: 12px;
  background: var(--dl-card);
}

.field-chip .fname {
  font-weight: 600;
  color: var(--dl-dark);
}

.field-chip .missing {
  color: var(--dl-warning);
  font-size: 11px;
}

.property-card {
  padding: 6px 14px 14px;
  max-height: calc(100vh - 150px);
  overflow: auto;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 10px;
}

.range-row {
  display: flex;
  gap: 6px;
  width: 100%;
}

.range-row :deep(.el-input-number) {
  width: 100%;
}

.switch-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
  font-size: 12px;
  color: var(--dl-text);
}

.switch-grid label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.theme-swatches {
  display: flex;
  gap: 4px;
  margin: -6px 0 10px;
}

.theme-swatches span {
  width: 22px;
  height: 10px;
  border-radius: 3px;
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.hint-box {
  font-size: 12px;
  color: var(--dl-text-secondary);
  background: var(--dl-bg);
  border: 1px dashed var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 8px 10px;
  line-height: 1.7;
}

.sig-row {
  display: flex;
  gap: 6px;
  align-items: center;
  margin-bottom: 6px;
}

.panel-card {
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 8px 10px;
  margin-bottom: 8px;
  cursor: pointer;
}

.panel-card:focus-visible { outline: 3px solid var(--dl-state-focus); outline-offset: 2px; }

.render-metadata { margin-top:10px; border-top:1px solid var(--dl-border); padding-top:8px; }
.render-metadata summary { cursor:pointer; color:var(--dl-text-secondary); font-size:12px; }

.panel-card .form-grid { grid-template-columns: minmax(0, 1fr); }
.panel-full-width { grid-column: 1 / -1; }
.panel-range-inputs { display:flex; align-items:center; gap:4px; margin-top:6px; width:100%; }
.panel-range-inputs :deep(.el-input-number) { min-width:0; width:calc((100% - 20px) / 2); }

.panel-card.active {
  border-color: var(--dl-primary);
  background: var(--dl-state-hover);
  box-shadow: inset 3px 0 0 var(--dl-primary);
}

.panel-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.export-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
}
</style>
