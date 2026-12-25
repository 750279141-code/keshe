"""End-to-end acceptance test: terminal <-> platform over real TCP.

Covers discovery/connection, position and heartbeat reporting, the 0x8001
platform ACK path, threshold control, temperature and door alarms, LED mode
transitions, fan/phone/fatigue commands, history upload and the 10-second
display timeout.
"""
from __future__ import annotations

import socket
import time

from app_harness import ROOT, GeoApp


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> None:
    port = find_free_port()
    platform = GeoApp(
        [
            "--role", "platform", "--host", "127.0.0.1",
            "--port", str(port), "--hal", "sim", "--gps", "sim",
            "--door-timeout", "2",
        ],
        "platform",
    )
    device = GeoApp(
        [
            "--role", "device", "--host", "127.0.0.1",
            "--port", str(port), "--hal", "sim", "--gps", "sim",
            "--door-timeout", "2", "--pos-interval-ms", "500",
            "--heartbeat-interval-ms", "1000",
        ],
        "device",
    )
    try:
        platform.wait_for("程序已启动", 8)
        platform.wait_for(r"NET listening on TCP port", 8)
        device.wait_for("程序已启动", 8)
        platform.wait_for(r"NET accepted peer", 8)
        device.wait_for(r"NET connected to", 8)
        platform.wait_for(r"LED图形切换: 正常", 8)

        # Terminal position and heartbeat; the platform must answer 0x8001.
        platform.wait_for(r"位置 seq=\d+ alarm=", 8)
        device.wait_for(r"平台通用应答: .*resp_id=0x0200", 8)
        platform.wait_for(r"收到终端心跳", 8)
        device.wait_for(r"平台通用应答: .*resp_id=0x0002", 8)
        platform.wait_for(r"TX 0x8001 PlatformAck", 8)

        # Threshold deployment and temperature alarm with fan/buzzer linkage.
        platform.send("threshold 15 -5")
        device.wait_for(r"平台设置温度阈值: 上限=15\.00 下限=-5\.00 结果=成功", 8)
        platform.wait_for(r"温度阈值应答: .*result=0 上限=15\.00 下限=-5\.00", 8)
        device.send("sim temp 20")
        device.wait_for(r"温度越界报警: 20\.00C", 8)
        device.wait_for(r"LED图形切换: 报警", 8)
        device.send("info")
        device.wait_for(r"越界=是", 8)
        device.wait_for(r"风扇=开 \(自动=是 手动=否\) 蜂鸣器=响", 8)
        device.send("sim temp 5")
        device.wait_for(r"温度恢复正常", 8)
        device.send("info")
        device.wait_for(r"越界=否", 8)
        device.wait_for(r"LED图形切换: 正常", 8)

        # Low-temperature alarm must not start the cooling fan.
        device.send("sim temp -10")
        device.wait_for(r"温度越界报警: -10\.00C", 8)
        device.send("info")
        device.wait_for(r"越界=是", 8)
        device.wait_for(r"风扇=关 \(自动=否 手动=否\) 蜂鸣器=响", 8)
        device.send("sim temp 5")
        device.wait_for(r"温度恢复正常", 8)
        device.wait_for(r"LED图形切换: 正常", 8)

        # Platform's own long-door timeout must send 0x8811 in both directions.
        device.send("sim door open")
        platform.wait_for(r"平台判定箱门长时间开启，自动下发 0x8811 开报警", 8)
        device.wait_for(r"平台控制: 箱门报警=开", 8)
        device.wait_for(r"箱门报警: 平台请求且箱门开启", 5)
        device.send("sim door close")
        device.wait_for(r"箱门报警解除", 5)
        platform.wait_for(r"平台检测箱门关闭，自动下发 0x8811 解除", 8)
        device.wait_for(r"平台控制: 箱门报警=解除", 8)

        # Downstream control commands and their terminal 0x0001 ACKs.
        platform.send("fan on")
        device.wait_for(r"平台控制: 风扇=开", 8)
        platform.wait_for(r"终端通用应答: .*resp_id=0x8812", 8)
        platform.send("fan off")
        device.wait_for(r"平台控制: 风扇=关", 8)
        platform.send("phone 13800138000")
        device.wait_for(r"平台下发电话号码: 13800138000", 8)
        platform.send("fatigue 1")
        device.wait_for(r"平台控制: 作业状态=疲劳驾驶", 8)
        device.wait_for(r"LED图形切换: 报警", 8)
        platform.send("fatigue 0")
        device.wait_for(r"平台控制: 作业状态=解除", 8)
        device.wait_for(r"LED图形切换: 正常", 8)

        # History upload (62 route points in the shipped data file).
        device.send("uppath")
        device.wait_for(r"历史轨迹上传结束: 成功=62 解析=62", 15)
        platform.wait_for(r"位置 seq=", 8)

        # Local keyboard and 10-second display timeout.
        device.send("sim key 6")
        device.wait_for(r"显示页 \d+/10 类型=", 8)
        device.wait_for(r"10秒无按键，数码管进入默认循环", 12)

        # GPS loss and recovery exercise the fault LED pattern.
        device.send("sim gps off")
        device.wait_for(r"GPS 模块不可用", 8)
        device.wait_for(r"LED图形切换: 故障", 8)
        device.send("info")
        device.wait_for(r"GPS: 可用=否 定位=否 卫星=0", 8)
        device.send("sim gps on")
        device.wait_for(r"GPS 模块恢复可用", 8)
        device.wait_for(r"LED图形切换: 正常", 8)

        print("PASS test_sim_discovery: full terminal <-> platform scenario")
    finally:
        results = ROOT / "results"
        results.mkdir(exist_ok=True)
        device.save(results / "acceptance_device.log")
        platform.save(results / "acceptance_platform.log")
        platform.stop()
        device.stop()


if __name__ == "__main__":
    main()
