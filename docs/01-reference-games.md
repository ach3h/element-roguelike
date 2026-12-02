# 01 · 参考案例库(像素魔法肉鸽 / 画线手势 / 元素反应)

> 调研日期:2026-12-02(Asia/Shanghai)
> 本文档只收录**已打开原文核对过**的事实;凡是仅来自搜索摘要、未打开原文的内容一律标 ⚠️,**策划/美术引用前请先点链接复核**。

## 0. 阅读约定

| 标记 | 含义 |
|---|---|
| ✅ | 已打开来源页面,事实可在该页找到 |
| ⚠️ | 仅来自搜索摘要,或页面无法抓取,**未核实** |
| 💡 | 调研者基于事实做的**设计推断/建议**,不是来源原话,需原型验证 |

---

## 1. 像素风 / 魔法肉鸽参考案例

### 1.1 Noita(Nolla Games)

- 来源:
  - Steam:<https://store.steampowered.com/app/881100/Noita/>
  - 官网 FAQ:<https://noitagame.com/>
  - 开发者技术访谈(80.lv,2019-04-05):<https://80.lv/articles/noita-a-game-based-on-falling-sand-simulation>
  - GDC 2019 Petri Purho 演讲(Game Developer 转介绍页,视频在 GDC 官方 YouTube):<https://www.gamedeveloper.com/design/video-understanding-the-remarkable-tech-and-design-of-i-noita-i->
- ✅ 已核实事实:
  - Steam 页面自述"每个像素都被物理模拟",可燃烧、融化、冻结、蒸发(见 Steam 页)。
  - 官网 FAQ:每个像素是某种材料;液体、气体、沙、刚体各按规则模拟,另有"简化的化学反应、电、热力学"模拟;使用自研 Falling Everything 引擎。
  - 80.lv 访谈:基础是 falling-sand 式的元胞自动机;液体像素"先看能否下落,否则看左右";火会向随机方向尝试点燃相邻像素,**油可燃、水不可燃,火碰到水会把水转成蒸汽**;气体规则是"倒过来的水";木头燃烧一段时间后消失。
  - 法杖系统:玩家在区域之间改造随机生成的法杖;访谈称其受卡组构筑类游戏启发(原文此句被截断,具体游戏名未核实)。
- 核心借鉴点:
  - 💡 "**简单的局部规则 + 少量材料 → 涌现反应**"是本项目格子化区域系统的直接理论依据(见 02 文档)。
  - 💡 火碰水→蒸汽、反应有"速率"(见 §3.3 Noita 反应表)——本项目可用"每 tick 触发概率/持续时间"表达反应强弱。
- 避坑点:
  - ⚠️ Noita 是**逐像素**模拟,且依赖自研 C++ 引擎;本项目不应照搬逐像素,而是降采样成粗格子(见 02 §5)。
  - 💡 Noita 的复杂度和不可读的连锁对新手不友好;本项目要"高正反馈、直观",反应数量应克制。

### 1.2 Wizard of Legend(Contingent99)

- 来源:
  - Steam:<https://store.steampowered.com/app/445980/Wizard_of_Legend/>
  - Game Developer 访谈 *Designing Wizard of Legend's fighting game-inspired spell combos*(2018-06-15):<https://www.gamedeveloper.com/design/designing-i-wizard-of-legend-i-s-fighting-game-inspired-spell-combos>
  - 开发者日志 *A Closer Look at Arcana Combinations*(IndieDB,2016-07):<https://www.indiedb.com/games/wizard-of-legend/features/a-closer-look-at-arcana-combinations-in-wizard-of-legend>
- ✅ 已核实事实:
  - Steam 自述:"over a hundred unique spells and relics",强调精确移动与"聪明地连招"。
  - 访谈:开发者"借鉴格斗游戏",在**视觉之前**先为每个法术手调三个值——**多快生效(启动)、多快能取消接下一个法术、释放后多久恢复**;并权衡伤害与冷却。
  - 访谈:法术被归类为 combo **opener / extender / finisher**;无冷却的"基础奥术(basic arcana)"用来串联其他法术,调整次数很多。
  - 日志示例:Freezing Lunge(水系,击退+冻结)让玩家安全充能 Ball Lightning;Wind Slash→Storm Drift 撞墙追加眩晕→Tornado 收尾。
