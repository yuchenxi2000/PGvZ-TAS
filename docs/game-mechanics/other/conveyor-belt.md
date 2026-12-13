# 传送带补卡与卡片滑入

本文依据 PGvZ 1.4.5 的反编译源码核对。

战斗中，`Challenge.Update()` 在传送带关卡调用 `Challenge.UpdateConveyorBelt()`。
该方法先通过 `SeedBank.UpdateConveyorBelt()` 推进皮带动画和卡片位置，再递减
`Challenge.mConveyorBeltCounter`，到期后按关卡规则补卡。

`SeedBank.AddSeed()` 为新卡同时设置两个滑入偏移。手机版使用纵向的 `SeedPacket.mOffsetY`，
电脑版（经典）使用横向的 `SeedPacket.mClassicOffsetX`。经典布局的绘制、鼠标命中和
`SeedBank.IsSeedPacketAccessible()` 都使用横向偏移。数字键选卡还会检查 `SeedPacket.CenterY()`，
它在经典布局中也读取纵向偏移。

「连续传送带」在原生 `Challenge.UpdateConveyorBelt()` 执行前清零补卡倒计时，返回后清零
两个卡片偏移，让新补入的卡片在两种布局中都能立即到位。
