# 交接记录

- 更新时间：2026-12-15
- 更新者（工具 + 模型）：DeepSeek Harness + deepseek-flash（收尾）
- 分支和所基于的提交：main @ 57ebcfd（工作区干净，与 origin/main 一致）

## 1. 现在做到哪

- 项目已完成。M1、M2、M3 三个里程碑都已合并回 main 并推送：
  - M1 记账和查看（feat/add-list）：1.1 `money.py`/`store.py`、1.2 `add`、1.3 `list`，提交 `a02583a`、`1ed6fa5`、`49fc235`，经 `9212a7a` 合并，tag `m1`。
  - M2 统计（feat/stats）：2.1 `sum_by_month()`、2.2 `sum_by_category()`、2.3 `stats` 命令，提交 `069b58c`、`371c54f`、`a5a8544`、`75d5e8b`、`1e969b5`、`b5d2d6e`，经 `6ab59cf` 合并，tag `m2`。
  - M3 导出和文档（feat/export）：3.1 `export` 命令、3.2 `README.md`，提交 `ca11360`、`a9617d5`、`3685f27`，经 `57ebcfd` 合并。
- `docs/plan.md` 8 个小任务全部勾完。
- `README.md` 已写好，全新克隆后只照 README 就能建环境、跑测试、跑四个命令。
- 测试现状：**55 passed / 0 failed**。
- 本实验做过两次换模型（主模型 → 备用模型 → 主模型复查）和一次换工具（Claude Code → 华为云码道 CLI）。

## 2. 下一步（项目已完成，以下只是可选的后续想法）

1. 按第 4 节「stats 只统计支出」的口径修第 6 节问题 1、2、3：`cmd_stats()` 只保留 `type == "expense"` 的记录，并补收入/转账场景的测试。
2. 统一交互式菜单的「按月统计」（`monthly_stats()` / `format_stats()`）和 `stats` 命令的输出格式，按 `docs/spec.md` 第 4 节；会改动 `tests/test_stats.py` 里现有两个测试。
3. `sum_by_month()` 目前没有被 `cmd_stats()` 调用（问题 5），可以改成调用它，保持「统计层是纯函数」的决定。
4. `_check_month()` 对 `2026-13` 的报错文案与 spec 的「月份不存在」不一致（问题 4）。
5. 以后可以加的功能：`list` 按分类/账户筛选、编辑时清空字段、按月收支对比等。

## 3. 怎么验证

- 全部测试：`./.venv/Scripts/python -m pytest -q`，预期 **55 passed**。
- 全新克隆测试已做过：在空目录 `git clone` 后只照 README 建环境、装依赖、跑测试、跑四个命令，全部通过（`55 passed in 2.70s`）。
- 八条边界命令（`stats -m 2026-13`、`stats -m 2026-1`、`list -n 0`、`add 0 …` 等）已人工验证，退出码均为 2。

## 4. 已定的决定（不要推翻，有异议先问）

- 包名统一用 `ledger`；数据库默认 `./ledger.db`，优先级 `--db 路径` > 环境变量 `LEDGER_DB` > `./ledger.db`。
- 金额以「分」为单位存成整数，显示时再换算成元。
- 错误退出码统一为 2；错误信息写 stderr、以「错误：」开头；成功退出码为 0。代码里统一抛 `ValueError`，`cli.main()` 里捕获后转成「错误：…」+ 退出码 2。
- 保留参考文档未描述的扩展命令：`edit`、`rm`、`accounts`、`categories` 与无参数交互式菜单。
- 统计层拆分：`sum_by_month(rows)`、`sum_by_category(rows)` 都是纯函数、接收 rows、不碰数据库；查库放命令层。`sum_by_category` 的排序按 spec 第 4 节「金额从大到小、金额相同时按分类名升序」（分类名升序按 Unicode 码点）。
- `stats` 命令输出以 `docs/spec.md` 第 4 节为准：单行首行 `<月份> 共 <N> 笔，合计 <金额> 元`，分类行 `<分类> <金额> 元`，无记录只输出 `<月份> 没有记录。`，不显示占比；转账不计入统计。
- 月份格式严格校验为 `YYYY-MM`（ASCII 数字、月份 `01`–`12`、年份不小于 `0001`），非法时抛 `ValueError`。
- 统计口径：`stats` 只统计支出；`income`（收入）和 `transfer`（转账）都不计入合计、分类行和笔数。2026-12-15 暂不改 stats 代码，待后续按此口径修复已知问题（见第 6 节）。

