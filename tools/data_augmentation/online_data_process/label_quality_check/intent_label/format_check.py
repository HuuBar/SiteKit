def field_check(task_order, intent_type, sub_tasks, language):
    task_order_field_checker = all(elem not in (None, "") for elem in task_order) and (len(task_order) > 0)
    intent_type_field_checker = all(elem not in (None, "") for elem in intent_type) and (len(intent_type) > 0)
    sub_tasks_field_checker = all(elem not in (None, "") for elem in sub_tasks) and (len(sub_tasks) > 0)
    language_field_checker = (language not in (None, ""))
    return task_order_field_checker and intent_type_field_checker and sub_tasks_field_checker and language_field_checker


def value_check(task_order, intent_type, language):
    task_order_value_checker = all(x == i + 1 for i, x in enumerate(task_order))
    intent_type_value_check = all(x in ["QA", "API", "OTHER"] for x in intent_type)
    language_value_checker = (language in ["en", "ar", "EN", "AR"])
    return task_order_value_checker and intent_type_value_check and language_value_checker


def format_check(task_order, intent_type, sub_tasks, language):
    if not field_check(task_order, intent_type, sub_tasks, language):
        return False, "[ERROR] 字段完整性检查不通过！"
    if not value_check(task_order, intent_type, language):
        return False, "[ERROR] 枚举值校验不通过！"
    return True, ""
