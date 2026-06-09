# peter_tingle — 可视化指南（Agent 索引）

> **用户要可视化操作时，打开 `agent/guide.html`**，不要用本文件替代网页。

## 触发语

用户说以下任一意图时，**直接调取可视化指南**：

- 「可视化」「可视化操作」「打开可视化指南」
- 「流程图」「看图示」「网页版说明」
- 「guide」「打开 guide」

## Agent 必做

1. 告知路径：**`agent/guide.html`**（工作区根目录下）  
2. **帮用户打开**：  
   - Mac：`open agent/guide.html`  
   - Windows：`start agent\guide.html`  
   - Linux：`xdg-open agent/guide.html`  
3. 若终端打开失败，提示用户在访达 / 资源管理器中**双击** `agent/guide.html`，或用浏览器打开  
4. 简要说明页内五个标签：**总流程 · 两大用法 · 文档地图 · 适用场景 · 常用指令**

## 文件说明

| 文件 | 作用 |
|------|------|
| **`agent/guide.html`** | 自包含可视化网页（**主文件**） |
| `agent/reference.md` | 本索引，供 Agent 检索 |
| `agent/examples.md` | 可视化调用示例 |
| `agent/scripts/export_document.py` | Markdown → Word（原生脚注）/ PDF |
| `agent/scripts/build_citation_index.py` | 被引用文献按作者归集 → `索引.md` |
| `agent/formats/` | 内置导出格式（AGLC4、GB/T 7714、APA 7、MLA 9、多语言等） |

无需 localhost，无需 npm。
