# 询盘后端第二轮复核（`b400a0e`）

开发方，2026-12-20。复核审查方提交 `b400a0e`（先验证令牌再读附件、5 MiB 上限、提交结果跳转、每日汇总），对应交接文档待办第 1 项"复核本轮上传、通知和验证码顺序"。范围：`worker/`、`scripts/inquiry.mjs`、`src/components/InquiryForm.astro` 的提交处理器、`docs/api-inquiry.md`，并核对 `AGENTS.md` 第 6 节。没有改 `worker/`、`scripts/` 里的任何文件。

**结论**　后端逻辑是对的：验证码和限流确实在读附件之前，5 MB 和文件类型前后端一致，通知、重试和删除的并发处理没有发现漏洞，[上一轮复核](backend-review.md)的第 1、3、4 项已在代码里解决（第 1 项还差线上满额实测），第 2 项签名密钥仍等业主重新生成。代码里没有必须修的问题。必须修的只有一项文档问题（开发方自己的）：`AGENTS.md` 第 6 节还写着旧的限制和跳转，和现在的 Worker 对不上。另有 5 项应该修，最重要的两项：一是失败后验证码没有重置，买家要多点两次；二是"failed"状态永远不会结束，每日汇总会一直发。

## 必须修

### 1. `AGENTS.md` 第 6 节和现在的 Worker 不一致（开发方，只改文档）

`AGENTS.md` 说"规则只放这里"，但第 6 节有 6 处已过时。虽然写了"两者不同以 api-inquiry.md 为准"，下一个代理仍可能照着旧说法把 Worker "改回去"。

| `AGENTS.md` 第 6 节现在写的 | 实际（代码和 [api-inquiry.md](../api-inquiry.md)） |
| --- | --- |
| "the Worker still allows 20 MB each and 50 MB in total until the reviewer changes it" | Worker 单个和合计都是 5 MiB（`worker/form.ts:6`） |
| files 一行："the Worker still accepts them [.step/.stp] until the reviewer changes it" | Worker 只收 6 种扩展名，STEP 拒收（`worker/form.ts:20–31`，`worker/links.ts:35`） |
| 失败跳转 `/inquiry/failed/?error=<code>` | 不带查询参数（`worker/inquiry.ts:115`），失败页也不读它（`src/pages/inquiry/failed.astro:8`） |
| "(the Worker still uses `/contact/?error=<code>` until the reviewer changes it)" | 已改为 `/inquiry/failed/` |
| `cf-turnstile-response`："required when TURNSTILE_SECRET_KEY is set" | 永远必填；没配密钥时返回 500，故意不放行（`worker/inquiry.ts:12`） |
| 没有写字段顺序 | 令牌必须排在所有 `files` 前面，否则 400 turnstile（`worker/form.ts:74–75`） |

建议：开发方下一轮按上表改写第 6 节，只描述现状，删掉"until the reviewer changes it"这类过渡说法。

## 应该修

### 2. 验证码令牌只能用一次，但失败后前端没有重置（开发方，`InquiryForm.astro` 提交处理器）

- 位置：`worker/form.ts:74–75`（有附件时，读到第一个附件就去核验令牌），`src/components/InquiryForm.astro:286–305`。
- Turnstile 令牌核验一次就作废。有附件的询盘在读到第一个附件时就核验了，之后无论是 500（D1 或 R2 出错）、429、413、服务端字段校验失败，还是网络中断，令牌都已用掉。前端只在收到 `turnstile` 错误时才 `turnstile.reset()`。
- 结果：买家看到"Your inquiry was not sent. Try again"，点重发，服务器回 400 turnstile，页面说"The spam check expired. Tick it again"，再勾一次、第三次发送才成功。5 MB 附件要传三遍。
- 另外两种情况：
  - 验证码还没完成就点发送：令牌为空，照样上传，到第一个附件被拒。
  - 验证码脚本加载不出来（被插件或公司网络拦截）：页面没有勾选框，提示却是"Tick it again"，也不给 sales@ 邮箱，买家走不下去。
- 建议：
  - 除成功外，每次请求结束（包括网络错误）都调用 `turnstile.reset()`；
  - 发送前检查 `cf-turnstile-response` 是否为空，为空就提示先完成验证，不发请求；
  - turnstile 错误的提示也带上 sales@ 邮箱。

