# peter_tingle 工作区

- **用户常看**：`用户请点这里/`（文献、约束、中英文草稿，**全部为 Markdown**）
- **Agent Skill**：`.claude/skills/peter_tingle/SKILL.md`（安装后）；源文件在 `agent/SKILL.md`
- **总览与许可**：根目录 `README.md`

用户说 **「调用peter_tingle」** 时加载 Skill，按五步流程协助写作。

**五步**：①上传文献 → ②确定约束 → ③中文草稿（可选）→ ④外文草稿 → ⑤确认续写。  
**被引用文献**：`用户请点这里/被引用文献/`（原文+位置，按作者归集；`build_citation_index.py build`）。

**Markdown**：写作约束、草稿、文风存档均为 `.md`；文献合集另支持 PDF、Word、`.txt`。Skill 本身为 `SKILL.md`（通用 Agent Skills 格式）。
