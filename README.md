# gitdash

> 一条命令,把任意 git 仓库变成终端仪表盘:**提交热力图 · 贡献者排行 · 语言构成 · 编码作息**
> 只需 Python 3.9+ 与 git;终端中文对齐排版由内嵌的自研微库 [cjktable](https://github.com/JAKE1266/cjktable) 提供,无第三方运行时依赖。

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Dependencies](https://img.shields.io/badge/dependencies-0-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

## ✨ 特性

- 📅 **提交热力图**:近 365 天按日字符画(周一~周日七行对齐、五档热度),GitHub 贡献图的终端版
- 👥 **贡献者排行**:按邮箱聚合作者(大小写不敏感),附首次/最近提交日期
- 🗂 **语言构成**:按 tracked 文件扩展名统计,常见扩展名映射为语言名,Top 10 条形图
- ⏰ **编码作息**:星期 × 小时提交分布,找出你的「黄金编码时间」(尊重提交自身的时区)
- 🏆 **趣味指标**:活跃天数、日均提交、连续提交天数、最高产的一天
- 🔌 **可脚本化**:`--json` 输出全部结构化数据;`--days` 自定义统计窗口
- 🧪 **带测试**:23 个测试,其中集成测试用**真实 git 命令**搭建临时仓库做端到端验证
- 🖥 **中文友好**:表格按 CJK 双宽字符对齐(基于自研微库 [cjktable](https://github.com/JAKE1266/cjktable)),Windows / macOS / Linux 终端都不乱

## 📦 安装

```bash
python -m pip install .     # 安装为命令(获得 gitdash 命令)
gitdash --help

# 源码运行
PYTHONPATH=src python -m gitdash --help
```

要求:Python 3.9+ 与 git(采集数据用的是 git 本身)。

## 🚀 快速上手

```bash
gitdash                          # 当前目录的仓库
gitdash D:/work/api-server      # 指定仓库
gitdash . --days 30 --json      # 只看最近 30 天,输出 JSON
```

### 效果预览

```
gitdash · Git 仓库仪表盘 v1.0.0
仓库:C:\work\cashbook

◆ 总览
  提交总数 1 | 活跃 1/1 天 | 日均 1.0 次 | 连续提交 1 天(截至 2026-11-21)
  首次提交 2026-11-21 | 最近提交 2026-11-21
  最高产的一天:2026-11-21(1 次)

◆ 提交热力图(近 365 天)
   ┌─────────────────────────────────────────────────────┐
一 │                                                     │
六 │                                                    #│
   └─────────────────────────────────────────────────────┘
  图例:空=无提交  . o O #=少 → 多  窗口:2025-11-22 ~ 2026-11-21

◆ 贡献者
排名  作者      提交数  首次提交    最近提交
----  --------  ------  ----------  ----------
1     JAKE1266  1       2026-11-21  2026-11-21

◆ 语言构成(tracked 文件 16 个)
  Python         ████████████████████████████ 10 (62.5%)
  Markdown       ██████ 2 (12.5%)
  YAML           ███ 1 (6.2%)

◆ 编码作息(按提交本地时间)
  按星期:
  周六           ████████████████████████████ 1
```

## ❓ 常见问题

**Q: 为什么只显示最近一年?**
热力图默认窗口 `--days 365`;总览指标统计的是仓库全部历史,不受窗口影响。

**Q: 多个邮箱的同一作者会被合并吗?**
同一邮箱会合并(大小写不敏感);不同邮箱按不同作者计。邮箱别名归一(.mailmap)是路线图功能。

**Q: 提交时间是按谁的时区算的?**
作息分析用提交自身的本地时间(即作者提交时的时区),跨时区团队各自的时间习惯不会被错位。

**Q: 数据准确吗?**
采集走 `git log` 与 `git ls-files` 本身,不做任何缓存或猜测;空仓库、非 git 目录都有明确提示与退出码。

**Q: 想发布到 PyPI?**
`gitdash` 是占位名,发布前请在 `pyproject.toml` 换一个未被占用的名字。

## 📁 项目结构

```
gitdash/
├── .github/workflows/ci.yml   # CI:真实 wheel 离线安装,三系统 × Python 3.9/3.11/3.13
├── src/gitdash/
│   ├── core/
│   │   ├── gitio.py           # git 采集与解析(唯一外部依赖:git)
│   │   ├── stats.py           # 纯统计函数:热力网格/作者/作息/语言/总览
│   │   ├── render.py          # ASCII 渲染:热力图/条形图/表格(排版原语来自 cjktable)
│   └── cli.py                 # 命令行入口
├── tests/
│   ├── test_stats.py          # 纯逻辑单元测试
│   └── test_integration.py    # 真实 git 临时仓库端到端测试
└── pyproject.toml
```

## 🧪 开发与测试

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
# Windows(PowerShell):$env:PYTHONPATH="src"; python -m unittest discover -s tests -v
```

集成测试会在临时目录里用真实 `git` 命令建仓库、造提交(日期相对当天,任何时间运行都有效)。

## 🗺 路线图

- [ ] `.mailmap` 邮箱别名归一
- [ ] `--author` 过滤单人生成个人年报
- [ ] 代码行数(churn)统计与增删分布图

## 📄 许可证

[MIT](LICENSE) —— 可自由使用、修改与分发。

---

*同系列项目:[PyToolBox](https://github.com/JAKE1266/py-toolbox) 多功能工具箱 · [CashBook](https://github.com/JAKE1266/cashbook) 命令行记账本 · [DevBox](https://github.com/JAKE1266/devbox) 前端开发工具箱 · [csvq](https://github.com/JAKE1266/csvq) SQL 查 CSV · [cjktable](https://github.com/JAKE1266/cjktable) CJK 排版微库 · [duviz](https://github.com/JAKE1266/duviz) 磁盘占用可视化 · [httpoke](https://github.com/JAKE1266/httpoke) HTTP 调试工具 · [mdown](https://github.com/JAKE1266/mdown) Markdown→HTML · [msite](https://github.com/JAKE1266/msite) 静态文档站 · [crony](https://github.com/JAKE1266/crony) cron 表达式解析 · [pomo](https://github.com/JAKE1266/pomo) 番茄钟 · [termplot](https://github.com/JAKE1266/termplot) 终端数据图表 · [filewatch](https://github.com/JAKE1266/filewatch) 目录变更监控 · [packpeek](https://github.com/JAKE1266/packpeek) 压缩包检查与安全解压 · [statline](https://github.com/JAKE1266/statline) 统计摘要 · [difftool](https://github.com/JAKE1266/difftool) 文本差异 · [wordfreq](https://github.com/JAKE1266/wordfreq) 词频统计 · [hexview](https://github.com/JAKE1266/hexview) 十六进制查看器 · [quicktodo](https://github.com/JAKE1266/quicktodo) 待办清单 · [envcheck](https://github.com/JAKE1266/envcheck) .env 校验 · [ipcalc](https://github.com/JAKE1266/ipcalc) 子网计算器 · [quickjournal](https://github.com/JAKE1266/quickjournal) 速记日志 · [csv2md](https://github.com/JAKE1266/csv2md) CSV→Markdown · [namecase](https://github.com/JAKE1266/namecase) 命名风格转换 · [dirsinc](https://github.com/JAKE1266/dirsinc) 目录增量同步 · [stopwatch](https://github.com/JAKE1266/stopwatch) 正计时秒表 · [wordwrap](https://github.com/JAKE1266/wordwrap) 按显示宽度换行 · [mdtoc](https://github.com/JAKE1266/mdtoc) Markdown 目录生成 · [checksum](https://github.com/JAKE1266/checksum) 批量校验和 · [gitignore-gen](https://github.com/JAKE1266/gitignore-gen) .gitignore 模板 · [filefind](https://github.com/JAKE1266/filefind) 文件搜索 · [filedupe](https://github.com/JAKE1266/filedupe) 重复文件查找 · [passgen](https://github.com/JAKE1266/passgen) 密码/口令生成 · [logparse](https://github.com/JAKE1266/logparse) 访问日志分析 · [batchrename](https://github.com/JAKE1266/batchrename) 批量重命名 · [srttool](https://github.com/JAKE1266/srttool) SRT 字幕工具 · [unitconv](https://github.com/JAKE1266/unitconv) 单位换算 · [csvlint](https://github.com/JAKE1266/csvlint) CSV 数据校验 · [datecalc](https://github.com/JAKE1266/datecalc) 日期计算 · [jsonfmt](https://github.com/JAKE1266/jsonfmt) JSON 格式化 · [colortool](https://github.com/JAKE1266/colortool) 颜色换算与对比度 · [codec](https://github.com/JAKE1266/codec) 编解码工具 · [emoji](https://github.com/JAKE1266/emoji) emoji 处理*
