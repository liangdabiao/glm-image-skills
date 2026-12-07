# 本仓库的协作约定

## 生图 / 生视频 / 配音（花钱的任务）必须先做前置检查

1. 先读这里的记忆索引与生成类笔记：
   `C:\Users\49707\.zcode\cli\memories\projects\glm-image-skills-193b1b68d5453957\memory\MEMORY.md`
   以及 `xyq-cli-working-notes.md`、`xyq-image-generation-specify-count.md`、`dreamina-cli-working-notes.md`、`apiz-cli-working-notes.md`、`paid-generation-sample-first.md`。
2. 再读目标 CLI 的本地文档（apiz 在 `D:\apiz-skill\`；小云雀在 `~/.zcode/skills/xyq-skill/`；即梦在 `~/.agents/skills/dreamina-canvas-cli/`）。
3. 确认四件事后才允许提交：**模型（用文档默认，除非用户点名）· 参考图参数名 · 每次 1 张 · 总张数 = 用户说的数**。
4. 先出 1 张样张给用户验收，通过后再批量。
5. 已确认的事实（余额、模型列表、单价、参数名）不要重复查；**不准拿付费 API 试错找参数**。

## 代码约定

- Python 脚本读写图片时用隔离模式，并补用户 site-packages：
  `python -I -c "import sys,site,runpy; sys.path.append(site.getusersitepackages()); s=sys.argv[1]; sys.argv=[s]+sys.argv[2:]; runpy.run_path(s, run_name='__main__')" <script.py> <args>`

## Git

- 推送 GitHub 必须走代理：`git -c http.proxy=http://127.0.0.1:7890 push origin main`。
