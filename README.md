# 流萤 · 萤火桌宠

> 一只约 3.5cm 的 Q 版流萤桌面宠物。**下载一个 exe，双击就能用**：不用安装 Python，不用配置环境，也不用联网。每到约定的睡前时间，她还会自己入睡，轻轻对你说晚安。

<p align="center">
  <a href="https://github.com/xikaishang827-web/firefly-desktop-pet/releases/latest/download/FireflyPet.exe">
    <img alt="下载 Windows 版 FireflyPet.exe" src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F_%E4%B8%8B%E8%BD%BD_Windows_%E7%89%88-FireflyPet.exe-3FB894?style=for-the-badge" />
  </a>
</p>

<p align="center">
  <img alt="Windows 10/11 x64" src="https://img.shields.io/badge/Windows-10%2F11%20x64-0078D4?logo=windows&logoColor=white" />
  <a href="https://github.com/xikaishang827-web/firefly-desktop-pet/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/xikaishang827-web/firefly-desktop-pet?display_name=tag&color=F4D37A" /></a>
  <a href="https://github.com/xikaishang827-web/firefly-desktop-pet/actions/workflows/build-windows.yml"><img alt="Windows build" src="https://github.com/xikaishang827-web/firefly-desktop-pet/actions/workflows/build-windows.yml/badge.svg" /></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-4A9F89" /></a>
</p>

![桌面陪伴](screenshots/01_桌面陪伴.png)
![互动面板](screenshots/02_互动面板.png)

## 立即使用

适用于 **Windows 10 / 11 64 位（x64）** 电脑：

