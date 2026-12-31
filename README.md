# 山麓マート · 午后街角

本版从加油站的步行视角开始。男主站在 AE86 车尾，往左走可到油机，穿过停车位可到便利店。Windows 试玩版入口为 `Builds/Sanroku/Sanroku.exe`，请保留同目录的 DLL 和数据文件夹。按 `Alt + F4` 退出。

![Unity 实机步行视角](Preview/Walk-Unity.png)

[拖动查看同机位新旧对比](Preview/Daylight.html) · [盛夏映画](Preview/Look-Film.png) · [复古赛璐璐](Preview/Look-Cel.png) · [山道竞速](Preview/Look-Rally.png)

默认画风为 **盛夏映画**，明亮的暖色招牌和白色车漆衬着偏冷的树荫。按 **F6** 切到 **复古赛璐璐**，观察更硬的叶片色块、深色描边和蓝紫阴影。再按切到 **山道竞速**，对比低饱和远景、较细的轮廓和更强的车身反射。第三次按下回到默认画风。步行、车外和驾驶位均可切换，需先关闭服务菜单。选择只在本次游戏中生效。

| 操作 | 按键 |
| --- | --- |
| 步行、驾驶 | WASD 或方向键 |
| 慢跑 | 移动时按住左 Shift |
| 步行镜头 | 按住鼠标右键拖动，滚轮调距 |
| 上下车 | 车旁按 E 自动走向右门，走近途中按 Esc 取消。停车后按 E 下车 |
| 车门 | 停车后按 O 开关左门，P 开关右侧驾驶门 |
| 跳灯 | 按 L 升起并点亮，再按一次关闭 |
| 驾驶位 | 上车后按 V 切换视角，右键拖动观察，中键回正 |
| 服务菜单 | 靠近油机或店门按 F，数字 1 至 3 或鼠标选择，F 或 Esc 关闭 |
| 刹车、扶正 | 空格、R |
| 显示或隐藏日常界面 | H |
| 切换日间画风 | F6 |

当前是白天的单机街区试玩。油机显示屏是静态贴图，实际加油量与价格以服务菜单和油量条为准。商店内陈列、贩卖机正面、树冠与远山使用绘制贴图。街区外道路只供短距离试驾，尚未接入完整山道或联机功能。

## Unity 验证步骤

在已激活的 Unity 2022.3.62f3c1 中打开 `Foothill`，首次启动需要联网获取 URP 14。待包导入和 C# 编译完成后查看 Console。若场景未自动打开，从菜单选择 `Sanroku > Build afternoon scene`。该命令会重建 `Assets/Generated/Afternoon.unity` 及对应材质，需要保留手动修改时先另存。

打开 `Assets/Generated/Afternoon.unity` 并按 Play。编辑时的简易车辆在启动后由 AE86 替换。取消 PlayerCar 的 VehicleInteraction 组件中的 Start On Foot 可恢复驾驶开场。Unity 使用 `Summer.shader` 实现分段光照、树叶投影、玻璃反射和路面变化，`Generated/AfternoonInk.mat` 控制深度描边、远景雾化和暖光。Windows 版通过 `Sanroku > Build Windows preview` 生成。

男主源文件、第二版造型和导出方式见 [角色说明](ArtSource/Driver.md)。重建场景会用可读的静态 FBX 生成 `Assets/Resources/SanrokuDriver.prefab`。色板存的是线性色值，导入时关闭 sRGB、压缩和 Mipmaps。`DriverRig` 在启动时合并网格，为 45 根骨骼分配蒙皮权重。步行、上下车和驾驶复用同一个角色。走跑时根据实际位移调整步幅，左右脚分别采样地面高度。

## 重建模型

用 Blender 4.5.9 打开 `ArtSource/Sanroku.blend`，按小键盘 0 查看全景。场景按米建模，贴图已打包。`ArtSource/build.py` 调用 `station.py` 生成油机、雨棚和 2K 贴图，调用 `street.py` 生成店面细节、维修间、街道设施和山林。以下命令会重建 FBX、贴图、Blender 文件及两张预览，手工修改过的资产请先另存。生成招牌依赖 Windows 字体 msgothic.ttc 与 msyhbd.ttc。在命令末尾追加 `-- --export-only` 可跳过两次渲染。

```powershell
& '.\.tools\blender-4.5.9-windows-x64\blender.exe' -b --factory-startup --python-exit-code 1 -P ArtSource/build.py
```

## AE86 V2

![AE86 V2 在加油站](Preview/AE86-Front-Unity.png)

![Windows 试玩版驾驶位](Preview/Sanroku-Cockpit.png)

| 实机对照 | 上一版 | 本版 |
| --- | --- | --- |
| 驾驶位 | [旧视角](Preview/Cockpit-Before.png) | [完整方向盘和前方道路](Preview/Sanroku-Cockpit.png) |
| 握盘 | [旧握姿](Preview/Board-Grip-Before.png) | [仪表和握盘近景](Preview/Board-Grip.png) |
| 向右转约 112° | [旧换手姿态](Preview/Board-Cross112-Before.png) | [双手保持握点](Preview/Board-Cross112.png) |

