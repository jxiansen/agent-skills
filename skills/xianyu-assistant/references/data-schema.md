# 数据字段与口径

适用于闲鱼采集；字段可按品类增减，但不要改字段含义。数据保存在用户自己的 CSV 里，不写进 skill。

## 通用字段

| 字段 | 含义 | 示例 |
| --- | --- | --- |
| `sample_id` | 样本编号，匿名化 | `s-01` |
| `platform` | 平台 | 闲鱼 / 垂直平台 |
| `url` | 原始链接 | `https://...` |
| `collected_at` | 采集时间 | `2026-12-02` |
| `title_raw` | 原始标题/描述片段 | “[年款] [型号] [版本]…” |
| `sku` | 商品唯一型号 | `[型号] [版本]` |
| `variant` | 版本/配置 | 标准/高配、容量/颜色 |
| `model_year` | 年款 | 2024 |
| `first_owned_year` | 首次购买/激活年 | 2024 |
| `usage` | 使用强度（次数/小时/张等） | 9000 |
| `usage_unit` | 使用强度单位 | km / 小时 / 次 / 张 |
| `condition` | 成色/功能 | 正常 / 轻微痕迹 / 维修史 |
| `paperwork` | 权属/票据 | 票据齐全 / 保修内 / 缺票据 |
| `region` | 地区（省/市） | 江苏 |
| `seller_type` | 卖家类型 | 个人 / 商家 |
| `price` | 挂价 | 14900 |
| `currency` | 币种 | CNY |
| `original_price` | 原价/划线价 | 29999 |
| `price_cut` | 累计降价 | 1200 |
| `wants` | 想要人数 | 6 |
| `status` | 状态 | active / sold / wanted / parts / dealer_new |
| `notes` | 备注/异常 | 描述与标签不一致 |

`assets/template.csv` 是空模板。

## 品类映射

### 手机 / 数码

| 通用字段 | 品类字段 |
| --- | --- |
| `usage` | 电池循环/健康度、使用月数 |
| `usage_unit` | 次 / 月 |
| `first_owned_year` | 购买/激活年 |
| `variant` | 容量/颜色/网络版本 |
| `condition` | 成色等级、屏幕/边框/电池 |
| `paperwork` | 发票/保修/是否官换 |
| `notes` | 配件齐全度、是否拆修、是否锁 |

### 相机 / 镜头

| 通用字段 | 品类字段 |
| --- | --- |
| `usage` | 快门数 |
| `usage_unit` | 张 |
| `first_owned_year` | 购买年 |
| `variant` | 卡口/套机/单机身 |
| `condition` | 成色、霉斑/进灰/对焦 |
| `paperwork` | 发票/保修/水货行货 |
| `notes` | 箱说配件、维修史 |

### 家具 / 家电

| 通用字段 | 品类字段 |
| --- | --- |
| `usage` | 使用年限/次数 |
| `usage_unit` | 年 / 次 |
| `first_owned_year` | 购买年 |
| `variant` | 尺寸/材质/颜色 |
| `condition` | 成色、瑕疵、功能 |
| `paperwork` | 发票/保修 |
| `notes` | 拆装/搬运/尺寸限制 |

## 统一口径

- **价格**：统一到元；如果是“万”，乘 10000。含运费/权属变更费要单独记。
- **使用强度**：统一到声明的单位；区间值取中位或上限，并标记。
- **时间**：款年、首次购买/激活年、采集日期分开；不要用一个“年份”字段混装。
- **地区**：统一到省；跨省交易成本另记。
- **状态**：`active` 才进主分析；`sold` 用于反推成交，`wanted`/`parts`/`dealer_new` 排除。

## 最小可用字段（L1）

`sample_id, platform, sku, variant, usage, price, region, status`

没有这 8 个字段，不要开始算中位数。
