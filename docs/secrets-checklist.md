# 密钥和账号清单

只列**需要什么、放在哪里、谁保管**。这里不写任何密钥或密码的值。公开的编号（D1 数据库编号、网址、邮箱地址）为了写进配置可以写在这里。以后新增密钥，只在这里加一行名称。

规则：

- 真实的值只由业主保管（建议用密码管理器）。任何代理都不得把值写进代码、文档、提交记录、日志或聊天。
- 业主自己输入密钥；代理只提供命令。命令会单独询问值，不要把值写在命令里。
- 代理可以把一个值从 Cloudflare 直接送进 Worker secrets（例如 Turnstile 密钥、随机生成的签名密钥），前提是值不显示、不保存。
- 怀疑泄露了：立刻换新的，再告诉开发方和审查方。

## 账号

| 账号 | 用途 | 保管 | 状态 |
| --- | --- | --- | --- |
| GitHub | 存放代码（私有仓库） | 业主 | 已有 |
| 域名注册商 | 网站地址和邮箱域名 | 业主 | 已在 Cloudflare 注册 |
| Cloudflare | 网站托管、询盘数据库（D1）、图纸存储（R2）、防机器人验证（Turnstile） | 业主 | R2（免费额度，$0/月）、D1、Turnstile 已开通（2026-12-19）；Worker 已建但未部署 |
| 域名邮箱（Microsoft 365） | 收询盘；系统也用它发通知 | 业主 | 已能登录（2026-12-19）；sales@ 改共享邮箱待办，见下文"邮箱结构" |
| Microsoft Entra 应用 `jinchen-site-notify` | Worker 用它以 sales@ 发通知邮件 | 业主 | 已注册（单租户、无 Entra API 权限）；发信权限见下文"限制只能以 sales@ 发信" |

## 电脑上的文件（git 已忽略，不会上传）

| 名称 | 放在哪里 | 用途 | 保管 | 状态 |
| --- | --- | --- | --- | --- |
| COMPLIANCE_PRIVATE_TERMS | 项目根目录的 `.env`；以后还要放进 GitHub 的仓库密钥 | 合规自检用的客户名称，防止误写到网站上 | 业主 | 已有 |
| SITE_URL | `.env` | 正式网址 `https://www.jinchenindustrial.com`，不是秘密 | 业主确定 | 已写入 |
| PUBLIC_TURNSTILE_SITE_KEY | `.env` | Turnstile 的公开站点密钥，不是秘密 | 业主 | 已写入（2026-12-19） |
| PUBLIC_PREVIEW | `.env` 或构建环境 | 预览版开关，正式上线时必须是 false（`.env` 里不写就是 false） | 开发方 | 不写 |
| CLOUDFLARE_API_TOKEN | `.env` | wrangler 和部署脚本用它操作 Cloudflare，**是密钥** | 业主 | 已写入；令牌名 `jinchen-site-deploy`，2027-03-18 过期 |
| CLOUDFLARE_ACCOUNT_ID | `.env` | Cloudflare 账户编号，不是秘密 | 业主 | 已写入 |
| FILE_LINK_SECRET（测试值） | `.dev.vars` | 只在本机测试用，不能和正式值相同 | 审查方 | — |

`CLOUDFLARE_API_TOKEN` 的权限只有这些（2026-12-19 业主在 Cloudflare 后台建）：

- 本账户：Workers Scripts 编辑、Workers R2 Storage 编辑、D1 编辑、Turnstile 编辑、Account Settings 读取；
- 只限 jinchenindustrial.com：Zone 读取、DNS 编辑、Workers Routes 编辑、Single Redirect 编辑。

wrangler 会自动读项目根目录的 `.env`，所以 `npm run deploy`、`npm run db:migrate:remote` 不需要另外登录。上线后换一个新令牌，旧的删掉。

## Cloudflare 上的密钥（Worker `jinchen-site` 的 secrets）

2026-12-19 已全部存好。查看名称（不显示值）：`npx wrangler secret list --name jinchen-site`。

| 名称 | 用途 | 状态 | 保管 |
| --- | --- | --- | --- |
| TURNSTILE_SECRET_KEY | 核对提交的人不是机器人 | 已存（从 Turnstile 直接送入） | Cloudflare 后台可随时查看 |
| FILE_LINK_SECRET | 给图纸下载链接签名，防止别人猜到；续签过期链接（`npm run inquiry:links`）时本机也要用同一个值 | **要重新生成**：现在的值是开发方随机生成直接存入的，没有人保管，续签用不了 | 业主，存密码管理器 |
| INQUIRY_TO | 收询盘通知的邮箱地址 | 已存：sales@jinchenindustrial.com | 业主 |
| GRAPH_TENANT_ID | Microsoft 365 发邮件用 | 已存 | 业主 |
| GRAPH_CLIENT_ID | 同上 | 已存 | 业主 |
| GRAPH_CLIENT_SECRET | 同上，**12 个月后过期**（约 2027-12-19，以 Entra 后台显示为准），到期前要换 | 已存（业主在自己的终端里输入） | 业主 |
| GRAPH_SENDER | 发通知用的邮箱地址 | 已存：sales@jinchenindustrial.com | 业主 |

