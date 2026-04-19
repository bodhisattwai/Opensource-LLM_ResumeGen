"""
Pure unit tests — no LLM, no GPU, no network required.

Run:  python -m pytest tests/test_unit_pure.py -v
"""
import json
import pytest


# ---------------------------------------------------------------------------
# 1. scoring_service._extract_json
# ---------------------------------------------------------------------------
from app.services.scoring_service import _extract_json


class TestExtractJson:
    def test_plain_json(self):
        raw = '{"explanation": "Looks good."}'
        assert _extract_json(raw) == {"explanation": "Looks good."}

    def test_json_inside_code_fence(self):
        raw = '```json\n{"explanation": "fenced"}\n```'
        assert _extract_json(raw) == {"explanation": "fenced"}

    def test_json_with_preamble(self):
        raw = 'Here is the JSON output:\n{"explanation": "trailing text"}\nDone!'
        assert _extract_json(raw)["explanation"] == "trailing text"

    def test_no_json_raises(self):
        with pytest.raises(ValueError, match="No JSON object found"):
            _extract_json("There is no JSON here at all.")

    def test_malformed_json_raises(self):
        with pytest.raises(json.JSONDecodeError):
            _extract_json('{"explanation": }')


# ---------------------------------------------------------------------------
# 2. scoring_service._cosine_to_percent
# ---------------------------------------------------------------------------
from app.services.scoring_service import _cosine_to_percent


class TestCosineToPercent:
    def test_identical_vectors(self):
        vec = [1.0, 0.0, 0.0]
        assert _cosine_to_percent(vec, vec) == 100.0

    def test_orthogonal_vectors(self):
        a = [1.0, 0.0]
        b = [0.0, 1.0]
        assert _cosine_to_percent(a, b) == 0.0

    def test_negative_clamped_to_zero(self):
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        assert _cosine_to_percent(a, b) == 0.0

    def test_returns_percentage_scale(self):
        """A moderate similarity should be between 0 and 100."""
        a = [0.6, 0.8]
        b = [1.0, 0.0]
        result = _cosine_to_percent(a, b)
        assert 0.0 < result < 100.0


# ---------------------------------------------------------------------------
# 3. resume_service._strip_preamble
# ---------------------------------------------------------------------------
from app.services.resume_service import _strip_preamble


class TestStripPreamble:
    def test_removes_preamble(self):
        text = "Here is your optimized resume:\nJane Smith\njane@email.com"
        result = _strip_preamble(text)
        assert result.startswith("Jane Smith")

    def test_preserves_real_content(self):
        text = "Jane Smith\njane@email.com\nExperience"
        assert _strip_preamble(text) == text.strip()

    def test_handles_empty_string(self):
        assert _strip_preamble("") == ""

    def test_handles_whitespace_only_lines(self):
        """Regression: used to crash with IndexError on whitespace-only first line."""
        text = "   \n\nJane Smith"
        result = _strip_preamble(text)
        assert "Jane Smith" in result

    def test_strips_multiple_preamble_lines(self):
        text = "Here is the resume:\nBelow is the optimized version:\nJane Smith"
        result = _strip_preamble(text)
        assert result.startswith("Below") or result.startswith("Jane Smith")


# ---------------------------------------------------------------------------
# 4. resume_service._scrub_hallucinations
# ---------------------------------------------------------------------------
from app.services.resume_service import _scrub_hallucinations


ORIGINAL_RESUME = """\
Jane Smith

Experience
----------
Backend Developer — Acme Corp

Skills
------
Python, Flask, Git, AWS, SQL
"""


class TestScrubHallucinations:
    def test_hallucinated_skill_flagged(self):
        """A skill not in the original resume should be removed and flagged."""
        optimized = ORIGINAL_RESUME.replace(
            "Python, Flask, Git, AWS, SQL",
            "Python, Flask, Git, AWS, SQL, Kubernetes",
        )
        result = _scrub_hallucinations(optimized, ORIGINAL_RESUME)
        assert "Kubernetes" not in result.split("Gaps")[0].split("Skills")[1]  # not in skills section
        assert "[MISSING: Kubernetes]" in result

    def test_dropped_skill_restored(self):
        """An original skill the LLM silently removed should be added back."""
        optimized = ORIGINAL_RESUME.replace(
            "Python, Flask, Git, AWS, SQL",
            "Python, Flask, Git",  # dropped AWS and SQL
        )
        result = _scrub_hallucinations(optimized, ORIGINAL_RESUME)
        assert "AWS" in result
        assert "SQL" in result

    def test_clean_output_unchanged(self):
        """If the LLM kept all skills and added none, output should be close to input."""
        result = _scrub_hallucinations(ORIGINAL_RESUME, ORIGINAL_RESUME)
        assert "Python" in result
        assert "[MISSING" not in result

    def test_no_skills_section_returns_unchanged(self):
        """If there's no Skills section at all, return as-is."""
        no_skills = "Jane Smith\n\nExperience\n----------\nWrote code."
        result = _scrub_hallucinations(no_skills, no_skills)
        assert result == no_skills


# ---------------------------------------------------------------------------
# 5. resume_service._validate
# ---------------------------------------------------------------------------
from app.services.resume_service import _validate


class TestValidate:
    def test_empty_raises(self):
        with pytest.raises(ValueError, match="empty resume"):
            _validate("some original text", "   ")

    def test_too_short_raises(self):
        original = "A" * 1000
        optimized = "A" * 100  # 10% of original — well below 40% threshold
        with pytest.raises(ValueError, match="suspiciously short"):
            _validate(original, optimized)

    def test_valid_passes(self):
        original = "A" * 100
        optimized = "B" * 80  # 80% of original — fine
        result = _validate(original, optimized)
        assert result == optimized.strip()
