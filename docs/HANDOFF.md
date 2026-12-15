# 交接记录

- 更新时间：2026-12-15
- 更新者（工具 + 模型）：Claude Code + deepseek-v4-pro[1m]
- 分支和所基于的提交：main @ 6ab59cf（工作区干净，与 origin/main 一致）

## 1. 现在做到哪

- M1 记账和查看（分支 feat/add-list）已合并回 main：任务 1.1 `money.py`/`store.py`、1.2 `add`、1.3 `list`。提交 `a02583a`、`1ed6fa5`、`49fc235`，经 `9212a7a` 合并。
- M2 统计（分支 feat/stats）已合并回 main 并推送到 origin：任务 2.1 `sum_by_month()`、2.2 `sum_by_category()`、2.3 `cmd_stats()`，经 `6ab59cf`（`merge: M2 统计`）合并。`feat/stats` 分支仍存在（本地和 origin 都在 `b5d2d6e`），已被 main 吸收，可择期删除。
- `docs/plan.md`：2.1/2.2/2.3 已勾掉；剩余 3.1、3.2 未做。
- 测试现状：**44 passed / 0 failed**（本会话用 pytest 实跑确认）。
- 本会话做了一次代码审查：对 `git diff m1...feat/stats`（即已合并进 main 的 M2 内容）对照 `docs/spec.md` 第 4 节逐条检查，发现 7 个问题（见第 6 节）。只列出、未改代码。

## 2. 下一步（按顺序，写到能直接照做）

1. 先和用户确认一件事：M2 统计刚合并进 main，但审查发现 7 个问题（见第 6 节），其中「收入被当支出一起合计」需要先定收入在 stats 里怎么处理（不计入 / 单独一行 / 与支出合并）。要么先开个修复分支处理这些，要么先做 M3 导出、回头再修 stats。不要自行决定。
2. 从 main 切出 `feat/export`（main 已含 M2）。不要用 `git push --force` / `git reset --hard` / 删分支，需要时先问。
3. 做任务 3.1（`export` 命令）。注意：`docs/plan.md` 写的是 `ledger/exporter.py`，但仓库里实际文件是 `ledger/export.py`，改实际文件 `ledger/export.py` 和 `ledger/cli.py` 的 `cmd_export()`。现有实现与 `docs/spec.md` 第 5 节不一致，至少需要：
   - CSV 列改为 spec 规定的 `日期、分类、金额(元)、说明`（现有 `CSV_HEADER` 多了类型、账户、转入账户，且分类列排第 4 位）。
   - 排序改为日期从旧到新；现有 `store.list_transactions()` 是 `date DESC, id DESC`，`export_csv()` 直接复用它，需要单独处理排序（可在 `export.py` 里按 `(date, id)` 升序排，或给 `store.list_transactions` 加排序参数但不改变 `list` 命令默认行为）。
   - 不传月份导出全部记录，传 `-m 月份` 只导出该月；月份要按 spec 第 1 节校验格式和值（可复用 `cli._check_month()`），非法时报错、退出码 2。
   - 保留 UTF-8 BOM（`utf-8-sig`），目标文件已存在时直接覆盖，成功输出 `已导出 <N> 条记录到 <文件路径>`。
   - 先在 `tests/test_export.py`（需要时加 `tests/test_cli.py`）补测试，再改 `ledger/export.py` / `ledger/cli.py`，最后跑全部测试。
4. 3.1 验证：`./.venv/Scripts/python -m pytest -q` 全部通过；手工冒烟可用临时库：`./.venv/Scripts/python -m ledger --db <临时路径>.db add 12.5 午饭 -c 餐饮 -d 2026-12-09`，再 `./.venv/Scripts/python -m ledger --db <临时路径>.db export out.csv -m 2026-12`，检查 CSV 表头、顺序和 Excel 中文显示。
5. 把 `docs/plan.md` 里 3.1 的 `[ ]` 改成 `[x]`，提交任务 3.1。
6. 做任务 3.2 `README.md` 使用说明：写全新克隆后照 README 能跑通的步骤（虚拟环境、安装依赖、`add`/`list`/`stats`/`export` 示例、`--db` / `LEDGER_DB` 说明），然后勾掉 3.2。

## 3. 怎么验证

- 全部测试：`./.venv/Scripts/python -m pytest -q`。当前预期 **44 passed**。
- 本会话实跑过 pytest（44 passed / 0 failed），并用临时库对 `stats` 冒烟复现了两个边界问题：一条收入会把合计和分类一起计入（问题 1）、只有转账的月份会输出「没有记录。」（问题 3）。没有做其它手工冒烟。

## 4. 已定的决定（不要推翻，有异议先问）

