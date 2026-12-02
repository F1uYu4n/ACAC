#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 apktool 反编译目录中 NetworkManager 的两个分区取数方法，
替换为转发到 com.acac.fix.Patch 的一行调用。

    python3 scripts/patch_smali.py build/decoded

改动仅限这两个方法的实现体，方法签名、注解、类结构、其它业务代码一律不动，
因此原 APK 的其它逻辑（推荐页、详情页、播放、弹幕）完全不受影响。
"""

import os
import sys

TARGET = os.path.join("smali", "com", "xx", "afaf", "network", "NetworkManager.smali")

MARK = "Lcom/acac/fix/Patch;->"

# header: smali 方法声明行; sig: 泛型签名注解里的类型串; call: 转发语句
PATCHES = [
    {
        "header": ".method public final getCategory(ILo9/a;)V",
        "sig": ["(I", "Lo9/a;", ")V"],
        "call": "invoke-static {p1, p2}, Lcom/acac/fix/Patch;->category(ILo9/a;)V",
    },
    {
        "header": ".method public final getCategoryDetail(IILo9/a;)V",
        "sig": ["(II", "Lo9/a;", ")V"],
        "call": "invoke-static {p1, p2, p3}, Lcom/acac/fix/Patch;->categoryDetail(IILo9/a;)V",
    },
]


def build_body(p):
    sig = "\n".join('            "%s",' % s for s in p["sig"])
    # 去掉最后一行多出来的逗号
    sig = sig.rstrip(",")
    return (
        "\n"
        "    .locals 0\n"
        "    .annotation system Ldalvik/annotation/Signature;\n"
        "        value = {\n"
        "%s\n"
        "        }\n"
        "    .end annotation\n"
        "\n"
        "    %s\n"
        "\n"
        "    return-void\n" % (sig, p["call"])
    )


def patch_one(src, p):
    header = p["header"]
    start = src.find(header)
    if start < 0:
        raise SystemExit("找不到方法: %s" % header)

    end = src.find(".end method", start)
    if end < 0:
        raise SystemExit("方法未正常结束: %s" % header)
    end += len(".end method")

    if MARK in src[start:end]:
        return src, False

    new = header + build_body(p) + ".end method"
    return src[:start] + new + src[end:], True


QUALITY_TARGET = os.path.join(
    "smali", "com", "xx", "afaf", "ui", "fragment", "detail", "s.smali"
)

QUALITY_MARK = "ACACFIX: 过滤 4K 档位"

QUALITY_GUARD_MARK = "ACACFIX: 传入列表若一个 representation 都没有"

QUALITY_ANCHOR = (
    ".method public final d(Ljava/util/List;)V\n"
    "    .locals 5\n"
)

QUALITY_GUARD = """    # ACACFIX: 传入列表若一个 representation 都没有（番剧接口常回空 adaptationSet），
    # 直接返回，不要清空已建好的清晰度列表；否则 s.c() 返回 null，播放器不加载 -> 黑屏
    invoke-interface {p1}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object v0

    const/4 v1, 0x0

    :patch_scan
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v2

    if-eqz v2, :patch_scan_end

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Lcom/xx/afaf/model/AdaptationSet;

    invoke-virtual {v2}, Lcom/xx/afaf/model/AdaptationSet;->getRepresentation()Ljava/util/List;

    move-result-object v2

    if-eqz v2, :patch_scan

    invoke-interface {v2}, Ljava/util/List;->size()I

    move-result v2

    add-int/2addr v1, v2

    goto :patch_scan

    :patch_scan_end
    if-nez v1, :patch_go

    return-void

    :patch_go