### 3. "failed"状态没有出口，每日汇总会天天发（审查方，`worker/scheduled.ts`、`scripts/inquiry.mjs`）

- 位置：`worker/scheduled.ts:39,66`（转为 failed），`worker/scheduled.ts:45–58`（汇总统计所有 failed），`scripts/inquiry.mjs:69–83`。
- 询盘转成 failed 后，除了 2 年后清理或按邮箱删除，没有任何代码或命令能把它改掉。我在 `worker/` 和 `scripts/` 里搜过 `status=`，只有 pending、failed、notified、console、deleting 几种写法。
- 结果：只要出过一次通知失败，哪怕业务员早已人工跟进，每天 08:30 的汇总邮件都会写 "Failed: 1"，连发 2 年。大家会习惯性忽略，等到真正出现新的失败时就看不出来了。
- 建议：加一个 `npm run inquiry:resolve -- <id>`，把人工处理过的询盘标成 `handled`（汇总和 pending 列表都不再统计），或者汇总只统计最近 7 天转为 failed 的。同步更新 `api-inquiry.md` 的状态说明。

### 4. 通知发不出去时，没有命令能看到询盘内容（审查方，`scripts/inquiry.mjs`）

- `inquiry:pending` 只列编号、时间、状态，`inquiry:links` 只给图纸链接。Graph 连续失败时（权限出错、买家邮箱被 Graph 拒收等），业务员知道有询盘，却看不到买家姓名、邮箱和需求，只能自己写 SQL 去查 D1。网站承诺 48 小时内报价。
- 建议：加 `npm run inquiry:show -- <id>`，在终端显示联系方式、留言、所选品类和附件名（不落盘，不写日志），和 `inquiry:links` 一起用。

### 5. 网络分块很小时，合法的 5 MB 上传会被当成"太大"（审查方，`worker/multipart.ts:27`）

- `more()` 在读取请求体超过 4096 次时抛 `LimitExceeded`，返回 413。5 MiB 加上字段和边界，平均每块小于约 1.3 KB 就会超过这个次数。
- 复现：用 `worker/multipart.ts` 解析一个 5 MiB 附件，每次读取分别送 16384、4096、1460、1024 字节。前三种都通过，**1024 字节时返回 413**。脚本在 `.cache/scratch/reads-limit.mts`（不在仓库里），运行 `node --experimental-strip-types .cache/scratch/reads-limit.mts`。
- Cloudflare 线上实际交给 Worker 的块有多大，本机测不出来，而且可能和买家的网络有关（慢速移动网络）。真碰上了，买家会看到 "Your files are too large to send"，以为是文件太大。
- 建议：上线前的满额实测里，临时记录一次每个请求的读取次数和最小块大小（只记数字，不记内容），确认离 4096 很远；如果不远，就把这个上限和 CPU 一起重新评估，比如按字节数换算（`maxBytes / 512`）。实测时还要确认没有出现 413。

### 6. 蜜罐命中不留任何痕迹（审查方，`worker/form.ts:106`）

- 蜜罐字段叫 `website`。有些浏览器插件或自动填表工具会填 "website" 这类字段，`autocomplete="off"` 不一定拦得住。真买家一旦被误判，会看到成功页，询盘却被静默丢弃，日志里什么都没有。
- 建议：命中时记一行 `console.info('Honeypot', id)`（不带任何内容），上线后看看次数；如果有，再考虑把字段改成不容易被自动填写的名字（前后端一起改）。

## 可以不修

