from ttsvp.text import prepare_text, split_for_limit


def test_prepare_strips_markdown_and_comments():
    raw = (
        "# Heading\n"
        "// a comment\n"
        "This is **bold** and *italic* and `code`.\n"
        "```\nprint('skip me')\n```\n"
        "Last line.\n"
    )
    out = prepare_text(raw)
    assert "Heading" in out
    assert "comment" not in out
    assert "bold" in out and "**" not in out
    assert "skip me" not in out
    assert "code" in out and "`" not in out
    assert "Last line." in out


def test_prepare_drops_footnotes_after_rule():
    raw = "Main body text.\n\n---\nFootnote that should be dropped.\n"
    out = prepare_text(raw)
    assert "Main body text." in out
    assert "Footnote" not in out


def test_split_returns_single_when_under_limit():
    assert split_for_limit("short", 100) == ["short"]


def test_split_zero_limit_is_unlimited():
    text = "a" * 1000
    assert split_for_limit(text, 0) == [text]


def test_split_respects_limit():
    text = "\n\n".join(f"Paragraph number {i} with some words." for i in range(20))
    chunks = split_for_limit(text, 80)
    assert len(chunks) > 1
    assert all(len(c) <= 80 for c in chunks)


def test_split_breaks_long_paragraph_by_sentence():
    text = "First sentence here. " * 10
    chunks = split_for_limit(text.strip(), 60)
    assert all(len(c) <= 60 for c in chunks)
    # Reassembled content preserves the words.
    assert "First" in " ".join(chunks)
