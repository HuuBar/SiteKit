import string


def _is_arabic_char(char: str) -> bool:
    """判断单个字符是否属于阿拉伯语 Unicode 范围"""
    code = ord(char)
    return (
            (0x0600 <= code <= 0x06FF) or
            (0x0750 <= code <= 0x077F) or
            (0x08A0 <= code <= 0x08FF) or
            (0xFB50 <= code <= 0xFDFF) or
            (0xFE70 <= code <= 0xFEFF) or
            (0x1EE00 <= code <= 0x1EEFF)
    )


def _check_arabic_ratio(sub_tasks, ar_threshold=0.5):
    """检查所有 sub_task 中阿拉伯语字符比例是否达标"""
    for sub_task in sub_tasks:
        non_space_chars = [c for c in sub_task if not c.isspace()]
        if not non_space_chars:
            return False, "[ERROR] 当前Intent Label为空！"

        arabic_count = sum(1 for c in non_space_chars if _is_arabic_char(c))
        ratio = arabic_count / len(non_space_chars)

        if ratio < ar_threshold:
            return False, "[ERROR] 当前Intent Label中阿拉伯语比例低于阈值！"

    return True, ""


def language_check(language, sub_tasks, ar_threshold=0.5):
    if language in ("en", "EN"):
        allowed = set(string.ascii_letters + string.digits + string.punctuation + " " + "'")
        for sub_task in sub_tasks:
            if not all(char in allowed for char in sub_task):
                return False, "[ERROR] 当前Intent Label存在非英文字符！"
        return True, ""

    elif language in ("ar", "AR"):
        return _check_arabic_ratio(sub_tasks, ar_threshold)

    else:
        # 可选：支持其他语言或默认通过
        return True, ""
