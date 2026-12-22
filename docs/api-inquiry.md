# 询盘接口与 Cloudflare 部署

## 提交询盘

向同源 `POST /api/inquiry` 发送 `multipart/form-data`。浏览器发送 FormData 时让浏览器自动填写 boundary。脚本用 `Accept: application/json`。浏览器导航或接受 HTML 且没有明确请求 JSON 时使用 303。先发送文本字段（包括蜜罐和令牌），最后发送所有 `files`。网页在构造 FormData 后按原顺序重新追加附件，不改控件位置。

| 字段 | 规则 |
| --- | --- |
| name | 必填，去首尾空白后 1–100 字符 |
| email | 必填，有效邮箱，最多 254 字符 |
| company / country | 可选，分别最多 150 / 80 字符 |
| message | 必填，去首尾空白后 10–5000 字符 |
| products | 可选，可重复，空值视为未选择。最多 20 个，每个符合 `^[a-z0-9-]{1,64}$`，存入去重后的 JSON 数组 |
| configs | 可选，单个字符串，最多 8192 个 UTF-8 字节。预留为最多 5 项的 JSON 数组，每项为 `{ type, version, params }`。当前只检查字节数，原样存入 configs_json，空值存 NULL，不解析结构或执行内容 |
| files | 同名文件字段 0–5 个，单个和合计均 ≤ 5 MB，1 MB = 1024² 字节。无名称且长度为零表示未选择 |
| cf-turnstile-response | 必填且必须排在文件前，最多 2048 字符。服务端向 [Siteverify](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/) 验证成功状态与当前主机名 |
| website | 蜜罐，填入内容后返回正常成功响应，丢弃数据，不通知、不占用最终限流名额。每次命中只写固定日志 `Inquiry honeypot hit`，按该事件统计次数，不写编号、IP、字段值、文件名或令牌 |
| phone / quantity / consent | 兼容现有表单。电话与数量可选，分别最多 40 / 200 字符，附到留言末尾。网页要求勾选同意，接口收到 consent 时只接受字符串 true |

文件名剥离路径、规范化并过滤字符，主体最多 80 个字符。扩展名不区分大小写。仅检查前 4096 字节，PDF 以 `%PDF` 开头，PNG 和 JPG/JPEG 检查对应魔数，DXF 含 `SECTION`，DWG 以 `AC10` 开头。其他扩展名一律拒绝，包括 STEP/STP。服务端不解析图纸、不执行内容。文件头校验不能保证文件安全，下载后按不可信附件处理。

## 响应

成功返回 200 和 `{"ok":true,"id":"<uuid>"}`，HTML 提交成功返回 303 到 `/inquiry/sent/`。POST 失败返回 `{"ok":false,"errors":[{"field":"email","message":"Enter a valid email address."}]}` 形式的错误列表。400 额外给出 `error` 错误码及 `fields` 字段到提示的映射，兼容现有表单。

HTML 提交失败返回 303 到 `/inquiry/failed/`（无查询参数）。关闭 JavaScript 后如果无法获取 Turnstile 令牌，公开站点仍会返回 turnstile 错误，不能绕过校验。

| HTTP | code | 含义 |
| --- | --- | --- |
| 400 | validation | 字段不合规、超过 5 个附件、格式不匹配、表单损坏 |
| 400 | turnstile | 缺少令牌、验证失败或主机名不符 |
| 413 | too_large | 单文件、总大小或 multipart 解析上限超限 |
| 415 | media_type | 未按 multipart/form-data 提交 |
| 429 | rate_limited | 同一 IP 滚动 60 分钟内已占用 5 个名额 |
| 500 | server | 缺少配置、验证服务不可用、无法限流、文件保存失败或询盘无法持久交付 |

其他方法返回 405 和 Allow，不跳转。未知 API 路径返回 404。

## 存储、通知与清理

