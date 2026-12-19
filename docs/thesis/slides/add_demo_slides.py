"""Add GIFs, entrance animations, the 60-second video and the live-demo slide to the defense deck.

Reads the deck as committed in git (so reruns give the same result), adds three
slides with speaker notes, renumbers the main slides and writes the deck in place.
Media come from slides/media (see gen_flow_gif.py and README there).

Run: docs/thesis/.venv-docx/bin/python docs/thesis/slides/add_demo_slides.py
"""
from __future__ import annotations

import copy
import io
import re
import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
REPO = HERE.parents[2]
DECK = HERE / "Czen_bao_ve_luan_van.pptx"
MEDIA = HERE / "media"
REL = DECK.relative_to(REPO).as_posix()
SOURCE_REV = "d9f36f4"  # last commit of the deck before these slides were added

SHAPE_TAGS = {"sp", "grpSp", "graphicFrame", "cxnSp"}  # pictures are re-added, not copied


def source_deck() -> Presentation:
    blob = subprocess.run(["git", "-C", str(REPO), "show", f"{SOURCE_REV}:{REL}"], check=True,
                          capture_output=True).stdout
    return Presentation(io.BytesIO(blob))


def shape(slide, name):
    return next(s for s in slide.shapes if s.name == name)


def set_text(shp, text: str) -> None:
    """Replace the text of a shape, keeping the first run's formatting."""
    paras = shp.text_frame.paragraphs
    first = paras[0]
    for p in paras[1:]:
        p._p.getparent().remove(p._p)
    runs = first.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    runs[0].text = text


def clone_slide(prs, src, keep: set[str]):
    """New slide on the same layout with deep copies of the named shapes of `src`."""
    new = prs.slides.add_slide(src.slide_layout)
    for s in list(new.shapes):
        s._element.getparent().remove(s._element)
    src_bg = src._element.cSld.bg
    if src_bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(src_bg))
    tree = new.shapes._spTree
    for s in src.shapes:
        tag = s._element.tag.split("}")[1]
        if tag in SHAPE_TAGS and s.name in keep:
            tree.append(copy.deepcopy(s._element))
    return new


def dup(slide, proto, left, top, width, height, text=None):
    el = copy.deepcopy(proto._element)
    slide.shapes._spTree.append(el)
    s = slide.shapes[-1]
    s.left, s.top, s.width, s.height = Inches(left), Inches(top), Inches(width), Inches(height)
    if text is not None:
        set_text(s, text)
    return s


def move(prs, slide, index: int) -> None:
    ids = prs.slides._sldIdLst
    el = next(e for e in ids if prs.part.related_part(e.rId) is slide.part)
    ids.remove(el)
    ids.insert(index, el)


def poster(video: Path, at: float, out: Path) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", str(video), "-frames:v", "1", str(out)],
                   check=True)
    return out


def notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def swap_picture(slide, name: str, image: Path, left=None, top=None, width=None, height=None):
    """Replace a picture by another image in the same z-position (geometry kept unless given)."""
    old = shape(slide, name)
    g = [old.left, old.top, old.width, old.height]
    for i, v in enumerate((left, top, width, height)):
        if v is not None:
            g[i] = Inches(v)
    new = slide.shapes.add_picture(str(image), *g)
    old._element.addprevious(new._element)
    old._element.getparent().remove(old._element)
    return new


def swap_fit(slide, name: str, image: Path):
    """Swap a picture, fitting the new image inside the old box (centered, aspect kept, no crop)."""
    from PIL import Image as PILImage

    old = shape(slide, name)
    with PILImage.open(image) as im:
        ar = im.width / im.height
    w, h = old.width, old.height
    if w / h > ar:
        nw, nh = int(h * ar), h
    else:
        nw, nh = w, int(w / ar)
    E = 914400
    return swap_picture(slide, name, image, (old.left + (w - nw) / 2) / E, (old.top + (h - nh) / 2) / E,
                        nw / E, nh / E)


def add_table_rows(table, rows: list[list[str]], before: int) -> None:
    """Insert rows (copies of an existing body row, so the styling is kept) before row index `before`."""
    tbl = table._tbl
    proto = tbl.tr_lst[2]
    anchor = tbl.tr_lst[before]
    for values in rows:
        tr = copy.deepcopy(proto)
        anchor.addprevious(tr)
        for tc, v in zip(tr.tc_lst, values):
            ps = tc.txBody.p_lst
            for extra in ps[1:]:
                tc.txBody.remove(extra)
            runs = ps[0].r_lst
            for extra in runs[1:]:
                ps[0].remove(extra)
            runs[0].t.text = v


