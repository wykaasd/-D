# 山麓 · 男主角第二版

用 Blender 4.5.9 打开同目录的 `SanrokuDriver.blend`。模型以米为单位，脚底位于原点所在的地面，身高约 1.78 米。默认视图可旋转检查各部位，按 F12 查看分段光照、材质颗粒和 Freestyle 描边。

## 模型与预览

`Preview/Driver-Refined.png` 展示正面、斜侧面和背面，`Preview/Driver-Refined-Portrait.png` 展示头部和上衣细节。初版的 `Driver-Views.png` 和 `Driver-Portrait.png` 保留用于对照。

第二版缩短了颈部，增加额前和后脑的细发束，让锁骨线和领口沿肩颈曲面贴合。短袖调整为炭灰蓝，背部加入不对称的斜褶、袖口收褶和下摆堆叠，方便从第三人称视角观察。

`Foothill/Assets/Art/SanrokuDriver.fbx` 和 `SanrokuDriverPalette.png` 应放在同一目录。FBX 有 12 个静态网格、107,892 个三角面，共用 128 × 128 的色板贴图，UV 指向各色块的中心。Blender 中角色沿 −Y 朝前，+Z 向上。导出时脚底保持在原点高度，头发最高点为 1.777 米。

驾驶位近景能看到指甲、手指关节、表带和表壳。电子表显示固定的 14:30。前臂扭转时，左右各有一个形态键按实际转角补偿蒙皮收缩。运行时角色顶点色的 RGB 分别标记手臂、腕表和表带下的阴影，透明度用于在驾驶位隐藏头部。短袖的第二套 UV 记录袖片范围，让整个袖口跟随上臂，导入时应关闭自动生成光照贴图 UV。

Blender 的渲染节点与 Freestyle 描边只用于预览。FBX 本身不含骨骼、蒙皮或动画，游戏内的材质与动作由 Unity 端负责。发束、眼睑、衣褶和鞋面包含独立的几何片，调整站姿或运行时蒙皮时要检查肩、肘、髋、膝的变形和衣物穿插。

## Unity 角色与 AE86 联动

在 `Foothill/Assets/Scripts` 下，`DriverRig.cs`、`DriverArms.cs` 和 `DriverDetails.cs` 共同生成 45 根骨骼、手指权重和眨眼形态。行走时按实际移动距离推进步态，双脚向下探测地面。驾驶位使用同一个角色，主相机在车内隐藏自己的头部，保留双手和仪表。

`VehicleInteraction.cs` 管理走近、拉门、落座、关门、驾驶与下车。`BoardingRoute.cs` 检查通往右门的路线、落脚点和障碍物。车辆朝前为本地 +Z，右侧为 +X。更改座椅或车门尺寸后，在 `DriverSeatPose.cs` 中复查骨盆和双脚的位置、手与门把手及方向盘的接触点。转向和踩踏板使用车辆的实际控制输入。

### 手部动作与复查

`driver_upper.py` 中的 `palm_and_thumb` 从掌面直接向外接出虎口和拇指。两段活动长度约为 34 毫米和 21 毫米。改动根部、指间关节或指尖时，需同步 `DriverArms.cs` 中的 `BindHand` 和 `ThumbEnd`。手臂网格的第二套 UV 由 `driver_export.py` 写入。U 为手指编号除以 5，从食指到小指依次为 1 到 4，拇指为 5，手掌为 0。拇指的 V 从 0 到 1 依次混合手腕、拇指近节和末节的权重。调整指甲和指节褶皱时保留对应的顶点组。

`DriverSeatPose.GuideDoor` 使用关门时的把手坐标。右侧外把手中心为 (0.852, 0.748, −0.437) 米，内拉手为 (0.614, 0.603, 0.242) 米，均按 Unity 车体方向、从路面起算。两个握点跟随实际门转角移动。更换门板时，需一起复查 `Editor/DriverHandCheck.cs` 中独立测量的握点。

`DriverArms.Grip` 根据肩、肘、腕与掌心到握点的距离迭代求解手臂姿势。外把手使用下勾动作，内拉手使用上握动作。转向时一只手跟住轮圈，另一只手松开绕过前臂重新握住。后台验证会在进入、离开、转向、回正、半途停顿和反打时测量手腕转动与握点间距。`Hand check digitBones` 检查 28 根手指骨的主权重和两侧拇指长度。`thumbTipRimMM` 在直行、左右 90°、左右 225° 和两侧打满时读取蒙皮变形后的指尖到轮圈中心线的距离。轮圈截面半径约 15 到 17 毫米。另需查看近景确认虎口、指腹和衣袖的实际变形。

### 录制演示

先完成 [项目说明](../README.md) 中的场景构建。退出 Unity，在项目根目录按顺序执行以下命令。录制使用固定步长和预设操作，包含一个专门展示驾驶员与跳灯的车外机位。Unity 把帧序列写到 `.tools/BoardingFrames`，Blender 将其编码为 1280 × 720、24 帧每秒的无声视频 `Foothill/Boarding.mp4`。

```powershell
$editor = 'C:\Program Files\Unity 2022.3.62f3c1\Editor\Unity.exe'
$project = (Resolve-Path -LiteralPath 'Foothill').Path
$log = Join-Path $project 'BoardingCapture.log'
$run = Start-Process -FilePath $editor -WindowStyle Hidden -ArgumentList @('-batchmode','-projectPath',('"' + $project + '"'),'-executeMethod','SanrokuVehicle.RecordBoardingCheck','-logFile',('"' + $log + '"')) -Wait -PassThru
if ($run.ExitCode -ne 0) { throw "录制失败，请查看 $log" }
& '.\.tools\blender-4.5.9-windows-x64\blender.exe' -b -t 5 --factory-startup --python-exit-code 1 -P ArtSource/boarding_movie.py
```

录制 [手部动作原速特写](../Preview/Hands.mp4) 时，给上述 Unity 参数列表增加 `'-handDetail'`，并在 Blender 命令末尾追加 `-- --hand-detail`。Unity 以每秒 60 帧采集到 `.tools/HandFrames`，Blender 按相同帧率输出 `Foothill/Hands.mp4`。转向输入按物理步长提交。车保持静止，依次展示左打死、回正、左右 90° 修正、右打死和回正。

## 重建

在项目根目录用 PowerShell 运行下列命令。使用独立压缩包时，可以将开头的 Blender 路径替换为电脑上 Blender 4.5.9 的安装路径。压缩包只含角色资产和重建代码。

```powershell
& '.\.tools\blender-4.5.9-windows-x64\blender.exe' -b --factory-startup --python-exit-code 1 -P ArtSource/driver.py -- --draft
```

此命令只把试渲染写到 `.tools`。使用 `--draft --portrait` 可同时检查全身和肩颈，使用 `--head` 可单独查看头部。删除末尾的 `-- --draft` 将重新生成并覆盖同名模型、色板和第二版预览，手工改过的源文件请先另存。

`driver.py` 提供基础网格工具和色板。`driver_head.py` 与 `driver_hair.py` 控制头颈和头发。`driver_upper.py` 控制短袖、双臂、手和电子表。`driver_denim.py` 控制牛仔裤和运动鞋。`driver_export.py` 整理部件并导出共用材质。`driver_studio.py` 负责预览着色和机位。
