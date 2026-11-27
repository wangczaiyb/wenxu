# 第三方依赖与素材

文序依赖Vue、Vite、Element Plus、ECharts、Vue Flow、Dagre、JSZip、FastAPI、SQLAlchemy、Matplotlib等项目，版本见前端锁文件、后端依赖声明和约束快照。安装包保留各自上游许可证。

## 随源码提供的SheetJS

- 文件：`frontend/public/vendor/xlsx.full.min.js`。
- 来源：[SheetJS Community Edition](https://github.com/SheetJS/sheetjs)。
- 保留原始版权头，用于浏览器模式Excel解析。
- [Apache License 2.0副本](../frontend/public/vendor/SheetJS-LICENSE.txt)随库分发；不为整个文序项目指定许可证。

## 容器字体

Render Docker 镜像通过 Debian 官方包安装 DejaVu 与文泉驿正黑字体，用于跨平台绘图和 PDF 中文嵌入。字体由各自上游许可证约束，系统包保留版权和许可证于镜像 `/usr/share/doc/`；不复制 Windows 商业字体进入镜像。

## 设计参考

论文配图设计研究参考[CCF-Figure](https://github.com/Deepshare-Official/CCF-Figure)与[academic-figure-generator](https://github.com/LigphiDonk/academic-figure-generator)。参考图、来源与MIT声明见[设计研究说明](figure-studio/references/THIRD_PARTY_NOTICES.md)。参考图不作为文序的模型生成结果或产品内素材。

## 品牌和截图

品牌资源位于`frontend/public/branding/`。AI设计候选保留生成记录，不能仅凭生成结果认定商标唯一性或注册可用性。

`docs/manual/images/`截图来自隔离程序，使用合成输入和专用测试账号，不代表已有生产客户或真实实验发现。`docs/manual/examples/`仅用于教学和核验，不应作为科研证据。
