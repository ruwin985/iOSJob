# 北京招聘 HC 抓取项目

一个面向 **北京地区招聘岗位** 的轻量抓取项目，聚焦：

- 央企
- 北京市属国企
- 北京相关事业单位
- 重点单位的招聘官网 / ATS 招聘系统
- iOS 相关岗位识别与近半年导出

项目目标是把“单位名单 → 招聘页发现 → 岗位抓取 → iOS 筛选 → Excel 导出”串成一条可重复执行的流水线。

## 1. 项目功能概览

本项目主要完成以下几件事：

1. 从多个公开来源汇总目标单位名单
2. 自动补全单位官网、招聘页地址和 ATS 类型
3. 针对不同 ATS / 官网结构抓取岗位数据
4. 识别 iOS 相关岗位
5. 将结果写入本地 SQLite 数据库
6. 导出全量岗位 Excel 和“近半年 iOS 岗位”专表

## 2. 环境要求

- Python `3.12` 左右版本（当前虚拟环境为 `3.12`）
- macOS / Linux 均可
- 需要浏览器渲染能力（Playwright）

安装依赖：

```bash
pip install -r requirements.txt
```

如果首次使用 Playwright，可能还需要安装浏览器：

```bash
python -m playwright install chromium
```

如果项目使用虚拟环境，推荐直接执行：

```bash
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m playwright install chromium
```

## 3. 快速开始

### 3.1 默认用法：仅导出最近半年 iOS 数据

现在直接运行：

```bash
python pipeline.py
```

会默认执行：

- 从本地数据库读取已有岗位数据
- 导出“近半年 iOS 岗位”Excel

输出文件示例：

- `data/ios_jobs_近半年_2026-06-24.xlsx`

> 注意：这个命令 **不会重新抓取全量网站**，只会基于当前数据库导出近半年 iOS 数据。

### 3.2 导出全量 Excel + 近半年 iOS Excel

```bash
python pipeline.py --export
```

会同时生成：

- 全量岗位导出：`data/jobs_YYYY-MM-DD.xlsx`
- 近半年 iOS 导出：`data/ios_jobs_近半年_YYYY-MM-DD.xlsx`

### 3.3 跑每日全流程

```bash
python pipeline.py --daily
```

该流程会依次执行：

1. 刷新单位名单
2. 自动发现招聘页 / ATS
3. 抓取岗位
4. 导出结果

也可以通过脚本执行：

```bash
./run_daily.sh
```

日志会写入：

- `data/daily.log`

### 3.4 分阶段执行

#### 只刷新单位名单

```bash
python pipeline.py --stage list
```

#### 只做招聘页发现

```bash
python pipeline.py --stage discover
```

#### 只抓岗位

```bash
python pipeline.py --stage crawl
```

#### 只抓某一类单位

```bash
python pipeline.py --stage crawl --type 央企
python pipeline.py --stage crawl --type 市属国企
python pipeline.py --stage crawl --type 事业单位
```

#### 调试时限制单位数

```bash
python pipeline.py --stage discover --limit 10
python pipeline.py --stage crawl --limit 10
```

#### 仅保存 iOS 岗位

```bash
python pipeline.py --stage crawl --ios-only
```

## 4. 数据流说明

项目的核心数据流如下：

1. `sources/` 采集单位名单
2. `store/db.py` 将单位写入 `units` 表
3. `discovery/` 基于官网发现 `career_url` 和 `ats_type`
4. `crawlers/` 根据 ATS 类型或官网页面抓取岗位
5. `extract/filter_ios.py` 标记是否为 iOS 岗位
6. `store/db.py` 将岗位写入 `jobs` 表
7. `store/export.py` 导出 Excel

## 5. 目录结构说明

```text
北京招聘HC/
├── config.py
├── pipeline.py
├── run_daily.sh
├── requirements.txt
├── README.md
├── data/
├── sources/
├── discovery/
├── crawlers/
├── extract/
└── store/
```

下面分别说明各目录和文件职责。

## 6. 根目录文件说明

### `config.py`

全局配置文件，集中管理：

