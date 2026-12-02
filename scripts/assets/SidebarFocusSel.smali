.class public final Lcom/xx/afaf/ui/view/SidebarFocusSel;
.super Ljava/lang/Object;
.source "SidebarFocusSel.smali"

# implements Landroid/view/View$OnFocusChangeListener;
.implements Landroid/view/View$OnFocusChangeListener;


# direct methods
.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public final onFocusChange(Landroid/view/View;Z)V
    .locals 0

    # ACACFIX: 侧栏 tab 获得焦点即触发点击逻辑，页面随焦点上下移动自动切换（无需按 OK）
    if-eqz p2, :cond_0

    invoke-virtual {p1}, Landroid/view/View;->performClick()Z

    :cond_0
    return-void
.end method
