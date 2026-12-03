# 窗口焦点与音频

依据本地 PGvZ 1.4.3 Windows 版的反编译源码。

- `Sexy.Main.OnDeactivated()` 先调用 `LawnApp.LostFocus()`。后者调用 `SoundManager.SetMasterVolume(0)`，现有音效实例和新建实例都会使用静音后的总音量。随后 `OnDeactivated()` 调用 `MusicInterface.PauseMusic()`，并通过 `LawnApp.AppEnteredBackground()` 执行[失焦自动存档](save-format.md#失焦时保存)。`Board.TryToSaveGame()` 普通存档分支还会调用 `Music.GameMusicPause(true)`，更新关卡音乐的暂停状态。
- `Sexy.Main.OnActivated()` 先调用 `LawnApp.GotFocus()`，将音效总音量写回 `mSfxVolume`，随后调用 `MusicInterface.ResumeMusic()`。此调用可能恢复失焦前已经暂停的音乐。
- `RunWhenLocked` 控制失焦时是否继续更新游戏，以及 `LostFocus()` 是否自动打开暂停对话框。两侧的音量写入和 `Main` 的音乐暂停、恢复原本都独立于该字段。

开启「后台运行」时，PGvZ-TAS 跳过焦点处理中的音量和音乐调用，以及失焦自动存档中的音乐暂停。关闭时，失焦和切回均使用原生音频流程，符合条件时也会照常打开暂停对话框。切回时沿用失焦时的设置，使原生的静音、暂停和恢复成对执行。失焦期间修改开关，新的音频规则从下次失焦起生效。主动暂停、音量设置、退出关卡和生存模式切轮仍走各自的原生流程。
