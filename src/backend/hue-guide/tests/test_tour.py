import re

from guide.tour import BRIDGES, TourEngine, list_tours, load_tour, split_sentences


def strip(text):  # narration carries audio cues such as [warmly]
    return re.sub(r"\[[^]]*\]\s*", "", text)


def engine(tour="lang_tu_duc", lang="vi"):
    return TourEngine(load_tour(tour), lang=lang)


def test_both_tours_load_with_matching_languages():
    assert set(list_tours()) >= {"lang_tu_duc", "lang_khai_dinh"}
    for tid in ("lang_tu_duc", "lang_khai_dinh"):
        t = load_tour(tid)
        assert len(t.stops) >= 6
        for st in t.stops:
            for seg in st.segments:
                assert seg["vi"].strip() and seg["en"].strip() and "source" in seg


def test_split_sentences_keeps_short_fragments_attached():
    assert split_sentences("Dạ. Kính chào quý khách đã đến với lăng.") == ["Dạ. Kính chào quý khách đã đến với lăng."]
    assert len(split_sentences("Câu một khá dài đây. Câu hai cũng khá dài.")) == 2


def test_plain_narration_walks_every_sentence_in_order():
    e = engine()
    first = e.next_line()
    assert first[0] == "sentence" and strip(first[1]).startswith("Dạ, kính chào")
    n = 0
    while (line := e.next_line()) is not None:
        e.spoken(line[0])
        n += 1
        assert n < 500
    assert e.finished
    sentences = sum(len(s.sentences("vi")) for s in e.tour.stops)
    assert len(e.history) == sentences
    # between consecutive stops: "any questions?" then the next-stop announcement
    assert n == sentences + 2 * (len(e.tour.stops) - 1)


def test_interrupted_sentence_is_repeated_after_a_bridge():
    e = engine()
    e.spoken("sentence")
    kind, cut = e.next_line()
    e.cut_off(kind)  # the visitor asks a question in the middle of it
    assert e.next_line() == ("bridge", BRIDGES["vi"])
    e.spoken("bridge")
    assert e.next_line() == ("sentence", cut)  # same sentence again, not the next one
    assert cut not in e.history


def test_bridge_cut_off_again_still_resumes_same_sentence():
    e = engine()
    _, cut = e.next_line()
    e.cut_off("sentence")
    e.cut_off("bridge")  # a follow-up question during the bridge
    e.spoken("bridge")
    assert e.next_line() == ("sentence", cut)


def test_skip_and_go_to_announce_the_new_stop():
    e = engine()
    e.skip_stop()
    kind, text = e.next_line()
    assert kind == "stop" and e.tour.stops[1].title["vi"] in text
    e.spoken("stop")
    assert e.next_line()[0] == "sentence"

    idx = e.find_stop("đưa tôi tới Bi đình")
    assert e.tour.stops[idx].id == "bi_dinh"
    e.go_to_stop(idx)
    assert e.state()["stop_id"] == "bi_dinh"


def test_find_stop_without_diacritics_and_in_english():
    e = engine("lang_khai_dinh")
    assert e.tour.stops[e.find_stop("cung thien dinh")].id == "cung_thien_dinh"
    assert e.tour.stops[e.find_stop("the bronze statue")].id == "tuong_dong"
    assert e.find_stop("lăng") is None


def test_switching_language_keeps_position():
    e = engine()
    e.go_to_stop(3)
    e.spoken("stop")
    e.spoken("sentence")
    e.set_lang("en")
    assert e.state()["stop_id"] == e.tour.stops[3].id
    assert e.next_line()[1] in e.tour.stops[3].sentences("en")
    assert not e.set_lang("fr")  # narration is vi/en only; answers can be in any language


def test_state_for_client():
    s = engine().state()
    assert s["tour_id"] == "lang_tu_duc" and s["stop_index"] == 0 and 0 <= s["progress"] < 1
    assert len(s["stops"]) == 8


