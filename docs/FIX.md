# ACAC TV 客户端修复记录（v1.0.3 → v1.0.10）

测试设备：海信 VIDAA TV（Android 8.0 / API 26）· 包名 `com.xx.afaf` · 原始版本 v1.0.3（versionCode 5）

## 一、现象

打开 App 后只有「推荐」标签有内容；动画 / 娱乐 / 生活 / 音乐 / 舞蹈 / 游戏 / 科技 / 影视 / 体育 / 鱼塘 十个分区全部空白，一直转圈。

![before](images/before.jpg)

## 二、根因

已在真机上双向验证（抓 logcat + 直接请求站点）：

1. 这是 AcFun 的第三方 TV 客户端，**分区页不调用官方 API，而是抓网页 HTML 再按 DOM 类名解析**。
2. 「推荐」走首页分片接口，该接口目前仍返回旧版 HTML 片段，所以正常：

   ```
   GET https://www.acfun.cn/?pagelets=pagelet_douga,pagelet_life,...&reqID=0&ajaxpipe=1
   ```

3. 分区走旧版频道页：

   ```
   GET https://www.acfun.cn/v/list{cid}/index.htm
   ```

   解析器固定依赖 `div.channel-channel-module`（分区块）与 `div.video-item` / `div.module-title`（视频卡）。

4. A 站已把频道页改成 **Vue 单页应用**。实测该 URL 返回 200、约 780 KB，但：

   ```
   channel-channel-module : 0 次
   video-item             : 0 次
   ```

   页面数据全部内嵌在 `window.__INITIAL_STATE__` 的 JSON 里，HTML 里根本没有卡片节点。

   → 解析结果恒为空数组 → 每个分区都空白。

结论：**不是账号、网络或设备问题，是站点改版导致旧解析逻辑失效。**

## 三、现行接口（从 A 站前端 bundle 逆向得到）

现行频道页对应的 XHR 接口：

| 用途 | 接口 |
|---|---|
| 分区视频列表（主要用这个） | `POST /rest/pc-direct/channel/resource/query/match`　body：`sortField=rankScore&channelId={cid}&page={n}` |
| 首页区块 | `GET /rest/pc-direct/page/getBlocksByCid?cid={cid}` |
| 区块内容 | `GET /rest/pc-direct/page/getModulesByBlockId?blockId={id}` |
| 热词 | `GET /rest/pc-direct/tag/getHotTag?channelId={cid}` |
| 排行榜 | `POST /rest/pc-direct/rank/channel` |

实测 `channel/resource/query/match`：

```json
{"result":0,"total":10000,"feed":[ 30 条 ],"channelInfo":{...}}
```

单个 feed 元素的字段：

| 字段 | 说明 |
|---|---|
| `title` | 标题（**不是** `contentTitle`） |
| `dougaId` | 稿件 id，用于拼 `https://www.acfun.cn/v/ac{dougaId}` |
| `coverUrl` | 封面 |
| `viewCount` / `danmakuCount` | 播放 / 弹幕数 |
| `durationMillis` | 时长（毫秒）；为空时取 `videoList[0].durationMillis` |
| `createTimeMillis` | 发布时间 |
| `user.name` | UP 名（**不是** `userName`） |

> 第一版补丁用了 `contentTitle` / `userName`，结果卡片有封面但标题与 UP 名为空——这是最容易踩的坑。

频道 cid：动画 1、娱乐 60、生活 201、音乐 58、舞蹈 123、游戏 59、科技 70、影视 68、体育 69、鱼塘 125、番剧 155。文章区不涉及。

## 四、补丁实现

原则：**不修改任何原有业务代码**，只换数据来源。

1. `apktool d` 反编译，将 `smali/com/xx/afaf/network/NetworkManager.smali` 中两个方法的实现整体替换为一行转发（由 `scripts/patch_smali.py` 幂等完成）：

   | 原方法 | 转发到 |
   |---|---|
   | `getCategory(ILo9/a;)V` | `Patch.category(ILo9/a;)V` |
   | `getCategoryDetail(IILo9/a;)V` | `Patch.categoryDetail(IILo9/a;)V` |

   方法签名与泛型注解保留原样，只改方法体。

