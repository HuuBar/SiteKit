
from tools.online_data_process.utils.llm.request_model_api import RequestModelAPI
from tools.online_data_process.utils.translate.prompt.prompt_for_qa_translate import (CN_2_AR_BASE_PROMPT,
INITIAL_MODE, RETRANS_MODE, CN_2_EN_BASE_PROMPT, EN_2_AR_BASE_PROMPT, INITIAL_MODE_FOR_EN)
from tools.online_data_process.utils.translate.prompt.prompt_for_tranlate_quality_check import CHECK_FOR_CN_2_AR, \
    CHECK_EN_2_AR

# 属性
request_model = RequestModelAPI() # 调用模型


def tranlate_cn_2_ar(query, ar_query=""):
    # 包含两个步骤
    # 质检 + 翻译
    # 质检 -> pass -> break
    #     -> no pass -> 翻译
    # 翻译英文
    iteration_times = 10
    count_trans = 0
    check_result = {}
    while count_trans < iteration_times:
        # 翻译
        if not check_result:
            if not ar_query:
                cn_2_ar_prompt = CN_2_AR_BASE_PROMPT + "\n" + INITIAL_MODE.format(query=query)
                # 调用接口翻译
                ar_query = request_model.request(cn_2_ar_prompt)
        else:
            critical_issues_list = check_result.get("critical_issues")
            focus_points_list = check_result.get("retranslation_guide").get("focus_points")
            terminology_corrections = check_result.get("retranslation_guide").get("terminology_fixes")
            context_description = check_result.get("retranslation_guide").get("context_hint")
            style_requirements = check_result.get("retranslation_guide").get("style_requirement")
            cn_2_ar_prompt = CN_2_AR_BASE_PROMPT + "\n" + RETRANS_MODE.format(query=query,
                                                                       current_translation=ar_query,
                                                                       critical_issues_list=critical_issues_list,
                                                                       focus_points_list=focus_points_list,
                                                                       terminology_corrections=terminology_corrections,
                                                                       context_description=context_description,
                                                                       style_requirements=style_requirements)
            # 调用接口翻译
            ar_query = request_model.request(cn_2_ar_prompt)

        # 翻译质检
        check_prompt = CHECK_FOR_CN_2_AR.format(original_chinese_query=query, arabic_query=ar_query)
        check_result = request_model.request_retry(check_prompt)
        score = check_result.get("score", 0)
        count_trans += 1

        if score >= 8.0:
            return ar_query
        else:
            if count_trans == iteration_times:
                return "翻译次数已达上限"
            else:
                continue


def tranlate_cn_2_en(query, en_query=""):
    # 翻译英文
    iteration_times = 10
    count_trans = 0
    check_result = {}
    while count_trans < iteration_times:
        # 翻译
        if not check_result:
            if not en_query:
                cn_2_en_prompt = CN_2_EN_BASE_PROMPT + "\n" + INITIAL_MODE.format(query=query)
                # 调用接口
                en_query = request_model.request(cn_2_en_prompt)
        else:
            critical_issues_list = check_result.get("critical_issues")
            focus_points_list = check_result.get("retranslation_guide").get("focus_points")
            terminology_corrections = check_result.get("retranslation_guide").get("terminology_fixes")
            context_description = check_result.get("retranslation_guide").get("context_hint")
            style_requirements = check_result.get("retranslation_guide").get("style_requirement")
            cn_2_en_prompt = CN_2_EN_BASE_PROMPT + "\n" + RETRANS_MODE.format(query=query,
                                                                       current_translation=en_query,
                                                                       critical_issues_list=critical_issues_list,
                                                                       focus_points_list=focus_points_list,
                                                                       terminology_corrections=terminology_corrections,
                                                                       context_description=context_description,
                                                                       style_requirements=style_requirements)
            # 调用接口
            en_query = request_model.request(cn_2_en_prompt)

        # 翻译质检
        check_prompt = CHECK_FOR_CN_2_EN.format(original_chinese_query=query, english_query=en_query)
        check_result = request_model.request_retry(check_prompt)
        score = check_result.get("score", 0)
        count_trans += 1
        if score >= 8.0:
            return en_query
        else:
            if count_trans == iteration_times:
                return "翻译次数已达上限"
            else:
                continue


def trans_query_on_and_off(query_en):
    if query_en.lower() == "on":
        return "فتح"  # turn on

    if query_en.lower() == "off":
        return "إيقاف التشغيل"  # turn off

    return ""


def tranlate_en_2_ar(query, ar_query=""):
    # on/off 直接翻译为指定值
    if query.lower() == "on" or query.lower() == "off":
        return trans_query_on_and_off(query)

    # 包含两个步骤
    # 翻译英文
    iteration_times = 10
    count_trans = 0
    check_result = {}
    while count_trans < iteration_times:
        # 翻译
        if not check_result:
            if not ar_query:
                en_2_ar_prompt = EN_2_AR_BASE_PROMPT + "\n" + INITIAL_MODE_FOR_EN.format(query=query)
                # 调用接口翻译
                ar_query = request_model.request(en_2_ar_prompt)
        else:
            critical_issues_list = check_result.get("critical_issues")
            focus_points_list = check_result.get("retranslation_guide").get("focus_points")
            terminology_corrections = check_result.get("retranslation_guide").get("terminology_fixes")
            context_description = check_result.get("retranslation_guide").get("context_hint")
            style_requirements = check_result.get("retranslation_guide").get("style_requirement")
            en_2_ar_prompt = EN_2_AR_BASE_PROMPT + "\n" + RETRANS_MODE.format(query=query,
                                                                       current_translation=ar_query,
                                                                       critical_issues_list=critical_issues_list,
                                                                       focus_points_list=focus_points_list,
                                                                       terminology_corrections=terminology_corrections,
                                                                       context_description=context_description,
                                                                       style_requirements=style_requirements)
            # 调用接口翻译
            ar_query = request_model.request(en_2_ar_prompt)

        # 翻译质检
        check_prompt = CHECK_EN_2_AR.format(original_english_query=query, arabic_query=ar_query)
        check_result = request_model.request_retry(check_prompt)
        score = check_result.get("score", 0)
        count_trans += 1

        if score >= 8.0:
            return ar_query
        else:
            if count_trans == iteration_times:
                return "翻译次数已达上限"
            else:
                continue
