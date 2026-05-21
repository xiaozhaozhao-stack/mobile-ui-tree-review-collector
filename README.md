# Mobile UI Tree Review Collector

作者：赵文卓 / Zhao Wenzhuo

项目定位：基于 Android UI Tree 的公开评论采集与液态奶感官评价分析教学项目。

这个项目把手机屏幕上已经可见的公开评论文本整理成结构化数据，再用乳品感官词典、去重清洗和 TF-IDF 权重方法，分析评论中的外观、香气、新鲜度/品质、口感、滋味等维度。

## 项目用途

- 学习 Android UI Tree 文本采集流程
- 公开评论文本清洗、去重和保存
- 构建乳品感官词典和高频词表
- 将评论映射到液态奶感官评价维度
- 生成可复现的 CSV 分析结果
- 展示论文、课程项目或开源教学方法

## 安全边界

本项目只保留公开、合规、可教学的部分：

- 不包含网络层数据采集或平台限制绕过内容
- 不包含登录凭据、个人联系信息、交易配送细节或非公开对话
- 不采集不可公开访问的数据
- 不提供批量滥用、骚扰、绕开权限或破坏平台规则的方法

使用者应遵守目标平台服务条款、当地法律法规和研究伦理要求。公开发布数据前，请再次做匿名化和抽样处理。

## 项目结构

```text
.
├── README.md
├── LICENSE
├── NOTICE
├── requirements.txt
├── pyproject.toml
├── main.py
├── run_demo.py
├── src/
│   └── mobile_ui_tree_review_collector/
│       ├── adb_ui_tree_collector.py
│       ├── cli.py
│       ├── qda_export.py
│       ├── sensory_analysis.py
│       ├── storage.py
│       ├── text_cleaning.py
│       └── uiautomator2_collector.py
├── data_sample/
│   ├── sample_comments.txt
│   └── sensory_dictionary.csv
├── docs/
│   ├── ETHICS_AND_PRIVACY.md
│   ├── USAGE.md
│   └── YOUTUBE_SCRIPT.md
└── tests/
```

## 快速运行

```bash
python run_demo.py
```

运行后会在 `output/demo/` 中生成：

- `comment_sensory_scores.csv`
- `dimension_summary.csv`

## 安装依赖

```bash
pip install -r requirements.txt
```

如果只运行 demo，没有安装 `jieba` 时，程序会使用内置的简化分词逻辑；正式分析建议安装 `jieba`。

## 采集当前手机页面

方式一：使用 `uiautomator2`，适合已经手动打开评论区的场景。

```bash
python main.py collect-u2 --output output/comments.txt --max-items 200
```

方式二：使用 ADB UI Tree，适合需要保存 XML dump 和 CSV 的场景。

```bash
python main.py collect-adb --output-dir output/adb --max-swipes 80
```

## 分析评论

```bash
python main.py analyze \
  --input data_sample/sample_comments.txt \
  --dictionary data_sample/sensory_dictionary.csv \
  --output-dir output/analysis
```

## 开源说明

本仓库适合公开展示“方法”和“流程”，不建议公开完整原始评论大表。公开视频或论文材料中建议使用抽样数据、合成样例和统计结果。
