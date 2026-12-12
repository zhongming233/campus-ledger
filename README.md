# campus-ledger

给大学生用的命令行记账工具，仅依赖 Python 标准库 + SQLite，测试用 pytest。

## 安装

```bash
pip install -e .            # 提供 `ledger` 命令
# 或直接运行：python -m campus_ledger
```

## 用法

无参数运行进入交互式菜单，带子命令则直接执行：

```bash
# 记一笔支出
ledger add 12.5 午饭 -c 餐饮

# 记一笔收入
ledger add 2000 生活费 -t income -c 生活费

# 转账（现金 -> 支付宝）
ledger accounts add 支付宝
ledger add 200 转到支付宝 -t transfer -a 现金 --to-account 支付宝

# 列出最近记录 / 按月按分类统计 / 导出 CSV
ledger list
ledger stats            # 默认当月，可用 --month 2026-12
ledger export --out out.csv

# 修改 / 删除记录
ledger edit 3 --amount 15 --description 晚饭
ledger rm 3

# 账户 / 分类管理
ledger accounts
ledger accounts add 银行卡
ledger categories
ledger categories add 健身 expense
```

## 数据存储

数据库保存在用户主目录 `~/.campus-ledger/ledger.db`（Windows 下为
`%USERPROFILE%\.campus-ledger\ledger.db`），首次运行自动创建并写入预设账户与分类。

金额一律以整数「分」存储，避免浮点误差。预设账户：`现金`；预设支出分类：
`餐饮、交通、购物、学习、娱乐、日用、其他`；预设收入分类：`生活费、兼职、奖学金、其他`。

## 测试

```bash
pip install pytest
pytest
```