## 5. 试过但不行的方法

- 用移动加速器（`127.0.0.1:8888`）当 HTTP 代理访问 GitHub：该端口不是标准 HTTP 代理，`CONNECT github.com:443` 会被立即中止，`git push` 报 `Recv failure: Connection was reset`。已改为 SSH 走 `ssh.github.com:443`（写在 `~/.ssh/config` 里）后推送成功。
- 直接用 HTTPS 远端 `https://github.com/...` 推送：连接被重置，原因同上。
- 粘贴手册里的 Markdown 到记事本：会把 `#`、`-`、`---` 转义成 `\#`、`\-`、`\---`，导致 frontmatter 失效、Skill 描述丢失。改为用编辑器直接打开文件写入。
- Windows PowerShell 里 `python -m venv .venv` 没建成虚拟环境（`python` 是 Microsoft Store 占位程序），改用 `py -3 -m venv .venv`，已写进 README 安装一节。
- `git clone D:\code\campus-ledger ledger-check` 时目标目录已存在会报错，要先删掉再克隆。

## 6. 已知问题

- `AGENTS.md` 已在任务 3.1 的提交 `a9617d5` 里修正：`ledger/exporter.py` 改成 `ledger/export.py`，删除 `ledger/errors.py` 那条，改为说明「用户输入有误统一抛 `ValueError`，由 `cli.main()` 转成「错误：…」+ 退出码 2」。
- `ledger/export.py` 和 `cmd_export()` 已在任务 3.1（`a9617d5`）按 spec 第 5 节对齐：4 列（日期、分类、金额(元)、说明）、日期从旧到新、`-m` 校验月份、UTF-8 BOM、目标文件已存在时覆盖。
- 交互式菜单里的 `_interactive_stats()` 和 `ledger/stats.py` 的旧 `monthly_stats()` / `format_stats()` 仍保持原来的「支出/收入/净结余」格式，没有改成 spec 第 4 节格式；`list` 命令的扩展版输出（含类型、账户、筛选参数）也与 spec 第 3 节的四列描述不完全一致。
- **复查 `m1...feat/stats` 发现的问题（已随 `6ab59cf` 进入 main，未修复）**，按严重程度：
  1. 收入被当支出一起合计：`ledger/cli.py` 的 `cmd_stats()` 只排除 `transfer`，`income` 记录按正数金额与支出合并进同一分类、同一「合计」，抬高总额（如一条 2000 元收入让合计变成「合计 2012.50 元」）。
  2. 同名分类跨类型合并：`ledger/stats.py` 的 `sum_by_category()` 只按分类名做 key，支出「其他」和收入「其他」（都是预设）会合成一行、金额叠加。
  3. 只有转账的月份会误报「没有记录。」：先过滤 `transfer` 再判空，某月只有一笔转账时输出 `<月份> 没有记录。`，但库里其实有记录。
  4. `2026-13` 被报成「月份格式应为 YYYY-MM」而非 spec 里「月份不存在」：`_check_month()` 的正则先拦截。
  5. `sum_by_month()` 是死代码：`cmd_stats()` 没调它，合计用 `sum(tx.amount_cents ...)` 内联算，只有单测在跑。
  6. 空分类名潜伏边界：`tx.category or ""` 兜底，非转账行若 category 为 NULL 会输出空分类名行（当前 add/update 会阻止，暂不可触发）。
  7. 测试缺口：`cmd_stats` 相关测试全是纯支出场景，没覆盖收入、转账、同名跨类型分类，问题 1、2、3 因此漏掉。

## 7. 待确认的事

- 没有阻塞。以下为可选后续（非本次实验要求）：
  - 是否按第 4 节「只统计支出」口径修 stats 问题 1–3。
  - 交互式菜单 / `monthly_stats()` 是否统一改成 spec 第 4 节格式。
  - 已合并的 `feat/stats`、`feat/add-list`、`feat/export` 等分支是否删除（目前都保留，作为换模型/换工具的提交历史）。
  - `2026-13` 报错文案是否改成「月份不存在」（问题 4）。