- 对 Cloudflare 提供的 IP 做独立用途的 HMAC-SHA256，只存摘要。D1 表 inquiry_slots 用一条条件插入预占名额，失败时释放。缺失 IP 的请求共用一个限流组。
- 把文件写入私有 R2 的 `inq/{yyyy}/{mm}/{id}/{n}-{安全文件名}`，年月使用 UTC，序号从 1 开始。D1 表 inquiries 只存询盘及文件引用，结构见 [schema.sql](../worker/schema.sql)。
- 先入库再通知。console 只记录编号和附件数，不发邮件。Graph 以纯文本发送摘要和下载链接，不附加文件。初始通知结果为 console、notified 或 pending。重试到期变为 failed，人工跟进确认后为 handled，删除过程中为 deleting。Graph 失败但入库成功仍返回成功，进入下方的自动重试流程。限流正常且只有询盘写入失败时，Graph 接受邮件也算成功。两者都失败会尝试删除本次 R2 对象并释放名额。
- `GET /api/files/:id/:n?exp=&sig=` 用 HMAC-SHA256 签署路径和 Unix 秒级到期时间，签发后 7 天失效，过期时间不能超过当前时间加 7 天。按 D1 文件记录找存储路径，缺少记录时仅在最近 90 天的 R2 月份前缀内查找对应编号，不从签名反推月份。签名错误、过期返回 403，文件不存在返回 404。成功仅提供禁止缓存的附件下载。持有链接即可下载，禁止记录完整 URL 或转发。轮换 FILE_LINK_SECRET 会使旧链接失效并重置 IP 分组。
- 表单上传的图纸保存 90 天，询盘记录保存 2 年，客户可要求提前删除。期限从询盘创建时刻计算。定时任务每小时清空到期的 files_json，删除早于两个日历年前的询盘及其限流记录，并清理超过一小时的限流记录。到达 90 天立即拒绝正常下载。R2 实体文件由下方生命周期规则清理。[Cloudflare 说明](https://developers.cloudflare.com/r2/buckets/object-lifecycles/)指出实际清理通常在到期后 24 小时内完成。上线前核对隐私承诺和实际删除时间。

### 上传和免费计划 CPU 验证

- 直接调用接口也受限制。请求体上限为 5 MiB 加 128 KiB 的字段与边界开销。先检查 Content-Length，再按流累计，附件合计超过 5,242,880 字节立即拒绝。解析最多 48 个字段，每个头部 8 KiB、文本字段 32 KiB。为限制异常碎片和反复伪造边界的 CPU 开销，超过 `max(4096, ceil(请求体字节上限 / 1000))` 次非结束读取（当前 5374 次，覆盖每块 1000 或 1024 字节的满额请求）或 256 次无效边界后缀也返回 413。
- 遇到第一个附件头，先验证 Turnstile、再预占限流名额，通过后才迭代附件正文。网络层可能已将头和部分正文放在同一个数据块。令牌缺失或靠后、验证失败、限流均不会写 R2。无附件时在字段校验后验证。Siteverify 和 Graph 不跟随重定向。
- 通过验证后仅保留有界数据块和文件头，整张表单有效才经 [FixedLengthStream](https://developers.cloudflare.com/workers/runtime-apis/streams/transformstream/) 逐个写入私有 R2，无需预先创建分段。每个请求最多保留 5 MiB 文件内容，另有解析和运行时开销。
- 2026-12-19 Windows 本机实测。独立 workerd 进程运行打包的 Worker，合成随机内容的 PDF，模拟 Siteverify、D1、R2 消费流和 Graph 接口，实际执行请求解析、校验、哈希、签名和邮件构造。每组预热 20 次，再测 6 批，每批 100 次。取进程 TotalProcessorTime 增量除以请求数，单位 ms/请求。数据预先生成，未计入网络等待。Chrome 提交的整段耗时另计。

| 附件 | 输入块 | 平均 CPU | 最慢批均值 |
| --- | --- | --- | --- |
| 1 × 5 MiB | 64 KiB | 7.24 | 9.84 |
| 5 × 1 MiB | 64 KiB | 6.07 | 8.13 |
| 1 × 5 MiB | 16 KiB | 5.86 | 6.88 |
| 5 × 1 MiB | 16 KiB | 5.91 | 9.69 |

四组平均值比 [Workers Free 的 10 ms 限额](https://developers.cloudflare.com/workers/platform/limits/#cpu-time)低 2.76–4.14 ms。批均值接近上限，不能证明每次请求都达标。保留 5 MiB，不设置 limits.cpu_ms。

**上线前必须在线上实测满额附件。** 对外开放前，用正式域名、Turnstile、D1、R2 和 Graph 分别测试单个 5 MB 和 5 个合计 5 MB 的合成附件，逐次查看 Workers Logs 的 CPU time（不看浏览器等待时间）和错误。检查正常分块和小分块，确认满额不返回 413、多 1 字节返回 413。记录实际读取次数和最小块大小，不记录请求内容。本地 1000 和 1024 字节分块功能测试不能证明线上 CPU 有余量。**只要出现 1102 或单次 CPU 超过 8 ms，就暂停上线，把后端单个和合计上限降到 3 MB，通知开发方同步修改前端限制、提示和文案。** 更新边界测试和相关登记，重新构建并按 3 MB 满额复测，确认通过再开放。

### 通知重试和待处理汇总

- 首次通知计入 attempts。每小时 UTC 第 12 分钟，Graph 模式按上次失败时间和创建时间选出近 7 天的 pending，最多 20 条。持续未送达满 72 小时即转 failed，停止自动重试。last_error_at 只存最近失败时间。retry_after 是 15 分钟的发送占用期限，防止两个任务同时领取。发送成功转 notified，表示 Graph 已接受请求，仍需检查退信。邮件送出后若 D1 写回中断，恢复后可能重复通知，按询盘 ID 去重。
- 每天 UTC 00:30（北京时间 08:30）单独触发一次汇总。Graph 模式只统计查询时仍为 pending 和 failed 的记录，已标记 handled 的记录不再计入。有未处理通知才发给 INQUIRY_TO，只含两项计数和查询命令。无联系人、图纸或下载链接。汇总失败只写通用错误日志，不改变状态，不影响每小时的清理和重试。console 模式不发邮件。
- 每个工作班次查看 D1 的 pending、failed 和邮件退信，按创建时间跟进。工程或销售团队在 1–2 个工作日内回复并跟进，不承诺在此期间完成报价。不能等到 72 小时重试结束才处理。D1 写入失败而 Graph 兜底成功的记录只能在通知中找回，需按邮件中的 ID 人工检查 R2 和邮箱。
- 旧库和新库都执行同一迁移命令。脚本先执行 schema.sql，再检查表结构，只补缺少的列，保留已有数据。远端上线前先备份 D1，再执行迁移，最后发布新 Worker。

### 本地管理命令

使用 Node 24 和已登录正确账户的 Wrangler。默认操作远端。仅测试本地时在末尾加 `--local`，PowerShell 请把 npm 的分隔符写成 `'--'`，并核对确认提示中的目标环境。下面的占位符需换成实际参数。

```sh
npm run inquiry:pending
npm run inquiry:show -- <inquiry-id>
npm run inquiry:resolve -- <inquiry-id>
npm run inquiry:links -- <inquiry-id>
npm run inquiry:delete -- <email>
```

- `npm run inquiry:pending` 分页列出所有待通知和通知失败的编号、创建时间、状态、尝试次数和上次失败时间。不改状态。查本地库用 `npm run inquiry:pending -- --local`。这个列表只反映通知结果，不能判断业务员有没有回复。
- `inquiry:show` 按完整 UUID 显示一条询盘的时间、通知状态、联系人、公司、国家、邮箱、留言（含已填写的电话和数量）、品类、配置及附件清单。清单按原顺序给出安全文件名和字节数，旧记录缺少大小时为 null。只查 D1，不读 R2，不输出附件内容、存储键、签名链接或 IP 摘要。清单不代表文件仍可下载。查看命令在本进程关闭 Wrangler 磁盘调试日志。只在受控终端查看，勿转存或分享输出。正在删除的记录不可查看。
- 人工跟进完成后执行 `inquiry:resolve`。命令默认直接更新远端，只将指定 UUID 的 failed 原子改为 handled，保留询盘和附件，不发信、不改变保留期限。重复操作、编号不存在、正在删除或其他状态均报错且不更改记录。用 `inquiry:pending` 确认已从待办消失。已生成的汇总不会撤回。
- 续签时 SITE_URL 沿用生产构建的环境文件读取顺序，进程变量优先。只在受控终端进程里注入与 Worker 一致的 FILE_LINK_SECRET，完成后清除。命令通过 Wrangler 读取 D1，逐个核对 R2 对象，保留原序号，只输出仍存在且在 90 天内的文件链接。Wrangler 的读取结果直接丢弃，不生成本地图纸。新链接有效期 7 天，不能延长图纸保留时间。不要保存终端输出或把链接放进工单。
- 核实请求人身份后按完整邮箱匹配，忽略 ASCII 字母大小写。先列出 ID、创建时间、图纸数量。仅输入小写 `yes` 才处理所列快照。逐条标记 deleting，先删 R2，再删限流记录和询盘。正在发送的记录会拒绝删除，等待发送结束后重新执行。中断时保留未完成条目的引用，可重新执行并再次核对。完成后再查询一次，检查有无新增记录。
- 删除命令只覆盖能从 D1 找到的询盘及文件。Graph 邮件、退信、D1 未入库的兜底图纸和电脑下载副本须由负责人另行核对处理。每月按收件箱通知编号核对 D1，单独追查仅邮件兜底的记录和文件。由邮件直接收到的附件按业务往来记录管理，收到删除请求时一并处理。表单图纸的电脑下载副本按同一 90 天期限删除，已经合作的按业主确认的例外另行管理，站点 R2 不自动延期。

## 本地运行

1. `npm ci`。仅在本地被忽略的 `.dev.vars` 设置随机的 FILE_LINK_SECRET，使用独立测试值。保持 NOTIFIER 为 console。本地也需要验证。自动化测试模拟 Siteverify 答复，手动联调时需配置独立测试组件的 TURNSTILE_SECRET_KEY，并在对应主机名下获取新令牌。
2. 设置 PUBLIC_PREVIEW 为 true 后执行 `npm run build`，再执行 `npm run db:migrate:local` 和 `npx wrangler dev --local`。预览网页禁用真实提交，可在另一个终端用以下命令测试本地接口（示例为 Bash，先将一次性令牌放入 TEST_TOKEN）。
3. 确认返回 200、控制台有 ConsoleNotifier 编号，并在本地 D1 核对状态。自动测试运行 `npx vitest run` 和 `npm run check:worker`。

```sh
curl -H "Accept: application/json" -F "name=Test" -F "email=buyer@example.org" -F "message=Please quote this part" -F "consent=true" -F "cf-turnstile-response=$TEST_TOKEN" http://127.0.0.1:8787/api/inquiry
```

## 首次生产部署清单

1. `npx wrangler login`，确认账户与域名。创建私有 R2 桶 **jinchen-inquiries**，关闭公共访问，不给桶绑定域名。在桶的生命周期规则中为前缀 `inq/` 设置 90 天后删除，或执行一次 `npm run r2:lifecycle`。用 `npx wrangler r2 bucket lifecycle list jinchen-inquiries` 核对规则。单独部署 Worker 不会创建这条规则。
2. 创建 D1 数据库 **jinchen-inquiries**，将 UUID 填入 [wrangler.jsonc](../wrangler.jsonc) 的 database_id，执行 `npm run db:migrate:remote`。确认 Worker **jinchen-site** 绑定 DB、FILES 和 ASSETS，定时触发器为 `12 * * * *` 和 `30 0 * * *`。本轮已填 database_id 和 vars.SITE_URL。
3. 为正式域名创建 Turnstile 组件，构建环境设置 SITE_URL（真实 HTTPS 地址）、PUBLIC_TURNSTILE_SITE_KEY、PUBLIC_PREVIEW=false。由前端维护者填好 src/data/site.ts 中的 site.email。
4. 在正确账户下用以下命令逐项交互输入密钥，不把值放进命令行、代码、日志或公开构建变量。FILE_LINK_SECRET 使用密码管理器生成的独立高熵随机密钥。正式上线前七项都要设置。当前签名密钥没有留存，须由业主先在密码管理器生成并保存新值，再按[密钥清单](secrets-checklist.md)更新 Worker，验证签发、续签和下载。

```sh
npx wrangler secret put TURNSTILE_SECRET_KEY
npx wrangler secret put FILE_LINK_SECRET
npx wrangler secret put INQUIRY_TO
npx wrangler secret put GRAPH_TENANT_ID
npx wrangler secret put GRAPH_CLIENT_ID
npx wrangler secret put GRAPH_CLIENT_SECRET
npx wrangler secret put GRAPH_SENDER
```

5. 邮箱开通前仅用 console 做本地测试。开通后在 Microsoft Entra 配置[应用凭证](https://learn.microsoft.com/en-us/graph/auth-v2-service)及 [Graph sendMail](https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0) 的 Mail.Send 应用权限，限制发件邮箱范围。把 wrangler.jsonc 中 vars.NOTIFIER 切换为 graph，并将 vars.SITE_URL 设置为与生产构建一致的 HTTPS 源地址（无路径、无结尾斜杠），用于定时重试的文件链接。
6. 生产构建必须走 `npm run build`，不得直接运行 `astro build`。部署运行 `npm run deploy`，它会拒绝 console、全零或缺少的 D1 ID、错误的 R2 绑定，并用 Wrangler 查询 jinchen-inquiries 生命周期。查询失败、规则停用、前缀不是精确的 inq/、未设置 90 天对象过期或重试网址不一致都会停止。通过后强制关闭预览并重新执行生产构建，成功后才发布 Worker 与 dist。不得直接调用 wrangler deploy 绕过这些检查。
7. 在 Workers & Pages → jinchen-site → Settings → Domains & Routes 给 **Worker** 添加正式自定义域名。为 `/api/inquiry` 的 POST 配置 Cloudflare 边缘限流。核对 DNS、HTTPS、Turnstile 允许的域名和 SITE_URL 一致。使用无敏感内容的图纸验证提交、D1、R2、通知、下载及过期拒绝，确认后开放真实询盘。
