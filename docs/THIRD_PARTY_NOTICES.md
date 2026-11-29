# 第三方组件说明

文序使用 Vue、Vite、Element Plus、ECharts、Vue Flow、Dagre、JSZip、FastAPI、SQLAlchemy、Matplotlib、NumPy、SciPy、python-docx、ReportLab 等组件。版本见前端锁文件与后端依赖约束；组件保留各自许可证。

## SheetJS

浏览器Excel解析组件为 `frontend/public/vendor/xlsx.full.min.js`，来源为 [SheetJS Community Edition](https://github.com/SheetJS/sheetjs)，保留原始版权头。随源码的 [Apache License 2.0](../frontend/public/vendor/SheetJS-LICENSE.txt) 适用于该组件，不为整个文序项目指定许可证。

## Windows 运行环境

Windows安装包使用 [CPython官方嵌入式分发](https://www.python.org/)，在 `python` 目录保留Python许可证。Python库各自的 `.dist-info` 目录保留许可证。安装包不包含Windows系统商业字体，运行时使用本机可用字体。

## 设计参考

论文配图的信息组织参考 [CCF-Figure](https://github.com/Deepshare-Official/CCF-Figure) 与 [academic-figure-generator](https://github.com/LigphiDonk/academic-figure-generator)。本仓库不再分发设计研究参考图，未引入这些仓库的可执行代码或配置。