2. 新增 `com.acac.fix.Patch`（纯 Java，零第三方依赖）：

   - `HttpURLConnection` POST 上表接口，`org.json` 解析；
   - 组装 App 原有的 `HomeRecommendItem` + `AcContent`：`viewType=2` 是分区块标题行，`viewType=1` 是视频卡；
   - 回调切回主线程 `Handler(Looper.getMainLooper()).post(...)`，与原 Retrofit 回调的线程模型一致；
   - 卡片 `url` 设为 `https://www.acfun.cn/v/ac{dougaId}`，复用原有的点击跳转逻辑；
   - 时长 / 播放 / 弹幕 / 日期按中文习惯格式化（`mm:ss`、`1.2万`、`1.1亿`、`yyyy-MM-dd`）。

3. 标题行的 `titleId` 传 `100000 + cid`。原逻辑里 `titleId` 会被 `b9.a` 映射成顶部标签索引，点标题会「原地切标签」；加上偏移量后不再命中映射，于是点标题 / 「更多」会正常打开 `CategoryDetailFragment` 的可翻页列表（每页 30 条）。

4. 构建：`javac`(target 1.8) → `d8 --min-api 19` → 生成 `classes2.dex` 注入 APK（apktool 产出的 `classes.dex` 保持不变）→ `zipalign -p 4` → `apksigner`（v1 + v2，自签证书）。

5. 签名与官方不同，必须先卸载旧包再安装，否则 `INSTALL_FAILED_UPDATE_INCOMPATIBLE`。卸载会清掉登录态与观看记录。

## 五、验证结果（真机）

| 项 | 结果 |
|---|---|
| 动画(1) / 娱乐(60) / 生活(201) / 音乐(58) / 舞蹈(123) / 游戏(59) / 科技(70) / 影视(68) / 体育(69) / 鱼塘(125) | 全部返回 30~31 条并正常渲染，无异常日志 |
| 卡片信息 | 封面、标题、UP 名、播放量、弹幕数、时长、日期齐全 |
| 标题行 → 分区详情 | 正常打开分页列表（page=1 30 条、page=2 29 条） |
| 视频详情页 | 正常（标题 / UP / 分P / 相关推荐） |
| 播放 + 弹幕 | 正常 |

![after](images/after.jpg)

![detail](images/detail.jpg)

## 六、1.0.4 修复的翻页缺陷

首版 1.0.4 只解决了「没数据」，翻页路径上还有三个真机可复现的问题，同版一并修掉。

### 1. 翻页请求并发 → 页序错乱、丢失整页

App 的滚动监听每滚一格就 `page + 1` 并请求下一页，而 `page == 1` 走 `set()` 替换、`page > 1` 走 `add()` 追加。首版补丁每页各开一个线程，实测一次快滑发出 13 个请求后，响应按 `4,7,5,6,3,9,8,14,10,12,13,11,15` 乱序到达，于是：

- 列表里第 4 页的内容排在第 3 页前面；
- 首屏 `page=1` 与 `page=2` 间隔 27 ms 发出，若 `page=1` 后到，它的 `set()` 会把已追加的第 2 页整个冲掉，列表凭空少 30 条。

修复：每个 cid 一个**单线程队列**（`Executors.newSingleThreadExecutor()`），响应严格按请求顺序回到 UI 线程。

### 2. 在途去重与页码短路

同一 `(cid, page)` 在途时不再重复发请求；页码不大于已交付的最高页、或超过 `total` 反推的末页时，直接回空列表。

### 3. 翻到末尾整页变「网络错误」

接口对越界页码返回 `result=21`（实测 334 页的分区第 335 页、鱼塘第 76 页之后），首版把它当异常抛给 UI，`BaseFragment.c0()` 会把内容区 `setVisibility(GONE)` 换成错误图标加一行 `acfun result=21 msg=null`。

修复：`page == 1` 时用 `total / 每页条数` 算出末页并缓存；越界请求本地短路回空列表；万一仍拿到 `result=21` 也按「没有更多」处理。App 收到空列表只会 `d0(false)` 收尾，不会报错。

### 4. 日期

`MM-dd` 跨年有歧义，改为 `yyyy-MM-dd`（不带时分，否则会被同行 UP 名挤到截断）。

验证：一次快滑连发 17 个页请求（page 3~19），完成顺序严格为 `3,4,5,…,19`，全部落在同一个工作线程。

## 七、复现步骤

```bash
# 1. 准备：原始 v1.0.3 APK、apktool 2.x、Android build-tools、JDK8 + JDK11+
export SRC_APK=/path/to/ACAC_API19_v1.0.3.apk
export APKTOOL_JAR=/path/to/apktool.jar
export BUILD_TOOLS=$ANDROID_HOME/build-tools/34.0.0
export JAVA_HOME=/path/to/jdk11+
export JAVA8_HOME=/path/to/jdk8

# 2. 构建
bash scripts/build.sh            # → dist/ACAC_API19_v1.0.10.apk

# 3. 安装（签名不同，必须先卸载）
adb uninstall com.xx.afaf
adb install -r dist/ACAC_API19_1.0.4-fix.apk

# 4. 观察日志
adb logcat -s ACACFIX:*
```

