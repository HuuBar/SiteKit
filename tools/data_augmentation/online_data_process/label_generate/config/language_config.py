class LanguageConfig:
    """语言生成配置类"""
    BOTH = "both"  # 生成英语和阿拉伯语
    EN_ONLY = "en"  # 只生成英语
    AR_ONLY = "ar"  # 只生成阿拉伯语

    @staticmethod
    def get_languages(config):
        """根据配置返回要生成的语言列表"""
        if config == LanguageConfig.BOTH:
            return ["en", "ar"]
        elif config == LanguageConfig.EN_ONLY:
            return ["en"]
        elif config == LanguageConfig.AR_ONLY:
            return ["ar"]
        else:
            raise ValueError(f"无效的语言配置: {config}")
