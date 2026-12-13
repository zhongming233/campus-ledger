# 交接记录

- 更新时间：2026-12-13
- 更新者（工具 + 模型）：Claude Code 2.1.346 + deepseek-v4-pro[1m]
- 分支和所基于的提交：main @ 35f298a

## 1. 现在做到哪

- 任务 1–3 已完成：仓库、虚拟环境、`docs/spec.md`、`docs/plan.md`、`AGENTS.md`、`CLAUDE.md`、
  `docs/HANDOFF.md`、`.claude/skills/handoff/SKILL.md` 全部就位。
- `docs/spec.md` 与 `docs/plan.md` 已统一换成附录 A 参考版本（提交 a27defa）。
- 现有代码是 2026-12-09 一次性生成的完整实现（8 个命令 + 交互式菜单）。
  2026-12-12 已按参考文档做了一次对齐（提交 35f298a）：包名 `campus_ledger` → `ledger`、
  默认库改为 `./ledger.db`、支持 `--db` 与 `LEDGER_DB`、错误退出码统一为 2。
- 测试现状：`27 passed`。
- 尚未开始任务 4（开发循环：里程碑 M1）。

## 2. 下一步（按顺序，写到能直接照做）

1. 建分支：`git switch -c feat/add-list`
2. 做 1.1：把金额解析（元/分换算、非法输入报错）抽成 `ledger/money.py`，
   把建表、插入、查询抽成 `ledger/store.py`。现有实现分散在 `ledger/util.py`、
   `ledger/db.py`、`ledger/repository.py`，属于"拆分重构"而不是从零写。
3. 跑 `.\.venv\Scripts\python.exe -m pytest -q`，确认仍是 `27 passed`，再提交这一小任务。
4. 做 1.2 `add` 命令、1.3 `list` 命令（默认最近 10 条），每个小任务单独提交。
5. 之后依次 M2（`feat/stats`）、M3（`feat/export`），每完成一个里程碑合并回 main。

## 3. 怎么验证

- 全部测试：`.\.venv\Scripts\python.exe -m pytest -q`，预期 `27 passed`。
- 命令行冒烟：`ledger --db demo.db add 12.5 午饭 -c 餐饮` → `ledger --db demo.db list` → `ledger --db demo.db stats`。
- 错误分支：`ledger --db demo.db add -5 测试 -c 餐饮` 应输出「错误：金额必须是非负数」且退出码为 2
  （PowerShell 里用 `$LASTEXITCODE` 查看）。

## 4. 已定的决定（不要推翻，有异议先问）

- 包名统一用 `ledger`。早期实现叫 `campus_ledger`，2026-12-12 按参考文档改名，
  旧提交可在 `legacy/agent-code-20261209` 分支查看。
- 数据库默认 `./ledger.db`，优先级为 `--db 路径` > 环境变量 `LEDGER_DB` > `./ledger.db`。
  早期实现存在用户主目录 `~/.campus-ledger/ledger.db`，已按参考文档调整。
- 错误退出码统一为 2；错误信息写 stderr，以「错误：」开头。成功退出码为 0。
- 保留参考文档未描述的扩展命令：`edit`、`rm`、`accounts`、`categories` 与无参数交互式菜单。

## 5. 试过但不行的方法

- 用移动加速器（`127.0.0.1:8888`）当 HTTP 代理访问 GitHub：该端口不是标准 HTTP 代理，
  `CONNECT github.com:443` 会被立即中止，`git push` 仍然报 `Recv failure: Connection was reset`。
  改为 SSH 走 `ssh.github.com:443`（写在 `~/.ssh/config` 里）后推送成功。
- 直接用 HTTPS 远端 `https://github.com/...` 推送：连接被重置，原因同上。
- 粘贴手册里的 Markdown 到记事本：会把 `#`、`-`、`---` 转义成 `\#`、`\-`、`\---`，
  导致 frontmatter 失效、Skill 描述丢失。改为用编辑器直接打开文件写入。

## 6. 已知问题

- 现有实现比参考文档功能多，目录结构（`repository.py`/`util.py`）与参考 plan 的
  `money.py`/`store.py` 不一致，需要在 M1 里拆分对齐。
- 提交历史中代码是一次性写入的（2026-12-09 11:31–11:34），缺少按小任务的提交记录，
  M1–M3 需要补齐这类证据。
- `docs/plan.md` 用的参考版本里勾选框已是全部 `[x]`，开工前应改回 `[ ]`，
  否则看不出推进顺序。

## 7. 待确认的事

- `docs/plan.md` 的勾选框是否改回 `[ ]`（推荐改）。
- M1 的 1.1 按"拆分重构"处理（推荐），还是跳过后从 1.2 开始。
- 参考文档未描述的扩展命令是否长期保留（当前决定：保留，报告里说明）。
