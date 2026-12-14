---
name: mac-android-usb-sharing
description: 在 macOS 上用 USB 和 Gnirehtet 把 Mac 的网络共享给 Android。适用于连接、验证手机上网、拔插或重启后的重连、停止共享和排障。
---

# Mac 通过 USB 给 Android 上网

优先使用本机的「USB 上网.command」。移动启动器时，把同级的「配套」文件夹一并移动。

## 连接

1. 确认 Mac 能打开公网 HTTPS 页面。用终端检查时，可运行 `curl -fsSL --max-time 10 -o /dev/null https://example.com/`。
2. 用支持数据传输的 USB 线接一部 Android 手机。解锁手机并开启 USB 调试。ADB 与启动器一致，优先用 `~/Library/Android/sdk/platform-tools/adb`，其次用 `PATH` 中的 `adb`。运行 `adb -d get-state`，返回 `device` 后继续。
3. 确认启动器和配套文件齐全后，在 Finder 双击启动器，或用以下命令检查并在 Terminal 打开。若启动器已移动，先将 `USB_SHARING_DIR` 设为它所在的目录。新启动转发时保持运行共享的终端窗口打开。

手机弹出 USB 调试或 VPN 授权时，由用户在手机上确认。USB 调试授权后重新检查设备状态。

```bash
(
  dir="${USB_SHARING_DIR:-$HOME/Documents/Codex/USB 上网}"
  launcher="$dir/USB 上网.command"
  for file in "$launcher" "$dir/配套/gnirehtet"; do
    if [ ! -f "$file" ] || [ ! -x "$file" ]; then
      printf '缺少文件或无法执行 %s\n' "$file" >&2
      exit 1
    fi
  done
  if [ ! -f "$dir/配套/gnirehtet.apk" ]; then
    printf '缺少文件 %s\n' "$dir/配套/gnirehtet.apk" >&2
    exit 1
  fi
  open -a Terminal "$launcher"
)
```

```mermaid
flowchart LR
    A["启动器检查本机 TCP 31416"] -->|端口空闲| B["启动 Gnirehtet 转发"]
    A -->|已有 Gnirehtet 转发| C["复用现有转发"]
    A -->|其他程序占用| D["查看排障表"]
```

## 验证

1. 运行 `adb -d reverse --list`，确认存在 `localabstract:gnirehtet tcp:31416`，并在手机的系统 VPN 设置中确认 Gnirehtet 已连接。 [Gnirehtet 转发说明](https://github.com/Genymobile/gnirehtet/blob/master/DEVELOP.md#overview)
2. 请用户暂时关闭手机 Wi-Fi 和移动数据，用手机浏览器的无痕窗口打开一个 Mac 上也能访问的公网 HTTPS 页面。确认页面加载后恢复手机原来的网络设置。

## 重连与停止

- 拔插 USB 数据线或重启 Mac、手机后，重新检查 Mac 联网和 ADB 状态。再次运行同一启动器并验证。
- 在运行共享的终端按 `Control+C` 停止转发，或在手机的系统 VPN 设置中断开 Gnirehtet。

## 排障

| 现象 | 处理 |
| --- | --- |
| 找不到设备或显示 `offline` | 用 `adb devices` 查看状态。检查手机的 USB 调试设置，重插数据线，必要时更换数据线或 USB 口。 |
| 显示 `unauthorized` | 解锁手机并请用户处理 USB 调试授权，再查设备状态。 |
| 检测到多部 USB 设备 | 只保留要共享网络的 Android 手机，再查设备状态。 |
| 找不到 ADB 或「配套」 | 按启动器提示检查 Android SDK Platform-Tools，或检查同级「配套」内的 `gnirehtet` 是否可执行、`gnirehtet.apk` 是否存在。 |
| 端口 `31416` 被占用 | 用 `/usr/sbin/lsof -nP -iTCP:31416 -sTCP:LISTEN` 查占用者。确认后通过对应程序退出，释放端口后重试。 |
| 手机 VPN 未连接 | 请用户检查 Gnirehtet 的 VPN 授权。若已有其他 VPN 在用，请用户在手机设置里处理后重试。 |
| VPN 已连接但打不开网页 | 反向映射缺失时重新运行启动器。映射存在时，查看共享终端的客户端连接和 DNS 错误，并用 Mac 测试同一网址。 |
