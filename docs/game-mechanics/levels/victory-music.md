# 胜利音乐与音量计算

## 何时播放

PGvZ 1.4.5 在 `Board.FadeOutLevel()` 中停止背景音乐，再由 `LawnApp.PlayFoley()`
播放胜利短曲。普通胜利使用 `FoleyType.Winmusic`，对应 `Content/sounds/winmusic.xnb`。
冒险第 50 关或即将获得金向日葵时使用 `Finalfanfare`。非战斗场景直接结束关卡，
生存重新选卡等换轮分支也会跳过胜利短曲。

## 为什么调低音量后几乎听不见

`TodFoley.TodFoleyInitialize()` 只为 `Winmusic` 设置了 `UsesMusicVolume` 标志。
`PlayFoleyPitch()` 因此在播放前调用 `ApplyMusicVolume()`。令音乐滑块为 M、音效滑块为 S，
两者均取 0 到 1。正常聚焦、基础音量为 1 时，各步的线性增益如下。

| 环节 | 原生增益 |
|---|---|
| `TodFoley.ApplyMusicVolume()` 设置实例音量 | M × S |
| `XNASoundManager.SetMasterVolume()` 设置音效总音量 | 0.65 × S |
| `XNASoundInstance.Play()` 传给 MonoGame 的普通胜利音量 | 0.65 × M × S² |
| 未设置该标志的普通音效和 `Finalfanfare` | 0.65 × S |

例如音乐和音效均设为 10% 时，胜利短曲的增益为 0.00065，普通音效为 0.065。
相同素材下相差 40 dB。两项均为默认的 80% 时，差距只有约 3.9 dB。

## 修改器处理

`PlayerInfo` 中音乐和音效的默认值都是 0.8。修改器让普通胜利音乐的增益与 M 成正比，
并以原版默认设置校准系数。将默认 S 代入原公式，得到
`0.65 × 0.8² × M = 0.416 × M`。当 M 也为 0.8 时，两种算法的增益均为 0.3328。
音效滑块在非零范围内不再影响胜利音乐。音乐或音效任一项为零时，胜利音乐仍然静音。

`pgvztool/hook.py` 中的两个钩子仅对 `SOUND_WINMUSIC` 生效。

- `TodFoley__ApplyMusicVolume` 将实例音量设为 `0.416 × M`。`NewOptionsDialog`
  在调节滑块时调用 `RehookupSoundWithMusicVolume()`。由于 `SetVolume()` 只更新缓存，
  对正在播放的实例还要调用 `SetMasterVolume()` 让新音量立即生效。
- `XNASoundInstance__SetMasterVolume` 将该实例的非零总音量设为 1，保留音效静音和
  [窗口失焦静音](../other/window-focus-audio.md)。游戏创建实例、调节音效和切回窗口时
  都会写入总音量，因此需要在这三种情况下保持相同的处理。

## 跨平台复现

Windows、macOS 和 Android（Android Studio AVD）上均可复现。首次测试时，Windows
已调低音乐和音效音量，过关时几乎听不到胜利音乐。macOS 和 Android 当时沿用默认音量，
胜利音乐清晰可闻。将这两端的音乐和音效音量也调低后，出现了同样的现象。

- Windows 1.4.5 和 Android 1.4.5 APK 的 `winmusic.xnb`、`finalfanfare.xnb` 和
  `losemusic.xnb` 逐字节一致。两端 `Lawn.dll` 中的胜利音量计算相同。
- [PGvZ-Mac 的 1.4.5 补丁](https://github.com/yuchenxi2000/PGvZ-Mac/blob/HEAD/patches/macos-port-1.4.5.patch)
  使用 MonoGame.Framework.DesktopGL 3.8.1.303，未修改上述胜利音量计算。

若默认音量下也完全无声，可另行检查 `mMuteSoundsForCutscene` 和音效通道是否已满。
`XNASoundManager.GetSoundInstance()` 在通道不足时返回空，音量修正不改变通道分配。
