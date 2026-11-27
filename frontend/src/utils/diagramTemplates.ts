export interface TemplateNode {
  id: string;
  type: string;
  label: string;
  subtitle?: string;
}

export interface TemplateEdge {
  id: string;
  source: string;
  target: string;
  label?: string;
  arrow?: "end" | "both" | "none";
  dashed?: boolean;
}

export interface DiagramTemplate {
  id: string;
  name: string;
  description: string;
  theme: "academic" | "engineering" | "minimal";
  direction: "TB" | "LR" | "BT" | "RL";
  nodes: TemplateNode[];
  edges: TemplateEdge[];
}

const edge = (source: string, target: string, label = "", extra: Partial<TemplateEdge> = {}): TemplateEdge => ({
  id: `e-${source}-${target}-${label || "x"}`,
  source,
  target,
  label,
  arrow: "end",
  ...extra,
});

export const DIAGRAM_TEMPLATES: DiagramTemplate[] = [
  {
    id: "research-route",
    name: "科研技术路线图",
    description: "研究问题 → 数据 → 建模 → 验证 → 成果（论文插图）",
    theme: "academic",
    direction: "TB",
    nodes: [
      { id: "start", type: "start", label: "研究问题" },
      { id: "input", type: "input", label: "文献调研与数据采集" },
      { id: "clean", type: "process", label: "数据预处理与质量控制" },
      { id: "quality", type: "decision", label: "数据质量合格？" },
      { id: "model", type: "model", label: "特征构建与建模验证" },
      { id: "result", type: "decision", label: "结果显著？" },
      { id: "output", type: "output", label: "论文写作与成果输出" },
    ],
    edges: [
      edge("start", "input"),
      edge("input", "clean"),
      edge("clean", "quality"),
      edge("quality", "model", "是"),
      edge("quality", "input", "否：补充数据"),
      edge("model", "result"),
      edge("result", "output", "是"),
      edge("result", "model", "否：调参", { dashed: true }),
    ],
  },
  {
    id: "algorithm-flow",
    name: "算法执行流程图",
    description: "初始化 → 迭代 → 收敛判断 → 输出（极简风格）",
    theme: "minimal",
    direction: "TB",
    nodes: [
      { id: "start", type: "start", label: "开始" },
      { id: "input", type: "input", label: "输入数据 / 参数" },
      { id: "init", type: "process", label: "初始化状态与超参数" },
      { id: "iterate", type: "process", label: "迭代计算与参数更新" },
      { id: "check", type: "decision", label: "满足收敛条件？" },
      { id: "output", type: "output", label: "输出最优结果" },
      { id: "end", type: "end", label: "结束" },
    ],
    edges: [
      edge("start", "input"),
      edge("input", "init"),
      edge("init", "iterate"),
      edge("iterate", "check"),
      edge("check", "output", "是"),
      edge("check", "iterate", "否：继续迭代"),
      edge("output", "end"),
    ],
  },
  {
    id: "ai-architecture",
    name: "AI 系统架构图",
    description: "数据接入 → 特征服务 → 训练 / 推理 → 接口输出",
    theme: "engineering",
    direction: "LR",
    nodes: [
      { id: "data", type: "input", label: "数据接入", subtitle: "Batch / Stream" },
      { id: "feature", type: "service", label: "特征服务", subtitle: "Feature Store" },
      { id: "train", type: "model", label: "训练服务", subtitle: "Training Pipeline" },
      { id: "dk", type: "database", label: "模型与特征库" },
      { id: "infer", type: "model", label: "推理服务", subtitle: "Online Serving" },
      { id: "api", type: "output", label: "API / 业务输出" },
      { id: "monitor", type: "service", label: "监控与告警", subtitle: "Metrics / Logs" },
    ],
    edges: [
      edge("data", "feature"),
      edge("feature", "train"),
      edge("train", "dk", "写入", { arrow: "both" }),
      edge("dk", "infer", "加载", { arrow: "both" }),
      edge("infer", "api"),
      edge("train", "monitor", "指标", { dashed: true, arrow: "none" }),
    ],
  },
  {
    id: "software-architecture",
    name: "软件系统架构图",
    description: "客户端 → 网关 → 业务服务 → 数据库 / 缓存",
    theme: "engineering",
    direction: "TB",
    nodes: [
      { id: "client", type: "input", label: "客户端", subtitle: "Web / Mobile" },
      { id: "gateway", type: "service", label: "API 网关", subtitle: "Auth / Rate Limit" },
      { id: "user", type: "service", label: "用户服务" },
      { id: "biz", type: "service", label: "业务服务" },
      { id: "db", type: "database", label: "PostgreSQL" },
      { id: "cache", type: "database", label: "Redis 缓存" },
      { id: "monitor", type: "service", label: "监控与日志" },
    ],
    edges: [
      edge("client", "gateway", "HTTPS"),
      edge("gateway", "user"),
      edge("gateway", "biz"),
      edge("user", "db", "读写", { arrow: "both" }),
      edge("biz", "db", "读写", { arrow: "both" }),
      edge("biz", "cache", "缓存", { arrow: "both" }),
      edge("gateway", "monitor", "Trace", { dashed: true, arrow: "none" }),
    ],
  },
  {
    id: "data-pipeline",
    name: "数据处理流程图",
    description: "原始数据 → 清洗 → 变换 → 聚合 → 特征表",
    theme: "minimal",
    direction: "LR",
    nodes: [
      { id: "raw", type: "input", label: "原始数据" },
      { id: "clean", type: "process", label: "缺失值与异常值清洗" },
      { id: "transform", type: "process", label: "标准化 / 编码变换" },
      { id: "missing", type: "decision", label: "缺失率 > 5%？" },
      { id: "drop", type: "process", label: "插补或剔除" },
      { id: "aggregate", type: "process", label: "分组聚合与特征拼接" },
      { id: "output", type: "output", label: "特征表" },
    ],
    edges: [
      edge("raw", "clean"),
      edge("clean", "transform"),
      edge("transform", "missing"),
      edge("missing", "drop", "是"),
      edge("drop", "aggregate"),
      edge("missing", "aggregate", "否"),
      edge("aggregate", "output"),
    ],
  },
  {
    id: "experiment-design",
    name: "实验设计流程图",
    description: "假设 → 样本设计 → 随机分组 → 正式实验 → 结论",
    theme: "academic",
    direction: "TB",
    nodes: [
      { id: "start", type: "start", label: "研究假设" },
      { id: "design", type: "process", label: "样本量与检验效能计算" },
      { id: "random", type: "process", label: "随机分组与盲法设计" },
      { id: "pilot", type: "decision", label: "预实验通过？" },
      { id: "formal", type: "process", label: "正式实验与数据采集" },
      { id: "stats", type: "process", label: "统计分析" },
      { id: "output", type: "output", label: "结论与报告" },
    ],
    edges: [
      edge("start", "design"),
      edge("design", "random"),
      edge("random", "pilot"),
      edge("pilot", "formal", "是"),
      edge("pilot", "design", "否：调整设计"),
      edge("formal", "stats"),
      edge("stats", "output"),
    ],
  },
  {
    id: "model-training",
    name: "模型训练流程图",
    description: "数据划分 → 训练迭代 → 收敛判断 → 模型保存",
    theme: "engineering",
    direction: "LR",
    nodes: [
      { id: "data", type: "input", label: "训练数据" },
      { id: "split", type: "process", label: "训练 / 验证划分" },
      { id: "init", type: "model", label: "模型初始化" },
      { id: "forward", type: "model", label: "前向 / 反向传播" },
      { id: "converge", type: "decision", label: "验证损失收敛？" },
      { id: "save", type: "output", label: "保存模型与指标" },
      { id: "end", type: "end", label: "结束" },
    ],
    edges: [
      edge("data", "split"),
      edge("split", "init"),
      edge("init", "forward"),
      edge("forward", "converge"),
      edge("converge", "save", "是"),
      edge("converge", "forward", "否：继续训练"),
      edge("save", "end"),
    ],
  },
  {
    id: "business-flow",
    name: "业务流程图",
    description: "申请 → 审核 → 处理 → 通知 / 退回",
    theme: "engineering",
    direction: "TB",
    nodes: [
      { id: "start", type: "start", label: "用户申请" },
      { id: "input", type: "input", label: "提交材料" },
      { id: "review", type: "decision", label: "审核通过？" },
      { id: "reject", type: "output", label: "退回修改" },
      { id: "process", type: "process", label: "业务处理" },
      { id: "notify", type: "output", label: "结果通知" },
      { id: "end", type: "end", label: "结束" },
    ],
    edges: [
      edge("start", "input"),
      edge("input", "review"),
      edge("review", "process", "是"),
      edge("review", "reject", "否"),
      edge("reject", "input", "重新提交", { dashed: true }),
      edge("process", "notify"),
      edge("notify", "end"),
    ],
  },
];

export function templateById(id: string): DiagramTemplate | undefined {
  return DIAGRAM_TEMPLATES.find((t) => t.id === id);
}