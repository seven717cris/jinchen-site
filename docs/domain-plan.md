# 域名绑定方案（写于 2026-12-19，尚未切换）

正式网址是 `https://www.jinchenindustrial.com`。根域名 `jinchenindustrial.com` 只做跳转：301 永久跳到 www，路径和查询参数保持不变。

**切换要等**：审查方的后端修复和审查完成，`wrangler.jsonc` 的待写入项写好（见[密钥清单](secrets-checklist.md)的"待写入"），业主同意上线。

## 现在的 DNS（2026-12-19 查看）

域名在 Cloudflare 上已生效（Free 套餐），SSL/TLS 模式是 Full。现有记录都是 Microsoft 365 的：

- MX：jinchenindustrial.com
- TXT：jinchenindustrial.com 两条（SPF 和微软域名验证）、_dmarc
- CNAME：autodiscover、selector1._domainkey、selector2._domainkey、enterpriseenrollment、enterpriseregistration

**这些记录一条都不能改，也不能删**，否则收发邮件会出问题。根域名和 www 现在都没有 A、AAAA 或 CNAME 记录，所以加网站记录不会和邮件记录冲突。

## 切换步骤（按顺序）

1. **部署网站到 www**（审查方）
   - 在 `wrangler.jsonc` 加：`"routes": [{ "pattern": "www.jinchenindustrial.com", "custom_domain": true }]`。
   - 运行 `npm run deploy`。Cloudflare 会自动为 www 建 DNS 记录和 HTTPS 证书，不需要手动加 www 记录。
   - 打开 `https://www.jinchenindustrial.com`，检查首页、/what-we-make/、询盘页；提交一次测试询盘，确认 sales@ 收到通知、能下载附件。
2. **给根域名建一个占位记录**（开发方或审查方，用 API 令牌，或在后台 DNS → Records 手动加）
   - 类型 `AAAA`，名称 `@`（即 jinchenindustrial.com），内容 `100::`，**Proxied（橙色云朵）打开**。
   - `100::` 是一个不指向任何服务器的保留地址，请求都由 Cloudflare 在边缘处理，交给下一步的跳转规则。
3. **建跳转规则**（后台 Rules → Redirect Rules → Create rule → Single Redirect，或用 API）
   - 名称：`apex to www`
   - 条件：`Hostname` equals `jinchenindustrial.com`
   - 动作：Dynamic，表达式 `concat("https://www.jinchenindustrial.com", http.request.uri.path)`，状态码 `301`，勾选 **Preserve query string**
4. **HTTPS 设置**（后台 SSL/TLS → Edge Certificates）
   - 打开 **Always Use HTTPS**，让 http 自动跳到 https。
   - HSTS 先不开，等网站稳定运行几周后再考虑，因为开了以后很难撤回。
5. **检查**

   ```powershell
   curl.exe -sI "http://jinchenindustrial.com/what-we-make/?a=1"
   curl.exe -sI "https://jinchenindustrial.com/what-we-make/?a=1"
   curl.exe -sI "http://www.jinchenindustrial.com/"
   ```

   - 前两条应返回 `301`，`Location: https://www.jinchenindustrial.com/what-we-make/?a=1`；
   - 第三条应跳到 `https://www.jinchenindustrial.com/`；
   - 再给 sales@ 发一封外部邮件，并从 sales@ 往外发一封，确认邮件没受影响。

## 出问题时怎么退回

- 网站有问题：在 Worker `jinchen-site` 的 Settings → Domains & Routes 删掉 www 自定义域名，网站随即下线。邮件不受影响。
- 跳转有问题：删掉 `apex to www` 规则和根域名的 `AAAA 100::` 记录。
- 不需要动任何 Microsoft 365 的记录。

## 相关配置

- `.env`：`SITE_URL=https://www.jinchenindustrial.com`（构建用，写进 canonical 和 sitemap）。
- `wrangler.jsonc`：`vars.SITE_URL` 必须与它相同（重试邮件里的链接用）。
- Turnstile 站点已包含 jinchenindustrial.com 和 www.jinchenindustrial.com 两个域名。
- API 令牌 `jinchen-site-deploy` 已有这几步需要的权限（DNS 编辑、Workers Routes 编辑、Single Redirect 编辑），只限这个域名。
