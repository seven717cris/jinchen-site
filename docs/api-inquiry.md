# 询盘接口与 Cloudflare 部署

## 提交询盘

向同源 `POST /api/inquiry` 发送 `multipart/form-data`。浏览器发送 FormData 时让浏览器自动填写 boundary。脚本用 `Accept: application/json`。接受 HTML 且没有明确请求 JSON 时使用 303。

| 字段 | 规则 |
| --- | --- |
| name | 必填，去首尾空白后 1–100 字符 |
| email | 必填，有效邮箱，最多 254 字符 |
| company / country | 可选，分别最多 150 / 80 字符 |
| message | 必填，去首尾空白后 10–5000 字符 |
| products | 可选，可重复，空值视为未选择。最多 20 个，每个符合 `^[a-z0-9-]{1,64}$`，存入去重后的 JSON 数组 |
| configs | 可选，单个字符串，最多 8192 个 UTF-8 字节。预留为最多 5 项的 JSON 数组，每项为 `{ type, version, params }`。当前只检查字节数，原样存入 configs_json，空值存 NULL，不解析结构或执行内容 |
| files | 同名文件字段 0–5 个，单个 ≤ 20 MB，合计 ≤ 50 MB，1 MB = 1024² 字节。无名称且长度为零表示未选择 |
| cf-turnstile-response | 公开站点必填。服务端向 [Siteverify](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/) 验证成功状态与当前主机名 |
| website | 蜜罐，填入内容后返回正常成功响应，丢弃数据，不通知、不计数 |
| phone / quantity / consent | 兼容现有表单。电话与数量可选，分别最多 40 / 200 字符，附到留言末尾。网页要求勾选同意，接口收到 consent 时只接受字符串 true |

文件名剥离路径、规范化并过滤字符，主体最多 80 个字符。扩展名不区分大小写。仅检查前 4096 字节，PDF 以 `%PDF` 开头，PNG 和 JPG/JPEG 检查对应魔数，STEP/STP 以 `ISO-10303-21` 起始，DXF 含 `SECTION`，DWG 以 `AC10` 开头。服务端不解析图纸、不执行内容。文件头校验不能保证文件安全，下载后按不可信附件处理。

## 响应

成功返回 200 和 `{"ok":true,"id":"<uuid>"}`，HTML 提交成功返回 303 到 `/thank-you/`。POST 失败返回 `{"ok":false,"errors":[{"field":"email","message":"Enter a valid email address."}]}` 形式的错误列表。400 额外给出 `error` 错误码及 `fields` 字段到提示的映射，兼容现有表单。

HTML 提交失败返回 303 到 `/contact/?error=<code>`。关闭 JavaScript 后如果无法获取 Turnstile 令牌，公开站点仍会返回 turnstile 错误，不能绕过校验。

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
- 先入库再通知。console 只记录编号和附件数，不发邮件。Graph 以纯文本发送摘要和下载链接，不附加文件。状态为 console、notified 或 pending。Graph 失败但入库成功仍返回成功，需人工查看 pending，当前没有自动重发。限流正常且只有询盘写入失败时，Graph 接受邮件也算成功。两者都失败会尝试删除本次 R2 对象并释放名额。
- `GET /api/files/:id/:n?exp=&sig=` 用 HMAC-SHA256 签署路径和 Unix 秒级到期时间，提交后 7 天失效。签名错误、过期返回 403，文件不存在返回 404。成功仅提供禁止缓存的附件下载。持有链接即可下载，禁止记录完整 URL 或转发。轮换 FILE_LINK_SECRET 会使旧链接失效并重置 IP 分组。
- 每日 UTC 03:12 清空超过 90 天记录的 files_json，保留其余询盘信息，清理已过期限流记录。文件本身由下面的 R2 生命周期规则删除。[Cloudflare 说明](https://developers.cloudflare.com/r2/buckets/object-lifecycles/)指出实际清理通常在到期后 24 小时内完成。上线前核对隐私承诺和实际删除时间。

## 本地运行

1. `npm ci`。仅在本地被忽略的 `.dev.vars` 设置随机的 FILE_LINK_SECRET，使用独立测试值。保持 NOTIFIER 为 console，只有回环地址的 console 模式在未设置 Turnstile 密钥时允许免验证。
2. 设置 PUBLIC_PREVIEW 为 true 后执行 `npm run build`，再执行 `npm run db:migrate:local` 和 `npx wrangler dev --local`。预览网页禁用真实提交，可在另一个终端用以下命令测试本地接口。
3. 确认返回 200、控制台有 ConsoleNotifier 编号，并在本地 D1 核对状态。自动测试运行 `npx vitest run` 和 `npm run check:worker`。

```sh
curl -H "Accept: application/json" -F "name=Test" -F "email=buyer@example.org" -F "message=Please quote this part" -F "consent=true" http://127.0.0.1:8787/api/inquiry
```

## 首次生产部署清单

1. `npx wrangler login`，确认账户与域名。创建私有 R2 桶 **jinchen-inquiries**，关闭公共访问，不给桶绑定域名。在桶的生命周期规则中为前缀 `inq/` 设置 90 天后删除，或执行一次 `npm run r2:lifecycle`。用 `npx wrangler r2 bucket lifecycle list jinchen-inquiries` 核对规则。单独部署 Worker 不会创建这条规则。
2. 创建 D1 数据库 **jinchen-inquiries**，将 UUID 填入 [wrangler.jsonc](../wrangler.jsonc) 的 database_id，执行 `npm run db:migrate:remote`。确认 Worker **jinchen-site** 绑定 DB、FILES 和 ASSETS，定时触发器为 `12 3 * * *`。
3. 为正式域名创建 Turnstile 组件，构建环境设置 SITE_URL（真实 HTTPS 地址）、PUBLIC_TURNSTILE_SITE_KEY、PUBLIC_PREVIEW=false。由前端维护者填好 src/data/site.ts 中的 site.email。
4. 在正确账户下用以下命令逐项交互输入密钥，不把值放进命令行、代码、日志或公开构建变量。FILE_LINK_SECRET 使用密码管理器生成的独立高熵随机密钥。前两项是公开站点必需的，其余五项在启用 Graph 前设置。

```sh
npx wrangler secret put TURNSTILE_SECRET_KEY
npx wrangler secret put FILE_LINK_SECRET
npx wrangler secret put INQUIRY_TO
npx wrangler secret put GRAPH_TENANT_ID
npx wrangler secret put GRAPH_CLIENT_ID
npx wrangler secret put GRAPH_CLIENT_SECRET
npx wrangler secret put GRAPH_SENDER
```

5. 邮箱开通前保持 console 并人工查看 D1。开通后在 Microsoft Entra 配置[应用凭证](https://learn.microsoft.com/en-us/graph/auth-v2-service)及 [Graph sendMail](https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0) 的 Mail.Send 应用权限，限制发件邮箱范围。把 wrangler.jsonc 中 NOTIFIER 切换为 graph 后重新部署。
6. 生产构建必须走 `npm run build`，不得直接运行 `astro build`。部署运行 `npm run deploy`，它会拒绝占位 D1 ID，强制关闭预览并重新执行生产构建，成功后发布 Worker 与 dist 静态文件。
7. 在 Workers & Pages → jinchen-site → Settings → Domains & Routes 给 **Worker** 添加正式自定义域名。核对 DNS、HTTPS、Turnstile 允许的域名和 SITE_URL 一致。使用无敏感内容的图纸验证提交、D1、R2、通知、下载及过期拒绝，确认后开放真实询盘。
