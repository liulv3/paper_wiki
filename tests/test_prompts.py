from src.prompts import SUMMARY_SECTIONS, build_summary_prompt


def test_summary_prompt_contains_fixed_chinese_sections_and_paper_text():
    prompt = build_summary_prompt("Paper text about a method.")

    for section in SUMMARY_SECTIONS:
        assert section in prompt
    assert "Paper text about a method." in prompt
    assert "中文" in prompt
