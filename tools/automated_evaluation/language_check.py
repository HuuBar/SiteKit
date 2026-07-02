from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, List, Optional, Protocol, Sequence, Set, Tuple
import string


# =========================
# Domain model
# =========================
@dataclass(frozen=True)
class LanguageCheckInput:
    language: Optional[str]
    sub_tasks: Sequence[str]


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    message: str = ""


# =========================
# Infrastructure: language normalization
# =========================
class LanguageNormalizer(Protocol):
    def normalize(self, language: Optional[str]) -> Optional[str]:
        ...


class DefaultLanguageNormalizer:
    """Normalize language tags to lowercase; keep None as None."""
    @staticmethod
    def normalize(language: Optional[str]) -> Optional[str]:
        return language.lower() if isinstance(language, str) else None


# =========================
# Rule system (OOP + extensible)
# =========================
class Rule(Protocol):
    """
    A rule may decide whether it applies to the given input,
    and if it applies, it can validate and return an error message or None.
    """
    def applies_to(self, data: LanguageCheckInput) -> bool:
        ...

    def validate(self, data: LanguageCheckInput) -> Optional[str]:
        ...


class BaseRule:
    """Convenience base class."""
    @staticmethod
    def applies_to(self, data: LanguageCheckInput) -> bool:
        return True

    def validate(self, data: LanguageCheckInput) -> Optional[str]:
        raise NotImplementedError


class EnglishCharRule(BaseRule):
    def __init__(self, allowed_chars: Optional[Set[str]] = None):
        self.allowed_chars = allowed_chars or set(
            string.ascii_letters
            + string.digits
            + string.punctuation
            + " "
            + "\n\t"
            + "，。！？；：（）【】《》〈〉「」『』""''、—–…·≤±"
        )

    def applies_to(self, data: LanguageCheckInput) -> bool:
        return data.language in ("en", "EN", "en".lower(), "EN".lower())  # tolerant

    def validate(self, data: LanguageCheckInput) -> Optional[str]:
        # 保持原逻辑：若非英文直接跳过（由 applies_to 控制）
        for sub_task in data.sub_tasks:
            if not all(ch in self.allowed_chars for ch in sub_task):
                return "[ERROR] 当前Intent Label存在非英文字符！"
        return None


class ArabicRatioRule(BaseRule):
    ARABIC_RANGES = (
        (0x0600, 0x06FF),
        (0x0750, 0x077F),
        (0x08A0, 0x08FF),
        (0xFB50, 0xFDFF),
        (0xFE70, 0xFEFF),
        (0x1EE00, 0x1EEFF),
    )

    def __init__(self, ar_threshold: float = 0.5):
        self.ar_threshold = ar_threshold

    @classmethod
    def _is_arabic(cls, ch: str) -> bool:
        cp = ord(ch)
        return any(start <= cp <= end for start, end in cls.ARABIC_RANGES)

    def applies_to(self, data: LanguageCheckInput) -> bool:
        return data.language in ("ar", "AR", "ar".lower(), "AR".lower())  # tolerant

    def validate(self, data: LanguageCheckInput) -> Optional[str]:
        for sub_task in data.sub_tasks:
            total_chars = 0
            arabic_chars = 0

            for ch in sub_task:
                if ch.isspace():
                    continue
                total_chars += 1
                if self._is_arabic(ch):
                    arabic_chars += 1

            if total_chars == 0:
                return "[ERROR] 当前Intent Label为空！"

            if (arabic_chars / total_chars) < self.ar_threshold:
                return "[ERROR] 当前Intent Label中阿拉伯语比例低于阈值！"

        return None


# =========================
# Rule pipeline (extensible)
# =========================
class RulePipeline:
    """Applies rules in order, returns first error."""
    def __init__(self, rules: Iterable[Rule]):
        self._rules: List[Rule] = list(rules)

    @property
    def rules(self) -> Tuple[Rule, ...]:
        return tuple(self._rules)

    def add_rule(self, rule: Rule) -> None:
        self._rules.append(rule)

    def validate(self, data: LanguageCheckInput) -> CheckResult:
        for rule in self._rules:
            if not rule.applies_to(data):
                continue
            msg = rule.validate(data)
            if msg:
                return CheckResult(ok=False, message=msg)
        return CheckResult(ok=True, message="")


# =========================
# Factory/config for extensibility
# =========================
@dataclass(frozen=True)
class LanguageCheckerConfig:
    default_ar_threshold: float = 0.5


class LanguageRuleFactory:
    """
    Builds rule sets. You can extend by registering new language-specific rules
    or injecting completely custom pipelines.
    """
    def __init__(self, config: LanguageCheckerConfig):
        self.config = config

    def build_default_pipeline(self) -> RulePipeline:
        return RulePipeline(
            rules=[
                EnglishCharRule(),
                ArabicRatioRule(ar_threshold=self.config.default_ar_threshold),
            ]
        )

    def build_pipeline(self, *, ar_threshold: Optional[float] = None) -> RulePipeline:
        # 保持原逻辑：仅当阈值被覆盖时，替换 ArabicRatioRule 的阈值
        threshold = self.config.default_ar_threshold if ar_threshold is None else ar_threshold
        return RulePipeline(
            rules=[
                EnglishCharRule(),
                ArabicRatioRule(ar_threshold=threshold),
            ]
        )


# =========================
# Main service (OOP)
# =========================
class LanguageCheckerService:
    def __init__(
        self,
        *,
        pipeline: RulePipeline,
        normalizer: Optional[LanguageNormalizer] = None,
    ):
        self.pipeline = pipeline
        self.normalizer = normalizer or DefaultLanguageNormalizer()

    def check(self, language: Optional[str], sub_tasks: Sequence[str]) -> Tuple[bool, str]:
        normalized = self.normalizer.normalize(language)
        # 保持行为一致：原逻辑同时接受 "en"/"EN"、"ar"/"AR"
        # 这里 normalization 变成小写，但 rules 的 applies_to 也做了兼容；同时我们把 data.language 设为 normalized
        data = LanguageCheckInput(language=normalized, sub_tasks=sub_tasks)
        result = self.pipeline.validate(data)
        return result.ok, result.message


# =========================
# Backward-compatible function API
# =========================
_default_config = LanguageCheckerConfig(default_ar_threshold=0.5)
_factory = LanguageRuleFactory(_default_config)
_default_service = LanguageCheckerService(pipeline=_factory.build_default_pipeline())


def language_check(language, sub_tasks, ar_threshold: float = 0.5):
    """
    - 当 ar_threshold==0.5 时，使用默认全局实例
    - 否则创建临时 service（避免污染默认配置）
    """
    if math.isclose(ar_threshold, 0.5, rel_tol=1e-5):
        return _default_service.check(language, sub_tasks)

    service = LanguageCheckerService(
        pipeline=_factory.build_pipeline(ar_threshold=ar_threshold)
    )
    return service.check(language, sub_tasks)
