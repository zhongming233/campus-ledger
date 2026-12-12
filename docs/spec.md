# campus-ledger 需求规格说明

面向大学生的命令行记账工具，记录日常收支与账户间转账。

**技术约束**：仅使用 Python 标准库 + SQLite；测试用 pytest；不引入其他运行时依赖。

**交互方式**：支持子命令（argparse），也支持无参数进入交互式菜单。

---

## 1. 全局约定

| 项 | 约定 |
|---|---|
| 金额存储 | 内部一律用整数「分」，避免浮点误差 |
| 金额输入 | 「元」，支持最多两位小数，非负数（如 `12.5`、`12.50`、`12`） |
| 金额展示 | `￥12.50`；负数显示为 `-￥1.23` |
| 日期 | `YYYY-MM-DD`；`add` 默认当天，可用 `--date` 补记 |
| 数据库 | `~/.campus-ledger/ledger.db`（Windows 下 `%USERPROFILE%\.campus-ledger\ledger.db`），首次运行自动创建 |
| 退出码 | 成功 `0`；业务/输入错误 `1`，错误信息输出到 stderr，前缀 `错误：` |
| 类型 | `expense`（支出）/ `income`（收入）/ `transfer`（转账），展示为中文 |
| 分类类型 | `expense` / `income` |

### 预设数据（首次运行时自动写入）

- 账户：`现金`
- 支出分类：`餐饮、交通、购物、学习、娱乐、日用、其他`
- 收入分类：`生活费、兼职、奖学金、其他`

> 分类唯一性按 `(名称, 类型)` 组合约束——同一个名字可以同时作为支出分类和收入分类（例如「其他」）。

---

## 2. 数据模型

```sql
accounts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

categories (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    kind  TEXT NOT NULL CHECK (kind IN ('expense','income')),
    UNIQUE (name, kind)
);

transactions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    type          TEXT NOT NULL CHECK (type IN ('expense','income','transfer')),
    amount_cents  INTEGER NOT NULL,          -- 单位：分，恒为正，方向由 type 决定
    category_id   INTEGER,                    -- 收支时有值；转账为 NULL
    description   TEXT,
    account_id    INTEGER,                    -- 收支所属账户；转账为转出账户
    to_account_id INTEGER,                    -- 仅转账填转入账户，其余 NULL
    date          TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (category_id)   REFERENCES categories(id),
    FOREIGN KEY (account_id)    REFERENCES accounts(id),
    FOREIGN KEY (to_account_id) REFERENCES accounts(id)
);
```

---

## 3. 命令详解

通用规则：`ledger`（无参数）进入交互式菜单；否则执行对应子命令。所有子命令在参数解析或执行失败时输出 `错误：<信息>` 到 stderr 并以退出码 1 结束。

### 3.1 add —— 记一笔

```
ledger add <amount> [description] [-t TYPE] [-c CATEGORY] [-a ACCOUNT] [--to-account ACCOUNT] [--date YYYY-MM-DD]
```

| 参数 | 必填 | 说明 |
|---|---|---|
| `amount` | 是 | 金额（元），非负、最多两位小数 |
| `description` | 否 | 说明 |
| `-t/--type` | 否 | `expense`/`income`/`transfer`，默认 `expense` |
| `-c/--category` | 条件 | 收入/支出时必填；转账时忽略 |
| `-a/--account` | 否 | 默认 `现金` |
| `--to-account` | 条件 | 仅转账必填，转入账户 |
| `--date` | 否 | 默认当天 |

**输出（成功）**：`已记一笔： <日期> <类型> <金额> <分类> <说明> (<账户>)`；转账的账户列显示 `转出→转入`。

**边界情况**（均报错，退出码 1）：

- 金额非法：非数字、负数、超过两位小数
- 收入/支出未指定 `--category`
- 分类不存在；或分类类型与交易类型不匹配（如「餐饮」用在 `income`）
- 账户/转入账户不存在
- 转账未指定 `--to-account`；转入账户与转出账户相同
- 日期格式不是 `YYYY-MM-DD`

### 3.2 list —— 列出最近记录

```
ledger list [--limit N] [--month YYYY-MM] [--category NAME]
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `--limit` | `10` | 显示条数 |
| `--month` | 无 | 按月份筛选 |
| `--category` | 无 | 按分类筛选 |

**输出**：表头 `ID / 日期 / 类型 / 金额 / 分类 / 说明 / 账户`，按日期倒序、同日期按 ID 倒序；无记录时输出 `暂无记录`。

**边界情况**：

- 无任何记录，或筛选无命中 → `暂无记录`
- 按分类筛选时，转账记录（无分类）不会命中

### 3.3 stats —— 按月按分类统计

```
ledger stats [--month YYYY-MM]
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `--month` | 当月 | 统计月份 |