- 包名统一用 `ledger`；数据库默认 `./ledger.db`，优先级 `--db 路径` > 环境变量 `LEDGER_DB` > `./ledger.db`。
- 金额以「分」为单位存成整数，显示时再换算成元。
- 错误退出码统一为 2；错误信息写 stderr、以「错误：」开头；成功退出码为 0。代码里统一抛 `ValueError`，`cli.main()` 里捕获后转成「错误：…」+ 退出码 2。
- 保留参考文档未描述的扩展命令：`edit`、`rm`、`accounts`、`categories` 与无参数交互式菜单。
- 统计层拆分：`sum_by_month(rows)`、`sum_by_category(rows)` 都是纯函数、接收 rows、不碰数据库；查库放命令层。`sum_by_category` 的排序按 spec 第 4 节「金额从大到小、金额相同时按分类名升序」（分类名升序按 Unicode 码点）。
- `stats` 命令输出以 `docs/spec.md` 第 4 节为准：单行首行 `<月份> 共 <N> 笔，合计 <金额> 元`，分类行 `<分类> <金额> 元`，无记录只输出 `<月份> 没有记录。`，不显示占比；转账不计入统计。
- 月份格式严格校验为 `YYYY-MM`（ASCII 数字、月份 `01`–`12`、年份不小于 `0001`），非法时抛 `ValueError`。
- 统计口径：`stats` 只统计支出；`income`（收入）和 `transfer`（转账）都不计入合计、分类行和笔数。2026-12-15 暂不改 stats 代码，待 M3 做完后按此口径修复 stats 的已知问题（见第 6、7 节）。

## 5. 试过但不行的方法

- 用移动加速器（`127.0.0.1:8888`）当 HTTP 代理访问 GitHub：该端口不是标准 HTTP 代理，`CONNECT github.com:443` 会被立即中止，`git push` 报 `Recv failure: Connection was reset`。已改为 SSH 走 `ssh.github.com:443`（写在 `~/.ssh/config` 里）后推送成功。
- 直接用 HTTPS 远端 `https://github.com/...` 推送：连接被重置，原因同上。
- 粘贴手册里的 Markdown 到记事本：会把 `#`、`-`、`---` 转义成 `\#`、`\-`、`\---`，导致 frontmatter 失效、Skill 描述丢失。改为用编辑器直接打开文件写入。
- 本会话没有新的失败尝试。

## 6. 已知问题

- `AGENTS.md` 与实际代码有出入：`AGENTS.md` 写的是 `ledger/exporter.py` 和 `ledger/errors.py`（`LedgerError`），但仓库里实际是 `ledger/export.py`，且没有 `errors.py`（错误用 `ValueError` + `cli.main()` 统一转退出码）。`util.py`、`models.py` 仍存在，`repository.py` 已在 M1 拆进 `store.py`。
- `ledger/export.py` 和 `cmd_export()` 仍是早期扩展版，与 `docs/spec.md` 第 5 节不一致（表头多列且列顺序不同、按日期从新到旧而非从旧到新、月份未校验），这是任务 3.1 要处理的。
- 交互式菜单里的 `_interactive_stats()` 和 `ledger/stats.py` 的旧 `monthly_stats()` / `format_stats()` 仍保持原来的「支出/收入/净结余」格式，没有改成 spec 第 4 节格式；`list` 命令的扩展版输出（含类型、账户、筛选参数）也与 spec 第 3 节的四列描述不完全一致。这些是 M1 遗留的扩展实现，是否与 spec 对齐见第 7 节。
- **本会话审查 `m1...feat/stats` 发现的问题（已随 `6ab59cf` 进入 main，未修复）**，按严重程度：
  1. 收入被当支出一起合计：`ledger/cli.py` 的 `cmd_stats()` 只排除 `transfer`，`income` 记录按正数金额与支出合并进同一分类、同一「合计」，抬高总额（如一条 2000 元收入让合计变成「合计 2012.50 元」）。
  2. 同名分类跨类型合并：`ledger/stats.py` 的 `sum_by_category()` 只按分类名做 key，支出「其他」和收入「其他」（都是预设）会合成一行、金额叠加。
  3. 只有转账的月份会误报「没有记录。」：先过滤 `transfer` 再判空，某月只有一笔转账时输出 `<月份> 没有记录。`，但库里其实有记录。
  4. `2026-13` 被报成「月份格式应为 YYYY-MM」而非 spec 里「月份不存在」：`_check_month()` 的正则先拦截，`month < "0001-01"` 的「不存在」分支实际只剩年份 `0000` 能走到。
  5. `sum_by_month()` 是死代码：`cmd_stats()` 没调它，合计用 `sum(tx.amount_cents ...)` 内联算，只有单测在跑，与「统计层拆分」决定不一致。
  6. 空分类名潜伏边界：`tx.category or ""` 兜底，非转账行若 category 为 NULL（手工改库/未来导入）会输出空分类名行（当前 add/update 会阻止，暂不可触发）。
  7. 测试缺口：`cmd_stats` 相关测试全是纯支出场景，没覆盖收入、转账、同名跨类型分类，问题 1、2、3 因此漏掉。

## 7. 待确认的事

- 收入在 `stats` 里该怎么处理（问题 1）：不计入 / 单独一行 / 与支出合并？这决定要不要先修 stats 再开始 M3。
- 是否先开分支修复第 6 节的 stats 问题，还是直接进 M3 导出、回头再修？
- 交互式菜单的「按月统计」和 `ledger/stats.py` 的 `monthly_stats()` / `format_stats()` 是否要统一改成 spec 第 4 节格式（改了会影响 `tests/test_stats.py` 里现有的 `test_monthly_stats`、`test_format_stats_contains_net` 等测试）？
- 任务 3.1 导出列是否严格按 spec 第 5 节的 4 列（日期、分类、金额(元)、说明），去掉现有扩展版里的类型/账户/转入账户列？
- `feat/stats` 已合并进 main，是否删除该分支（本地和 origin 各一份）？
