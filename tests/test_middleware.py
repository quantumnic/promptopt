from promptopt.middleware import PromptOptMiddleware


LONG_MSG = "Please note that as an AI I help. " * 30 + "Fix my code."


def test_middleware_init():
    m = PromptOptMiddleware()
    assert m.model == "gpt-4o"


def test_process_openai_format():
    m = PromptOptMiddleware()
    body = {"messages": [{"role": "user", "content": LONG_MSG}]}
    result = m.process_request(body)
    assert "messages" in result
    assert isinstance(result["messages"][0]["content"], str)


def test_process_anthropic_format():
    m = PromptOptMiddleware()
    body = {"prompt": LONG_MSG}
    result = m.process_request(body)
    assert "prompt" in result


def test_stats_updated():
    m = PromptOptMiddleware()
    body = {"messages": [{"role": "user", "content": LONG_MSG}]}
    m.process_request(body)
    stats = m.get_stats()
    assert stats["requests_processed"] == 1


def test_stats_tokens_saved():
    m = PromptOptMiddleware()
    body = {"messages": [{"role": "user", "content": LONG_MSG}]}
    m.process_request(body)
    stats = m.get_stats()
    assert stats["total_tokens_saved"] >= 0


def test_reset_stats():
    m = PromptOptMiddleware()
    body = {"messages": [{"role": "user", "content": LONG_MSG}]}
    m.process_request(body)
    m.reset_stats()
    stats = m.get_stats()
    assert stats["requests_processed"] == 0
    assert stats["total_tokens_saved"] == 0


def test_short_message_not_optimized():
    m = PromptOptMiddleware()
    body = {"messages": [{"role": "user", "content": "hi"}]}
    result = m.process_request(body)
    assert result["messages"][0]["content"] == "hi"


def test_multiple_messages():
    m = PromptOptMiddleware()
    body = {
        "messages": [
            {"role": "system", "content": LONG_MSG},
            {"role": "user", "content": "Fix this."},
        ]
    }
    result = m.process_request(body)
    assert len(result["messages"]) == 2


def test_get_stats_structure():
    m = PromptOptMiddleware()
    stats = m.get_stats()
    assert "requests_processed" in stats
    assert "total_tokens_saved" in stats
    assert "total_cost_saved_usd" in stats
    assert "optimizations_applied" in stats


def test_process_empty_messages():
    m = PromptOptMiddleware()
    body = {"messages": []}
    result = m.process_request(body)
    assert result["messages"] == []
