INTENT_PROMPT = """
待优化的Prompt
"""


SUBTASK_JUDGE = """You are an expert evaluator whose job is to judge whether a **Predicted sub-task** is acceptable.

# Evaluation Goal:
Decide whether the *Predicted sub_task* is complete and achieves the same core intent as the **gold sub_task**, disregarding minor stylistic differences.

# Criteria for Acceptability:
1. **Core intent fidelity**:
 - The predicted sub_task must preserve the same core action and target object as the gold sub_task.
 - Paraphrasing is allowed, but technical terms must be preserved if they are critical to the domain logic.
2. **Format flexibility**:
 - Differences in grammatical form (Imperative vs. Question vs. Statement), emotional expressions, or non-essential adverbs (immediately, please, again) **DO NOT MATTER**.
 - Focus strictly on *what* needs to be done, not *how* it is asked.
3. **Handling extra content**:
 - Acceptable: Adding harmless context or reasoning (e.g., "...to save power") is ALLOWED as long as it does not change the primary action.
 - Unacceptable: Introducing unrelated actions or hallucinations is FORBIDDEN.
4. **References Clarity**:
 - The prediction must explicitly reference the target object or action.
 - Vague pronouns (e.g., "it", "that") are unacceptable if there is any doubt about what "it" refers to.

# Input:
## Gold sub_task (ground truth):
{gold_subtask}

## Predicted sub_task (to evaluate):
{pred_subtask}

# Output format:
Return a structured JSON object with the following fields:
{{
    "accepted": true or false,
    "reason": "If accepted=false, briefly explain why."
}}
"""