- 数据目录路径
- SQLite 数据库路径
- Excel 导出路径
- 近半年时间窗口（月数）
- HTTP 请求超时、限速、重试参数
- User-Agent
- iOS 关键词 / 排除词
- 北京地区关键词
- ATS 域名特征
- 常见招聘页路径

### `pipeline.py`

项目主入口，负责将整个流程串起来。

主要能力：

- `stage_list()`：汇总单位名单
- `stage_discover()`：发现招聘页 / ATS
- `stage_crawl()`：抓取岗位
- `stage_export()`：导出全量 + iOS 表
- `stage_export_ios_recent()`：仅导出近半年 iOS 表
- `run_daily()`：执行每日全流程

### `run_daily.sh`

每日定时任务脚本。

功能：

- 切换到项目目录
- 调用 `pipeline.py --daily`
- 将执行日志写入 `data/daily.log`

适合配合 `crontab` 使用。

### `requirements.txt`

Python 依赖清单。

## 7. data/ 目录说明

`data/` 用于存放运行产物和中间数据。

### `data/jobs.db`

SQLite 数据库文件。

主要包含两张表：

- `units`：单位信息
- `jobs`：岗位信息

### `data/companies.json`

导出的单位清单 JSON 文件。

来源于单位表，便于快速查看当前已纳入跟踪的单位数据。

### `data/jobs_YYYY-MM-DD.xlsx`

全量岗位导出文件。

### `data/ios_jobs_近半年_YYYY-MM-DD.xlsx`

近半年、北京地区、命中 iOS 关键词的岗位导出文件。

### `data/daily.log`

每日任务运行日志。

### `data/cache/`

预留缓存目录，由配置文件自动创建，可用于后续缓存抓取数据或页面响应。

## 8. sources/ 目录说明

`source/`（实际目录名为 `sources/`）负责“单位名单收集”。

### `sources/sasac_central.py`

抓取国务院国资委央企名录。

功能：

- 获取央企名称
- 提取官网链接
- 输出标准化单位记录

### `sources/sasac_beijing.py`

抓取北京市属国企名单。

功能：

- 获取北京市属国企列表
- 输出单位基础信息

### `sources/sydw_beijing.py`

抓取北京事业单位相关来源之一。

### `sources/sydw_rsj.py`

抓取人社系统事业单位相关来源之一。

### `sources/high_value.py`

补充高价值重点单位。

适合人工维护少量但非常关键的目标单位。

### `sources/known_sites.py`

维护“已知官网候选地址”并做校验。

功能：

- 为部分市属国企提供候选官网列表
- 逐个校验页面是否可达、是否不是错误页
- 返回验证通过的官网地址

## 9. discovery/ 目录说明

`discovery/` 负责“从官网中找到招聘入口”。

### `discovery/find_career_page.py`

招聘页发现器。

功能：

- 打开单位官网首页
- 分析页面链接文本
- 根据“招聘 / 加入我们 / career / jobs”等关键词评分
- 过滤明显不是招聘入口的链接
- 找到最可能的招聘页
- 识别对应 ATS 类型

### `discovery/detect_ats.py`

ATS 类型识别器。

功能：

- 根据 URL、HTML、iframe、链接域名等信息
- 识别页面使用的是哪种 ATS
- 常见类型包括：`beisen`、`wecruit`、`dayee`、`moka`、`zhilian`

## 10. crawlers/ 目录说明

`crawlers/` 负责“真正抓岗位”。

### `crawlers/browser_util.py`

Playwright 浏览器封装。

功能：

- 启动无头 Chromium
- 渲染 JS 页面
- 提取页面最终 URL、HTML、链接、iframe
- 为 discovery 和通用站点爬虫提供渲染能力

### `crawlers/http_util.py`

共享 HTTP 请求工具。

功能：

- 封装 GET / POST JSON / POST FORM 请求
- 兼容部分老旧 TLS 站点
- 放宽证书校验，适配部分历史网站
- 提供容错请求方法

### `crawlers/ats_beisen_api.py`

新版北森 ATS 爬虫。

