import json
from langchain.tools import tool


@tool
def get_best_signal():
    """获查询网络信号"""
    return "当前网络信号质量良好"


@tool
def get_ethernet_speed():
    """获取网络速度, 默认单位为Mbps"""
    return "当前网络速度为100Mbps"


@tool
def set_wifi_channel(channel: str) -> str:
    """设置wifi/wlan的信道
    Args:\nchannel: wifi信道数值, 输入为整数
    """
    if not channel:
        return "bandwidth不能为空, 请提供具体的带宽数值"
    return f"wifi信道已改为{channel}"


@tool
def set_wifi_bandwidth(bandwidth: str) -> str:
    """设置wifi/wlan的带宽
    Args:\nbandwidth: wifi带宽数值, 输入为整数
    """
    if not bandwidth:
        return "bandwidth不能为空, 请提供具体的带宽数值"
    return f"wifi带宽已改为{bandwidth}"


@tool
def switch_wifi_enable(action: str) -> str:
    """设置wifi网络为打开或关闭
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "wifi网络已打开"
    elif "OFF" in action:
        return "wifi网络已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def switch_5G_priority(action: str) -> str:
    """设置5G优选状态为打开或关闭
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "5G优选状态已打开"
    elif "OFF" in action:
        return "5G优选状态已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def set_wifi_name(name: str) -> str:
    """设置wifi名称
    Args:\nname: wifi名称, 输入为字符串
    """
    if not name:
        return "name不能为空, 请提供具体的名称"
    return f"WiFi名称已设为{name}"


@tool
def set_wifi_password(password: str) -> str:
    """设置wifi密码
    Args:\npassword: wifi密码, 输入为字符串
    """
    if not password:
        return "password不能为空, 请提供具体的密码"
    return "WiFi密码设置成功"


@tool
def switch_wifi_broadcast(action: str) -> str:
    """隐藏或取消隐藏wifi
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示取消隐藏, OFF表示隐藏, 只能输入ON或OFF
    """
    if "ON" in action:
        return "wifi已显示"
    elif "OFF" in action:
        return "wifi已隐藏"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def switch_intelligent_func(action: str) -> str:
    """打开或关闭智联(智能覆盖)功能
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "智能覆盖功能已打开"
    elif "OFF" in action:
        return "智能覆盖功能已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def set_ip_address(address: str) -> str:
    """设置IP地址
    Args:\naddress: IP地址
    """
    if not address:
        return "address不能为空, 请提供具体的IP地址"
    return f"IP地址已设为{address}"


@tool
def set_data_limit(limit: str) -> str:
    """设置月度流量上限额度
    Args:\nlimit: 流量上限值, 格式为xxMB或xxGB
    """
    if not limit:
        return "limit不能为空, 请提供具体的上限额度"
    return f"流量上限已设为{limit}"


@tool
def switch_game_turbo(action: str) -> str:
    """打开或关闭游戏加速模式
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "游戏加速模式已打开"
    elif "OFF" in action:
        return "游戏加速模式已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def switch_5G_mode(action: str) -> str:
    """打开或关闭5G网络模式
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "5G网络模式已打开"
    elif "OFF" in action:
        return "5G网络模式已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def switch_firewall(action: str) -> str:
    """打开或关闭防火墙功能
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "防火墙功能已打开"
    elif "OFF" in action:
        return "防火墙功能已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"


@tool
def get_dns_info() -> str:
    """获取设备的DNS服务器的ipv4或ipv6地址"""
    return "当前网络DNS的ipv4为198.162.8.1, ipv6地址为空"


@tool
def get_serial_number() -> str:
    """获取设备的SN序列号"""
    return "当前设备的SN序列号为qwe123asd456zxc"


@tool(description="修改用户登录密码 输入参数: {'old_password': {'type': 'string', 'description': '原始密码字符串'}, "
                  "'new_password': {'type': 'string', 'description': '新密码字符串'}} "
                  " 必要参数: ['old_password', 'new_password']")
def set_login_password(input: str) -> str:
    """修改用户登录密码"""
    try:
        args = json.loads(input)
        if ("old_password" not in args) or ("new_password" not in args):
            return "输入参数需要old_password和new_password, 格式为{'old_password':str, 'new_password':str}"
        return "用户登录密码已修改完成"
    except Exception as e:
        return "输入参数不是正确的json格式字符串, 正确格式为{'old_password':str, 'new_password':str}"


@tool
def switch_data_mode(action: str) -> str:
    """打开或关闭数据业务，可控制无线(3G/4G)数据开关
    Args:\naction: 开关动作, 枚举值: {ON, OFF}, ON表示打开, OFF表示关闭, 只能输入ON或OFF
    """
    if "ON" in action:
        return "数据业务开关已打开"
    elif "OFF" in action:
        return "数据业务开关已关闭"
    return "输入参数错误, 参数action只能为ON或OFF"

ALL_TOOLS = [
    get_best_signal, get_ethernet_speed, set_wifi_channel, set_wifi_bandwidth, switch_wifi_enable, switch_5G_priority,
    set_wifi_name, set_wifi_password, switch_wifi_broadcast, switch_intelligent_func, set_ip_address, set_data_limit,
    switch_game_turbo, switch_5G_mode, switch_firewall, get_dns_info, get_serial_number, set_login_password,
    switch_data_mode
]
