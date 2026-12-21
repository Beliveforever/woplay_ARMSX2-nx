# WoPlay ARMSX2

## 构建

在仓库根目录初始化锁定的 `woplay-sdk` 子模块。核心与前端分别使用相同的 SDK 提交构建，不需要相互引用构建目录。

- Switch 在 devkitPro 环境中运行 `bash gbastation/build-switch.sh`。使用 `switch/deps/switch_mesa_sdk` 下的 Vulkan SDK，也可以通过 `ARMSX2_SWITCH_MESA_SDK_ZIP` 提供 SDK 包。输出位于 `build-switch-vulkan/`。
- Windows 在 x64 VS 开发环境中运行 `gbastation/build-windows.ps1`，传入 `-RetroArch` 和 `-MingwBin`。使用 PCSX2 Windows 依赖和 clang-cl。可以用 `-Dependencies` 和 `-RetroArchLicense` 指定依赖和许可证位置。输出位于 `build-woplay-win/clangms/`。

## 文件约定

- 核心包解压到 `WoPlay/modules/`，保留整个 `armsx2/`。使用前端传入的 `storagePathsVersion = 1` 会话路径。BIOS 由用户放入 `WoPlay/system/ps2/`，模拟器运行配置与缓存位于 `WoPlay/system/armsx2/`。
- 补帧组件使用 `WoPlay/system/common/lsfg/Lossless.dll`。MAKO 和 SMAA 可独立使用。切换 LSFG 总开关、快速启动和线程选项后重新进入游戏。
- PS2 游戏内存档保留记忆卡文件名。两张默认卡为 `Mcd001.ps2` 和 `Mcd002.ps2`。每个游戏使用会话指定的存档目录。单 BIN 的 CUE 保留原登记，启动时传入 BIN。
- Switch 延用原生 `.p2s`。先将新即时档写入同目录临时文件，再轮换已有档位。后台压缩默认关闭，读档与下一次存档前等待写入完成。
- Windows 延用 `woplay-slot-N.state`。文件前八字节是 ZIP 有效长度，读档同时支持旧版尾部填充和紧凑格式。两端使用各自的即时档格式。旁边的 `.png` 只用于预览，丢失时仍能读档。
- 记录器跟随前端高级日志设置。核心日志位于 `WoPlay/Fronter/logs/ps2/armsx2.log`。

## 真机回归

1. 从游戏库和桌面图标分别启动同一游戏，确认原记忆卡进度和即时档可读。
2. 打开暂停菜单，另选空档位保存。返回游戏、再次打开菜单，确认缩略图和读档结果。
3. 测试后台压缩时连续覆盖同一测试档位，退出后重进读档。
4. 测试切换画面设置、快进、多人手柄和补帧。检查退出后返回原前端或 HOME，连续进入退出并验证强制关闭后的重新启动。
