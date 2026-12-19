# 询盘后端复核（`9912b1f`）

开发方，2026-12-19。独立复核审查方提交 `9912b1f`（流式上传、部署保护、Graph 重试、保留期清理），以 `d33687e` 为基准。未修改 `worker/`、`scripts/` 和 `wrangler.jsonc`。

**结论**　代码逻辑基本正确，测试可以复现，部署检查对真实的 R2 规则判断正确。上线前有两件事必须先解决：一是 Workers 免费计划的 CPU 上限，二是图纸链接签名密钥没有人保管（后者是开发方上一轮配置造成的）。另有一处防滥用的改进建议。

## 必须修

### 1. 免费计划下，大图纸上传会超出 CPU 上限

- 位置：`worker/multipart.ts:18–55`、`worker/uploads.ts:51–66`。每个字节都要经过 JavaScript 查找分隔符，再复制进 64 KiB 缓冲区。
- 复现：在本机 Node 24 里直接运行 `worker/multipart.ts`，用 64 KiB 分块模拟网络送来的请求，按 `UploadBatch.stage` 的方式复制。JIT 预热后测得：1 MB 约 1 ms，5 MB 约 5.5 ms，20 MB 约 19 ms，5 个 10 MB 文件（50 MB）约 53–56 ms。脚本在 `.cache/scratch/bench-multipart.mts`，不在仓库里。
- 影响：Workers 免费计划每个请求只有 10 ms CPU，账户目前没有开 Workers 付费计划。超过约 10 MB 的上传很可能以错误 1102 失败，访客只能看到失败。表单承诺单个 20 MB、合计 50 MB。Cloudflare 服务器和本机速度不同，但数量级差距足以说明问题。
- 建议：业主决定是否开通 Workers 付费计划（$5/月，默认每个请求 30 秒 CPU）。不开就要把上传上限降到约 5 MB，同时修改前端 `rules.ts`、Worker 和页面文案。
- **业主决定（2026-12-19）**：留在免费计划，暂不支持 3D，最多 5 个、合计 5 MB。前端已改；Worker 的限制和 STEP 类型待审查方改。上线前在正式环境实测一次 5 MB 上传。

### 2. 图纸链接签名密钥没有人保管（开发方的配置问题）

- 位置：`scripts/inquiry.mjs:19–23`、`docs/api-inquiry.md:59–63,82`。
- 上一轮开发方随机生成 FILE_LINK_SECRET，直接存进了 Worker，没有显示，也没有保存。但 `npm run inquiry:links` 续签链接时，要在本机进程里填入和 Worker 相同的值，运维说明也要求用密码管理器生成。所以现在没有人能续签过期链接。
- 建议：业主在密码管理器里生成一个 64 位随机值并保存，然后运行 `npx wrangler secret put FILE_LINK_SECRET --name jinchen-site` 粘贴。目前还没有询盘，换值没有副作用。已写进[密钥清单](../secrets-checklist.md)。

## 应该修

### 3. 图纸在验证码和频率限制之前就开始上传

- 位置：`worker/inquiry.ts:104–108`、`worker/form.ts` 读取循环、`src/components/InquiryForm.astro`（Turnstile 在附件之后）。
- 浏览器按页面顺序发送字段。Turnstile 的 `cf-turnstile-response` 排在 `files` 后面，所以 Worker 收到令牌之前已经把文件分段写进 R2。分段上传不可见，失败时会中止，这一点没问题。但没有令牌的请求也会消耗 R2 写入次数（每 5 MiB 一次 UploadPart，外加每个文件的创建和中止）和上面第 1 条的 CPU，而且不受每小时 5 次的限制。
- 建议：
  - 开发方把 Turnstile 移到附件之前，让令牌先到；
  - 审查方在收到令牌后立即验证，并拒绝在有效令牌之前出现的文件；
  - 上线时在 Cloudflare 后台给 `/api/inquiry` 加一条限流规则（免费计划有一条额度）。

### 4. 提交结果的跳转地址

- 位置：`worker/inquiry.ts:111,117`。
- 前端本轮新增了 `/inquiry/sent/` 和 `/inquiry/failed/`。`/thank-you/` 已 301 到 `/inquiry/sent/`，所以成功跳转现在也能用。
- 失败时仍跳到 `/contact/?error=<code>`，访客看不出失败。这正是上传审查第 1 条的问题。
- 建议审查方改成：成功 303 到 `/inquiry/sent/`，失败 303 到 `/inquiry/failed/?error=<code>`。约定已写进 `AGENTS.md` 的 Inquiry API。

## 建议

- `npm run inquiry:links` 只从当前进程读 SITE_URL，不读 `.env`；`scripts/production-env.mjs` 已有读取 `.env` 的函数，可以复用。
- Graph 发出了邮件、但 D1 没写入的询盘，按邮箱删除时查不到（审查方已在交接审查中指出）。业主每月例行检查时，要对照收件箱里的询盘编号。

## 已核对、没有发现问题

| 项目 | 结论 |
| --- | --- |
| 分段上传 | 除最后一段外每段正好 5 MiB，符合 R2 分段规则。64 KiB 以内的小文件整块写入。`commit` 先写小文件，再完成分段。失败时 `finally` 中止分段，并删除已写对象 |
| 表单解析 | 分隔符长度和字符检查、48 个字段上限、8 KiB 头部上限、文件内容里出现类似分隔符的字节、截断请求，都有处理 |
| 文件名 | `safeName` 和 `validKey` 的规则一致：字母、数字、下划线、连字符，最多 80 个字符，加八种扩展名。下载时文件名做了编码 |
| 下载链接 | IP 哈希和文件签名用不同的 HMAC 前缀；过期时间不超过 7 天；只接受 `exp` 和 `sig` 两个参数；响应禁止缓存，并加沙箱 |
| 保留期 | `cleanup` 删除满两年的询盘，90 天后清空文件记录。R2 规则删除 `inq/` 下满 90 天的对象。和本轮隐私政策"提交之日起 24 个月"、图纸 90 天一致 |
| 重试 | 领取和读取在同一条 D1 语句里完成，两个定时任务不会重复发送。15 分钟租约；3 天后转为 failed |
| 迁移 | `migrate.mjs` 可重复运行，逐列检查后才补列。远程 D1 已按新 schema 建好 |
| 部署检查 | `hasExpiry` 对线上 bucket 实际返回 true；NOTIFIER、database_id、SITE_URL 没配好时会阻止部署 |
| 删除命令 | 邮箱用十六进制字面量拼进 SQL，不会注入。先删 R2，再删 D1 记录。已在租约中的记录不会被删除 |

## 验证记录

- `npx vitest run`：28 项通过；`node --test scripts/test`：11 项通过；`npx tsc -p worker`：通过。
- CPU 测量：`node --experimental-strip-types .cache/scratch/bench-multipart.mts`，Windows 11 台式机，Node 24.16。
- 没有部署，也没有在正式 Cloudflare 上发过真实请求。
