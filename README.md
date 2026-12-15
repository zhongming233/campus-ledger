# campus-ledger

给大学生用的命令行记账工具，只用 Python 标准库和 SQLite，测试用 pytest。

## 安装

需要 Python 3.10 或更高版本。在项目根目录创建虚拟环境并安装依赖：

```bash
# Windows（PowerShell 或 Git Bash）
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements-dev.txt

# macOS / Linux 把 Scripts 换成 bin，例如 ./.venv/bin/python
```

> 如果 `python -m venv .venv` 没反应或被识别成 Microsoft Store 的占位程序，改用 `py -3 -m venv .venv`（或用本机 Python 的完整路径）。

下文示例里的 `python` 一律指虚拟环境里的 Python（Windows 为 `./.venv/Scripts/python`，macOS / Linux 为 `./.venv/bin/python`）。

也可以执行 `./.venv/Scripts/python -m pip install -e .` 安装本包，之后可直接用 `ledger` 命令代替 `python -m ledger`。

## 四个常用命令

数据库默认是当前目录下的 `./ledger.db`，首次运行会自动创建并写入预设账户和分类。

### 1. add 记一笔

```
python -m ledger add <金额> <说明> [-c 分类] [-d 日期]
```

分类不填默认为「其他」，日期不填默认为今天。下面三条命令依次执行，作为后续例子的数据：

```bash
python -m ledger add 12.5 午饭 -c 餐饮 -d 2026-12-09
python -m ledger add 3 地铁 -c 交通 -d 2026-12-08
python -m ledger add 45 买书 -c 学习 -d 2026-12-05
```

输出：

```
已记录 #1：2026-12-09 餐饮 12.50 元 午饭
已记录 #2：2026-12-08 交通 3.00 元 地铁
已记录 #3：2026-12-05 学习 45.00 元 买书
```

### 2. list 看列表

```
python -m ledger list [-n 条数]
```

按日期从新到旧显示，默认显示 10 条。`python -m ledger list` 输出：

```
编号  日期        分类  金额(元)  说明
----  ----------  ----  --------  ----
1     2026-12-09  餐饮  12.50     午饭
2     2026-12-08  交通  3.00      地铁
3     2026-12-05  学习  45.00     买书
```

### 3. stats 按月统计

```
python -m ledger stats [-m 月份]
```

月份不填默认为本月，只统计支出。`python -m ledger stats -m 2026-12` 输出：

```
2026-12 共 3 笔，合计 60.50 元
学习 45.00 元
餐饮 12.50 元
交通 3.00 元
```

### 4. export 导出 CSV

```
python -m ledger export <文件路径> [-m 月份]
```

不给月份时导出全部记录，给了月份只导出该月；按日期从旧到新排列，共 4 列（日期、分类、金额(元)、说明），编码为带 BOM 的 UTF-8（Excel 打开中文不乱码），目标文件已存在时直接覆盖。

`python -m ledger export out.csv` 输出：

```
已导出 3 条记录到 out.csv
```

`out.csv` 内容：

```
日期,分类,金额(元),说明
2026-12-05,学习,45.00,买书
2026-12-08,交通,3.00,地铁
2026-12-09,餐饮,12.50,午饭
```

除这四个命令外，还有 `edit`、`rm`、`accounts`、`categories` 等扩展命令；不带子命令直接运行会进入交互式菜单。用 `python -m ledger -h` 查看全部命令。

## 数据存储

数据库文件默认为当前目录下的 `./ledger.db`，首次运行自动创建。位置优先级：`--db 路径` > 环境变量 `LEDGER_DB` > `./ledger.db`。

金额一律以整数「分」存储，显示时再换算成元，避免浮点误差。

## 测试

```bash
python -m pytest -q
```

输出（实际运行结果，耗时因机器而异）：

```
.......................................................                  [100%]
55 passed in 4.91s
```
