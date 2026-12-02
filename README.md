# ACAC

![ic_launcher_tv](https://user-images.githubusercontent.com/4136777/233061622-45c39abf-ac55-424f-9400-d7dad636b830.png)

> [xiaye13579/ACAC](https://github.com/xiaye13579/ACAC) 的 fork。官方 v1.0.3 在 A 站改版后分区页全部空白，本仓库修复该问题，并持续跟进其他 bug。
> 成品 APK 见 [Releases](https://github.com/F1uYu4n/ACAC/releases)，补丁源码在 [`patch/`](patch)，构建脚本在 [`scripts/`](scripts)，技术细节在 [docs/FIX.md](docs/FIX.md)。

#### 一个第三方AcFun TV和Pad客户端，仅供学习与交流使用。该应用仅作为个人兴趣开发，应用没有任何破解行为，只是对于A站已有的API进行封装，所有数据来自于A站官方API，本人不对内容负责。应用通过firebase和appcenter收集的数据包括用户设备相关信息，以及崩溃日志，不会收集你的个人信息。
#### A third-party AcFun client for TV &amp; Pad, For learning and communication only. This application is developed as a personal interest. ACAC does not have any cracking behavior, but only encapsulates the existing API of AcFun. All data comes from the official API of AcFun. I am not responsible for the content. The data collected by the app through firebase and appcenter includes user device information and crash logs, and your personal information will not be collected.

---

## 修复清单

| 版本 | 修复的 bug |
|---|---|
| 1.0.4 | 分区页（动画/娱乐/生活/音乐/…）全部空白，一直转圈 |
| 1.0.4 | 分区翻页乱序、重复请求、翻到末页报「网络错误」 |
| 1.0.4 | 卡片日期缺少年份 |
| 1.0.6 | 部分视频点「观看」后黑屏，无报错、进度停在 00:00 |
| 1.0.6 | 4K 档位画面被横向拉宽，上下留白消失 |
| 1.0.7 | 竖屏视频的弹幕飘到左右黑边 |
| 1.0.8 | 双击 BACK 退出时间窗仅 2 秒，遥控来不及按第二次 |
| 1.0.8 | 搜索无结果时永远显示「正在加载..」 |
| 1.0.9 | 顶部频道栏需按 OK 才切换 → 焦点移动即切换 |
| 1.0.10 | 左侧菜单需按 OK 才切换 → 焦点移动即切换 |

最新版本：**[v1.0.10](https://github.com/F1uYu4n/ACAC/releases/latest)**

## 安装

自签证书，与官方包签名不同，**无法覆盖安装**：

```bash
adb uninstall com.xx.afaf     # 会清掉登录态与观看记录
adb install -r ACAC_API19_v1.0.10.apk
```

调试日志：`adb logcat -s ACACFIX:*`

## 构建

```bash
export SRC_APK=/path/to/ACAC_API19_v1.0.3.apk      # 官方原始包
export APKTOOL_JAR=/path/to/apktool_2.x.jar
export BUILD_TOOLS=$ANDROID_HOME/build-tools/34.0.0
export JAVA_HOME=/path/to/jdk11+
export JAVA8_HOME=/path/to/jdk8
bash scripts/build.sh
```

## 免责声明

本仓库只包含补丁源码、构建脚本和说明文档，不包含官方原始 APK。所有改动仅用于在自有设备上修复旧版本客户端的可用性，不涉及任何付费内容或会员权限。应用与内容版权归 AcFun 及原作者所有，请勿用于商业用途。