- 核心借鉴点:
  - 💡 **前摇/取消窗口/后摇三段式参数表**可直接套到"画线施法":前摇=落指到线开始生效、取消=允许在画线中断/切元素、后摇=松手后的短硬直。
  - 💡 把元素线按"开场(控场/湿润)→ 扩展(叠加)→ 收尾(引爆反应)"分类,指导肉鸽构筑奖励的类别配比。
- 避坑点:
  - 它的操作是 PC/手柄的**快捷键连招**,不能直接移植到单指画线;连招速度要靠"选元素→画线"的操作成本来重新平衡(见 03)。

### 1.3 Magicraft(魔法工艺,Wave Games / bilibili)

- 来源:
  - Steam:<https://store.steampowered.com/app/2103140/Magicraft/>
  - Rogueliker 评测(2024-11-29):<https://rogueliker.com/magicraft-review/>
  - TheGamer 新手指南(2024-11-20):<https://www.thegamer.com/magicraft-beginner-tips-tricks-guide/>
  - PCGamesN 1.0 报道(2024-11-02):<https://www.pcgamesn.com/magicraft/roguelike-launch-steam>
- ✅ 已核实事实:
  - Steam 页:Wave Games 开发、bilibili 发行,1.0 发售 2024-11-01(抢先体验 2023-11-01);页面宣称约百种法术、100 种属性法杖、80 种遗物。
  - Rogueliker:法术的槽位顺序有意义——位于左侧槽的法术效果会传递给右侧;可携带多把法杖切换。
  - TheGamer:**每把法杖独立法力池**;"用小伤害高效叠加"通常优于一次榨干法力;PCGamesN 认为其"类 Noita 的法术构筑 + Isaac/Gungeon 式弹幕射击"。
- 核心借鉴点:
  - 💡 "**顺序/位置决定修饰作用对象**"可映射为本项目"画线顺序决定叠加结果"(先水后火 ≠ 先火后水)。
  - 💡 资源池按"装备"而非角色拆分,可借鉴为"每元素独立墨量"(见 03 §3)。
- 避坑点:
  - 评测都强调其构筑深度和"屏幕被弹幕塞满"的倾向(TheGamer 提到某些构筑能把部分电脑卡到卡顿);本项目手机端必须对粒子/弹体数量设硬上限。

### 1.4 Tiny Rogues(RubyDev,抢先体验)

- 来源:Steam <https://store.steampowered.com/app/2088570/Tiny_Rogues/>
- ✅ 已核实事实:Steam 页写明 34 个职业、100+ 特质、三大构筑方向(近战/远程/魔法)、每局 10 层、有局外成长;处于抢先体验。Steam 页缓存提示开发者最近更新已超过 14 个月(以抓取时页面为准)。
- 核心借鉴点:💡 "每次升级从大量特质里选"的**特质池 + 三大构筑原型**,可参考做"元素升级池"的分类方式(火/水/土各一条主线 + 通用)。
- 避坑点:⚠️ 搜索摘要提到后续有大更新计划,我未打开原文核实,请勿引用。该作主要是近战/远程为主的弹幕地牢,**不是画线/区域**类,只用于构筑结构参考。

### 1.5 Archvale(idoz & phops / Balor Games)

- 来源:Steam <https://store.steampowered.com/app/1296360/Archvale/>
- ✅ 已核实事实:Steam 自述为"RPG bullet-hell";通过"徽章(badges)"搭配构筑;可制作 200+ 武器和护甲;支持共享/分屏合作。
- 核心借鉴点:💡 徽章式被动构筑(装备槽 + 小型被动)实现简单,适合做"反应强化"类被动。
- 避坑点:与魔法/画线关系不大,仅作像素弹幕 RPG 的构筑参考;**未核实**其具体视觉分层做法。

### 1.6 Enter the Gungeon(Dodge Roll)