"""

QUALITY_ITEM_ANCHOR = (
    "    check-cast v4, Lcom/xx/afaf/model/Representation;\n"
    "\n"
    "    .line 51\n"
    "    .line 52\n"
    "    invoke-virtual {v0, v4}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z"
)

QUALITY_ITEM_PATCH = """    check-cast v4, Lcom/xx/afaf/model/Representation;

    # --- ACACFIX: 过滤 4K 档位（本机 4K 解码会把画面横向拉宽）---
    invoke-virtual {v4}, Lcom/xx/afaf/model/Representation;->getQualityLabel()Ljava/lang/String;
    move-result-object v5
    if-eqz v5, :patch_add
    const-string v6, "2160"
    invoke-virtual {v5, v6}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z
    move-result v5
    # 标签含 2160（4K 档）-> 跳过；其余全部保留
    # 注意：不能按 height 判断，竖屏 1080p 的 height 就是 1920
    if-nez v5, :goto_0
    :patch_add
    # --- ACACFIX end ---

    .line 51
    .line 52
    invoke-virtual {v0, v4}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z"""


def patch_quality(root):
    """给 s.d(List) 加两道保险：
    1) 传入列表没有任何 representation 时直接返回，避免清空已建好的清晰度列表（黑屏）；
    2) 过滤 4K（2160P）档位，避开本机 4K 解码把画面横向拉宽的问题。
    """
    path = os.path.join(root, QUALITY_TARGET)
    if not os.path.isfile(path):
        print("  skipped  清晰度补丁（找不到 %s）" % path)
        return 0

    src = open(path, encoding="utf-8").read()
    changed = 0

    if QUALITY_GUARD_MARK not in src:
        head, sep, rest = src.partition(".method public final d(Ljava/util/List;)V")
        if not sep:
            print("  skipped  空列表保护（找不到 d(List)）")
        else:
            body, sep2, tail = rest.partition(".end method")
            body = body.replace(".locals 5", ".locals 7", 1)
            src = head + sep + QUALITY_GUARD + body + sep2 + tail
            changed += 1
            print("  patched  空列表保护 d(List)")

    if QUALITY_MARK not in src:
        if QUALITY_ITEM_ANCHOR in src:
            src = src.replace(QUALITY_ITEM_ANCHOR, QUALITY_ITEM_PATCH, 1)
            changed += 1
            print("  patched  4K 档位过滤")
        else:
            print("  skipped  4K 档位过滤（锚点未命中）")

    if changed:
        open(path, "w", encoding="utf-8", newline="\n").write(src)
    return changed


BACK_TARGET = os.path.join("smali", "com", "xx", "afaf", "MainActivity.smali")

BACK_MARK = "const-wide/16 v2, 0xfa0"

FOOTER_TARGET = os.path.join("smali", "e9", "b.smali")

FOOTER_MARK = "ACACFIX: 空列表不追加加载 footer"

FOOTER_OLD = """    iget-boolean v0, p0, Le9/b;->c:Z

    if-eqz v0, :cond_0

    invoke-virtual {v1}, Ljava/util/ArrayList;->size()I

    move-result v0

    add-int/lit8 v0, v0, 0x1

    goto :goto_0

    :cond_0
    invoke-virtual {v1}, Ljava/util/ArrayList;->size()I

    move-result v0

    :goto_0
    return v0"""

FOOTER_NEW = """    iget-object v0, p0, Le9/b;->b:Ljava/util/ArrayList;

    invoke-virtual {v0}, Ljava/util/ArrayList;->size()I

    move-result v1

    iget-boolean v0, p0, Le9/b;->c:Z

    if-eqz v0, :cond_0

    # ACACFIX: 空列表不追加加载 footer（搜索无结果时永远显示"正在加载.."）
    if-lez v1, :cond_0

    add-int/lit8 v1, v1, 0x1

    :cond_0
    return v1"""


def patch_back_timeout(root):
    """onBackPressed 双击退出超时 2s -> 4s（电视遥控操作 2 秒内二次按键太难）。"""
    path = os.path.join(root, BACK_TARGET)
    if not os.path.isfile(path):
        print("  skipped  BACK 超时补丁（找不到 %s）" % path)
        return 0

    src = open(path, encoding="utf-8").read()
    if BACK_MARK in src:
        print("  skipped  BACK 超时补丁（已打）")
        return 0

    old = "const-wide/16 v2, 0x7d0"
    if src.count(old) != 1:
        print("  skipped  BACK 超时补丁（0x7d0 出现 %d 次，非唯一，放弃）" % src.count(old))
        return 0

    src = src.replace(old, BACK_MARK, 1)
    open(path, "w", encoding="utf-8", newline="\n").write(src)
    print("  patched  BACK 双击退出超时 2s -> 4s")
    return 1


def patch_empty_footer(root):
    """e9/b.getItemCount：列表为空时不再额外 +1 渲染"正在加载.."footer。"""
    path = os.path.join(root, FOOTER_TARGET)
    if not os.path.isfile(path):
        print("  skipped  空 footer 补丁（找不到 %s）" % path)
        return 0

    src = open(path, encoding="utf-8").read()
    if FOOTER_MARK in src:
        print("  skipped  空 footer 补丁（已打）")
        return 0

    if FOOTER_OLD not in src:
        print("  skipped  空 footer 补丁（getItemCount 锚点未命中）")
        return 0

    src = src.replace(FOOTER_OLD, FOOTER_NEW, 1)
    open(path, "w", encoding="utf-8", newline="\n").write(src)
    print("  patched  空列表不追加加载 footer")
    return 1


TAB_FOCUS_CLASSES = [
    ("smali/com/xx/afaf/ui/fragment/tab/m.smali",
     "Lcom/xx/afaf/ui/fragment/tab/m;", ":cond_3"),
    ("smali/com/xx/afaf/ui/fragment/tab/k.smali",
     "Lcom/xx/afaf/ui/fragment/tab/k;", ":cond_4"),
]

TAB_FOCUS_MARK = "ACACFIX: TabView 焦点即选中"

# 混淆映射（本 APK material 被混淆）: getTabAt(I)->f(I), Tab.select()->TabLayout.j(tab, true)
TAB_FOCUS_BLOCK = """
    # ACACFIX: TabView 焦点即选中，频道随焦点左右移动自动切换
    move-object/from16 v0, p0

    iget-object v0, v0, {cls}->K0:Lcom/google/android/material/tabs/TabLayout;

    if-eqz v0, {end}

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Lcom/google/android/material/tabs/TabLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v1

    check-cast v1, Landroid/view/ViewGroup;

    if-eqz v1, {end}

    new-instance v2, Lcom/xx/afaf/ui/view/TabFocusSel;

    invoke-direct {{v2, v0}}, Lcom/xx/afaf/ui/view/TabFocusSel;-><init>(Lcom/google/android/material/tabs/TabLayout;)V

    invoke-virtual {{v1}}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v3

    const/4 v4, 0x0

    :goto_tabf
    if-ge v4, v3, {end}

    invoke-virtual {{v1, v4}}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v5

    invoke-virtual {{v5, v2}}, Landroid/view/View;->setOnFocusChangeListener(Landroid/view/View$OnFocusChangeListener;)V

    add-int/lit8 v4, v4, 0x1

    goto :goto_tabf

    {end}"""


def patch_tab_focus(root):
    """首页频道 TabLayout：tab 获得焦点即自动选中（移动即切换，无需按 OK）。
    挂载点在 h0() 末尾（g(Meta) 之后，TabLayout 已完成 populate）。
    """
    # 1) 监听器类文件
    here = os.path.dirname(os.path.abspath(__file__))
    src_cls = os.path.join(here, "assets", "TabFocusSel.smali")
    dst_cls = os.path.join(root, "smali", "com", "xx", "afaf", "ui", "view", "TabFocusSel.smali")
    if os.path.isfile(src_cls):
        if not os.path.isfile(dst_cls):
            open(dst_cls, "w", encoding="utf-8", newline="\n").write(open(src_cls, encoding="utf-8").read())
            print("  patched  TabFocusSel 监听器类")
    else:
        print("  skipped  TabFocusSel（缺 assets/TabFocusSel.smali）")

    # 2) m/k 两个 fragment 的 h0() 尾部插入挂载代码
    changed = 0
    for rel, cls, end_label in TAB_FOCUS_CLASSES:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            print("  skipped  焦点切换挂载（找不到 %s）" % rel)
            continue
        src = open(path, encoding="utf-8").read()
        if TAB_FOCUS_MARK in src:
            print("  skipped  焦点切换挂载（%s 已打）" % os.path.basename(rel))
            continue
        # 锚点：g(Meta) 调用后紧跟 return 所在的 label
        anchor = "Lh9/a;->g(Lcom/xx/afaf/constant/CategoryManager$Meta;)V"
        idx = src.find(anchor)
        if idx < 0:
            print("  skipped  焦点切换挂载（%s 锚点未命中）" % os.path.basename(rel))
            continue
        ret = src.find(end_label + "\n", idx)
        if ret < 0:
            print("  skipped  焦点切换挂载（%s 找不到 %s）" % (os.path.basename(rel), end_label))
            continue
        block = TAB_FOCUS_BLOCK.format(cls=cls, end=end_label)
        src = src[:ret] + block + src[ret:]
        open(path, "w", encoding="utf-8", newline="\n").write(src)
        changed += 1
        print("  patched  焦点切换挂载 -> " + os.path.basename(rel))
    return changed


SIDEBAR_FOCUS_TARGET = "smali/com/xx/afaf/ui/view/TabBarView.smali"
SIDEBAR_FOCUS_ANCHOR = (
    "    invoke-virtual {v3, p0}, Landroid/view/View;->setOnClickListener"
    "(Landroid/view/View$OnClickListener;)V\n"
)
SIDEBAR_FOCUS_MARK = "# ACACFIX: 每个 tab 注册焦点监听"
SIDEBAR_FOCUS_BLOCK = """    # ACACFIX: 每个 tab 注册焦点监听，获得焦点即 performClick（复用 onClick 切换逻辑）
    new-instance v4, Lcom/xx/afaf/ui/view/SidebarFocusSel;

    invoke-direct {v4}, Lcom/xx/afaf/ui/view/SidebarFocusSel;-><init>()V

    invoke-virtual {p2, v4}, Landroid/view/View;->setOnFocusChangeListener(Landroid/view/View$OnFocusChangeListener;)V

    invoke-virtual {v0, v4}, Landroid/view/View;->setOnFocusChangeListener(Landroid/view/View$OnFocusChangeListener;)V

    invoke-virtual {v1, v4}, Landroid/view/View;->setOnFocusChangeListener(Landroid/view/View$OnFocusChangeListener;)V

    invoke-virtual {v2, v4}, Landroid/view/View;->setOnFocusChangeListener(Landroid/view/View$OnFocusChangeListener;)V

    invoke-virtual {v3, v4}, Landroid/view/View;->setOnFocusChangeListener(Landroid/view/View$OnFocusChangeListener;)V

