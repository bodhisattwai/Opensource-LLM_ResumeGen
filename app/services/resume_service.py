import re
from functools import lru_cache

from app.services.llm_service import call_llm
from app.utils.prompt_loader import load_prompt


@lru_cache(maxsize=1)
def _get_prompt_template() -> str:
    return load_prompt("resume_optimization_prompt")


def _tokens(text: str) -> set[str]:
    """Lowercase word tokens from a block of text."""
    return set(re.findall(r"[a-z][a-z0-9#+.\-]*", text.lower()))


def _extract_original_skills(original: str) -> list[str]:
    """Pull the comma/newline-separated skills from the original resume's Skills section."""
    match = re.search(
        r"Skills\s*\n[-=]*\s*\n?(.*?)(\n(?=[A-Z][a-z])|\Z)",
        original,
        re.IGNORECASE | re.DOTALL,
    )
    if not match:
        return []
    return [s.strip() for s in re.split(r",|\n", match.group(1)) if s.strip()]


def _scrub_hallucinations(optimized: str, original: str) -> str:
    """
    Find the Skills section in `optimized`:
      - Remove skills not present in the original resume → flag as [MISSING:]
      - Restore any original skills the LLM silently dropped
    """
    original_tokens = _tokens(original)
    original_skills = _extract_original_skills(original)

    skills_pattern = re.compile(
        r"(Skills\s*\n[-=]*\s*\n?)(.*?)(\n(?=[A-Z][a-z])|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    match = skills_pattern.search(optimized)
    if not match:
        return optimized

    skills_block = match.group(2)
    raw_skills = [s.strip() for s in re.split(r",|\n", skills_block) if s.strip()]

    kept, removed = [], []
    for skill in raw_skills:
        skill_tokens = _tokens(skill)
        if skill_tokens & original_tokens:
            kept.append(skill)
        else:
            removed.append(skill)

    # Restore original skills the LLM silently dropped
    kept_lower = {s.lower() for s in kept}
    for orig_skill in original_skills:
        if orig_skill.lower() not in kept_lower:
            kept.append(orig_skill)

    new_skills_block = ", ".join(kept)
    optimized = (
        optimized[: match.start(2)]
        + new_skills_block
        + optimized[match.end(2):]
    )

    # Append [MISSING:] markers, deduplicating against any already present
    if removed:
        missing_lines = "\n".join(
            f"[MISSING: {skill}]"
            for skill in removed
            if f"[MISSING: {skill}]" not in optimized
        )
        if missing_lines:
            if "Gaps" not in optimized:
                optimized = optimized.rstrip() + "\n\nGaps\n----\n" + missing_lines
            else:
                optimized = optimized.rstrip() + "\n" + missing_lines

    return optimized


def _strip_preamble(text: str) -> str:
    skip_prefixes = (
        "here", "below", "optimized", "sure", "certainly",
        "of course", "as requested", "the following",
    )
    lines = text.strip().splitlines()
    while lines:
        words = lines[0].lower().strip().rstrip(":").split()
        if not words or words[0] not in skip_prefixes:
            break
        lines.pop(0)
    return "\n".join(lines).strip()


def _validate(original: str, optimized: str) -> str:
    if not optimized.strip():
        raise ValueError("LLM returned an empty resume.")
    if len(optimized.strip()) < len(original.strip()) * 0.4:
        raise ValueError(
            f"Optimized resume is suspiciously short "
            f"({len(optimized)} chars vs {len(original)} original). Possible truncation."
        )
    return optimized.strip()


def optimize_resume(resume: str, jd: str, timeout: int = 180) -> str:
    prompt = _get_prompt_template().format(job_description=jd, resume=resume)
    raw = call_llm(prompt, timeout=timeout)

    result = _strip_preamble(raw)
    result = _scrub_hallucinations(result, resume)
    return _validate(resume, result)
