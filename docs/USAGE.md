# 使用说明

## 1. 运行演示

```bash
python run_demo.py
```

这个命令只使用 `data_sample/` 中的样例评论，不连接手机。

## 2. 准备手机采集环境

需要准备：

- Android 手机
- 已开启开发者选项和 USB 调试
- 电脑可以使用 `adb devices` 看到设备
- 如果使用 `collect-u2`，需要安装 `uiautomator2`

建议先手动打开目标应用的公开评论区，再运行采集命令。这样可以减少误点和误采集。

## 3. 当前评论页采集

```bash
python main.py collect-u2 --output output/comments.txt --max-items 200
```

特点：

- 会读取当前屏幕上的文本元素
- 会尝试点击“展开”以保留长评论
- 会过滤常见按钮、价格、纯数字和页面元信息
- 会把每条评论保存为一行

## 4. ADB UI Tree 采集

```bash
python main.py collect-adb --output-dir output/adb --max-swipes 80
```

特点：

- 使用 `uiautomator dump` 保存当前 UI Tree
- 解析 XML 中的 `text` 和 `content-desc`
- 自动向上滑动并去重保存评论

## 5. 评论感官分析

```bash
python main.py analyze \
  --input output/comments.txt \
  --dictionary data_sample/sensory_dictionary.csv \
  --output-dir output/analysis
```

输出：

- `comment_sensory_scores.csv`：每条评论的维度分数
- `dimension_summary.csv`：各维度汇总

## 6. 发布前检查

公开仓库前建议检查：

- `output/` 是否已经加入 `.gitignore`
- 是否只放样例数据或统计结果
- 是否移除了个人联系信息、交易配送细节、登录凭据和非公开对话
- README 是否说明项目只用于学习、科研和公开评论分析
