# peter_tingle — 可视化操作示例（Agent）

面向 Agent：用户要**看图、看流程、可视化操作**时怎么做。

完整交互界面见 **`agent/guide.html`**（非 Markdown）。

---

## 示例 1：打开可视化指南

**用户**：「我想可视化看一下流程」「打开流程图」「有没有网页版说明」

**Agent 动作**：

1. 回复：可视化指南在 `agent/guide.html`  
2. 终端执行（按系统）：

```bash
# Mac
open agent/guide.html

# Windows (cmd)
start agent\guide.html
```

3. 说明页内可切换：总流程、两大用法、文档地图、适用场景、常用指令

**验收**：用户浏览器打开本地 HTML，可见「peter_tingle」标题与标签导航。

---

## 示例 2：启用 skill 时顺带提示

**用户**：「调用peter_tingle」（首次使用、表示不熟悉流程）

**Agent 动作**（开场白**第 4、5 步**，每次调用均须输出）：

> 需要看图可说 **打开可视化指南**。

> 首次使用建议浏览根目录 **`README.md`**（许可与总览）；日常写作请打开 **`用户请点这里/`**。

若用户随后说「打开可视化指南」，再执行示例 1 打开 `agent/guide.html`。

---

## 示例 3：用户找不到文件

**用户**：「guide 在哪」

**Agent 动作**：

- 路径：`peter_tingle/agent/guide.html`  
- 与 `SKILL.md` 同目录；安装 skill 时会一并复制到 `.cursor/skills/peter_tingle/`，但**请优先打开工作区** `agent/guide.html`（与 `用户请点这里/` 同步）

---

## 不要做的

| 不要 | 原因 |
|------|------|
| 引导 localhost / npm run dev | 本 skill 无 Web 后端 |
| 用 Markdown 长文替代打开 guide.html | 用户明确要求可视化 |
| 修改 guide.html 除非用户要求 | 默认只打开浏览 |
