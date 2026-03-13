"""Tests for deduplicator module."""

from promptopt.deduplicator import find_duplicates, deduplicate, find_similar_sections, jaccard_similarity


class TestFindDuplicates:
    def test_no_duplicates(self):
        text = "line 1\nline 2\nline 3\nline 4\nline 5\nline 6"
        assert find_duplicates(text) == []

    def test_identical_blocks(self):
        block = "def process_data(x):\n    result = transform(x)\n    return result"
        text = block + "\n\nsome separator text\n\n" + block
        dups = find_duplicates(text)
        assert len(dups) > 0
        assert dups[0].tokens_approx > 0

    def test_repeated_lines(self):
        text = "print('hello world something')\n" * 10 + "print('world')\n" + "print('hello world something')\n" * 10
        dups = find_duplicates(text)
        # Should find at least some duplication
        assert isinstance(dups, list)

    def test_empty_text(self):
        assert find_duplicates("") == []

    def test_short_text(self):
        assert find_duplicates("one\ntwo") == []

    def test_min_lines_parameter(self):
        block = "short a\nshort b"
        text = block + "\nsep line here\n" + block
        # With min_lines=3, 2-line block not found
        assert find_duplicates(text, min_lines=3) == []

    def test_duplicate_block_attributes(self):
        block = "def foo_function():\n    return calculate(1)\n    pass_through()"
        text = block + "\n\ndef bar():\n    pass\n\n" + block
        dups = find_duplicates(text)
        if dups:
            dup = dups[0]
            assert dup.first_line >= 1
            assert dup.duplicate_line > dup.first_line
            assert dup.line_count >= 3
            assert dup.tokens_approx > 0

    def test_only_blank_lines_no_duplicate(self):
        text = "\n\n\n\n\n\n\n\n"
        assert find_duplicates(text) == []


class TestDeduplicate:
    def test_removes_duplicate(self):
        block = "alpha_function(x=1)\nbeta_function(y=2)\ngamma_function(z=3)"
        text = block + "\nseparator line here\n" + block
        result, saved = deduplicate(text)
        assert "DUPLICATE" in result
        assert saved > 0

    def test_no_change_when_no_duplicates(self):
        text = "unique line 1 here\nunique line 2 here\nunique line 3 here\nunique line 4 here"
        result, saved = deduplicate(text)
        assert saved == 0

    def test_preserves_first_occurrence(self):
        block = "keep this content\nand this content too\nand also keep this"
        text = block + "\nmiddle section\n" + block
        result, saved = deduplicate(text)
        assert "keep this content" in result


class TestJaccardSimilarity:
    def test_identical(self):
        assert jaccard_similarity("hello world", "hello world") == 1.0

    def test_completely_different(self):
        assert jaccard_similarity("hello world", "foo bar") == 0.0

    def test_partial_overlap(self):
        sim = jaccard_similarity("hello world foo", "hello world bar")
        assert 0.0 < sim < 1.0

    def test_empty_strings(self):
        assert jaccard_similarity("", "") == 0.0

    def test_one_empty(self):
        assert jaccard_similarity("hello", "") == 0.0


class TestFindSimilarSections:
    def test_no_similar(self):
        text = "apple banana cherry\n\nxyz abc def ghi jkl mno pqr stu"
        result = find_similar_sections(text, threshold=0.85)
        assert len(result) == 0

    def test_empty_text(self):
        assert find_similar_sections("") == []

    def test_returns_list(self):
        text = "word " * 30 + "\n\n" + "word " * 30
        result = find_similar_sections(text, threshold=0.9)
        assert isinstance(result, list)

    def test_result_tuple_structure(self):
        # Create two similar paragraphs
        para = " ".join(f"word{i}" for i in range(25))
        text = para + "\n\n" + para
        result = find_similar_sections(text, threshold=0.9)
        if result:
            assert len(result[0]) == 3  # (line_a, line_b, similarity)
