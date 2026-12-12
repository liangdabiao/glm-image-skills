# 即梦 Seedance 2.5 样片模式 · dreamina-canvas 视频路线

> 适用：用户点名「即梦 / Seedance / 样片」时，用本路线替代 skill 默认的 apiz MiniMax-H3 做 R2V 成片。
> 前置阅读：`dreamina-canvas-cli` SKILL（同机已装 1.3.0，cn 区，OAuth 已登录，VIP）。
> 首次验证：2026-12-11，《石碣村水战》集一《诱敌》30 秒 m2v 样片（节点已建、报价已取、尚未 run）。
> 打斗/动作戏完整 SOP（15s 变长块+生图级风格锚点+出片三步必修）见 [seedance-fight-sop.md](seedance-fight-sop.md)。

## 一、模型与规格（2026-12-11 实测）

| 项 | 值 |
|---|---|
| model id | `seedance_2.5_draft`（别名 `seedance2.5draft`，displayName 即梦 Seedance 2.5 (样片模式)） |
| generationKind | `sample`（样片） |
| 可用 mode | `m2v`（多模态参考，最多数十张图）、`t2v`（prompt 必填）、`first_last_frame`（首帧或首帧+尾帧） |
| 分辨率 | 样片**固定 480P**（不是可选项） |
| 宽高比 | 必填：21:9 / 16:9 / 4:3 / 1:1 / **3:4** / 9:16（关键帧 3:4 竖图直接对上） |
| 时长 | `--duration` 秒，**4–30 秒**；6 镜×5 秒=30 秒满打正好一集 |
| 样片有效期 | **7 天**，过期不可再转正片；交付样片时必须提醒用户 |
| 转正片 | `node promote video-sample --resolution 1080p|4k`（另一次扣费，需另询价）——**只在用户点名转正时做，不主动建议、不列入交付清单**（2026-12-11 用户明令「我没有要求1080p」） |
| 实测报价 | 30 秒 m2v 样片 = **270 积分（≈9 积分/秒）**，个人账号 2026-12-11；对照 apiz H3 480p = 12 积分/秒（样片便宜 25%，且能升 1080p） |
| 声音 | **Seedance 2.5 是全能视频大模型：角色对白、吆喝、歌声、音效、配乐、旁白——提示词里写了什么声音，样片就生成什么声音**（提示语有就有）。水墨动漫不需要对口型（真人短剧才需要）；旁白和口型是两回事 |

## 二、命令流（quote 免费；`--run` 前必须过用户报批）

```bash
# 0. 建画布（免费）
dreamina-canvas canvas create "<项目名>" > canvas.json 2>&1
# projectId 在 data.project.projectId（嵌套！不是 data.id）

# 1. 传参考关键帧（免费）
dreamina-canvas resource upload --project-id <P> --file kf-x-1.png > res-1.json 2>&1
# resourceId 在 data.resourceId

# 2. 建 m2v 样片节点（免费，不扣分）
dreamina-canvas node create video --project-id <P> --mode m2v \
  --model seedance_2.5_draft --ratio 3:4 --resolution 480P --duration 30 \
  --ref res:<id1> --ref res:<id2> ... \
  --title "<节点名>" --prompt "$(cat prompt.txt)" > node.json 2>&1
# nodeId 在 data.node.nodeId（形如 node_+10位小写crockford）

# 3. 报价（免费）
dreamina-canvas node quote --project-id <P> --node-id <N> > quote.json 2>&1
# data.items[0].maxCredits = 本次 run 的积分上限

# 4. 报批 → 用户点头后才执行：
#    铁律：报「数量/时长/档位/总价=数量×单价」对照余额，不足即停

# 5. 批准凭证（每次 confirm 生成新 token；ceiling 必须 = maxCredits 才保住核准价）
dreamina-canvas node confirm --project-id <P> --node-id <N> --credit-ceiling 270 --yes
# 从返回里取 creditConfirmationToken

# 6. 运行（提交 UUID 每节点一个；停顿后续跑必须复用同一 submitId）
SUB=$(python -I -c "import uuid;print(uuid.uuid4())")
dreamina-canvas node run --project-id <P> --node-id <N> --submit-id $SUB \
  --credit-token <token> --yes --wait

# 7. 下载样片
dreamina-canvas resource download <resourceId> --project-id <P> -o "样片-集一.mp4"

# 8. 用户验收样片后，7 天内转正片（另扣费，价需先询）
dreamina-canvas node promote video-sample --node-id <N> \
  --resolution 1080p --credit-ceiling <报价> --yes
```

## 三、提示词写法