1. 点击上方的 **「下载 Windows 版 FireflyPet.exe」** 按钮，或直接打开 [最新版下载链接](https://github.com/xikaishang827-web/firefly-desktop-pet/releases/latest/download/FireflyPet.exe)。
2. 下载完成后双击 `FireflyPet.exe`，几秒后流萤就会出现在桌面右下角。
3. 悬停流萤出现操作条；左键摸头、拖动换位置、右键打开互动面板。想退出时，在系统托盘图标上右键 →「退出桌宠」。

> **首次运行提示：** exe 没有商业代码签名，Windows SmartScreen 可能会显示「Windows 已保护你的电脑」。点击「更多信息」→「仍要运行」即可。程序完全离线运行，不联网、不下载其他东西。
>
> 如果系统禁止单文件程序在临时目录解压，或遇到 `Could not create temporary directory!`，可以在装有 Python 3.10+ 的电脑上运行 `python firefly_pet.py`（见下方源码运行）；也可以使用 `tools/build.ps1` 在本机重新打包。

## 这只桌宠能做什么

- **直接使用 Q 版流萤形象**：九张透明贴纸表情，保留银发青尾、渐变眼、黑色头箍、绿色羽饰与黑金服装。
- **迷你尺寸**：在 150% 缩放的 16:10 屏幕上，桌面上可见人物约 **3.5cm**（116 逻辑像素）。
- **不挡视野的聊天气泡**：300px 深青色半透明小框，无名字栏，约 4–5 秒自动消失，鼠标可穿透。
- **随互动切换 Q 版表情**：`idle / happy / wink / sleepy / cheer / shy / confused / dizzy / surprised`。
- **轻松陪伴**：摸头、喂蛋糕、聊天、爱心/星星/蛋糕粒子；萤火值会记录在面板中。
- **萤火专注**：25 分钟陪伴计时，头顶小胶囊显示倒计时，完成后有奖励；状态跨重启保留。
- **休息模式**：切换为睡眠 Q 版贴纸，停止摇摆和动态粒子。
- **睡前约定**：可设置每晚的睡前时间；到点自动进入睡眠、弹出晚安气泡并发送系统提醒，也支持手动「现在说晚安」。
- **久坐与喝水提醒**：默认每 60 分钟提醒起身活动、每 45 分钟提醒喝水；只在你真正在电脑前时触发，离开座位会自动跳过。可在托盘中开关。
- **整点问候与节日台词**：早/中/晚/深夜有不同问候；元旦、情人节、儿童节、平安夜、圣诞节、跨年夜等固定节日有专属台词，优先于整点问候。
- **待办清单与倒数日**：在托盘中维护待办（支持 ☑/☐ 标记）与重要日期；有未完成事项或临近日期时流萤会主动提起。
- **鼠标注视与拖拽反应**：鼠标靠近时流萤会朝你的方向轻轻偏移；拖动她再放下会晃动一下、晕乎乎地说「头晕」。
- **系统托盘**：隐藏/显示、聊天、摸摸头、喂蛋糕、专注、休息、说晚安、睡前约定、久坐/喝水/整点提醒开关、待办清单、倒数日、保持置顶、退出。
- **有记忆**：位置、萤火值、置顶偏好、专注结束时间、睡眠状态与睡前约定写入 `%APPDATA%\FireflyPet\state.json`；目录不可写时会回退，不因配置问题崩溃。
- **每日屏幕时长**：自动统计当天在电脑前的累计时长（30 秒粒度），跨零点自动清零，用于后续的作息汇报。
- **纯离线**：无需联网，无遥测、无管理员权限、不写注册表。

## 操作方式

| 操作 | 效果 |
| --- | --- |
| 单击流萤 | 切换对应 Q 版表情，显示气泡、爱心和萤火值变化 |
| 按住拖动 | 移动到桌面任意位置，松开后记住位置 |
| 拖动后松手 | 流萤晃一下，被拎超过 0.9 秒会晕乎乎地说「头晕」 |
| 鼠标靠近流萤 | 她会朝你的方向轻轻偏移视线 |
| 悬停 | 桌宠下方淡入紧凑操作条：聊天 / 摸摸 / 喂食 / 专注 / 更多 |
| 右键流萤或点「更多」 | 打开互动面板；流萤露出惊讶表情 |
| 操作条点「专注」 | 开始或结束 25 分钟萤火专注，头顶出现倒计时胶囊 |
| 操作条点「喂食」 | 萤火值 +2，出现小蛋糕与星星粒子 |
| 右键 →「睡前约定」 | 打开睡前约定设置：开启/关闭、修改时间、立即说晚安 |
| 托盘 →「对她说晚安」 | 立即进入睡前仪式：睡眠贴纸 + 晚安气泡 + 星星粒子 |
| 托盘 →「待办清单…」 | 多行编辑待办；行首 ☑ 表示已完成 |
| 托盘 →「倒数日…」 | 维护重要日期，流萤会告诉你最近的还剩几天 |
| `Alt+F4` / 隐藏 | 隐藏到系统托盘，不退出程序 |
| 托盘图标 | 左键显示 / 打招呼；右键打开完整菜单与「退出桌宠」 |

> 操作条和互动面板会自动隐藏。点「休息一下」进入睡眠贴纸，再点「唤醒流萤」即可恢复。

## 睡前约定与晚安互动

- **默认开启**：每晚 **22:30** 自动进入睡眠并提醒。可在右键面板的「睡前约定」或托盘菜单的「睡前约定…」中修改时间或关闭。
- **到点会发生什么**：如果正在专注则先结束专注（不发放完成奖励）；随后切换为睡眠 Q 版贴纸、弹出晚安气泡并撒下星星。还会通过系统托盘发送「流萤的晚安提醒」。
- **如果流萤被隐藏**：仍会发送系统托盘通知并进入睡眠，不会强行弹出窗口；下次显示时她还在睡。
- **手动晚安**：点设置窗口里的「现在说晚安」，或托盘菜单「对她说晚安」，可以不等时间，随时开始睡前互动。
- **每晚只提醒一次**：若电脑在设定时间不在线，在之后 **4 小时**内打开程序会补一次提醒；超过宽限时间就等下一晚。
- **会记住**：时间、开关、今晚是否已提醒、睡眠状态都会保存；醒来后点「唤醒流萤」即可。

![睡前约定](screenshots/03_睡前约定.png)

## 陪伴提醒与日常小工具

- **久坐提醒（默认 60 分钟）**：只在检测到你仍在使用电脑时触发；离开座位超过 90 秒后再回来，会重新计算间隔。
- **喝水提醒（默认 45 分钟）**：与久坐提醒互相独立，可分别开关。
- **两类提醒都不会刷屏**：同类提醒之间至少间隔 20 分钟；触发后从当下重新计时。
- **整点问候**：7/12/18/22 点有专属台词；整点恰逢节日时优先说节日台词（元旦、情人节、劳动节、儿童节、国庆、平安夜、圣诞节、跨年夜）。
- **时段问候**：每天每个时段（早/午/晚）问候一次；深夜不吵人，只用睡前台词。
- **待办清单**：托盘打开多行编辑框；保存后流萤汇报剩余数量。数据存 `todos.json`，非法行会被自动清理。
- **倒数日**：格式为 `YYYY-MM-DD 名称`；流萤会挑出最近的一条告诉你还剩几天，跨年自动顺延（支持 2 月 29 日）。
- **以上功能全部可在托盘中单独开关**，设置会持久化。

## 为什么会「下载即可用」

- **一个文件带走全部**：Release 里的 `FireflyPet.exe` 由 PyInstaller 打成单文件，内含 Python 解释器、PySide6/Qt、Q 版素材、字体回退逻辑和程序代码。
- **无需安装**：不依赖目标电脑上已有的 Python，也不会改写 exe 所在目录。下载到「下载」文件夹或桌面都可以直接双击。
- **用户数据在用户目录**：运行状态默认写到 `%APPDATA%\FireflyPet\state.json`；临时解压由 PyInstaller 自动清理。
- **自动构建**：`.github/workflows/build-windows.yml` 会在 GitHub Actions 的 Windows 环境中重新打包，任何人都可以查看并下载构建产物（Actions → Windows Build → Artifacts）；推送 `v*` 标签时，`release-windows.yml` 会重新构建并把 `FireflyPet.exe`、`SHA256SUMS.txt` 挂到 Release。
- **平台范围**：以上「下载即可用」指 **Windows 10/11 x64**。本项目当前没有 macOS 或 Linux 的一键安装包；源码使用 PySide6，但其他系统的托盘与窗口行为尚未验证。

## 从源码运行

要求：Windows 10/11、Python 3.10+。

```powershell
git clone https://github.com/xikaishang827-web/firefly-desktop-pet.git
cd firefly-desktop-pet
python -m pip install -r requirements.txt
python firefly_pet.py
```

重新打包 Windows 单文件 exe：

```powershell
python -m pip install PyInstaller
powershell -ExecutionPolicy Bypass -File tools\build.ps1
```

或直接使用 PyInstaller：

```powershell
python -m PyInstaller -F -w -n FireflyPet --icon assets\firefly.ico --add-data "assets;assets" --version-file tools\version_info.txt firefly_pet.py
```

### 自动自测

```powershell
python tools\smoke_test.py
```

测试会在临时目录中运行，不会改动真实配置；当前版本已通过，输出 `SMOKE TEST PASSED`。

## 项目结构

```text
firefly-desktop-pet/
├─ firefly_pet.py              # 入口：托盘、计时器、窗口生命周期与交互调度
├─ pet_ui.py                   # 气泡 / 桌宠 / 操作条 / 互动面板（QPainter 自绘）
├─ pet_core.py                 # 状态读写、台词、专注与萤火值
├─ requirements.txt
├─ README.md
├─ LICENSE                     # MIT，仅适用于代码
├─ ASSETS_NOTICE.md            # Q 版立绘与角色权利声明
├─ assets/
│  ├─ pet_idle.png / pet_happy.png / pet_wink.png / pet_sleepy.png
│  ├─ pet_cheer.png / pet_shy.png / pet_confused.png / pet_dizzy.png
│  ├─ pet_surprised.png / pet_blink.png（兼容占位）
│  ├─ firefly.ico / firefly_icon_512.png
│  └─ q_contact_sheet.jpg
├─ screenshots/
│  ├─ 01_桌面陪伴.png
│  ├─ 02_互动面板.png
│  └─ 03_睡前约定.png
├─ prompt/
│  ├─ 流萤桌宠_九问workswarm_Prompt.docx
│  └─ 流萤桌宠_九问workswarm_Prompt.txt
├─ tools/
│  ├─ build.ps1
│  ├─ build_prompt_docx.py
│  ├─ make_icon.py
│  ├─ make_screenshots.py
│  ├─ smoke_test.py
│  └─ version_info.txt
└─ .github/workflows/build-windows.yml
```

## 已知限制

- 仅提供 Windows x64 的单文件下载；不支持 Windows ARM、macOS、Linux 的一键运行。
- Q 版素材没有统一的闭眼眨眼帧，因此没有自动眨眼；用表情切换、轻微浮动和小光点保持活泼。
- 对话是离线台词库（40+ 条中文台词，按动作与场景挑选），不是联网大模型。
- 久坐/喝水提醒基于程序内的输入观察（悬停/拖动桌宠时刷新活跃时间），不是全局键盘钩子；如果你长时间不碰桌宠区域，她可能以为你已离开座位而跳过提醒。
- 待办清单与倒数日使用系统输入对话框编辑，风格与主界面略有差异；数据保存在 `%APPDATA%\FireflyPet\` 下的独立 JSON 文件中。
- 未提供全局快捷键、开机自启动、导出对话记录或自学习。
- 若桌宠被拖到屏幕最底部，操作条会贴到任务栏上方并可能与桌宠底部重叠；把桌宠往上挪一点即可。
- 三张截图里的夜景壁纸与 Windows 风格任务栏是合成展示场景；桌宠、气泡、操作条、互动面板和睡前约定窗口均由实际控件渲染。截图按 150% 显示比例输出（2160×1350）。
- 睡前提醒依赖程序保持运行；如果设定时间时电脑关机，宽限 4 小时内启动会补发，超过宽限则要等下一晚。系统托盘通知的显示方式取决于 Windows 通知设置。
- 未经代码签名的独立程序可能被安全软件或沙箱拦截；这不表示程序包含联网或后台行为。源码、依赖和 GitHub Actions 构建过程都公开可审查。

## 素材、版权与免责声明

- 本项目是《崩坏：星穹铁道》的同人非商业作品，与米哈游官方无关；角色名称与设定的相关权利归其权利人所有。
- Q 版流萤贴纸由项目提供者提供，并做了透明去底、裁切与缩放处理；这些图片**不适用代码的 MIT 许可证**。详见 [ASSETS_NOTICE.md](ASSETS_NOTICE.md)。
- 代码与文档以 MIT 许可证发布；若权利人认为某张素材不宜公开，请通过 Issues 联系移除。
- `prompt/` 保存了课程作业使用的九问 workswarm Prompt，供查阅。

## 版本

- **v1.1.0**：新增「睡前约定」——可配置的每晚自动睡眠、系统提醒、晚安气泡/星星与手动晚安互动；新增睡前约定设置窗口与截图。
- **v1.2.0**：新增情感陪伴（久坐/喝水提醒、时段问候、节日台词）、实用工具（待办清单、倒数日、每日屏幕时长、整点问候）与表现升级（拖拽晃动 + 晕乎乎回弹、鼠标注视）。
- **v1.0.1**：Q 版迷你流萤、3.5cm 桌面尺寸、不挡视野的紧凑半透明聊天气泡、九种表情、自动构建与 Windows 单文件下载。