日志样例：

```
I/ACACFIX: enqueue cid=201 page=1 title=true
I/ACACFIX: enqueue cid=1 page=3 title=false
I/ACACFIX: cid=1 page=3 items=30
I/ACACFIX: cid=125 page=77 > last(76), skip
```

## 八、1.0.6 4K 档位画面被横向拉宽

**现象**：竖屏视频（如 `ac49029975`）播放时人物被拉得又宽又扁、上下留白消失；同一视频在 PC 浏览器正常。

**根因**：源流没问题——6 个档位硬解比对，分辨率与构图比例完全一致。问题在本机 4K 竖屏解码通路：视频窗口小于源帧时，它按「宽度取窗口像素、纵向整帧」的方式裁切再拉伸。

**改法**：`ui/fragment/detail/s.smali` 的 `d(List)` 组装清晰度列表时跳过 `qualityLabel` 含 `2160` 的档位，最高档自然回落到 `1080P+`。
注意**不能按 height 判断**：竖屏 1080p 档的 height 就是 1920，会把好档位全误杀，只剩 540P/360P。

**验证**：`ac49029975` 走 1080P+，比例正常；16:9 视频满屏正常。

## 九、1.0.6 点「观看」后黑屏（无任何报错）

**现象**：进播放器全黑、进度停在 00:00、弹幕照常飘，logcat 里没有播放器错误。

**根因**：`s.d(List)` 会被调用两次——第二次传入番剧详情接口的 `playList`，对普通视频经常是空列表；而该方法一进来就 `clear()` 再重填，空列表清空后 `s.c()` 返回 `null`，媒体源根本没创建。两次回调先后取决于网络时序，所以表现为偶发。

**改法**：同一个 `d(List)` 入口先统计传入列表的 representation 总数，为 0 直接 `return-void`，不再清空已有列表。

**验证**：`ac49015143` 正常起播。排查这类「黑屏但无报错」时，先看 `s.c()` 的返回值，比盯着解码日志快。

## 十、1.0.7 弹幕飘到左右黑边

**现象**：竖屏视频窗口只有 607×1080，弹幕却横穿整块 1920 宽的屏幕，左右黑边里全是滚动的评论。

**根因**：`res/layout/my_exo_styled_player_view.xml` 里 `DanmakuView` 是视频框 `AspectRatioFrameLayout` 的**兄弟节点**，宽高 `match_parent`，铺满整个播放器而不是铺满画面。

**改法**：把 `DanmakuView` 移进 `AspectRatioFrameLayout` 内部，作为最后一个子节点（仍在 SurfaceView 之上）。视频框在 FIT 模式下会用算出的画面尺寸二次 `onMeasure`，`match_parent` 的子节点因此等于画面矩形。

**验证**：竖屏视频弹幕只在中间竖条内滚动；16:9 视频仍是满屏弹幕。

## 十一、1.0.8 双击 BACK 超时与搜索空态假加载

### 11.1 BACK 双击退出窗口 2s → 4s

**现象**：播放页按 BACK 提示「再按一次退出」后，2 秒内来不及按第二次（遥控器操作），toast 消失后再按又得重来。

**改法**：`MainActivity.onBackPressed()` 中常量 `const-wide/16 v2, 0x7d0`（2000ms）改为 `0xfa0`（4000ms）。该常量在文件内唯一，一处改动同时放宽播放页与 Activity 级两处 `cmp-long` 判定。

**验证**：间隔 3s 双击 → 退出；间隔 4.5s → 不退出且计时重置；单次 BACK 正常返回。

### 11.2 搜索无结果永远显示「正在加载..」

**根因**：分页列表基类 `e9/b` 的 `c:Z` 是「还有更多」标志（默认 true），`getItemCount()` 在 `c=true` 时无条件 `size + 1`，列表尾部恒渲染 load-more footer。搜索无结果时 `size=0` 但 `c` 仍为 true，整页只剩 footer。

**改法**：`e9/b.smali` 的 `getItemCount()` 改为**仅当列表非空时才追加 footer**（`if-lez v1, :cond_0` 提前跳过）。对历史 / 排行 / 直播等所有复用该基类的列表同样安全——空列表本就没有「加载更多」语义。