- **风格锚点要给「生图级」细节（2026-12-11 九纹龙打斗样片 v1 失败教训）**：视频提示词开头只写「写意水墨速写风格，水墨留白、单色平涂、无字幕」一句太薄——动作一激烈模型就漂离风格。**必须把生图 episode json 里 anchor_cn 的关键句全文搬进视频提示词**（干笔纸底、留白比例、无轮廓线、宽笔墨块/细笔弧线、平涂一层一笔到位、色彩清单、造型锁、剪影纪律），并加一句「运动同样用水墨语言表现：刀光与身法拉出大动势墨团、飞白与速度线」。打斗 v2 实测风格全程守住。
- **时长默认 15 秒、时间块变长（2026-12-11 用户两次纠正）**：①打斗/动作类一律按 fight-prompt-director 默认 **15 秒**（135 积分），不是文戏流水线的 30 秒——时长是钱，用户没说 30s 就不准用 30s；②时间块**不准均分**：15s 基准=约 4 段、每段 3-4 秒（19-30s=五到七段、中段一次有效反转），起动 2 秒内、交锋两拍短接触、爆点前可插 2 秒静段蓄力——段长跟着戏剧功能走。
- 时间轴文学化：每段 `Xs：动作过程+运镜（@ImageN）`，与 `--ref` 传入顺序一一对应——**refs 的顺序就是 Image 编号**，这条是 H3 的经验；dreamina 的 prompt 引用语法是 `{{res:<resourceId>}}` / `{{node:<nodeId>}}`，`@ImageN` 在即梦是否生效**未实测**。
- 首跑建议：refs 按 @ImageN 的顺序传入 + 时间轴按同顺序描述（两边顺序一致就不会错位）；若首跑发现模型无视图片只照文字画，改在每段时间轴里显式写 `{{res:<id>}}` 再试。
- **动画声音六层（2026-12-11 用户纠正：这是动画，不是说书——角色之声与音效是主声源，旁白只是点缀）**：
  1. **角色之声（主）**：画内台词写明谁在说——`15-20s：阮小五把酒碗重重一顿，瞪眼喝问：「这水里捞食，日日看老天脸色！若能图个自在，便是死也值！」`——台词进对应时间段，就是角色的嗓音；
  2. **动作音效（主）**：桨声、凿船笃笃、水花扑通、铜钱哗啦、顿碗「当」、火箭破空呼啸——逐镜写明；
  3. **配乐 BGM**：笛箫/号子/战鼓，开头「音画设定」写一次方向，随情绪变化才逐镜标注；
  4. **环境底噪**：水声、苇叶沙沙、鸟鸣、月夜虫声，铺底写一次；
  5. **旁白（点缀）**：只在开场定场、大转场处一句，不逐段灌；
  6. **静**：该静的段明写「此刻万声俱寂，只余水声」，连 BGM 都退掉。
- **电影分镜写法（2026-12-11 状元桥实测模板，此前样片动作小＝只写了画面态没写动作与运镜）**：每段 = 机位与运镜 + 完整动作过程（起势→动作→到位）+ 台词/音效。示例骨架：
  `0-4s 特写起：刀落砧上剁臊子特写，肉屑飞溅，镜头缓推，主角的影子投上肉案越来越近（@Image1）；音效：剁肉笃笃、市井喧嚷。`
  `12-16s 甩镜慢镜肉雨：主角跳起把两包臊子劈面打去，镜头猛甩向对手，碎肉如雨泼洒半空，慢镜头里肉粒在脸上弹开（@Image4）；音效：哗啦炸开、人群哗然。`
  `20-25s 俯拍三连切：俯拍踏胸提拳怒喝；三个短切连打三拳——每切一拳战鼓一记；第三拳落，鼓点骤停，万声俱寂只余风声（@Image6）。`
  机位库：特写、过肩正反打、低角度仰拍、俯拍、甩镜、慢镜、跟随、环绕、升拉远景；静段明写「万声俱寂只余风声」。
- **完整参考案例**：《拳打镇关西·状元桥》逐字提示词+逐镜表+通用化模板见 [seedance-case-zhuangtouqiao.md](seedance-case-zhuangtouqiao.md)（2026-12-11 用户验收通过）。
- 末尾固定句：`全程水墨留白、单色平涂、无字幕`（把 skill 的负面纪律转成正句，即梦 prompt 无负面分支；水墨动漫不需要写对口型）。

## 四、与 style-video-episode 主流程的对接