重新生成 FILE_LINK_SECRET：在密码管理器里新建一条，生成 64 位随机密码（字母和数字）并保存，然后在 PowerShell 里运行 `npx wrangler secret put FILE_LINK_SECRET --name jinchen-site`，提示时粘贴。现在还没有询盘，换值没有影响；上线后再换会让已发出的下载链接失效。

Worker `jinchen-site` 是存密钥时自动建的空 Worker，没有网站内容，workers.dev 和预览网址都关着，也没有绑定域名。第一次 `npm run deploy` 会把网站部署到它上面。

更换 Graph 客户端密钥：在 Entra 后台新建一个密钥，然后在终端运行 `npx wrangler secret put GRAPH_CLIENT_SECRET --name jinchen-site` 并粘贴新值，最后删掉旧密钥。

## 邮箱结构

| 邮箱 | 类型 | 用途 |
| --- | --- | --- |
| yangcheng@jinchenindustrial.com | 个人邮箱（有许可证），含别名 info@ | 业主自己用。网站通知应用**不能**访问 |
| sales@jinchenindustrial.com | 共享邮箱，显示名 JINCHEN Sales（免费，不需要许可证，账号不能直接登录） | 网站显示的邮箱；收询盘通知（INQUIRY_TO），也是通知的发件人（GRAPH_SENDER） |

yangcheng@ 对 sales@ 有 FullAccess（Outlook 里自动出现）和 SendAs（能以 sales@ 的名义回信）。以后有同事负责报价，就给他也加这两个权限，不用共享密码。

## 限制只能以 sales@ 发信（Exchange Online）

不在 Entra 里给 Mail.Send：Entra 授予的 Mail.Send 对公司所有邮箱都有效。改用 Exchange Online 的"应用 RBAC"：只给 `Application Mail.Send` 角色，范围 `jinchen-sales-only` 只匹配共享邮箱 sales@。

| 步骤 | 状态 |
| --- | --- |
| Exchange 里登记应用（New-ServicePrincipal） | 已完成（2026-12-19） |
| 开启组织自定义（Enable-OrganizationCustomization，一次性，关不掉） | 已提交（2026-12-19），等微软生效 |
| 1. 从 yangcheng@ 移除 sales@ 别名 | **待办** |
| 2. 新建共享邮箱 sales@（JINCHEN Sales），禁止账号直接登录 | **待办** |
| 3. 给 yangcheng@ FullAccess（自动映射）和 SendAs | **待办** |
| 4. 管理范围 `jinchen-sales-only`（`PrimarySmtpAddress -eq 'sales@jinchenindustrial.com'`），给应用分配 `Application Mail.Send` | **待办**，要等组织自定义生效 |
| 5. Test-ServicePrincipalAuthorization：sales@ 为 InScope True，yangcheng@ 为 InScope False | **待办** |

脚本在开发方电脑的 `.cache/tools/exo-scope.ps1`，不在仓库里。每一步改动前都会说明并等你输入 y。已经完成的步骤会自动跳过，可以重复运行。第 1 至 3 步现在就能做；第 4 步如果提示组织自定义还没生效，过 2 小时再运行。

```powershell
powershell -ExecutionPolicy Bypass -File "E:\Build website\jinchen-site\.cache\tools\exo-scope.ps1"
```

## 待写入（等审查方推送后，开发方 pull 再写入；本轮不改 `worker/` 和 `wrangler.jsonc`）

| 名称 | 写到哪里 | 值 |
| --- | --- | --- |
| D1 数据库编号 | `wrangler.jsonc` 的 `d1_databases[DB].database_id` | `73679398-7520-48e0-9dec-a80801b52d0c`（数据库 `jinchen-inquiries`，北美西部，2026-12-19 建） |
| vars.NOTIFIER | `wrangler.jsonc` | `graph`；等上面"限制只能以 sales@ 发信"五步全部完成再改 |
| vars.SITE_URL | `wrangler.jsonc` | `https://www.jinchenindustrial.com`（必须与 `.env` 的 SITE_URL 相同） |
| 正式域名 | `wrangler.jsonc` 的 `routes` | `[{ "pattern": "www.jinchenindustrial.com", "custom_domain": true }]`，见 [域名方案](domain-plan.md)；**切换那天再加** |

已经在线上、不需要写进仓库的：

- R2 bucket `jinchen-inquiries`：私有；规则 `expire-inquiry-files` 让 `inq/` 下的对象 90 天后删除，审查方的部署检查已认可。另有 Cloudflare 默认规则：没传完的上传 7 天后清掉。
- D1：已执行 2026-12-19 的 `worker/schema.sql`（含 attempts、last_error_at、retry_after 三列和全部索引）。schema 以后再改，就运行 `npm run db:migrate:remote`。
- Turnstile 站点 `jinchen-site`：托管模式，域名 jinchenindustrial.com 和 www.jinchenindustrial.com。

## 网站上显示的邮箱

`src/data/site.ts` 的 `email` 已填 `sales@jinchenindustrial.com`（2026-12-19）。

## 仓库以外，由业主单独保管

- 客户名称，以及客户集团产品线的原文清单；
- 供货协议和律师意见；
- 支持网站数字和承诺的单据（出货单证、检验记录、镀锌厂报告等）。
