# 照片视觉身份证 Skill · Photo Visual ID

> [glm-image-skills](../README.md) 的三个 skill 之一。另两个是[图片风格蒸馏](../image-style-distill/README.md)和[风格视频成片](../style-video-episode/README.md)。

> 给一张图，出一张 16:9 的专业可视化分析板：原图标注、核心关键词、构图线稿与机位、关键细节放大、光影与色彩、六色配色（真实采样的 HEX）、中英文反推提示词。

把任何照片 / 插画拆解成一份**可复制的创作公式**。为 GLM 等具备视觉理解能力的大模型设计：模型负责看懂图，脚本负责把结论画成一块出版级的信息板。

![街角咖啡店插画的分析板](docs/board-cafe.jpg)

## 它解决什么问题

看到一张好图，想知道"它为什么好看、我怎么复现"。文字分析读起来累、留不下来；直接让生图模型画一张分析板，又会重绘原图、编造色值、把中文写花。

这个 skill 把两件事分开：

- **模型看图**：视觉判断、决定标注什么、每句结论怎么说。
- **脚本画图**：原图像素原样上板，细节从原图原分辨率裁切，色值在原图上采样，文字由排版引擎绘制。

所以成图是**忠实**的：原图不被篡改，颜色是真的，中文没有错字，每条坐标都精确对应画面里的东西。

## 工作原理与流程

```
图片 ──▶ prep.py ──▶ grid.jpg（坐标网格）+ prep.json（配色候选 / 光影统计）
                          │
                          ▼
                    模型深度看图，写 analysis.json
                          │
                          ▼
                    render.py ──▶ 3840×2160 分析板 + QC 报告
                          │
                          ▼
              模型看预览图，按 warnings 修改 ──▶ 重渲染（通常 2 轮内收敛）
```

| 步骤 | 做什么 |
|---|---|
| 1. 准备 | `prep.py` 生成带百分比刻度的坐标网格图，并提取配色候选、九宫格明暗统计等客观数据 |
| 2. 看图 | 模型对照网格图观察，判断第一 / 第二视觉焦点、核心记忆点、不可替代的视觉条件 |
| 3. 写分析 | 把结论写进 `analysis.json`，所有坐标用占原图的百分比 |
| 4. 渲染 + 质检 | `render.py` 出图并报告问题（文字溢出、卡片重叠、色值与命名不符…），修改后重渲 |
| 5. 交付 | 一张成图 + 4–6 行关键结论 |

分析板固定七个模块：**01** 原图与视觉标注 · **02** 核心关键词锚点 · **03** 构图与机位分析（自动线稿 + 红色辅助线）· **04** 关键细节参考 · **05** 光影与色彩特征 · **06** 配色参考 · **07** 完整反推提示词。

竖幅原图用「原图全高 + 右侧两行」版式，横幅 / 方形原图用「左上原图 + 右侧三列 + 底部横条」版式，自动选择。

## 安装

**依赖**：Python 3.9+，Pillow，numpy（装了 opencv-python 线稿更干净）。字体优先 Noto Sans / Serif SC，其次微软雅黑、苹方。

### 方式一：项目级（推荐）

把 `photo-visual-id/` 目录放进项目的 `.agents/skills/`：

```bash
cp -r photo-visual-id <你的项目>/.agents/skills/
```

### 方式二：全局

```bash
cp -r photo-visual-id ~/.agents/skills/
```

### 依赖

```bash
pip install pillow numpy opencv-python
```

之后在对话里丢一张图，说"分析这张图"即可触发。也可以手动跑脚本：

```bash
python photo-visual-id/scripts/prep.py   photo.jpg
# 编辑 视觉分析-photo/analysis.json
python photo-visual-id/scripts/render.py 视觉分析-photo/analysis.json
```

## 测试示例

### 示例一 · 竖幅绘本插画

输入：`examples/01-street-cafe/cafe.jpg`（1296 × 1728，3:4）。分析配置：[analysis.example.json](examples/01-street-cafe/analysis.example.json)