def renumber_ids(slide) -> None:
    """Give every shape on the slide a unique id (copies made with deepcopy share ids)."""
    nid, remap = 2, {}
    for el in slide.shapes._spTree.iter():
        if el.tag.endswith("}cNvPr"):
            remap.setdefault(el.get("id"), str(nid))
            el.set("id", str(nid))
            nid += 1
    timing = slide._element.find(f"{{{P_NS}}}timing")
    if timing is not None:  # keep video play triggers pointing at the right shape
        for t in timing.iter():
            if t.tag.endswith("}spTgt") and t.get("spid") in remap:
                t.set("spid", remap[t.get("spid")])


P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def add_entrance(slide) -> int:
    """Fade the content in block by block when the slide opens (no clicks needed).

    Kicker, title and footer stay static. Texts and pictures inside a card appear with the card.
    """
    from lxml import etree

    if slide._element.find(f"{{{P_NS}}}timing") is not None:
        return 0  # slides with videos keep the timing python-pptx wrote for them
    E = 914400
    items = []
    for sh in slide.shapes:
        if sh.name in ("Text 0", "Text 1") or sh.top >= Inches(6.7):
            continue
        items.append(sh)
    if not items:
        return 0
    boxes = [s for s in items if not (s.has_text_frame and s.text_frame.text.strip()) and s.shape_type == 1
             and s.width > Inches(1.0) and s.height > Inches(0.5)]

    def owner(s):
        cx, cy = s.left + s.width / 2, s.top + s.height / 2
        best = None
        for b in boxes:
            if b is s:
                continue
            if b.left <= cx <= b.left + b.width and b.top <= cy <= b.top + b.height:
                if best is None or b.width * b.height < best.width * best.height:
                    best = b
        return best

    groups: dict[int, list] = {}
    heads = {}
    for s in items:
        head, seen = s, {id(s)}
        o = owner(s)
        while o is not None and id(o) not in seen:
            seen.add(id(o))
            head = o
            o = owner(o)
        key = id(head)
        heads[key] = head
        groups.setdefault(key, []).append(s)
    order = sorted(groups, key=lambda k: (round(heads[k].top / E / 0.35), heads[k].left))
    ctn = [3]

    def nid():
        ctn[0] += 1
        return ctn[0]

    eff = []
    bld = []
    for gi, k in enumerate(order):
        delay = 250 + gi * 220
        for j, s in enumerate(groups[k]):
            spid = s.shape_id
            node = "afterEffect" if (gi == 0 and j == 0) else "withEffect"
            a, b, c = nid(), nid(), nid()
            eff.append(
                f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" '
                f'nodeType="{node}"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                f'</p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility'
                f'</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="450"/><p:tgtEl>'
                f'<p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')
            if s.has_text_frame:
                bld.append(f'<p:bldP spid="{spid}" grpId="0" animBg="1"/>')
    xml = (
        f'<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
        '<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
        '<p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
        '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
        f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
        + "".join(eff) +
        '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        '</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
        + (f'<p:bldLst>{"".join(bld)}</p:bldLst>' if bld else '') + '</p:timing>')
    el = etree.fromstring(xml)
    ext = slide._element.find(f"{{{P_NS}}}extLst")
    if ext is not None:
        ext.addprevious(el)
    else:
        slide._element.append(el)
    return len(order)


