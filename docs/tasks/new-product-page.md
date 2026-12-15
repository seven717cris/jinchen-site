# 任务模板：新增产品页

负责：**开发方**。规则见 AGENTS.md 红线 2、3、4、6 和 5a、5d、5e。

## 填写

- 产品类别（英文名）：
- 属于 docs/background.md 第 3 节的哪一批：第一批 / 第二批
- 工厂确认过的尺寸、规格、公差（没有就写"没有"）：
- 业主同意上线的日期：

## 开工前先确认（有一条不满足就停下来问业主）

- 这个产品在第一批或第二批名单里。"观察"名单里的，要先有律师意见和业主的书面同意。
- 不在排除品类里，也不是那些品类的零件或配件。
- 不能站人、不能走人；没有配 48.3 mm 钢管的接头；没有夹在梁边装护栏的夹具。
- 完全自己设计，没有参考客户的图纸、样品，也没有照抄其他公司的外观。

## 步骤

1. 每个类别只做一页，不按规格拆成多页。页面写明：`Shown as an example — we fabricate similar parts to your drawing`。
2. 用 `docs/templates/` 的模板，在 `src/content/categories/` 和 `src/content/products/` 新建文件，先设 `draft: true`。
3. 渲染图：在 `renders/products.py` 和 `renders/scene.py` 加模型，运行 `python renders/build.py <id>`，说明文字用 `3D rendering — example design`。**先发业主确认。**
4. 尺寸：没有工厂确认就不写。写了的每一个带单位的数字，都要登记到 `compliance/evidence.json`。
5. 载荷、认证、标准、锌层厚度、库存：没有文件依据就不写。
6. 英文按 5e 的写作规范，美式拼写。
7. 检查旧地址的跳转（`public/_redirects` 和 `astro.config.mjs`）会不会把新页面转走。
8. 业主确认后改成 `draft: false`，运行全部检查。
9. 更新 docs/handoff.md，提交，交给审查方。

## 验收标准

- `npm run check` 和两种构建都通过，合规自检 0 命中，没有断链。
- 页面上没有未登记的数字，图片都有正确的说明文字并已登记。
- 询盘表单能从这个产品页带上对应的类别。
- 390 px 和 1440 px 截图已发业主。
