from org_charts.prompts import SYSTEM_PROMPT, build_prompts, build_user_prompt

REQUIRED_KEYS = [
    "roots",
    "legend_detected",
    "legend_raw_text",
    "name",
    "title",
    "is_gartner_client",
    "raw_color",
    "children",
]


def test_system_prompt_non_empty():
    assert SYSTEM_PROMPT.strip()
    assert "JSON" in SYSTEM_PROMPT


def test_user_prompt_non_empty():
    assert build_user_prompt().strip()


def test_user_prompt_contains_every_schema_key():
    prompt = build_user_prompt()
    for key in REQUIRED_KEYS:
        assert f'"{key}"' in prompt, f"prompt is missing required schema key: {key}"


def test_build_prompts_returns_both():
    system_prompt, user_prompt = build_prompts()
    assert system_prompt == SYSTEM_PROMPT
    assert user_prompt == build_user_prompt()