NOTES_FLOW = (
    "Để thấy các thành phần vừa rồi phối hợp thế nào, em minh họa một lượt hội thoại cụ thể: tài xế nói "
    "“gọi khách báo là mình tới trễ 5 phút”. Âm thanh đi qua LiveKit tới tác nhân; STT chuyển thành văn bản; "
    "LLM, với danh sách công cụ được phép trong phiên, chọn công cụ call_customer kèm nội dung cần báo. "
    "Công cụ gọi API nghiệp vụ để lấy số của khách trong chuyến, rồi LiveKit SIP quay số qua Twilio tới điện "
    "thoại khách. Câu trả lời được đọc bằng TTS, và trợ lý chỉ xác nhận khi API báo thành công. "
    "Thanh phía dưới là độ trễ: nếu tới 1,6 giây sau khi tài xế dứt lời mà LLM chưa sinh token nào, câu đệm "
    "“Đợi mình một chút” được phát; nhờ vậy P95 đo ở Chương 6 là 1,99 giây, sát ngưỡng 2 giây. "
    "Lát nữa trong phần demo, Hội đồng sẽ thấy đúng luồng này chạy thật. (khoảng 45 giây)"
)
NOTES_TEASER = (
    "Trước khi demo trực tiếp, em xin chiếu một video ngắn 60 giây giới thiệu Czen, quay từ hệ thống thật: "
    "nhận chuyến bằng một câu nói, hỏi đường, nhờ Czen gọi khách thay và dẫn đường. Video làm theo dạng video "
    "ngắn để nắm ý tưởng trong một phút; bằng chứng kỹ thuật nằm ở phần demo trực tiếp ngay sau đây và ở "
    "Chương 6. [Bấm vào video để phát. Nếu thời gian gấp, bỏ qua slide này.]"
)
NOTES_LIVE = (
    "Bây giờ em demo trực tiếp trên hệ thống đang chạy trên máy này: sáu dịch vụ backend, tác nhân hội thoại "
    "nối LiveKit Cloud, và ứng dụng tài xế trên iPhone Simulator. Kịch bản gồm sáu bước như trên slide. "
    "Ở bước 3, Czen sẽ gọi điện thoại thật tới số của em, em đóng vai khách hàng và nghe máy để Hội đồng nghe "
    "cả hai phía. Ở bước 4, em cố ý báo đã đón khách khi còn cách điểm đón khoảng 2 km để thấy quy tắc 200 mét "
    "chặn thao tác sai; sau đó em chuyển vị trí tới điểm đón và báo lại. "
    "[Nếu mạng hoặc nhà cung cấp AI gặp sự cố: bấm phát clip dự phòng 2 phút 32 giây bên phải, cắt từ video "
    "demo giọng thật; các lượt hỏi–đáp giữ nguyên độ trễ thật.] (5–6 phút)"
)
NOTES_LINKS = (
    "Toàn bộ tài liệu đi kèm luận văn được liệt kê ở đây: video demo giọng thật, video hướng dẫn sử dụng, "
    "bộ thiết kế giao diện và video cài đặt. Hội đồng có thể xem lại sau buổi bảo vệ qua các đường dẫn này. "
    "Tiếp theo em xin chiếu video 60 giây rồi demo trực tiếp. (khoảng 20 giây)"
)
NOTES_CORE = (
    "Đây là phần lõi khó nhất của trợ lý giọng nói thời gian thực: nối LiveKit, STT, LLM và TTS lại với nhau thì "
    "chưa thành một cuộc hội thoại tự nhiên. Một câu nói của tài xế đi qua tám khâu. Trên điện thoại, chế độ "
    "voiceChat của iOS khử tiếng vọng và tiếng ồn bằng WebRTC; bộ lọc BVCTelephony chỉ bật cho cuộc gọi điện thoại, "
    "vì trong ứng dụng nó cắt mất cả tiếng nói. Silero VAD tách đoạn có tiếng nói; im lặng từ 0,25 đến 0,55 giây "
    "thì coi là hết lượt. Mô hình nhận biết hết lượt của LiveKit chưa hỗ trợ tiếng Việt, nên em dựa vào VAD cùng "
    "điểm ngắt của Google STT. LLM bắt đầu sinh câu trả lời ngay khi có bản ghi cuối, gọi công cụ, và TTS phát ngay "
    "từ đoạn văn bản đầu tiên. Đường phía dưới là chen ngang: tài xế nói đè lên Czen từ 0,5 giây thì Czen dừng để "
    "nghe. Các tham số này em chỉnh theo số đo ở Chương 6: hết lượt P50 0,97 giây, token đầu của LLM P50 1,11 giây. "
    "(khoảng 60 giây)"
)
NOTES_HARD = (
    "Slide này trả lời bốn câu hỏi mà trợ lý giọng nói nào cũng phải giải quyết. Thứ nhất, tiếng ồn: xử lý ngay "
    "trên điện thoại, thêm lọc ồn cho cuộc gọi và bỏ các bản ghi không phải lời nói; dù vậy tỷ lệ lỗi từ vẫn tăng "
    "từ 3,1 lên 7,3% khi có nhiễu khoang xe, em ghi nhận đây là hạn chế. Thứ hai, biết khi nào tài xế nói xong: "
    "VAD cộng điểm ngắt của STT với cửa sổ im lặng 0,25 đến 0,55 giây, đủ ngắn để kịp ngưỡng 2 giây. Thứ ba, nói "
    "ngập ngừng: cửa sổ ngắn dễ cắt câu sớm, nên LLM chỉ sinh trước; nếu tài xế nói tiếp thì bản nháp bị bỏ và câu "
    "được gộp lại. Đây là đánh đổi giữa độ trễ và cắt câu sớm; khi quay demo với giọng tự nhiên em nới cửa sổ lên "
    "0,7 đến 1,4 giây. Thứ tư, chen ngang: ngưỡng 0,5 giây, vì ở 0,3 giây tiếng vọng từ loa và tiếng xe làm Czen tự "
    "ngắt bốn lần trong một câu dài; sau 0,5 giây không ra chữ thì Czen nói tiếp thay vì im 2 giây như mặc định. "
    "Riêng câu xác nhận chuyến và câu chào tạm biệt thì không cho ngắt. (khoảng 75 giây)"
)
HARD = [
    ("Ồn, tiếng vọng: nghe sao cho đúng?",
     "Trên máy: iOS voiceChat khử vọng, khử ồn, tự cân âm lượng. Cuộc gọi SIP: thêm BVCTelephony. Bỏ bản ghi "
     "không phải lời nói (“nhạc chuông”, “tút tút”). Hạn chế: WER 3,1% → 7,3% khi có nhiễu khoang xe."),
    ("Khi nào tài xế đã nói hết câu?",
     "Silero VAD + điểm ngắt của Google STT: im lặng 0,25–0,55 s là hết lượt. Mô hình turn detector của LiveKit "
     "chưa hỗ trợ tiếng Việt nên không dùng. Đo được: hết lượt P50 0,97 s."),
    ("Nói ngập ngừng “à… ừm…”?",
     "LLM sinh trước khi tưởng đã hết câu; tài xế nói tiếp thì bản nháp bị bỏ, câu được gộp lại. Quá 1,6 s chưa "
     "có token thì phát câu đệm “Ừm, chờ mình xíu…”. Bản demo nới cửa sổ lên 0,7–1,4 s."),
    ("Tài xế chen ngang khi Czen đang nói?",
     "Nói đè ≥ 0,5 s thì Czen dừng để nghe; 0,5 s không ra chữ thì coi là ngắt giả và nói tiếp (mặc định LiveKit "
     "2 s). Ngưỡng 0,3 s từng tự ngắt 4 lần trong một câu. Câu xác nhận chuyến không cho ngắt."),
]
WHY = [
    ("Thao tác sai thì mất tiền → RQ4",
     "Nhận nhầm, hủy nhầm chuyến ảnh hưởng thu nhập và khách. Gọi công cụ chưa ổn định: gpt-4o hoàn thành dưới 50% "
     "nhiệm vụ τ-bench (Yao et al., 2024). Luận văn: xác nhận hai bước, quy tắc 200 m; đo 86,0% chọn đúng công cụ."),
    ("Độ trễ cộng dồn → RQ2",
     "Khoảng lặng tự nhiên giữa hai lượt nói chỉ 0–200 ms (Stivers et al., 2009), còn STT → LLM → TTS cộng dồn hàng "
     "giây. Luận văn: sinh trước, câu đệm; P95 1,99 s, sát ngưỡng 2 s."),
    ("Tiếng Việt trong khoang xe ồn → RQ3",
     "Tiếng động cơ, còi, gió làm sai chữ số địa chỉ, tên riêng: đúng các thông tin nghiệp vụ cần. Luận văn đo WER "
     "tăng từ 3,1% lên 7,3% khi có nhiễu khoang xe."),
    ("Chi phí khi có hàng triệu tài xế → RQ1",
     "Mỗi lượt gọi STT, LLM, TTS; mỗi phiên giữ một kết nối âm thanh. Luận văn đo 150–430 MB RAM mỗi phiên, tác vụ "
     "1 vCPU, 2 GB chỉ chứa 2–3 phiên."),
]
NOTES_WHY = (
    "Một câu hỏi tự nhiên là: nếu hữu ích như vậy, sao Grab hay Green SM chưa làm? Theo tài liệu công bố, các hãng đã có "
    "trợ lý cho tài xế nhưng dừng ở mức tư vấn và soạn tin nhắn. Các hãng không công bố lý do; đây là phân tích của em. "
    "Để giọng nói thực hiện nghiệp vụ thật thì phải vượt bốn rủi ro. Một, thao tác sai thì mất tiền: gọi công cụ của LLM "
    "chưa ổn định, nên luận văn có xác nhận hai bước và quy tắc 200 mét. Hai, độ trễ: người nói chuyện với nhau chỉ ngắt "
    "0 đến 200 mili-giây, còn chuỗi STT, LLM, TTS cộng dồn hàng giây. Ba, tiếng Việt trong xe ồn làm sai đúng những chữ "
    "số và tên riêng mà nghiệp vụ cần. Bốn, chi phí: mỗi phiên tốn bộ nhớ và lượt gọi AI, nhân với hàng triệu tài xế. "
    "Bốn rủi ro này chính là bốn câu hỏi nghiên cứu của luận văn, và Chương 6 đo từng rủi ro trên nguyên mẫu. "
    "(khoảng 50 giây)"
)
STEPS = [
    ("Điều phối viên tạo chuyến", "Ứng dụng nhận lời mời qua WebSocket; Czen tự mở phiên và đọc chuyến"),
    ("“Nhận chuyến này nhé”", "Tác nhân gọi confirm_trip; trạng thái chuyển sang đã nhận"),
    ("“Gọi cho khách báo mình tới trễ 5 phút”", "Czen gọi điện thoại thật cho khách qua LiveKit SIP và Twilio"),
    ("“Mình đón khách rồi” khi còn cách 2 km", "Bị từ chối theo quy tắc 200 m; chuyển GPS tới điểm đón rồi báo lại"),
    ("“Tới nơi rồi, hoàn thành chuyến”", "Trạng thái chỉ đổi khi API trả về thành công"),
    ("“Hôm nay mình kiếm được bao nhiêu?”", "Trả lời từ dữ liệu thật; xem lời thoại trên trang giám sát"),
]


