"""Customer hangs up after answering: the summary must keep what they said."""
from types import SimpleNamespace

from app.voicebot.processors.sip_call_watch import _hangup_summary


def _userdata(turns, turns_from=0):
    return {"_conv_service": SimpleNamespace(turns=turns), "customer_call": {"turns_from": turns_from, "mode": "agent"}}


def test_agent_call_keeps_customer_answer_when_customer_hangs_up():
    turns = [
        {"speaker": "driver", "text": "Gọi cho khách báo anh đang đứng ở cửa chính."},
        {"speaker": "ai", "text": "Dạ em chào anh chị..."},
        {"speaker": "customer", "text": "Có, tôi nghe rõ."},
        {"speaker": "customer", "text": "Tôi ra liền"},
        {"speaker": "ai", "text": "Bạn có câu hỏi gì cho tài xế không ạ?"},
    ]
    summary = _hangup_summary(_userdata(turns, turns_from=1), "vn", "agent", answered=True)
    assert "Tôi ra liền." in summary and "Có, tôi nghe rõ." in summary
    assert "Gọi cho khách" not in summary  # driver line before the call is not quoted
    assert "cúp máy" in summary


def test_falls_back_to_generic_text_when_customer_said_nothing():
    turns = [{"speaker": "ai", "text": "Dạ em chào anh chị..."}]
    assert _hangup_summary(_userdata(turns), "vn", "agent", answered=True) == (
        "Khách đã cúp máy trước khi cuộc trò chuyện kết thúc."
    )


def test_unanswered_call_never_quotes_anything():
    turns = [{"speaker": "customer", "text": "alo"}]
    summary = _hangup_summary(_userdata(turns), "vn", "agent", answered=False)
    assert "alo" not in summary and "chưa bắt máy" in summary


def test_background_mode_is_unchanged():
    turns = [{"speaker": "customer", "text": "Tôi ra liền"}]
    assert _hangup_summary(_userdata(turns), "vn", "background", answered=True) == "Khách cúp máy trong cuộc gọi nền."


def test_english_quote():
    turns = [{"speaker": "customer", "text": "Coming now"}]
    assert _hangup_summary(_userdata(turns), "en", "bridge", answered=True) == (
        'The customer answered and said: "Coming now." Then they hung up.'
    )
