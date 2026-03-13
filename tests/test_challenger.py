"""Tests for challenger module."""

from promptopt.challenger import challenge, Challenge, ChallengeIssue


class TestChallenge:
    def test_empty_prompt(self):
        result = challenge("")
        assert result.score >= 90
        assert result.grade == "A"

    def test_lean_prompt_high_score(self):
        lean = "Fix this bug: IndexError on line 5 of app.py"
        result = challenge(lean)
        assert result.score >= 75
        assert result.grade in ("A", "B")

    def test_bloated_prompt_low_score(self):
        bloated = "Please note that as an AI language model, " * 20 + "fix my code"
        result = challenge(bloated)
        # Boilerplate detected, score should be penalized
        assert result.score <= 90
        assert any(i.category == "boilerplate" for i in result.issues)

    def test_grade_a_for_simple(self):
        result = challenge("Fix bug on line 5")
        assert result.grade == "A"

    def test_challenge_result_structure(self):
        result = challenge("Test prompt for structure validation")
        assert isinstance(result, Challenge)
        assert isinstance(result.score, int)
        assert isinstance(result.grade, str)
        assert isinstance(result.verdict, str)
        assert isinstance(result.issues, list)
        assert isinstance(result.quick_wins, list)
        assert 0 <= result.score <= 100
        assert result.grade in ("A", "B", "C", "D", "F")

    def test_issue_structure(self):
        bloated = "As an AI language model, " * 10 + "help me please note that it is important"
        result = challenge(bloated)
        if result.issues:
            issue = result.issues[0]
            assert isinstance(issue, ChallengeIssue)
            assert issue.severity in ("high", "medium", "low")
            assert isinstance(issue.category, str)
            assert isinstance(issue.description, str)
            assert isinstance(issue.tokens_wasted, int)
            assert isinstance(issue.fix, str)

    def test_quick_wins_max_three(self):
        text = "Please note that " * 5 + "As an AI, " * 5
        text += "\n```python\n# comment\n# comment\ncode()\n```"
        text += "\n\n\n\n\n"
        result = challenge(text)
        assert len(result.quick_wins) <= 3

    def test_score_decreases_with_issues(self):
        clean = "Fix the bug in app.py line 10"
        messy = (
            "As an AI language model, please note that "
            + "it is important to note that " * 5
            + "\n\n\n\n"
        )
        clean_result = challenge(clean)
        messy_result = challenge(messy)
        assert clean_result.score >= messy_result.score

    def test_total_tokens_populated(self):
        result = challenge("Hello world test prompt here")
        assert result.total_tokens > 0

    def test_cost_fields(self):
        result = challenge("Hello world test prompt")
        assert result.cost_now >= 0
        assert result.cost_optimized >= 0

    def test_boilerplate_detected(self):
        text = "Please note that as an AI, it is important to note that this matters."
        result = challenge(text)
        has_bp = any(i.category == "boilerplate" for i in result.issues)
        assert has_bp