![街角咖啡店](docs/board-cafe.jpg)

- **第一焦点**：暖光橱窗，全图最亮最暖处。**第二焦点**：右下回望的柯基。
- **记忆点**：晾晒的红围巾 → 红帽 → 红包袋，一条自上而下的绛红线索。
- **构图**：石质门洞构成框中框，深色人群压住左下，视线沿队伍走到柯基。
- **光**：左上方低角度暖阳侧光，店内橙黄灯光作为第二光源，前景近剪影。
- **配色**：日晒砖橙 `#DE8758` · 奶石灰白 `#E4D4C6` · 深藏青 `#1D232C` · 绛红 `#7B3330` · 暖驼棕 `#794F3A` · 冷灰蓝 `#748185`

### 示例二 · 横幅风景照片

输入：`examples/02-lake-sunset/boat.jpg`（3840 × 2160，16:9，[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Golden_sunset_silhouette_of_a_small_boat_on_a_calm_lake.jpg)，CC0）。分析配置：[analysis.example.json](examples/02-lake-sunset/analysis.example.json)

![落日湖面](docs/board-boat.jpg)

- **第一焦点**：撑篙人剪影，全图唯一的竖线。**第二焦点**：落日光晕，全图最亮处。
- **记忆点**：一小片深色剪影压住一大片金色光晕的非对称均衡。
- **构图**：地平线居中，小船与落日分列两侧、几乎同高。
- **光**：逆光剪影，光源在画面内靠近水平线，云层把光揉软。
- **配色**：深夜蓝 `#04070F` · 焦橙 `#A03A08` · 落日金 `#D39939` · 琥珀 `#D6822B` · 暖灰棕 `#6A5146` · 青灰蓝 `#242531`

## 目录结构

```
photo-visual-id/
├── README.md                   # 本文件
├── SKILL.md                    # 流程：准备 → 看图 → 写 JSON → 渲染质检 → 交付
├── references/
│   ├── analysis-guide.md       # 怎么看图、怎么下判断、提示词怎么写
│   └── schema.md               # analysis.json 每个字段的说明 + 完整示例
├── scripts/
│   ├── prep.py                 # 坐标网格图 + 配色候选 + 光影统计
│   ├── render.py               # analysis.json → 分析板 + QC 报告
│   ├── pv_lineart.py           # 构图线稿自动提取
│   ├── pv_layout.py            # 版式（竖幅 / 横幅两种骨架）
│   ├── pv_modules.py           # 七个模块的绘制
│   ├── pv_draw.py              # 绘图底座：超采样图形、中英混排换行、自适应字号
│   └── pv_fonts.py             # 字体解析（可变字体字重）
├── examples/                   # 测试输入 + 对应的 analysis.json
└── docs/                       # README 用图
```

## 设计原则

- **忠实第一**。原图不重绘，细节从原图裁，色值在原图采。冲突时优先保证真实、准确、可读。
- **证据优先**。分析板上的每句话都来自画面里看得见的证据；焦距、光圈、后期只能从效果反推，一律用推测语气。
- **图决定内容**。不预设题材、不套固定标签：人像看脸和光，建筑看几何和透视，风景看层次和天光。
- **不堆赞美**。"极具张力"换不成任何画面信息；"前景大衣接近剪影"才能复现。

## 已知限制

- 成图 3840 × 2160；原图分辨率更低时上板会偏软（脚本会提示）。
- 构图线稿是算法从原图提取的墨线 + 明暗调子，硬边少的图（雾、柔光、纯渐变）线稿偏稀疏，属正常。
- 没有安装 OpenCV 时会退回 Pillow 实现，线条略粗。
- 只支持本地图片文件；网址需先下载。

## License

代码部分 MIT。示例图片：`cafe.jpg` 为 AI 生成的测试插画；`boat.jpg` 来自 Wikimedia Commons，CC0。