def main() -> None:
    prs = source_deck()
    s10, s17 = prs.slides[9], prs.slides[16]

    # --- research gap: the product rows of Bảng 2.3 (Grab, Android Auto / CarPlay), as in mục 2.9.2 ---
    gap = prs.slides[6]
    tb = next(sh for sh in gap.shapes if sh.has_table)
    add_table_rows(tb.table, [
        ["Android Auto, CarPlay", "Có", "Một phần (dẫn đường)", "Không (người lái chung)", "Không", "Không công bố"],
        ["Grab Driver AI Assistant", "Có (nói hoặc gõ)", "Một phần (tư vấn)", "Có", "Không công bố", "Không công bố"],
    ], before=len(tb.table.rows) - 1)
    for r in list(tb.table.rows)[2:]:
        r.height = Inches(0.33)
    tb.height = sum(r.height for r in tb.table.rows)
    shape(gap, "Shape 2").height = tb.height + Inches(0.02)
    shape(gap, "Text 3").top = Inches(1.97) + tb.height + Inches(0.10)
    notes(gap, gap.notes_slide.notes_text_frame.text.strip() + " Hai dòng sản phẩm lấy từ mục 2.9.2: Grab đã có Driver AI "
          "Assistant cho tài xế, nói hoặc gõ để được tư vấn và soạn tin nhắn, nhưng bài công bố không nêu việc nhận chuyến "
          "hay cập nhật trạng thái chuyến; Green SM có Trợ lý Tài xế dạng gợi ý, cảnh báo trong ứng dụng, không nhắc tới "
          "giọng nói. Các sản phẩm này chạy với số lượng lớn tài xế, điều luận văn chưa có; khác biệt là luận văn dùng giọng "
          "nói để thực hiện nghiệp vụ chuyến đi qua công cụ, có cả kênh điện thoại cho hãng nhận chuyến qua tổng đài.")

    # --- animated figures in place of static ones (gen_slide_gifs.py) -----------
    notes(s10, s10.notes_slide.notes_text_frame.text.strip() + " Hình động trên slide lần lượt sáng bảy chặng mà "
          "một câu nói đi qua: ứng dụng, LiveKit, tác nhân trên Fargate, nhà cung cấp AI, API Gateway, Lambda và "
          "bảng trips; câu trả lời đi ngược lại theo đường đó.")
    pic = swap_picture(s10, "Image 0", MEDIA / "arch_luong.gif")
    pic.crop_left = pic.crop_right = 0
    swap_picture(prs.slides[18], "Image 0", MEDIA / "rq2_do_tre.gif")  # RQ2
    swap_picture(prs.slides[20], "Image 0", MEDIA / "rq3_wer.gif")     # RQ3 / RQ4
    run = prs.slides[15]  # "Một lần chạy thật": one real recording instead of three stills
    for n in ("Image 1", "Image 2", "Shape 4", "Shape 6"):
        el = shape(run, n)._element
        el.getparent().remove(el)
    gh = 4.55
    gw = gh * 360 / 768
    swap_picture(run, "Image 0", MEDIA / "app_that.gif", 0.89, 1.99, gw, gh).crop_top = 0
    frame17 = shape(run, "Shape 2")
    frame17.left, frame17.top, frame17.width, frame17.height = Inches(0.89), Inches(1.99), Inches(gw), Inches(gh)
    for i, n in enumerate(("Text 3", "Text 5", "Text 7")):
        t = shape(run, n)
        t.left, t.top, t.width, t.height = Inches(0.89 + gw + 0.30), Inches(2.25 + i * 1.25), Inches(3.35), Inches(0.9)
        set_text(t, f"{i + 1}  " + t.text_frame.text)
    pics = [s for s in run.shapes if s.shape_type == 13]
    for p_ in pics:
        p_.crop_top = p_.crop_bottom = 0

    # --- step-by-step figures and real phone clips (gen_static_gifs.py) ---------------
    swap_fit(prs.slides[10], "Image 0", MEDIA / "tac_nhan_mo_dun.gif")  # agent design
    swap_fit(prs.slides[11], "Image 0", MEDIA / "co_che_luot.gif")      # turn and session handling
    swap_fit(prs.slides[12], "Image 0", MEDIA / "luong_man_hinh.gif")   # screen flow
    proto = prs.slides[14]  # prototype: three clips from the real-voice demo instead of screenshots
    for n, gif in (("Image 0", "app_ban_do.gif"), ("Image 1", "app_moi_chuyen.gif"), ("Image 2", "app_hoi_dap.gif")):
        swap_fit(proto, n, MEDIA / gif)
    for n in ("Shape 2", "Shape 4", "Shape 6"):  # outline frames sit on top of the pictures; drop them
        el = shape(proto, n)._element
        el.getparent().remove(el)
    set_text(shape(proto, "Text 7"), "Hỏi đáp với Czen")
    for s_, extra in ((prs.slides[10], " Hình động trên slide lần lượt sáng khung dùng lại rồi chín mô-đun tự phát "
                       "triển, mỗi mô-đun một dòng chú thích."),
                      (prs.slides[11], " Hình động đi theo đúng thứ tự một lượt: STT, LLM, gọi API, ngữ cảnh, dịch vụ "
                       "Chuyến đi, quay lại LLM, câu đệm và TTS."),
                      (prs.slides[12], " Hình động đi theo luồng chính của tài xế: đăng nhập, trang chủ, bảng mời nhận "
                       "chuyến, khung trợ lý Czen, tab Chuyến, dẫn đường và Thu nhập."),
                      (proto, " Ba đoạn trên slide cắt từ video demo giọng thật: bản đồ, bảng mời nhận chuyến đếm "
                       "ngược và một đoạn hỏi đáp tua nhanh ba lần.")):
        notes(s_, s_.notes_slide.notes_text_frame.text.strip() + extra)

    # --- A: animated flow, after the architecture slide (10) ---------------------
    a = clone_slide(prs, s10, {"Text 0", "Text 1", "Shape 2", "Text 3", "Text 4", "Text 5"})
    set_text(shape(a, "Text 1"), "Một lượt hội thoại đi qua hệ thống")
    frame = shape(a, "Shape 2")
    frame.top, frame.height = Inches(1.90), Inches(3.55)
    a.shapes.add_picture(str(MEDIA / "luong_mot_luot.gif"), Inches(1.01), Inches(1.99), width=Inches(11.32))
    cap = shape(a, "Text 3")
    cap.top = Inches(5.62)
    set_text(cap, "Ví dụ “gọi khách thay tài xế”: STT → LLM chọn công cụ → API nghiệp vụ → LiveKit SIP gọi khách → "
                  "TTS. Câu đệm ở mốc 1,6 s giữ P95 ở 1,99 s (Chương 6).")
    notes(a, NOTES_FLOW)
    move(prs, a, 10)

    # --- B: 60-second video --------------------------------------------------------
    card, head, body = shape(s17, "Shape 2"), shape(s17, "Text 3"), shape(s17, "Text 4")
    b = clone_slide(prs, s17, {"Text 0", "Text 1", "Text 19", "Text 20"})
    set_text(shape(b, "Text 1"), "Czen trong 60 giây")
    tik = MEDIA / "czen_tiktok_720.mp4"
    vh = 4.70
    vw = vh * 9 / 16
    b.shapes.add_movie(str(tik), Inches(0.89), Inches(1.99), Inches(vw), Inches(vh),
                       poster_frame_image=str(poster(tik, 2.0, MEDIA / "_poster_tiktok.png")), mime_type="video/mp4")
    x = 0.89 + vw + 0.30
    w = 12.44 - x
    items = [
        ("Video ngắn quay từ hệ thống thật", "Màn hình ứng dụng tài xế và giọng Czen ghi trực tiếp; phụ đề lấy từ nhật ký hội thoại."),
        ("Bốn việc trong một phút", "Nhận chuyến bằng một câu nói, hỏi đường tới điểm đón, nhờ Czen gọi khách thay, dẫn đường."),
        ("Ngay sau đây: demo trực tiếp", "Cùng các luồng đó, chạy trên hệ thống đang hoạt động trước Hội đồng."),
    ]
    y = 1.99
    for h, t in items:
        dup(b, card, x, y, w, 1.42)
        dup(b, head, x + 0.23, y + 0.23, w - 0.46, 0.29, h)
        dup(b, body, x + 0.23, y + 0.57, w - 0.46, 0.70, t)
        y += 1.42 + 0.22
    notes(b, NOTES_TEASER)
    move(prs, b, 18)  # after the old slide 17, which is now 18

    # --- C: live demo --------------------------------------------------------------
    c = clone_slide(prs, s17, {"Text 0", "Text 1", "Text 19", "Text 20"})
    set_text(shape(c, "Text 1"), "Demo trực tiếp trên hệ thống đang chạy")
    lw = 6.55
    y = 1.99
    for i, (h, t) in enumerate(STEPS, 1):
        dup(c, card, 0.89, y, lw, 0.66)
        dup(c, head, 1.05, y + 0.08, lw - 0.30, 0.27, f"{i}  {h}")
        dup(c, body, 1.05, y + 0.36, lw - 0.30, 0.26, t)
        y += 0.66 + 0.10
    bx = 0.89 + lw + 0.25
    bw = 12.44 - bx
    vw2 = bw - 0.24
    vh2 = vw2 * 9 / 16
    dup(c, card, bx, 1.99, bw, vh2 + 1.20)
    back = MEDIA / "czen_demo_du_phong.mp4"
    c.shapes.add_movie(str(back), Inches(bx + 0.12), Inches(2.11), Inches(vw2), Inches(vh2),
                       poster_frame_image=str(poster(back, 6.0, MEDIA / "_poster_backup.png")), mime_type="video/mp4")
    dup(c, head, bx + 0.23, 2.11 + vh2 + 0.15, bw - 0.46, 0.29, "Clip dự phòng · 2 phút 32 giây")
    dup(c, body, bx + 0.23, 2.11 + vh2 + 0.47, bw - 0.46, 0.50,
        "Chỉ chiếu nếu mạng hoặc nhà cung cấp AI gặp sự cố; cắt từ video demo giọng thật.")
    notes(c, NOTES_LIVE)
    move(prs, c, 19)

    for f in MEDIA.glob("_poster_*.png"):
        f.unlink()

    # --- agenda, notes of the links slide, page numbers ---------------------------
    for s in prs.slides[1].shapes:
        if s.has_text_frame and s.text_frame.text == "Nguyên mẫu, một lần chạy thật, video minh họa":
            set_text(s, "Nguyên mẫu, video 60 giây, demo trực tiếp")
        elif s.has_text_frame and s.text_frame.text == "Khoảng trống nghiên cứu so với các công trình liên quan":
            set_text(s, "Chuỗi xử lý theo tầng, gọi công cụ, khoảng trống nghiên cứu")
    notes(prs.slides[17], NOTES_LINKS)

    # --- theory slide into the main deck, list of links into backup ---------------
    # Section 02 had only the research-gap table; the cascaded-pipeline slide carries the theory
    # the design decisions rest on. The links slide is reference material, kept for questions.
    links, theory = prs.slides[17], prs.slides[28]
    foot = shape(theory, "Text 20")
    foot.left, foot.width = Inches(11.79), Inches(0.65)
    set_text(foot, "0 / 0")  # renumbered below with the other main slides
    notes(theory, theory.notes_slide.notes_text_frame.text.strip() + " (khoảng 40 giây)")
    foot = shape(links, "Text 20")
    foot.left, foot.width = Inches(10.97), Inches(1.47)
    set_text(foot, "Dự phòng · 1 / 8")
    notes(links, "Nếu Hội đồng hỏi về tài liệu đi kèm: video demo giọng thật, video hướng dẫn sử dụng, bộ thiết kế "
                 "giao diện và video cài đặt; đường dẫn ở trên slide.")
    move(prs, theory, 6)   # theory first, then the research gap it leads to
    move(prs, links, 28)   # first backup slide, after "Em xin cảm ơn"

    # --- real-time core: pipeline GIF + the four hard cases, after "Cơ chế xử lý lượt và phiên" ---
    core = clone_slide(prs, s10, {sh.name for sh in s10.shapes if sh.top < Inches(1.95) or sh.top >= Inches(6.7)
                                  or sh.name == "Shape 2"})
    set_text(shape(core, "Text 1"), "Lõi thời gian thực: một câu nói đi qua tám khâu")
    fr = shape(core, "Shape 2")
    gw_, gh_ = 11.32, 11.32 * 600 / 1600
    fr.left, fr.top, fr.width, fr.height = Inches(0.89), Inches(1.95), Inches(gw_ + 0.24), Inches(gh_ + 0.24)
    core.shapes.add_picture(str(MEDIA / "loi_thoi_gian_thuc.gif"), Inches(1.01), Inches(2.07), width=Inches(gw_))
    notes(core, NOTES_CORE)
    hard = clone_slide(prs, s17, {"Text 0", "Text 1", "Text 19", "Text 20"})
    set_text(shape(hard, "Text 0"), shape(core, "Text 0").text_frame.text)
    set_text(shape(hard, "Text 1"), "Bốn tình huống khó của hội thoại giọng nói")
    foot = shape(hard, "Text 20")  # cloned from the links slide, which already carries its backup footer
    foot.left, foot.width = Inches(11.79), Inches(0.65)
    set_text(foot, "0 / 0")
    cw, ch = 5.65, 2.18
    for i, (h, t) in enumerate(HARD):
        x, y = 0.89 + (i % 2) * (cw + 0.25), 1.99 + (i // 2) * (ch + 0.20)
        dup(hard, card, x, y, cw, ch)
        dup(hard, head, x + 0.23, y + 0.20, cw - 0.46, 0.29, f"{i + 1}  {h}")
        b_ = dup(hard, body, x + 0.23, y + 0.62, cw - 0.46, ch - 0.76, t)
        for r in b_.text_frame.paragraphs[0].runs:
            r.font.size = Pt(14)
    notes(hard, NOTES_HARD)
    move(prs, core, 14)
    move(prs, hard, 15)

    # --- why the big platforms stop at advice: the four risks = the four RQs, after the research gap ---
    why = clone_slide(prs, s17, {"Text 0", "Text 1", "Text 19", "Text 20"})
    set_text(shape(why, "Text 0"), next(sh.text_frame.text for sh in prs.slides[6].shapes if sh.name == "Text 0"))
    set_text(shape(why, "Text 1"), "Vì sao các nền tảng lớn mới dừng ở trợ lý tư vấn?")
    foot = shape(why, "Text 20")
    foot.left, foot.width = Inches(11.79), Inches(0.65)
    set_text(foot, "0 / 0")
    cw, ch = 5.65, 1.92
    for i, (h, t) in enumerate(WHY):
        x, y = 0.89 + (i % 2) * (cw + 0.25), 1.95 + (i // 2) * (ch + 0.16)
        dup(why, card, x, y, cw, ch)
        dup(why, head, x + 0.23, y + 0.18, cw - 0.46, 0.29, f"{i + 1}  {h}")
        b_ = dup(why, body, x + 0.23, y + 0.56, cw - 0.46, ch - 0.68, t)
        for r in b_.text_frame.paragraphs[0].runs:
            r.font.size = Pt(13)
    note_line = dup(why, body, 0.89, 1.95 + 2 * ch + 0.16 + 0.12, 11.55, 0.40,
                    "Grab, Green SM đã có trợ lý cho tài xế nhưng chỉ tư vấn, soạn tin nhắn (mục 2.9.2). Các hãng không "
                    "công bố lý do; đây là phân tích của học viên. Bốn rủi ro này là bốn câu hỏi nghiên cứu, đo ở Chương 6.")
    for r in note_line.text_frame.paragraphs[0].runs:
        r.font.size = Pt(12)
    notes(why, NOTES_WHY)
    move(prs, why, 8)  # right after "Khoảng trống nghiên cứu"

    pat = re.compile(r"^(\d+) / (\d+)$")
    totals = {int(pat.match(sh.text_frame.text.strip()).group(2))
              for s in prs.slides for sh in s.shapes if sh.has_text_frame and pat.match(sh.text_frame.text.strip())}
    main_total = max(totals) + 6
    n = 0
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.has_text_frame and pat.match(sh.text_frame.text.strip()):
                set_text(sh, f"{i} / {main_total}")
                n += 1
    animated = 0
    for s in prs.slides:
        renumber_ids(s)
        animated += 1 if add_entrance(s) else 0
    prs.save(DECK)
    print(f"{DECK.name}: {len(prs.slides)} slides, {animated} with entrance animation, "
          f"{n} footers renumbered to / {main_total}, "
          f"{DECK.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
