# campus-ledger 实施计划

需求见 [`spec.md`](spec.md)。计划拆成 **3 个里程碑**，每个里程碑再拆成小任务。

**任务粒度约定**：每个小任务聚焦单一可交付物，足够小、一次对话即可完成。
**验证约定**：每个任务都写明「怎么验证它做完了」——优先用可复现的命令（pytest 用例或手动命令），验证通过即视为完成。

---

## 里程碑 1：数据层（纯函数库，不涉及 CLI）

目标：跑通「金额 → 入库 → 查询 → 统计 → 导出」的完整数据链路，全部由 pytest 验证。

### 1.1 项目骨架
- **产出**：`pyproject.toml`、`campus_ledger/__init__.py`、`campus_ledger/__main__.py`、`.gitignore` 补充 `*.egg-info/`
- **验证**：`pip install -e .` 成功；`.venv/Scripts/python.exe -c "import campus_ledger"` 无报错

### 1.2 金额与日期工具（`campus_ledger/util.py`）
- 实现 `yuan_to_cents`（元→分）、`cents_to_yuan`（分→元）、`fmt_amount`（`￥12.50`）、`display_width`/`pad`（终端对齐）、`check_date`
- **验证**：`tests/test_util.py` 通过——含边界（`12.5→1250`、`0.01→1`）与非法输入（`abc`、`-1`、`1.234`、空串）报 ValueError

### 1.3 数据库连接与建表（`campus_ledger/db.py`）
- 实现 `connect`（默认主目录路径、外键开启）、`init_db`（建表 + 预设数据，幂等）
- **验证**：`tests/test_db.py` 通过——预设账户/分类齐全、重复 `init_db` 不产生重复、分类为 11 条（7 支出 + 4 收入）

### 1.4 账户与分类 CRUD（`campus_ledger/repository.py`）
- 实现 `list/add/delete`（账户、分类）、`get_*_by_name`；分类唯一性按 `(名称,类型)`，按名查找带类型消歧
- **验证**：`tests/test_repository.py` 中账户/分类用例通过——增删查、重名报错、删除仍被引用的账户/分类报错

### 1.5 交易新增与查询（`repository.py` 续）
- 实现 `add_transaction`（支出/收入/转账三态 + 分类类型匹配 + 转账转入账户校验）、`get_transaction`、`list_transactions`（limit/month/category 过滤）
- **验证**：`tests/test_repository.py` 中交易用例通过——记支出成功、缺分类报错、分类类型不匹配报错、转账转入账户正确、同名账户转账报错

### 1.6 交易修改与删除（`repository.py` 续）
- 实现 `update_transaction`（部分字段更新，未传字段保持不变）、`delete_transaction`
- **验证**：`tests/test_repository.py` 中 `test_update_transaction` / `test_delete_transaction` 通过

### 1.7 按月按分类统计（`campus_ledger/stats.py`）
- 实现 `monthly_stats`（支出/收入按分类求和、合计、净结余）与 `format_stats`（文本渲染）
- **验证**：`tests/test_stats.py` 通过——合计数值正确、分类降序、转账不计入、净结余格式正确

### 1.8 CSV 导出（`campus_ledger/export.py`）
- 实现 `export_csv`（列 `日期,类型,金额,分类,说明,账户,转入账户`，`utf-8-sig`，支持 month/category 过滤）
- **验证**：`tests/test_export.py` 通过——列与金额正确、按分类过滤有效

> 里程碑 1 完成标志：`pytest` 中数据层用例（test_util/test_db/test_repository/test_stats/test_export）全绿。

---

## 里程碑 2：子命令 CLI（argparse）

目标：为数据层包一层命令行接口，每个子命令可用 `ledger <cmd>` 独立调用。

### 2.1 解析器与入口骨架（`campus_ledger/cli.py`）
- 实现 `build_parser`（8 个子命令 + 参数）、`main`（分派、打开库、错误捕获、退出码 0/1）
- **验证**：`.venv/Scripts/ledger.exe --help` 显示全部子命令；错误输入以 `错误：` 输出到 stderr 且退出码 1

### 2.2 `add` 子命令
- 实现 `cmd_add`，输出 `已记一笔： …`
- **验证**：`ledger add 12.5 午饭 -c 餐饮` 成功；`ledger add abc x -c 餐饮` 报错退出码 1（`tests/test_cli.py::test_invalid_amount_via_cli`）

### 2.3 `list` 子命令
- 实现 `cmd_list` + 表格渲染（`_print_table`/`print_transactions`），无记录输出 `暂无记录`
- **验证**：`ledger list` 表格对齐且含中文不乱；空库输出 `暂无记录`（`tests/test_cli.py::test_list_via_cli`）

### 2.4 `stats` 子命令
- 实现 `cmd_stats`，默认当月、`--month` 覆盖
- **验证**：`ledger stats --month 2026-12` 输出支出/收入/净结余（`tests/test_cli.py::test_stats_via_cli`）

### 2.5 `export` 子命令
- 实现 `cmd_export`，默认 `ledger_export.csv`、`--out` 覆盖，打印导出条数
- **验证**：`ledger export --out out.csv` 生成文件且内容正确（临时目录验证）

### 2.6 `edit` / `rm` 子命令
- 实现 `cmd_edit`（至少一个字段才修改）、`cmd_rm`
- **验证**：`ledger edit 3 --amount 15` 更新成功；`ledger edit 3`（无字段）报错；`ledger rm 99` 报错

### 2.7 `accounts` / `categories` 子命令
- 实现 `cmd_accounts`、`cmd_categories`（含 `add`/`rm` 子动作）
- **验证**：`ledger accounts add 支付宝`、`ledger categories add 健身 expense` 成功；`ledger categories rm 其他`（无类型）报歧义错误

### 2.8 CLI 测试收尾
- 补全 `tests/test_cli.py`（add/list/stats 的成功与失败路径）
- **验证**：`pytest tests/test_cli.py` 全绿

> 里程碑 2 完成标志：`ledger --help` 正常，8 个子命令端到端可用，`pytest` 全绿。

---

## 里程碑 3：交互式菜单 + 打磨

目标：无参数运行即可交互使用，并完成安装与整体验证。

### 3.1 菜单主循环
- 实现 `interactive`（主菜单、选项分派、`错误：` 捕获后回主菜单、`0` 退出）
- **验证**：模拟输入脚本跑「记一笔 → 最近记录 → 退出」不报错

### 3.2 菜单各项处理
- 实现 `_interactive_add/list/stats/export` 与 `_interactive_accounts/categories/edit/delete`，复用数据层函数
- **验证**：模拟输入覆盖转账、账户增删、修改记录各分支，结果与子命令一致

### 3.3 安装与端到端冒烟
- 确认 `pip install -e .` 提供 `ledger` 命令；用临时数据库（`db_path`）跑一遍全部子命令
- **验证**：临时目录冒烟脚本输出正确（add→list→stats→export→accounts→categories），不写真实主目录数据

### 3.4 文档与最终回归
- 补 `README.md`（安装、命令示例、数据位置）；确认 `.gitignore` 覆盖 `*.db`/`*.csv`/`*.egg-info/`
- **验证**：`pytest` 全量通过；`git status` 无构建产物（egg-info）被追踪

> 里程碑 3 完成标志：`pytest` 27 用例全绿，子命令与交互式菜单均可用，`ledger` 命令安装成功。