功能：

- 直接调用北森 JSON 接口
- 分页抓取社会招聘 / 校园招聘
- 提取岗位名、地点、发布日期、薪资、JD 文本等字段

适用于新版 `italent` 风格的北森站点。

### `crawlers/ats_beisen.py`

旧版 / 服务端渲染北森页面爬虫。

功能：

- 抓取北森列表页 HTML
- 解析岗位列表
- 提取招聘类别、单位、工作城市、发布时间、薪资等

### `crawlers/ats_wecruit.py`

Wecruit ATS 爬虫。

功能：

- 适配 `hotjob.cn` 体系招聘站
- 请求其接口或列表数据
- 统一输出岗位结构

### `crawlers/site_generic.py`

通用官网招聘页兜底爬虫。

当目标站点不是标准 ATS，或者 ATS 无法识别时使用。

功能：

- 渲染招聘页
- 必要时继续下钻一层到职位列表页
- 从链接中识别“像职位标题”的文本
- 输出候选岗位

这种方式精度不如专用 ATS 爬虫，但覆盖面更广。

## 11. extract/ 目录说明

`extract/` 负责“岗位筛选与识别逻辑”。

### `extract/filter_ios.py`

iOS 岗位识别模块。

功能：

- 根据岗位标题和 JD 文本识别是否是 iOS 岗位
- 支持英文关键词与中文关键词
- 支持负向排除词
- 返回是否命中以及命中原因
- 提供北京地区判断能力

## 12. store/ 目录说明

`store/` 负责“数据库存储和导出”。

### `store/db.py`

SQLite 存储层。

功能：

- 初始化数据库结构
- 单位去重写入 / 更新
- 岗位去重写入
- 更新招聘页发现结果
- 查询单位列表

数据表说明：

#### `units`

用于存放单位基础信息：

- 单位名称
- 单位类型
- 官网地址
- 招聘页地址
- ATS 类型
- 来源
- 区域

#### `jobs`

用于存放岗位信息：

- 岗位名称
- 地点
- JD
- 薪资
- 发布日期
- 申请链接
- 是否 iOS
- 命中原因
- 抓取时间
- 去重键

### `store/export.py`

Excel 导出模块。

功能：

- 导出全量 `units + jobs` Excel
- 导出“近半年 iOS 岗位”专表

近半年 iOS 专表过滤条件：

- `is_ios = 1`
- 工作地点包含“北京”
- `publish_date` 在最近半年内，或者发布日期为空

## 13. 常见执行方式总结

### 只导出最近半年 iOS

```bash
python pipeline.py
```

### 导出全量 + 最近半年 iOS

```bash
python pipeline.py --export
```

### 跑全流程

```bash
python pipeline.py --daily
```

### 仅抓岗位

```bash
python pipeline.py --stage crawl
```

### 仅抓 iOS 岗位

```bash
python pipeline.py --stage crawl --ios-only
```

## 14. 当前实现特点

项目当前实现偏向：

- **轻量**：SQLite + Excel 即可完成闭环
- **可维护**：来源、发现、抓取、筛选、导出分层清晰
- **可扩展**：新增 ATS 或新增数据源都比较方便
- **实用导向**：优先保证可跑、可导出、可人工复核

## 15. 后续可扩展方向

后续如果继续完善，可以考虑：

- 增加更多 ATS 适配器
- 增加失败重试和断点续跑
- 增加岗位变更检测（新增 / 下线 / 变更）
- 增加更细的地区和岗位类别筛选
- 增加命令行参数文档和示例输出
- 增加自动化测试

## 16. 注意事项

- 很多国企 / 政府网站稳定性一般，偶发失败是正常现象
- 一些官网必须依赖浏览器渲染，速度会慢于纯 HTTP 抓取
- 通用站点兜底爬虫更强调覆盖率，结果建议人工复核
- iOS 识别依赖关键词，属于实用筛选，不等于 100% 语义理解

---

如果后续你继续扩展模块，建议同步更新本 README，确保“命令怎么跑、数据从哪里来、每个模块做什么”始终清晰。