1. 第 1 步（剧本/分镜/关键帧）不变；关键帧 3:4。
2. 第 3 步替换为：上传该集全部关键帧 → m2v 一条样片（每镜 4–5 秒，6 镜正好 30 秒满打；7 镜用 28 秒）→ 样片交用户审。
3. 用户验收后：promote 升 1080p → 下载正片。**声音按「动画声音六层」写进时间轴提示词**（角色台词+音效为主，旁白点缀），样片/正片自带全部人声与音效；仅当用户点名零积分旁白版时才走 edge-tts 路线。
4. 某镜不满意：可用 `first_last_frame`（该镜关键帧做首帧）单独重做该段，ffmpeg 硬切拼接。

## 五、坑位清单

- **余额对照必须用即梦自己的余额！**（2026-12-11 犯过）：即梦积分与 apiz 积分是两个独立账户，互不相通。即梦 CLI **没有余额查询命令**（只有 quote/confirm/run，服务端在 run 时强制校验余额、不足会拒绝且不扣分），对照余额要么问用户/看即梦网页积分页，要么用小 ceiling 试跑——**绝不能拿 apiz 的余额去判断即梦够不够**。当日误拿 apiz 544.99 对照即梦 810 报了「不足」，被用户纠正（其即梦有 4000+）。
- **并行竞态**：多条后台命令共用 `mkdir` 时，先单独建目录再发并行任务（王进定妆那条因 cd 抢跑直接失败，未扣费但白跑）。
- **GBK 乱码**：Git Bash 里 dreamina JSON 中文会花——一律输出重定向到文件，再用 `python -I` 以 utf-8 读；花的不代表服务端数据坏。
- **嵌套返回结构**：`canvas create` → `data.project.projectId`；`node create` → `data.node.nodeId`；别按顶层找。
- **confirm token 一次性**：每次 `node confirm` 生成新 token；ceiling 不等于 maxCredits 会被拒或锁不住核准价。
- **样片 7 天**：交付样片时连同有效期一起告诉用户；过期只能重新生成（重新走 quote/confirm/run）。
- **样片合并必须「concat filter 全重排」，只修视频帧率不够（2026-12-11 两次平台拒收教训）**：Seedance 样片帧率不规整，`concat -c copy` 直拷保留时间戳跳变→平台报「该视频内部存在时间戳跳变」。但只给视频加 `fps=30` 重压制**仍会被拒**——第二批坑在音频：各段音频采样率/声道不一致（Seedance 原生 44100Hz stereo，edge-tts 旁白版 24000Hz mono），concat demuxer 拼音频时时间基错乱，整段音频被吞（30 秒空洞）。**可靠配方（已实测两轮全绿）**：视频、音频各走一条 concat 链，逐段显式统一格式后由滤镜重排全部时间戳，成品脚本 `.work/hlm/merge_cfr.sh`：
  ```bash
  ffmpeg -i s1.mp4 -i s2.mp4 ... \
    -filter_complex "[0:v]fps=30,settb=AVTB,format=yuv420p[v0];[0:a]aresample=44100,asettb=AVTB,aformat=sample_fmts=fltp:channel_layouts=stereo[a0];... \
    [v0][v1]...concat=n=N:v=1:a=0[v];[a0][a1]...concat=n=N:v=0:a=1[a]" \
    -map "[v]" -map "[a]" -c:v libx264 -crf 18 -r 30 -fps_mode cfr -pix_fmt yuv420p \
    -c:a aac -b:a 128k -ar 44100 -avoid_negative_ts make_zero -movflags +faststart 输出.mp4
  ```
  **合并后必须反向验证再交付**：`ffprobe -show_entries frame=pts_time`（视频帧距应全部=1/30）+ `-show_entries packet=pts_time,duration_time`（音频包间距应全部=pkt时长，无空洞、无负 PTS）——上一版修复版就是漏了这步验证才把 30 秒音频空洞交给了用户。
- **单条样片上传前也要 CFR 归一化（2026-12-11 九纹龙打斗样片实测）**：Seedance 原生样片是 VFR（721 帧里 0.033s/0.05s 间隔混杂，均值约 24fps），外加 AAC 首包 -23ms 负 PTS——直接上传平台同样可能报时间戳问题。**交付上传版前一律**：用 `merge_cfr.sh` 以单输入跑一遍（fps=30 CFR 重压制）→ `python .work/hlm/verify_ts.py <成片>` 体检（视频帧距全=1/30、音频零空洞、无负 PTS），全绿才交付。
- **失败即停**：run 失败不重试烧钱，停下反馈用户（同主 skill 铁律 10）。

## 六、账目模板（汇报用）

```
Seedance 2.5 样片 · <项目名>
- 样片 N 条 × <时长>s × 9 积分/秒 = <总价>
- 余额 <X> → 扣后 <Y>（不足即停另行说明）
- 转正片（可选，7 天内）：1080p 报价 <待询>
- 旁白轨：edge-tts 免费
```
