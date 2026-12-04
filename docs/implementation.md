# 实现与故障恢复

[返回使用说明](../README.md)

## 程序做了什么

1. **读自己的存档。** `SaveData.py` 读取 V5.60C 档案，解开压缩并验证人物数据校验值，供界面展示。人物名称、属性和装备来自用户选中的槽位。查看详情时，`RoleEffects.py` 再用游戏资源补全效果文字、套装与专精威力。
2. **准备援手。** `GroupBattle.py` 打开当前安装的 `resource/td.zx5`，在 `War.sta` 的第 803 条训练对战中填入援手和站位。重新压缩后立即解包检查，原版选人页仍提供双方核心。
3. **用当前游戏开战。** `GameSession.py` 检查存档版本、运行中的游戏和原始资源，写好备份与恢复记录后才替换战斗资源，再从主游戏目录启动 `jshyl5.exe`。变速可用时，`SpeedGear.py` 为本次的游戏进程设置两倍速，并把结果传回界面。
4. **退出后还原。** 同一个后台任务继续监视游戏进程。当游戏和启动器都结束后还原 `td.zx5`。关闭工具窗口时后台任务可以继续完成这一步。

## 资源恢复

- 游戏仍在运行时先保存并退出。工具的原资源备份位于工具目录的 `td.zx5.group-battle-original`，恢复记录位于 `main-game-resource.json`。
- 断电或任务意外中止之后，下次点 **列阵开战** 会先核对并恢复上一场留下的资源，再准备本次阵容。
- 如果工具提示 `td.zx5` 已被其他程序更新，它会保留现有资源和备份。先确认当前游戏版本，再决定是否用对应备份恢复。直接覆盖可能丢掉这期间的游戏更新。
- 上次选择的存档和阵容只记在本机的 `last-roster.json`。发布故障反馈时，提供工具版本、游戏版本和错误文字即可。

## 文件索引

| 文件 | 负责内容 |
| --- | --- |
| `GroupBattleUI.py` / `WuxiaTheme.py` | Qt Widgets 界面、列表过滤和排序、自适应布局、山水主题与自绘控件 |
| `SaveData.py` / `RoleEffects.py` | 存档解析、人物详情和游戏内文本 |
| `GroupBattle.py` / `GameSession.py` | 阵容校验、战斗资源写入、游戏启动和备份恢复 |
| `SpeedGear.py` / `native/GearControl.cs` | 找到本机 GearNT 0.46，复用或启动管理程序，为单机游戏设置速度 |
| `JinshuGroupBattle-v9.spec` | 用 .NET Framework 编译 32 位变速助手，用 PyInstaller 将工具和资产打包 |
| `assets/moonlit-mountains.png` | 应用内原创山水背景，由 ImageGen 生成 |

## 依赖与署名

- `SaveData.py` 的只读解析代码取自 [JinshuSaveEditor](https://github.com/460649891/JinshuSaveEditor)，遵循原有 [MIT 声明](../LICENSES/JinshuSaveEditor-MIT.txt)。群战工具已把需要的部分整理到仓库中，构建时不需要另一个项目。
- 界面使用 [Qt for Python / PySide6](https://doc.qt.io/qtforpython-6/)，Windows 本地打包使用 [PyInstaller](https://pyinstaller.org/)。具体版本见 [requirements-build.txt](../requirements-build.txt)。
- 游戏资源、字体、GearNT 及其 DLL 从用户自己安装的目录读取，不随仓库分发。相关权利归各自作者。
