# glm-image-skills · 给大模型的两个看图 Skill

> **照片视觉身份证** + **图片风格蒸馏**。模型负责看图、下判断，脚本负责量数、画板——每次都产出一张出版级的大信息图：内容忠实，中文不出错。

为 GLM 等具备视觉理解能力的大模型设计，可在支持 `.agents/skills/` 目录的 Agent 环境里使用。装好之后，在对话里丢一张图、说一句话就行。

<table>
<tr>
<td width="50%"><a href="photo-visual-id/README.md"><img src="photo-visual-id/docs/board-cafe.jpg" alt="照片视觉身份证 · 街角咖啡店分析板"></a></td>
<td width="50%"><a href="image-style-distill/README.md"><img src="image-style-distill/docs/board-retro-watercolor.jpg" alt="图片风格蒸馏 · 复古欧风水彩蒸馏板"></a></td>
</tr>
<tr>
<td align="center"><b>照片视觉身份证</b> · 街角咖啡店插画</td>
<td align="center"><b>图片风格蒸馏</b> · 复古欧风水彩</td>
</tr>
</table>

## 两个 Skill

| | 照片视觉身份证 | 图片风格蒸馏 |
|---|---|---|
| 文件夹 | [`photo-visual-id/`](photo-visual-id/README.md) | [`image-style-distill/`](image-style-distill/README.md) |
| 输入 | 一张照片 / 插画 | 1–3 张同一种风格的参考图 |
| 产出 | 3840 × 2160 视觉分析板 | 4800 × 3200 风格蒸馏板 + 风格档案 |
| 回答的问题 | 这张图为什么好看，怎么复现 | 这种画风怎么变成可复用的提示词 |
| 板上有什么 | 原图标注、核心关键词、构图线稿与机位、关键细节放大、光影与色彩、六色配色、中英文反推提示词 | 参考图大图、中文锚定段、中文负面约束、场景段配方与示例、使用规则，底部一条依据带 |
| 方法学 | 通用照片视觉分析系统 | 百图斩的来图识别 SOP |

**怎么选**：想搞懂某一张图，用身份证；想复现某一种画风，用蒸馏。两者可以接力——身份证分析过的图，可以当作蒸馏的参考图。

## 共同的工作方式

两个 skill 的结构一样：一份 `SKILL.md` 告诉模型怎么做，`references/` 放方法学和字段说明，`scripts/` 负责准备素材和渲染成图。

```
图片 ──▶ 准备脚本 ──▶ 坐标网格图 + 客观数据（配色候选 / 量化指纹）
              │
              ▼
      模型深度看图，把结论写成 JSON
              │
              ▼
      渲染脚本 ──▶ 大信息图 + QC 报告
              │
              ▼
      模型看预览图，按 warnings 修改 ──▶ 重渲染（通常 2 轮内收敛）
```

- **模型看图，脚本画图。** 视觉判断交给模型；版式、排版、取色、裁切交给确定性的代码。
- **不用生图模型画板。** 生图模型会重绘原图、编造色值、把中文写花。这里的原图像素原样上板，细节从原图裁切，色值在原图采样。
- **证据优先。** 板上的每句结论都来自图里看得见的证据；推测的内容用推测的语气。
- **质检闭环。** 渲染脚本会报告文字溢出、条目数量不对、必备句缺失、判定与实测矛盾等问题，模型据此修改。

## 安装

**依赖**：Python 3.9+，Pillow，numpy；照片视觉身份证装了 opencv-python 线稿更干净。字体优先 Noto Sans / Serif SC，其次微软雅黑、苹方。

```bash
pip install pillow numpy opencv-python
```

### 方式一：项目级（推荐）

把两个 skill 文件夹放进当前项目的 `.agents/skills/`：

```bash
cp -r photo-visual-id image-style-distill <你的项目>/.agents/skills/
```

### 方式二：全局

```bash
cp -r photo-visual-id image-style-distill ~/.agents/skills/
```

## 使用

装好之后在对话里：

- 丢一张图，说"分析这张图" → 照片视觉身份证
- 丢 1–3 张同种风格的参考图，说"蒸馏这个风格" → 图片风格蒸馏

想手动运行、或者了解每个字段怎么填，看各 skill 的 README：

- [照片视觉身份证 · 详细说明](photo-visual-id/README.md)
- [图片风格蒸馏 · 详细说明](image-style-distill/README.md)

## 目录结构

```
glm-image-skills/
├── README.md                   # 本文件：两个 skill 的总览
├── photo-visual-id/            # Skill 一：照片视觉身份证
│   ├── README.md               # 原理、流程、安装、测试示例
│   ├── SKILL.md                # 给模型的流程说明
│   ├── references/             # analysis-guide.md · schema.md
│   ├── scripts/                # prep.py · render.py · 绘图模块
│   ├── examples/               # 两个测试示例（图 + analysis.json）
│   └── docs/                   # README 用图
└── image-style-distill/        # Skill 二：图片风格蒸馏
    ├── README.md
    ├── SKILL.md
    ├── references/             # sop.md · schema.md
    ├── scripts/                # fingerprint.py · render.py · 绘图模块
    ├── examples/               # 测试示例（参考图 + distill.json + 导出的档案）
    └── docs/
```

## License

代码部分 MIT。

示例图片：`cafe.jpg` 为 AI 生成的测试插画；`boat.jpg` 来自 Wikimedia Commons，CC0；`ref-a.png`、`ref-b.png` 取自「百图斩」项目自带素材（社媒帖子的 AI 生成配图），仅用于演示。图片风格蒸馏的方法学来自「百图斩」。  图片身份证参考了：黑科技宝库-图像逆向工程神器:把任何照片拆成可复制的创作公式(附提示词)


感谢社区支持： https://linux.do
