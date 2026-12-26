from guide.agent import no_more_questions


def test_no_more_questions_in_every_language():
    for t in ["No more questions, thank you so much, Hương!", "Dạ, em không còn câu hỏi nào nữa ạ.",
              "Non, nous n'avons plus de questions. Merci !", "没有其他问题了，谢谢您！", "Không ạ, cảm ơn chị."]:
        assert no_more_questions(t), t


def test_a_new_question_is_not_the_end():
    for t in ["No more questions about this, but where is the toilet?", "Chị ơi, lăng Gia Long có xa không ạ?",
              "Why did the workers revolt?", "Yes, how long did it take to build?"]:
        assert not no_more_questions(t), t


def test_cues_in_any_language_are_stripped():
    from guide.agent import strip_tags
    assert strip_tags("[agréablement] L'empereur est monté") == "L'empereur est monté"
    assert strip_tags("[dịu dàng] Dạ, đúng là nghe rất buồn.") == "Dạ, đúng là nghe rất buồn."
    assert strip_tags("[laughs softly] Yes!") == "Yes!"