- **买家在保存阶段关掉页面**：上传完成后，Worker 依次写 R2、写 D1、发邮件。Cloudflare 在客户端断开后可能中止这次请求。如果正好停在写完 R2、还没写 D1 的时候，文件成为孤儿（90 天后由 R2 规则删除），名额占用 1 小时，买家也没看到成功页。影响小，可以不管；要管就用 `ctx.waitUntil` 包住保存和通知。
- **附件格式不符时不说是哪个文件**：`Choose a PDF, DXF, DWG, PNG or JPEG with matching contents.` 不带文件名，5 个附件时买家不知道是哪一个。前端只查扩展名，不查文件头，所以改名的文件（比如 PNG 改成 .jpg）要上传完才被拒。可以在消息里带上文件名。
- **少数合法文件会被拒**：文件名只有扩展名（`.pdf`，`worker/form.ts:36`）；PDF 前面有几个字节的前缀（规范允许 `%PDF` 不在第 0 字节）；DXF 开头的注释超过 4096 字节才出现 `SECTION`。都很少见，被拒后买家可以发邮件。
- **`form` 字段的错误前端不显示**：服务端返回 `fields.form`（"Send each field only once."、"Send a complete multipart form."）时，页面只说"Check the highlighted fields"，却没有高亮任何地方。正常表单不会触发。
- **Graph 拒收的回复地址**：服务端邮箱校验较宽，`a,b@c.d` 这类地址能通过，Graph 可能拒发，这条询盘会一直重试到 failed。前端 `type="email"` 已经拦住了正常买家，只影响手工构造的请求，而这类请求还要先通过验证码。
- **重试的子请求数**：每条重试要发 2 个外部请求（取令牌、发信），每批 20 条共 40 个，离免费计划每次 50 个的上限不远。现在没问题，以后把 `LIMIT 20` 调大之前要先把令牌改成整批共用。
- **文档小缺口**：`api-inquiry.md` 第 43 行说状态有 console、notified、pending，实际还有 failed 和 deleting。电话和数量附在留言后面，存进去的留言可能略超 5000 字，没有影响。

## 已核对、没有发现问题

| 项目 | 结论 |
| --- | --- |
| 5 MB 上限 | 前端 `rules.ts` 和 Worker 都是 5 × 1024² = 5,242,880 字节，单个和合计都用 `>` 判断：正好 5 MiB 两边都放行，多 1 字节两边都拒绝（`size.test.ts` 有单个和合计的边界测试）。请求体上限多留 128 KiB，正常表单的文字字段（留言 5000 字，即使全是中文或表情也只有十几 KB）、令牌和 5 个文件头远远用不完 |
| 文件类型 | 前端 `EXTENSIONS`、Worker `matchesHeader`、下载路径 `validKey`、`api-inquiry.md` 都是同样 6 种：pdf、dxf、dwg、png、jpg、jpeg。扩展名不区分大小写，空文件两边都拒绝 |
| 字段顺序 | JS 提交时，文字字段、蜜罐、令牌、consent 按页面顺序，附件删掉后重新追加到最后，顺序不变（`InquiryForm.astro:266–271`，表单控件位置没动）。没选文件时不发空文件，令牌在字段校验之后才核验。关闭 JS 时空文件排在令牌前，直接 400，跳到失败页，符合 noscript 提示 |
| 验证码顺序 | 第一个附件的头一到，就依次做 Siteverify、IP 哈希、D1 预占名额，然后才读附件正文。测试用只给一块数据的流验证了：令牌缺失、靠后、无效、名额已满时都只读了 1 块，R2 没有写入 |
| 写入时机 | 附件先放在内存里（最多 5 MiB），整张表单校验通过后才逐个写入 R2。字段不合格、蜜罐命中、验证失败都不会写 R2 |
| 限流 | 一条带条件的 INSERT 预占名额，并发的第 6 个请求拿不到。失败、蜜罐和校验错误都会在 `finally` 里释放，只有成功的询盘计数 |
| 通知顺序 | 先写 R2，再写 D1，再发通知。D1 记录带 15 分钟租约，定时任务不会和首发撞车；首发失败立刻可重试；两者都失败时删除本次文件、释放名额、返回 500；只有 D1 失败但邮件发出时返回 200，链接仍能下载 |
| 重复提交 | 成功后到跳转之间按钮会短暂恢复，但令牌已作废，第二次提交会被验证码挡住，不会产生重复询盘 |
| 重试和汇总 | 领取和读取在同一条 D1 语句里完成；72 小时转 failed；汇总单独触发，不含联系人和链接 |
| 删除和续签命令 | 参数用十六进制字面量拼进 SQL，不会注入；正在发送的记录拒绝删除；续签只给 90 天内、R2 里还在的文件；SITE_URL 已按上轮建议从 `.env` 读取 |
| 日志 | 只记询盘编号和附件数量，没有联系人、文件名、令牌或链接 |

## 验证记录

- `npm test`：Worker 34 项通过；`npm run test:scripts`：12 项通过；`npm run check:worker`：通过。
- 分块实验：`.cache/scratch/reads-limit.mts`，Windows 11，Node 24，结果见第 5 条。
- 其余结论来自读代码和推演，没有部署，也没有在线上发过请求。