驾驶位能看到完整的三辐方向盘。轮圈内侧有暗红缝线，顶部红白标随方向盘转动。仪表台有独立出风口、空调滑块和收音机。中控和腕表均固定显示 14:30，空调、收音机和后视镜下的防眩拨片仅作装饰。步行和驾驶均使用 SMAA 抗锯齿，切到驾驶位时减弱泛光，保留仪表读数的清晰度。

日间配色和树冠、远山、天空的光照定义在 `Foothill/Assets/Resources/Daylight.hlsl`。切换时 `Trueno.SetDaylight` 会重拍六面环境反射。后台验证在每套画风下用固定机位采集 `Look-*.png` 与 `Road-*.png`，对比页还需保留 `Preview/Station-BeforeSummer.png`。

从车尾开始就能按 **E**。男主会走到右侧驾驶门，转身拉门，低头跨进车内，落座后拉上门并握住方向盘。也可以在车旁约 3 米内先按 **P** 开门看内饰。两扇门都关好、人物坐稳后即可开车。

按 **V** 切到右舵驾驶位，按 **L** 能看到跳灯升起。转向时双手跟随方向盘，脚随油门和刹车移动。停稳后按 **E**，男主会推门、起身下车、关门，再恢复步行。当前只走右门，门边被挡时请挪车留出站立及开门空间。

[上下车和驾驶实机短片（无声）](Preview/Boarding.mp4) · [拉门](Preview/Board-Latch.png) · [低头进车](Preview/Board-Duck.png) · [车外看驾驶员](Preview/Board-Glass.png) · [握方向盘](Preview/Board-Wheel.png) · [转向](Preview/Board-Turn.png) · [下车](Preview/Board-Exit.png)

[转向原速演示，60 帧/秒](Preview/Hands.mp4) · [握住轮圈](Preview/Board-Grip.png) · [左转约 90°](Preview/Board-Left90.png) · [交叉换手](Preview/Board-LeftCross225.png) · [左打死](Preview/Board-LeftLock.png) · [回正](Preview/Board-Return.png)

同机位对比手指比例和虎口衔接，可查看 [握盘修改前](Preview/Grip-BeforeThumb.png) 和 [修改后](Preview/Board-Grip.png)，以及 [左转修改前](Preview/Left90-BeforeThumb.png) 和 [修改后](Preview/Board-Left90.png)。

停车时按 **V** 切到驾驶位。轻点 **A** 或 **D** 可以微调方向。直行时左手握在 9 点、右手握在 3 点，左转 90° 时左手到 6 点、右手到 12 点。继续按住 **A**，超过约 120° 后开始换手，约 1.56 秒到达左极限。松开按键会自动回正，也可以直接按 **D** 反打。转向速度随车速升高而降低，方向盘和前轮始终共用同一个物理转角。

[车尾](Preview/AE86-Rear-Unity.png) · [轮组](Preview/AE86-Wheel-Unity.png) · [开门](Preview/AE86-Doors-Unity.png) · [驾驶室](Preview/AE86-Cabin-Unity.png) · [驾驶视角](Preview/AE86-Cockpit-Unity.png)

进入 Play 后，Trueno 加载 FBX 并隐藏编辑器中的占位模型。车速表读取刚体速度，转速表按车速估算。驾驶位三面后视镜共用一台后向相机，画面来自不同裁剪区域。上下车动作按这辆车和当前男主的尺寸调校，极端视角下仍可能看到手臂与门板、衣物与座椅局部穿插，急转身时也可能轻微滑步。模型制作和改装接口见 [车辆说明](ArtSource/AE86.md)。

## 街区服务

- 车辆停在油机 5.5 米内，人走到油机旁按 `F`，选择 5 升、10 升或加满。初始 18 升，容量 50 升，单价 135 日元。行驶会消耗燃油。
- 便利店在玻璃门前按 `F` 购物。咖啡、功能饮料和饭团立即恢复专注度。首版使用门口菜单，尚未开放室内。
- 按 `1`、`2`、`3` 或点击选项付款，按 `F` 或 `Esc` 关闭。所有数值只在本轮 Play 内生效。

## 后台验证

关闭图形编辑器后，在项目根目录运行。测试会自动退出，需要保留图形设备才能生成截图。截图输出在 `Foothill` 根目录，`Preview` 中的同名文件是本轮保留的实机结果。使用 `SanrokuVehicle.RebuildAndCheck` 会先重建场景、角色预制体与材质，再执行同样的检查。

```powershell
$editor = 'C:\Program Files\Unity 2022.3.62f3c1\Editor\Unity.exe'
$project = (Resolve-Path -LiteralPath 'Foothill').Path
$log = Join-Path $project 'AfternoonCheck.log'
$run = Start-Process -FilePath $editor -WindowStyle Hidden -ArgumentList @('-batchmode','-projectPath', ('"' + $project + '"'), '-executeMethod','SanrokuVehicle.RunPhysicsSmokeTest','-logFile', ('"' + $log + '"')) -Wait -PassThru
$run.ExitCode
```