"""


def patch_sidebar_focus(root):
    """左侧侧边栏 TabBarView：tab 获得焦点即 performClick（复用 onClick 切页逻辑）。
    构造函数末尾 5 个 setOnClickListener 之后插入（v4 由 .locals 5 提供）。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    src_cls = os.path.join(here, "assets", "SidebarFocusSel.smali")
    dst_cls = os.path.join(root, "smali", "com", "xx", "afaf", "ui", "view", "SidebarFocusSel.smali")
    if os.path.isfile(src_cls):
        if not os.path.isfile(dst_cls):
            open(dst_cls, "w", encoding="utf-8", newline="\n").write(open(src_cls, encoding="utf-8").read())
            print("  patched  SidebarFocusSel 监听器类")
    else:
        print("  skipped  SidebarFocusSel（缺 assets/SidebarFocusSel.smali）")

    path = os.path.join(root, SIDEBAR_FOCUS_TARGET)
    if not os.path.isfile(path):
        print("  skipped  侧栏焦点切换（找不到 %s）" % SIDEBAR_FOCUS_TARGET)
        return 0
    src = open(path, encoding="utf-8").read()
    if SIDEBAR_FOCUS_MARK in src:
        print("  skipped  侧栏焦点切换（已打）")
        return 0
    idx = src.find(SIDEBAR_FOCUS_ANCHOR)
    if idx < 0:
        print("  skipped  侧栏焦点切换（锚点未命中）")
        return 0
    ret = idx + len(SIDEBAR_FOCUS_ANCHOR)
    src = src[:ret] + "\n" + SIDEBAR_FOCUS_BLOCK + src[ret:]
    open(path, "w", encoding="utf-8", newline="\n").write(src)
    print("  patched  侧栏焦点切换 -> TabBarView.smali")
    return 1


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)

    root = sys.argv[1]
    path = os.path.join(root, TARGET)
    if not os.path.isfile(path):
        raise SystemExit("找不到 %s（先执行 apktool d 反编译原始 APK）" % path)

    src = open(path, encoding="utf-8").read()
    changed = 0
    for p in PATCHES:
        src, ok = patch_one(src, p)
        changed += 1 if ok else 0
        print(("  patched  " if ok else "  skipped  ") + p["header"])

    if changed:
        open(path, "w", encoding="utf-8", newline="\n").write(src)
    changed += patch_quality(root)
    changed += patch_back_timeout(root)
    changed += patch_empty_footer(root)
    changed += patch_tab_focus(root)
    changed += patch_sidebar_focus(root)
    print("完成，改动方法数 = %d" % changed)


if __name__ == "__main__":
    main()