- 来源:官方 Wiki 弹体页 <https://enterthegungeon.wiki.gg/wiki/Projectiles>
- ✅ 已核实事实:Wiki 列出敌方弹体共用一批精灵,多数基础弹体使用名为 `10x10_projectile_dark_001`、`8x8_alternating_enemy_projectile_001` 的精灵——**即敌方弹体是少量统一规格的小精灵,按尺寸命名**;并说明在不同弹幕中形状/动画可变。
- ⚠️ 未核实:搜索摘要提到"子弹用亮白/红色以便在像素场景中突出""开发中放大弹体以保证公平",以及 Dave Crooks 提到"辅助瞄准"。这些来自 GameRevolution / Gameranx 访谈摘要(<https://www.gamerevolution.com/originals/463743-enter-the-gungeon-developer-what-makes-good-roguelike-interview>),**我没有打开原文,请先核实再用**。
- 核心借鉴点:💡 弹体"少规格、强统一、与场景色相区分"是弹幕可读性的基本做法,建议本项目为敌方弹幕建立**专属危险色 + 形状规范**(见 02 §4)。

> **关于"像素美术分层与可读性"的结论来源说明**:Steam 商店头图是营销插画,**不是游戏内截图**(我已逐张查看,见 §5),不能据此分析战斗画面的明度/饱和度。02 文档的视觉层级规范来自通用可读性原则(§4.1)+ 💡 设计建议,**建议美术用各游戏实机截图自行做灰度测试后再定稿**。

---

## 2. 画线 / 手势施法机制参考

### 2.1 路径/区域型(线本身决定效果)

#### Ōkami(大神)· Celestial Brush

- 来源:Wikipedia <https://en.wikipedia.org/wiki/%C5%8Ckami>(Fandom 页 <https://okami.fandom.com/wiki/Celestial_Brush_techniques> 抓取被拒 403,⚠️ 未核实)
- ✅ 已核实事实:
  - 玩家**暂停游戏并调出画布**后绘制(PS2 版用左摇杆,后续移植用 Wii 遥控/触屏等);用途包括战斗、解谜、通用玩法。
  - 示例:画**圈**=强风;画**线穿过敌人**=切割;在断桥上涂抹=修桥。
  - 墨水有限(墨水瓶),**不用时随时间恢复**,防止只靠笔刷通关。
  - 有笔刷招式的"升级/变体":Inferno 可获得图案不同的 Fireburst。
  - Wii 版为辅助绘制,提供"自由笔画"与"从起点画直线"两个按钮。
- 核心借鉴点:
  - 💡 **形状语义**(线=切/墙,圈=区域/风暴)可映射成"开放线=带状区域,闭合圈=面状区域"。
  - 💡 **墨量有限 + 不用时恢复**是限制画线滥用的成熟范式。
  - 💡 "变体=另一种图案"→ 对应本项目"画线形态改造"的构筑点(例如升级后直线变成折线自动闭合)。
- 避坑点:Ōkami 是**暂停式**画布,节奏与实时肉鸽不同;本项目只能用"局部慢动作"折中(见 §2.3)。

#### Lineguard(网页/可手机游玩的画线防御)

- 来源:<https://lineguard.cc/how-to-play/>
- ✅ 已核实事实(来自其官方玩法页):
  - 在屏幕任意位置按下拖动画线,**松手完成**。
  - **笔按下时时间变慢**("slow time while your pen is down"),让玩家有余裕放线。
  - 线有**最大长度**(超出后"线不再增长");墨水以"墨滴"计,**一滴=一条线**,用后缓慢回复。
  - 线**存在约 4.5 秒后淡出**,无法造永久墙。
  - 线对物体的作用:阻挡、**像镜子一样反弹**、作为桥、斜线可发射角色。
  - 危险用红点/红色 "!" 预警;"近距离挡住"给 Perfect 与慢动作。
  - 手机建议:Run 模式横屏、Fight 模式竖屏。
- 核心借鉴点:💡 与本项目最接近的**"画线=松手即生效 + 按住子弹时间 + 墨滴 + 线有寿命"**组合,四件套均可直接借鉴。
- 避坑点:它的线是**物理屏障**,不涉及元素叠加;且是独立小作,**未核实**其手感调优数据。

#### Ink Defense(iOS,2026 年新上架)

- 来源:App Store <https://apps.apple.com/dk/app/ink-defense/id6833568022>
- ✅ 已核实事实(来自商店描述):单指玩法;**画圈消灭怪物**,一圈套住一群触发 "mega loop" 并带来短暂慢动作;画线阻挡或**斜线滑入熔岩**;一切消耗墨水,墨水缓慢恢复且击杀返还一点;每波后三选一升级卡(如尖刺线、连锁闪电);版本记录 1.0.0 发布于 11 月 13 日、1.0.1 更新说明提到"波数、墨水、Boss 血条移到桌面区域,让从顶部来的怪物不再被遮挡"。
- 核心借鉴点:💡 **画圈=区域/多目标**、**波后三选一改造"线的性质"**与本项目构筑思路一致;版本更新里"HUD 别遮挡来袭方向"是值得照抄的 HUD 经验。
- 避坑点:这是个人开发者新上线应用,评分数量不足(商店页显示尚无足够评分),**只当创意参考,不当成熟范式**。

#### 其他线索(⚠️ 仅搜索结果出现,未打开原文)

- Save The Cat – Draw To Save(App Store)、Bulwark(Exekite Hub)、Draw to Defend 网页版。如需扩展调研可作为下一轮对象。

### 2.2 符文 / 手势识别型

| 作品 | 识别方式(✅ 已核实) | 来源 |
|---|---|---|
| **LostMagic**(DS,Taito,2006) | 触屏画符文;**画得越准法术越强**;有些符文更难画;**慢慢画会让自己挨打**;18 种符文、6 元素;可把 2~3 个符文**融合**(第一个符文决定效果类型、其余决定元素),共 396 种法术。Metacritic 68/100,评价一般 | <https://en.wikipedia.org/wiki/LostMagic> |
| **Castlevania: Dawn of Sorrow**(DS,2005) | Magic Seal:Boss 血量归零后,画出**限时内**的指定图案(连接圆周上的点),失败则 Boss 回血;图案随等级复杂。评论:提示后难以立刻拿触控笔,GameSpot 提到只能用指甲;GameSpy 称触屏玩法是"噱头" | <https://en.wikipedia.org/wiki/Castlevania:_Dawn_of_Sorrow> |
| **Arx Fatalis**(PC,2002) | 按住 Ctrl + 鼠标在"空中"画符文,**必须正确画出**才能施法;符文组合解锁新法术;Xbox 版为适配手柄简化为方向键输入,并可**预存最多 3 个法术**,另有"即时魔法模式"直接从列表选择 | <https://en.wikipedia.org/wiki/Arx_Fatalis> |
| **Magic Touch: Wizard for Hire**(Nitrome,iOS/Android,2015) | 画出气球上的符号来戳破;**一次画出符号会戳破屏上所有同符号气球**,多个击杀有连击奖励;有"沙漏"(画螺旋→全场变慢,但玩家仍可正常速度画)等法术 | <https://nitrome.wiki.gg/wiki/Magic_Touch:_Wizard_for_Hire>、<https://nitrome.wiki.gg/wiki/Spells> |

- 💡 **对本项目的总结**:
  - 手势识别型的共同问题是**识别失败的挫败感**(Dawn of Sorrow 评论、LostMagic 的"难画符文"),而且需要玩家**记忆符号**——不适合高频战斗。
  - 可借鉴的是"**画得准有奖励**"(LostMagic)与"**一笔多目标**"(Magic Touch 的同符号全屏生效),本项目用"画圈闭合识别"这一个**极少量手势**即可,不做通用符文识别。
  - Magic Touch 的"沙漏法术"证明了"**全场慢速但玩家画线速度不变**"是可行的手机端体验,与 Lineguard 的子弹时间同类。

### 2.3 对"横屏动作肉鸽 + 元素区域叠加"的画线规则提炼(💡 设计建议,非来源原话)

| 议题 | 来源依据 | 建议初值(**占位,需实测**) |
|---|---|---|
| 释放时机 | Lineguard:松手完成;Ōkami:画完即生效 | **松手即放**为主;同时**边画边显示预览轨迹**;不建议"边画边生成",因为取消机制与墨量结算会变复杂 |
| 线长与消耗 | Lineguard:最大长度 + 一滴一线;Ōkami:墨水瓶有限、不用时恢复 | **按长度扣墨**(连续消耗,更直观)+ 有最大长度截断;超出自动停止增长而不是失败 |
| 冷却 | Lineguard/Ink Defense:墨水回复;Ōkami:不用时恢复 | **墨量回复代替技能冷却**;各元素独立墨条或共享墨条二选一(见 03 §3) |
| 最小长度 | Dawn of Sorrow 评论、LostMagic:识别失败很挫败 | 小于最小长度**视为取消**,不扣墨、不进冷却 |
| 点采样/平滑 | — (工程常识) | 触点按距离阈值重采样(例如每 8–12 逻辑像素一个点)+ 简单滑动平均,再栅格化(见 02 §5) |
| 辅助反馈 | Lineguard:按下时变慢;Ink Defense:套圈慢动作;Magic Touch:沙漏 | **画线期间局部/全局慢动作**,并给慢动作设"每次画线最长实时时长"上限,防止常驻子弹时间 |
| 取消机制 | — | 拖回取消区、长度过短、系统打断(touch cancel)——见 03 §6 |

---

## 3. 元素区域叠加反应参考

### 3.1 Divinity: Original Sin 2(Larian)

- 来源:
  - Fextralife Wiki <https://divinityoriginalsin2.wiki.fextralife.com/Environmental_Effects>
  - GamePressure 指南(2020-03-09)<https://www.gamepressure.com/originalsinii/environmental-effects-and-combinations/zea274>
  - GameFAQs <https://gamefaqs.gamespot.com/pc/179840-divinity-original-sin-ii/faqs/75293/environmental-effects-fields>
- ✅ 已核实事实:
  - 火面:施加燃烧、清除湿润;**可被水/冰扑灭,扑灭时产生蒸汽云,火自然熄灭产生烟**;与毒、油接触会**爆炸/引燃**。
  - 水面:火→蒸汽,冰→冻结,电→带电水面(电击/眩晕)。
  - 油面:减速(无视魔法护甲),遇火燃烧。
  - 毒面:中毒,遇火爆炸。
  - 湿润面可被电击成"大范围晕眩池";水面可作为蔓延火的**隔离带**(Fandom 指出"水与火产生蒸汽并留下干燥地面")。
  - 还有"祝福/诅咒"修饰层,会整体改变地表效果。
- ⚠️ 未核实:搜索摘要称其内部是"格子化的地表状态系统",来自第三方文章(如 Habr 复刻文章、Vectree),**我没有打开核实,不能当作 Larian 官方实现**。
- 核心借鉴点:
  - 💡 "**表面=有类型 + 有物态(液/冰/云) + 修饰层**"的数据模型清晰,易于移植为格子数据。
  - 💡 "**可被某元素转化/清除**(火被水熄灭→蒸汽)"是肉鸽中的"克制"正反馈来源。
- 避坑点:DOS2 是回合制,玩家有时间读地面;**实时手游里同时存在的表面类型必须大幅削减**(本项目只保留火/水/土 + 少数衍生)。

### 3.2 Spellbreak(Proletariat)

- 来源:PCGamesN 组合表(2020-09-25)<https://www.pcgamesn.com/spellbreak/combos>(官方 Fandom Wiki 抓取被拒 403)
- ✅ 已核实事实(PCGamesN 引用 Spellbreak wiki):
  - 6 元素职业(Conduit/Pyromancer/Tempest/Stoneshaper/Toxicologist/Frostborn),玩家左右手各一个元素手套,**不同元素技能相互组合产生新现象**。
  - 火球打冰→**蒸汽坑(Steam Puddle)**;蒸汽可被冰系 Flash Freeze 重新冻结为冰块;蒸汽被电击后带电。
  - 火+毒=Dragonfire;引燃毒云=大爆炸并扑灭附近火;火焰龙卷风被毒化后**垂直爆炸**——即**三种以上技能的连锁**。
  - 击中冰块/水坑会电击一小圈;火墙(Flamewall)会吸引闪电打击。
- 核心借鉴点:💡 **"区域物(坑/云/墙)+ 弹体"的二次触发**,以及"**蒸汽→再冻结**"这类可逆链,适合做"二阶/三阶连锁"的**视觉与规则范本**。
- 避坑点:这是 PvP 大逃杀,组合表很庞大(见页面);本项目只取"火/水/土 3×3"。

### 3.3 Noita 的材料反应(数据化范本)

- 来源:
  - 反应总表 <https://noita.wiki.gg/wiki/Table_of_Alchemical_Reactions>(页面声明数据由 `materials.xml` 数据挖掘,"可能不完整")
  - 熔岩页 <https://noita.wiki.gg/wiki/Lava>
- ✅ 已核实(来自上表):
  - `fire + water → fire + steam`(速率 20);`fire + ice → water`(速率 40)。
  - `lava + water → rock_static + steam`(速率 80);熔岩页中显示为"Lava + Water → Rock (Mossy) + Steam"。
  - `lava + mud → sand_static + steam`(速率 80),熔岩页中为"Lava + Mud → Ground + Steam"——**泥被熔岩烘成地面并冒蒸汽**。
  - `water + soil → air + mud`(速率 5);`water + soil_lush / fungisoil → swamp + soil`(速率 10)——**水+土→泥/沼**。
  - 熔岩页:熔岩带来接触伤害并施加着火;"流动速度与水相近"。
- ⚠️ **重要**:在我检索到的 Noita 反应表中**没有"黑曜石(obsidian)"产物**;熔岩+水固化为岩石类材料。因此 02 文档里"熔岩+水=黑曜石"是**本项目的原创命名**,不是 Noita 的既有设计。
- 核心借鉴点:💡 **"反应=(反应物A, 反应物B)→(产物A', 产物B') + 速率"**的查表模型,直接作为我们 `reaction_table` 的数据格式。

### 3.4 Magicka

- 来源:StrategyWiki <https://strategywiki.org/wiki/Magicka/Elements>
- ✅ 已核实事实:水+火=蒸汽;水+冷=冰;蒸汽加冷变回水,冰加火变回水;水会让目标**被淋湿**,电对湿目标**双倍伤害**、湿状态下施电会伤到自己;火与冷互相抵消、电与土互相对立。
- 核心借鉴点:💡 **"状态(湿/燃烧)+ 元素 → 倍率/反应"** 的体系,以及**可逆反应**(蒸汽↔水↔冰)。
- 避坑点:Magicka 的元素是**输入组合**(最多 5 个元素拼法术),与本项目"画线+区域叠加"不同,仅借鉴反应逻辑。

### 3.5 Genshin Impact

- 来源:HoYoWiki <https://wiki.hoyolab.com/pc/genshin/entry/5206?lang=en-us>
- ⚠️ **页面为前端渲染,我抓取到的正文为空,未能核实**;搜索摘要提到蒸发(Vaporize)、融化(Melt)、冻结(Frozen)、超载(Overloaded)及倍率数字,**本文档不引用任何倍率数值**。
- 💡 可借鉴的**概念层面**(通用):元素附着 → 触发反应 → 反馈(伤害飘字/颜色/音效)。请策划自行打开官方 Wiki 复核后再引用具体机制。

---

## 4. 技术与交互类参考(供 02 / 03 使用)

### 4.1 可读性与视觉规范(二手来源,谨慎使用)

- aigamedev.ai 教程(2026-10-30):<https://aigamedev.ai/tutorials/visual-readability-in-games/>
  - ✅ 页面内容:列出五个技巧——剪影、明度对比、饱和度聚焦、描边/浅色轮廓、单一危险色;建议"灰度测试 + 对比度 ≥3:1(WCAG 对图形的最低要求)"。
  - ⚠️ 这是**AI 生成演示站点的教程文章**,性质为二手总结。其引用的原始论文 Valve《Illustrative Rendering in Team Fortress 2》(NPAR 2007):<https://valvearchive.com/Presentations/NPAR%202007/NPAR07_IllustrativeRenderingInTeamFortress2.pdf>(我只读到搜索摘要,未打开 PDF)。
- 💡 本项目采用其中**不依赖具体数值**的原则:先靠明度而非色相区分、背景降饱和、危险物统一专属颜色并配合形状。

### 4.2 游戏手感(打击感)

- Vlambeer *The Art of Screenshake*(Jan Willem Nijman,2013):Game Developer 概述 <https://www.gamedeveloper.com/design/vlambeer-co-founder-shares-advice-on-building-better-action-games>;视频(搜索结果给出的链接,未逐帧核实)<https://www.youtube.com/watch?v=AJdEqssNZ-U>
- ✅ 已核实:演讲用一个平淡的横版射击游戏演示 **30 个小改动**,例如让画面向开火方向的反方向轻微震动,以提升手感。
- ⚠️ 搜索摘要还提到"击中停顿(hit-stop)、击退、枪口闪光、相机延迟"等条目,我未看视频原文,**需要时请自行核对视频**。

### 4.3 引擎与平台

| 主题 | 事实 | 来源 |
|---|---|---|
| Godot 触控事件 | ✅ `InputEventScreenTouch.index`:"一个 index = 一根手指";含 `pressed`、`canceled`、`position`;`InputEventScreenDrag` 对应拖动 | <https://docs.godotengine.org/en/stable/classes/class_inputeventscreentouch.html> |
| Godot 桌面模拟触控 | ✅ 项目设置 Input Devices/Pointing → "Emulate Touch From Mouse" | <https://docs.godotengine.org/en/stable/tutorials/inputs/input_examples.html> |
| Godot 触控 index 跨平台一致性 | ⚠️ 存在社区提案 #3772(搜索结果出现,未打开):<https://github.com/godotengine/godot-proposals/issues/3772> → 建议自己维护"手指→角色"映射 | 同左 |
| Godot Web 导出 | ✅ 仅 WebGL 2.0 / Compatibility 渲染;4.3 起默认单线程导出(性能不及多线程但免跨域隔离头,更兼容 itch.io/Poki/CrazyGames);**Godot 4 的 C# 项目目前不能导出 Web**;Web 音频默认走 Web Audio 采样播放(不支持 AudioEffects) | <https://docs.godotengine.org/en/latest/tutorials/export/exporting_for_web.html> |
| Android 手势导航 | ✅ Android 10+;返回手势=左/右边缘向内滑,可用 `setSystemGestureExclusionRects` 局部放弃;**底部 Home/切换手势不能放弃**;游戏可用 `Window.setSystemGestureExclusionRects`,且应只在游戏进行中排除;需要底部滑动的游戏可用沉浸模式(用户上滑可重新启用系统手势) | <https://developer.android.com/develop/ui/views/touch-and-input/gestures/gesturenav> |
| 手机握持研究 | ✅ Steven Hoober 2013:观察 1,333 人,其中 780 人在触屏;单手 49%、托持+单指/拇指 36%、双手 15%;大量使用竖屏,双手时横屏占比出人意料地低;**作者在 2017 年的评论回复中承认文中的握持/拇指触达插图是"过度假设"(原话含 "it's a lie"),并说人们实际更偏好触摸屏幕中部而非角落/边缘,请忽略那些图** | <https://www.uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php> |
| 触控目标尺寸 | ⚠️ 搜索摘要:Apple 建议 ≥44×44 pt;Material/Android ≥48×48 dp 且间距≥8 dp——**我没有打开全文**:<https://developer.apple.com/design/human-interface-guidelines/buttons.md>、<https://support.google.com/accessibility/android/answer/7101858?hl=en> | |

> 💡 关键推论:Hoober 的数据**不是游戏、也基本不是横屏双拇指**场景,且作者已更正"拇指热区"图。因此 03 文档的热区方案只能作为**初始假设**,必须靠真机原型 + 我们自己的触点热力图验证。

---

## 5. 已下载的参考图(Steam header)

下载自 Steam 官方 CDN(`https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/<appid>/header.jpg`),均已用 PIL 校验为有效 JPEG,460×215。

| 本地路径 | 游戏 | 商店页 | 我对图片的观察 |
|---|---|---|---|
| `docs/references/steam_noita_header.jpg` | Noita | <https://store.steampowered.com/app/881100/Noita/> | 像素字体 Logo,橙红渐变字+暗绿背景,**高对比、暖色主体 vs 冷暗背景** |
| `docs/references/steam_magicraft_header.jpg` | Magicraft | <https://store.steampowered.com/app/2103140/Magicraft/> | 手绘风营销插画(非像素),红色背景上的**白蓝法术光效** |
| `docs/references/steam_wizard-of-legend_header.jpg` | Wizard of Legend | <https://store.steampowered.com/app/445980/Wizard_of_Legend/> | 手绘风角色群像,元素色(电/火/冰)各占色相 |
| `docs/references/steam_archvale_header.jpg` | Archvale | <https://store.steampowered.com/app/1296360/Archvale/> | 手绘风营销插画 |
| `docs/references/steam_tiny-rogues_header.jpg` | Tiny Rogues | <https://store.steampowered.com/app/2088570/Tiny_Rogues/> | 像素字体 Logo + 插画 |

**使用限制**:
1. 这些是**营销头图**,不是实机战斗截图,**不能用于分析战场可读性**;
2. 版权归各游戏权利人所有,仅作内部参考,**不得放进游戏或对外发布物**;
3. 若要做可读性分析,请在 Steam 商店页的"截图/视频"里取实机画面(我未下载)。