**输出**：`<月份> 收支统计`，随后依次为：

- `支出：` 各分类金额（降序）+ `支出合计`
- `收入：` 各分类金额 + `收入合计`
- `净结余 = 收入合计 − 支出合计`
- 无记录的分类显示 `（无）`

**边界情况**：该月无任何记录 → 合计为 `￥0.00`，净结余 `￥0.00`。转账不计入收支。

### 3.4 export —— 导出 CSV

```
ledger export [--month YYYY-MM] [--category NAME] [--out FILE]
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `--month` | 无 | 按月份筛选 |
| `--category` | 无 | 按分类筛选 |
| `--out` | `ledger_export.csv` | 输出文件（当前目录） |

**输出**：CSV 文件，列顺序 `日期,类型,金额,分类,说明,账户,转入账户`；类型为中文，金额为「元」两位小数；使用 `utf-8-sig` 编码（Excel 打开中文不乱码）。成功时打印 `已导出 N 条记录到 <文件>`。

**边界情况**：无命中记录 → 仅表头的空文件，N=0；按分类筛选时转账不命中。

### 3.5 edit —— 修改记录

```
ledger edit <id> [--type TYPE] [--amount AMOUNT] [--description TEXT] [--category NAME] [--account NAME] [--to-account NAME] [--date YYYY-MM-DD]
```

| 参数 | 说明 |
|---|---|
| `id` | 必填，要修改的记录编号 |

其余参数均可选；至少提供一个才会执行修改。

**输出（成功）**：`已更新： <日期> <类型> <金额> <分类> <说明> (<账户>)`。

**边界情况**：

- `id` 不存在 → 报错
- 未提供任何可选字段 → 报错 `请至少指定一个要修改的字段`
- 其余校验同 `add`（分类类型匹配、转账转入账户、金额/日期合法性等）

### 3.6 rm —— 删除记录

```
ledger rm <id>
```

**输出（成功）**：`已删除记录 <id>`。

**边界情况**：`id` 不存在 → 报错。

### 3.7 accounts —— 账户管理

```
ledger accounts                 # 列出账户
ledger accounts add <name>      # 添加账户
ledger accounts rm <name>       # 删除账户
```

**输出**：列出 `[id] 名称`；添加 `已添加账户：<名称>`；删除 `已删除账户：<名称>`。

**边界情况**：

- 账户名不能为空
- 添加已存在的账户 → 报错 `账户已存在`
- 删除不存在的账户 → 报错 `账户不存在`
- 删除仍被交易引用的账户 → 报错 `账户「X」仍有 N 条交易记录，无法删除`

### 3.8 categories —— 分类管理

```
ledger categories                            # 列出分类
ledger categories add <name> <kind>          # 添加分类，kind = expense|income
ledger categories rm <name> [kind]           # 删除分类，kind 可选
```

**输出**：列出 `[id] 支出/收入 名称`；添加 `已添加分类：<支出/收入> <名称>`；删除 `已删除分类：<名称>`。

**边界情况**：

- 分类名不能为空；`add` 的 `kind` 必须是 `expense` 或 `income`
- 添加已存在的（同名同类型）分类 → 报错 `分类已存在`
- 删除不存在的分类 → 报错 `分类不存在`
- 同名分类在支出和收入中都存在、且 `rm` 未指定 `kind` → 报错提示需指定类型
- 删除仍被交易引用的分类 → 报错 `分类「X」仍有 N 条交易记录，无法删除`

---

## 4. 交互式菜单

无参数运行 `ledger` 后循环显示：

```
===== campus-ledger 记账 =====
1) 记一笔     2) 最近记录
3) 按月统计   4) 导出 CSV
5) 账户管理   6) 分类管理
7) 修改记录   8) 删除记录
0) 退出
```

- 逐项提示输入所需字段，空输入采用与子命令相同的默认值
- 账户管理 / 分类管理各有二级选项（列出 / 添加 / 删除）
- 业务/输入错误打印 `错误：<信息>` 后回到主菜单继续，不退出
- 输入 `0` 退出，打印 `再见！`

菜单复用与子命令完全相同的底层函数，不重复业务逻辑。

---

## 5. 非功能要求

- **金额精度**：解析用 `Decimal`（字符串）转「分」，禁止用 `float` 参与金额运算。
- **外键**：连接时开启 `PRAGMA foreign_keys=ON`。
- **幂等初始化**：建表用 `IF NOT EXISTS`、预设用 `INSERT OR IGNORE`，重复初始化不产生重复数据。
- **测试**：pytest；每个测试使用独立的临时数据库（`tmp_path`），不触碰真实数据。
