# campus-ledger

给大学生用的命令行记账工具，仅依赖 Python 标准库 + SQLite，测试用 pytest。

## 安装

```bash
pip install -e .            # 提供 `ledger` 命令
# 或直接运行：python -m ledger
```

## 用法

无参数运行进入交互式菜单，带子命令则直接执行：

```bash
# 记一笔支出（金额、说明必填，分类默认「其他」）
ledger add 12.5 午饭 -c 餐饮

# 指定日期
ledger add 12.5 午饭 -c 餐饮 -d 2026-12-01

# 记一笔收入
ledger add 2000 生活费 -t income -c 生活费

# 转账（现金 -> 支付宝）
ledger accounts add 支付宝
ledger add 200 转到支付宝 -t transfer -a 现金 --to-account 支付宝

# 列出最近记录（默认 10 条）/ 按月按分类统计 / 导出 CSV
ledger list
ledger list -n 20
ledger stats             # 默认当月
ledger stats -m 2026-12
ledger export out.csv
ledger export out.csv -m 2026-12

# 修改 / 删除记录
ledger edit 3 --amount 15 --description 晚饭
ledger rm 3

# 账户 / 分类管理
ledger accounts
ledger accounts add 银行卡
ledger categories
ledger categories add 健身 expense

# 指定数据库文件（也可以设环境变量 LEDGER_DB）
ledger --db D:/data/test.db list
```

## 数据存储

数据库默认为当前目录下的 `./ledger.db`，首次运行自动创建并写入预设账户与分类。

优先级：`--db 路径` > 环境变量 `LEDGER_DB` > `./ledger.db`。

金额一律以整数「分」存储，避免浮点误差。预设账户：`现金`；预设支出分类：
`餐饮、交通、购物、学习、娱乐、日用、其他`；预设收入分类：`生活费、兼职、奖学金、其他`。

退出码：成功 `0`，参数或业务错误 `2`（错误信息写到 stderr，以「错误：」开头）。

## 测试

```bash
pip install pytest
pytest
```