**验证**：搜索无结果关键词，结果区空白，`uiautomator dump` 中「正在加载」出现 0 次。

## 十二、1.0.9 顶部频道栏焦点即切换

**需求**：首页频道栏（推荐/动画/娱乐/…）原本要把焦点移到标签上再按 OK 才切换，改为焦点移动即切换。

**实现**：首页两个 fragment（`ui/fragment/tab/m.smali`、`k.smali`，共用 `fragment_home.xml` 的 Material `TabLayout`）在 `h0()` 末尾（分类数据 `h9/a.g(Meta)` 触发 populate 之后）为每个 TabView 挂焦点监听。新增监听器类 `com/xx/afaf/ui/view/TabFocusSel`：hasFocus 时遍历 `tabLayout.getChildAt(0)`（SlidingTabIndicator）匹配焦点位置，调用对应 tab 的选中逻辑，`setupWithViewPager` 挂的监听会同步 `setCurrentItem`。

**坑**：本 APK 的 material 库被 R8 混淆，`TabLayout.getTabAt(I)` 与 `Tab.select()` 的方法名都不存在，直接调用会 `NoSuchMethodError` 闪退。混淆映射：`getTabAt(I)` → `f(I)`，`select()` → `j(tab, true)`。另外 `k.smali` 是 `.locals 18`，引用 `p0` 前必须 `move-object/from16`。

**验证**：焦点移到频道栏后按右键，选中项逐个自动切换且内容同步刷新；OK 键行为不变；进出详情页、侧栏切换后功能持续正常。

## 十三、1.0.10 左侧菜单焦点即切换

**需求**：左侧栏（搜索/首页/排行/直播/我的）沿用频道栏的交互，焦点上下移动即切页。

**实现**：侧栏是自定义控件 `com/xx/afaf/ui/view/TabBarView`（FrameLayout），构造函数为 5 个 tab 注册 `setOnClickListener(this)`，`onClick` 里执行视觉选中 `a(i)` + 切页回调 `f.a(i)`。新增无状态监听器 `SidebarFocusSel`：`onFocusChange` 中 hasFocus 时直接 `view.performClick()`，完整复用原 onClick 逻辑（含选中态与切页），无需感知 index。挂载点在构造函数 5 条 `setOnClickListener` 之后，`.locals 5` 的 `v4` 空闲可用。

**验证**：焦点进入侧栏后按 DOWN，首页 → 排行自动切换（图标高亮同步）；按 UP 回移切回首页；移到「我的」正常进个人页。频道栏切换回归正常，全新会话 0 FATAL EXCEPTION。

## 十四、补丁清单

除 1.0.7 的弹幕修复改的是布局 XML 外，其余全部由 `scripts/patch_smali.py` 幂等完成（每个改动点带 `ACACFIX` 标记，重放不会重复插入）：

| 版本 | 函数 | 目标 |
|---|---|---|
| 1.0.4 | 方法体转发，见第四节 | `network/NetworkManager.smali` |
| 1.0.6 | `patch_quality()` | `ui/fragment/detail/s.smali` 的 `d(List)` |
| 1.0.8 | `patch_back_timeout()` | `MainActivity.smali` |
| 1.0.8 | `patch_empty_footer()` | `e9/b.smali` 的 `getItemCount()` |
| 1.0.9 | `patch_tab_focus()` | `ui/fragment/tab/{m,k}.smali` + `scripts/assets/TabFocusSel.smali` |
| 1.0.10 | `patch_sidebar_focus()` | `ui/view/TabBarView.smali` + `scripts/assets/SidebarFocusSel.smali` |

## 十五、已知限制

- 分区固定 `sortField=rankScore`（热度），每页 30 条，翻页正常；未做「最新」/ 时长 / 日期筛选 UI（原 App 界面也没有这些控件）。实测 `sortField=createTime` 可用（按最新投稿），需要时只改一个字符串。
- 未改动「推荐」「文章区」等其它入口的行为。
- 「搜索页 → 热门搜索」永远为空：原 App 里 `HotWordModel` 只出现在适配器绑定分支，工程内没有任何地方往列表填数据（与站点改版无关，是原版遗留），补丁层没有可挂钩的入口。
- 「UP 主页（用户空间）」仍走 HTML 解析，实测现返回空壳 `<div id="ac-space-video-list"></div>`，大概率也是空的；入口较深，未纳入本次修复。
- A 站再次改接口时，只需修改 `patch/src/com/acac/fix/Patch.java` 中的 `API` 常量与 `toContent()` 字段映射，重跑 `scripts/build.sh`。
