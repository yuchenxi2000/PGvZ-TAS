# 隐形僵尸的绘制

PGvZ 2.0.2 将本体可见性集中到内部属性 `Zombie.BodyVisible`。内置「隐形战争」使用 `GameMode.ChallengeInvisighoul`，创意关卡使用 `CSInvisibleZombie` 组件。两种情况下，界面预览僵尸（`ZOMBIE_WAVE_UI`）仍然可见。

- `Zombie.Draw()` 在两个冰冻层之间读取 `BodyVisible`，决定是否绘制本体。
- `Zombie.HasShadow()` 先按类型、阶段、高度和是否在水中等条件排除无需影子的对象，最后才返回 `BodyVisible`。`Board` 在低帧率模式下跳过普通影子条目。高级画面的 `BoardScene.ZombieBody()` 和 `BossBall()` 也读取该属性来处理投影。
- 黄油仍由 `Draw()` 单独检查关卡模式和创意组件。隐形关卡使用独立贴图，普通关卡中植物僵尸或没有黄油动画轨道的僵尸也需要独立贴图。

修改器挂钩 `BodyVisible` 的读取方法，仅在原版返回不可见时查询「隐形僵尸显形」开关，保留原有的阴影限制。另在 `Draw()` 的黄油分支中让显形后的僵尸按普通关卡规则绘制，避免黄油轨道与独立贴图重复。两个挂钩都不改写关卡模式或创意组件。