def test_answer_voice_follows_question_language():
    from guide.agent import detect_lang
    assert detect_lang("Chị ơi, vua Tự Đức có bao nhiêu bà vợ vậy chị?") == "vi"
    assert detect_lang("Sorry to interrupt, why did the workers revolt?") == "en"
    assert detect_lang("Excusez-moi, à quel âge l'empereur est-il monté sur le trône ?") == "fr"
    assert detect_lang("请问，嗣德皇帝真正的墓在哪里？") == "zh"
    assert detect_lang("Yes, it's our first time in Huế. We're excited to try bún bò Huế later.") == "en"
    assert detect_lang("Còn lăng vua Gia Long thì ở đâu chị, có xa đây không?") == "vi"


def walk(e):
    """Play lines until the engine has nothing to say; return the kinds spoken."""
    kinds = []
    while (line := e.next_line()) is not None:
        e.spoken(line[0])
        kinds.append(line[0])
        assert len(kinds) < 200
    return kinds


def test_gps_mode_waits_for_arrival_at_the_next_stop():
    e = engine()
    first, second = e.tour.stops[0], e.tour.stops[1]
    assert e.on_location(first.lat, first.lng) is None  # already at stop 0: gps mode on
    kinds = walk(e)
    assert kinds[-1] == "walk" and e.waiting_arrival and e.stop_idx == 1
    assert e.next_line() is None  # silent until the group arrives
    assert e.on_location(first.lat + 0.002, first.lng) is None  # 220 m away: still walking
    assert e.on_location(second.lat, second.lng) == 1
    kind, text = e.next_line()
    assert kind == "here" and second.title["vi"] in text
    e.spoken("here")
    assert e.next_line()[0] == "sentence"


def test_gps_arrival_mid_narration_jumps_after_the_current_sentence():
    e = engine()
    e.on_location(e.tour.stops[0].lat, e.tour.stops[0].lng)
    e.spoken("sentence")
    far = e.tour.stops[4]
    assert e.on_location(far.lat, far.lng) is None and e.pending_stop == 4
    e.spoken("sentence")  # the sentence being spoken finishes
    assert e.stop_idx == 4 and e.next_line()[0] == "here"


def test_every_stop_has_coordinates():
    for tid in ("lang_tu_duc", "lang_khai_dinh"):
        for st in load_tour(tid).stops:
            assert st.lat and st.lng and 16.3 < st.lat < 16.5 and 107.5 < st.lng < 107.7


def test_multi_mode_tells_each_segment_in_vi_then_en_then_zh():
    e = engine(lang="multi")
    langs = []
    while e.stop_idx == 0 and (line := e.next_line()) is not None:
        if line[0] == "sentence":
            langs.append(e.next_lang)
        e.spoken(line[0])
    # first stop: the welcome segment and the location segment, each vi → en → zh
    assert langs[0] == "vi" and "zh" in langs
    order = [lg for i, lg in enumerate(langs) if i == 0 or langs[i - 1] != lg]
    assert order == ["vi", "en", "zh", "vi", "en", "zh"]


def test_multi_mode_announcements_and_bridge_follow_the_line_language():
    e = engine(lang="multi")
    for st in e.tour.stops:
        assert any(seg.get("multi") for seg in st.segments)
    # jump to the zh part of the first segment and cut it off
    while e.next_line()[0] == "sentence" and e.next_lang != "zh":
        e.spoken("sentence")
    e.cut_off("sentence")
    kind, text = e.next_line()
    assert kind == "bridge" and e.next_lang == "zh" and text == "好，我们继续。"
    e.skip_stop()
    kinds = []
    while (line := e.next_line()) and line[0] == "stop":
        kinds.append(e.next_lang)
        e.spoken("stop")
    assert kinds == ["vi", "en", "zh"]


def test_zh_sentence_split():
    assert split_sentences("欢迎各位。我叫香，是导游。", "zh") == ["欢迎各位。我叫香，是导游。"]
    assert len(split_sentences("这座陵墓建于一八六四年。皇帝驾崩后，这里改称谦陵。", "zh")) == 2


def test_invitation_to_ask_before_moving_on():
    e = engine()
    while e.stop_idx == 0:
        e.spoken(e.next_line()[0])
    kind, text = e.next_line()
    assert kind == "invite" and "hỏi" in text
    e.spoken("invite")
    assert e.next_line()[0] == "stop"
    m = engine(lang="multi")
    while m.stop_idx == 0:
        m.spoken(m.next_line()[0])
    assert m.next_line()[0] == "invite" and m.next_lang == "en"
