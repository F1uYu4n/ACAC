.class public final Lcom/xx/afaf/ui/view/TabFocusSel;
.super Ljava/lang/Object;
.source "SourceFile"

# interfaces
.implements Landroid/view/View$OnFocusChangeListener;


# instance fields
.field private final a:Lcom/google/android/material/tabs/TabLayout;


# direct methods
.method public constructor <init>(Lcom/google/android/material/tabs/TabLayout;)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/xx/afaf/ui/view/TabFocusSel;->a:Lcom/google/android/material/tabs/TabLayout;

    return-void
.end method


# virtual methods
.method public onFocusChange(Landroid/view/View;Z)V
    .locals 5

    # ACACFIX: tab 获得焦点时自动选中，让频道随焦点移动切换（无需按 OK）
    if-eqz p2, :cond_1

    const/4 v2, 0x1

    iget-object v0, p0, Lcom/xx/afaf/ui/view/TabFocusSel;->a:Lcom/google/android/material/tabs/TabLayout;

    if-eqz v0, :cond_1

    # indicator = tabLayout.getChildAt(0) (TabLayout$SlidingTabIndicator)
    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Lcom/google/android/material/tabs/TabLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v1

    check-cast v1, Landroid/view/ViewGroup;

    if-eqz v1, :cond_1

    invoke-virtual {v1}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v2

    const/4 v3, 0x0

    :goto_0
    if-ge v3, v2, :cond_1

    invoke-virtual {v1, v3}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v4

    if-eq v4, p1, :cond_0

    add-int/lit8 v3, v3, 0x1

    goto :goto_0

    :cond_0
    # 混淆映射: getTabAt(I) -> f(I), Tab.select() -> TabLayout.j(tab, true)
    invoke-virtual {v0, v3}, Lcom/google/android/material/tabs/TabLayout;->f(I)Li6/f;

    move-result-object v4

    if-eqz v4, :cond_1

    invoke-virtual {v0, v4, v2}, Lcom/google/android/material/tabs/TabLayout;->j(Li6/f;Z)V

    :cond_1
    return-void
.end method
