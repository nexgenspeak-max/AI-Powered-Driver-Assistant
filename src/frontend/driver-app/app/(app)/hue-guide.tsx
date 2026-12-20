import { useEffect, useRef, useState } from 'react'
import { Animated, Easing, Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import { useFonts } from 'expo-font'
import { router, useLocalSearchParams } from 'expo-router'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { HueGuideMap } from '../../src/features/hue-guide/HueGuideMap'
import { HUE_GUIDE_URL, useHueGuide, type NarrationLang, type TourId } from '../../src/features/hue-guide/useHueGuide'

/**
 * "Thuyết minh Huế": Hương, an AI voice guide, narrates the tomb the visitor is in; the visitor
 * can interrupt with a question at any time (any of vi/en/fr/zh), Hương answers and resumes.
 *
 *   driver-app:///(app)/hue-guide?tour=lang_tu_duc&lang=vi
 *   driver-app:///(app)/hue-guide?tour=lang_tu_duc&room=hue-demo-1&listen=tourist   (demo recording)
 */

const VIOLET = '#8B5CF6'
const BG = ['#1B1530', '#121212'] as const
const TOURS: { id: TourId; label: string }[] = [
  { id: 'lang_tu_duc', label: 'Lăng Tự Đức' },
  { id: 'lang_khai_dinh', label: 'Lăng Khải Định' },
]

const LANG_LABEL = { vi: 'VI', en: 'EN', multi: 'Đa ngữ' } as const
const SPEAKING: Record<string, string> = { vi: 'Tiếng Việt', en: 'English', zh: '中文', fr: 'Français' }

// The iOS simulator runtime ships no Chinese font (zh captions rendered blank / as tofu), so the
// screen bundles Noto Sans SC (SIL Open Font License) for any text containing Han characters.
const HAN = /[\u4e00-\u9fff]/
const cjk = (text?: string | null) => (text && HAN.test(text) ? { fontFamily: 'NotoSansSC' } : null)

// Hidden for now: guessing the language of answers from caption text was wrong too often.
const SHOW_LANG_BADGE = false
const EN_WORDS = new Set(['the', 'and', 'of', 'to', 'is', 'was', 'you', 'we', 'in', 'it', 'his', 'he', 'a', 'this', 'are', 'for', 'with', 'here', 'what', 'your', 'i'])

type Credit = { tour: string; stop: string; author: string; license: string }

function Wave({ active }: { active: boolean }) {
  const bars = useRef([0, 1, 2, 3, 4].map(() => new Animated.Value(0.3))).current
  useEffect(() => {
    const loops = bars.map((v, i) =>
      Animated.loop(
        Animated.sequence([
          Animated.timing(v, { toValue: 1, duration: 260 + i * 70, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
          Animated.timing(v, { toValue: 0.3, duration: 260 + i * 70, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
        ]),
      ),
    )
    if (active) loops.forEach((l) => l.start())
    else bars.forEach((v) => v.setValue(0.3))
    return () => loops.forEach((l) => l.stop())
  }, [active, bars])
  return (
    <View style={styles.wave}>
      {bars.map((v, i) => (
        <Animated.View key={i} style={[styles.waveBar, { transform: [{ scaleY: v }] }]} />
      ))}
    </View>
  )
}

export default function HueGuideScreen() {
  const params = useLocalSearchParams<{ tour?: string; lang?: string; room?: string; listen?: string }>()
  const insets = useSafeAreaInsets()
  useFonts({ NotoSansSC: require('../../assets/fonts/NotoSansSC-Regular.otf') })
  const [tour, setTour] = useState<TourId>(params.tour === 'lang_khai_dinh' ? 'lang_khai_dinh' : 'lang_tu_duc')
  const [lang, setLang] = useState<NarrationLang>(
    params.lang === 'en' || params.lang === 'multi' ? params.lang : 'vi',
  )
  const [credits, setCredits] = useState<Credit[]>([])
  // the screen stays mounted between deep links: follow the link's tour/lang each time
  useEffect(() => {
    if (params.tour === 'lang_tu_duc' || params.tour === 'lang_khai_dinh') setTour(params.tour)
    if (params.lang === 'vi' || params.lang === 'en' || params.lang === 'multi') setLang(params.lang)
  }, [params.tour, params.lang, params.room])
  const captionRef = useRef<ScrollView>(null)
  // A link that names a room (demo recording) decides tour and lang directly: the state above only
  // catches up one render later, and the room would be created with the previous link's lang.
  const linkTour = params.tour === 'lang_tu_duc' || params.tour === 'lang_khai_dinh' ? params.tour : null
  const linkLang = params.lang === 'vi' || params.lang === 'en' || params.lang === 'multi' ? params.lang : null
  const g = useHueGuide({
    tour: params.room && linkTour ? linkTour : tour,
    lang: params.room && linkLang ? linkLang : lang,
    room: params.room,
    listen: params.listen,
  })
  const st = g.state

  useEffect(() => {
    fetch(`${HUE_GUIDE_URL}/photos/credits.json`)
      .then((r) => r.json())
      .then(setCredits)
      .catch(() => {})
  }, [])

  const stopId = st?.stop_id ?? st?.stop_ids?.[st?.stop_index ?? 0]
  const credit = credits.find((c) => c.tour === tour && c.stop === stopId)
  const total = st?.stops.length ?? 0
  const idx = st?.stop_index ?? 0
  const caption = g.guideLine?.text || st?.speaking || ''
  // Badge language: a narration line carries its language in the tour state; an answer is classified
  // by its text (an English line with names like "Tự Đức" must not count as Vietnamese).
  const captionLang = (() => {
    if (!caption) return null
    if (HAN.test(caption)) return 'zh'
    if (st?.speaking && st.speaking_lang && st.speaking.startsWith(caption.slice(0, 16))) return st.speaking_lang
    const words = caption.toLowerCase().split(/\s+/)
    const english = words.filter((w) => EN_WORDS.has(w.replace(/[^a-z']/g, ''))).length
    const viMarks = (caption.match(/[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]/gi) ?? []).length
    return english >= 2 && english * 2 >= viMarks / 2 ? 'en' : viMarks >= 3 ? 'vi' : 'en'
  })()
  const asking = g.question && Date.now() - g.question.at < 20000 ? g.question : null

  const switchLang = (l: NarrationLang) => {
    setLang(l)
    void g.command({ cmd: 'lang', lang: l })
  }

  return (
    <LinearGradient colors={BG} style={{ flex: 1 }}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 8, paddingBottom: insets.bottom + 24 }}>
        {/* header */}
        <View style={styles.header}>
          <Pressable onPress={() => router.back()} style={styles.back} hitSlop={10}>
            <Text style={styles.backText}>‹</Text>
          </Pressable>
          <View style={{ flex: 1 }}>
            <Text style={styles.title} numberOfLines={1}>Thuyết minh Huế</Text>
            <Text style={styles.subtitle}>Hương · hướng dẫn viên AI</Text>
          </View>
          <View style={styles.langPill}>
            {(['vi', 'en', 'multi'] as const).map((l) => (
              <Pressable key={l} onPress={() => switchLang(l)} style={[styles.langBtn, lang === l && styles.langOn]}>
                <Text style={[styles.langText, lang === l && { color: '#fff' }]}>{LANG_LABEL[l]}</Text>
              </Pressable>
            ))}
          </View>
        </View>

        {/* tour switch */}
        <View style={styles.segment}>
          {TOURS.map((t) => (
            <Pressable key={t.id} onPress={() => setTour(t.id)} style={[styles.segBtn, tour === t.id && styles.segOn]}>
              <Text style={[styles.segText, tour === t.id && { color: '#fff' }]}>{t.label}</Text>
            </Pressable>
          ))}
        </View>

        {/* hero photo */}
        <View style={styles.hero}>
          {stopId ? (
            <Image source={{ uri: `${HUE_GUIDE_URL}/photos/${tour}/${stopId}.jpg` }} style={StyleSheet.absoluteFill} />
          ) : null}
          <LinearGradient colors={['transparent', 'rgba(10,8,18,0.92)']} style={StyleSheet.absoluteFill} />
          <View style={styles.heroBottom}>
            <View style={styles.chip}>
              <Text style={styles.chipText}>{total ? `Điểm ${idx + 1}/${total}` : 'Đang kết nối…'}</Text>
            </View>
            <Text style={styles.heroTitle} numberOfLines={2}>
              {st?.stop ?? st?.tour ?? ''}
            </Text>
            {credit ? (
              <Text style={styles.credit} numberOfLines={1}>
                Ảnh: {credit.author} · {credit.license} · Wikimedia Commons
              </Text>
            ) : null}
          </View>
          <View style={[styles.progress, { width: `${Math.round((st?.progress ?? 0) * 100)}%` }]} />
        </View>

        {/* live caption */}
        <View style={styles.card}>
          <View style={styles.guideRow}>
            <LinearGradient colors={['#7C3AED', '#A855F7']} style={styles.avatar}>
              <Text style={styles.avatarText}>H</Text>
            </LinearGradient>
            <Text style={styles.guideName}>Hương</Text>
            {SHOW_LANG_BADGE && captionLang && st?.lang === 'multi' ? (
              <View style={styles.langBadge}>
                <Text style={[styles.langBadgeText, cjk(SPEAKING[captionLang])]}>{SPEAKING[captionLang]}</Text>
              </View>
            ) : null}
            <View style={{ flex: 1 }} />
            <Wave active={g.guideSpeaking} />
            <Pressable style={styles.round} onPress={() => void g.command({ cmd: st?.paused ? 'resume' : 'pause' })}>
              <Text style={styles.roundText}>{st?.paused ? '▶︎' : '❚❚'}</Text>
            </Pressable>
            <Pressable style={styles.round} onPress={() => void g.command({ cmd: 'skip' })}>
              <Text style={styles.roundText}>⏭</Text>
            </Pressable>
          </View>
          <ScrollView
            style={styles.captionBox}
            ref={captionRef}
            onContentSizeChange={() => captionRef.current?.scrollToEnd({ animated: true })}
            showsVerticalScrollIndicator={false}
          >
            <Text style={[styles.caption, cjk(caption)]}>{caption || (g.status === 'connected' ? '…' : 'Đang mời Hương vào đoàn…')}</Text>
          </ScrollView>
          {/* one fixed slot: the visitor's words, else the walking note */}
          <View style={styles.noteSlot}>
            {asking ? (
              <View style={styles.question}>
                <Text style={[styles.questionText, cjk(asking.text)]} numberOfLines={2}>
                  <Text style={styles.questionLabel}>Khách: </Text>
                  {asking.text}
                </Text>
              </View>
            ) : st?.waiting_arrival ? (
              <View style={styles.walk}>
                <Text style={styles.walkText} numberOfLines={2}>
                  🚶 Đang đi tới {st.stops[idx]} — tới nơi Hương kể tiếp
                </Text>
              </View>
            ) : null}
          </View>
        </View>

        {/* map */}
        <View style={styles.mapCard}>
          {st?.coords?.length ? (
            <HueGuideMap coords={st.coords} legs={st.legs} current={idx} visited={st.visited ?? []} position={g.position} />
          ) : null}
        </View>

        {/* stops */}
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.stops}>
          {(st?.stops ?? []).map((name, i) => (
            <Pressable
              key={name}
              onPress={() => void g.command({ cmd: 'goto', stop: st?.stop_ids[i] })}
              style={[styles.stop, i === idx && styles.stopOn, st?.visited?.includes(i) && i !== idx && styles.stopDone]}
            >
              <Text style={[styles.stopN, i === idx && { color: '#fff' }]}>{i + 1}</Text>
              <Text style={[styles.stopName, i === idx && { color: '#fff' }]} numberOfLines={2}>
                {name}
              </Text>
            </Pressable>
          ))}
        </ScrollView>

        {g.error ? <Text style={styles.error}>Lỗi kết nối: {g.error}</Text> : null}
      </ScrollView>
    </LinearGradient>
  )
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 16, gap: 12 },
  back: { width: 40, height: 40, borderRadius: 20, backgroundColor: 'rgba(255,255,255,0.08)', alignItems: 'center', justifyContent: 'center' },
  backText: { color: '#fff', fontSize: 28, lineHeight: 30, marginTop: -2 },
  title: { color: '#fff', fontSize: 20, fontWeight: '800' },
  subtitle: { color: '#B9A8F5', fontSize: 13, marginTop: 2 },
  langPill: { flexDirection: 'row', backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: 18, padding: 3 },
  langBtn: { paddingHorizontal: 8, paddingVertical: 6, borderRadius: 15 },
  langOn: { backgroundColor: VIOLET },
  langText: { color: '#A39CB8', fontWeight: '700', fontSize: 11 },
  segment: { flexDirection: 'row', marginHorizontal: 16, marginTop: 12, backgroundColor: 'rgba(255,255,255,0.06)', borderRadius: 14, padding: 4 },
  segBtn: { flex: 1, paddingVertical: 9, borderRadius: 11, alignItems: 'center' },
  segOn: { backgroundColor: '#2A2438' },
  segText: { color: '#A39CB8', fontWeight: '700', fontSize: 14 },
  hero: { marginHorizontal: 16, marginTop: 12, height: 150, borderRadius: 22, overflow: 'hidden', backgroundColor: '#1E1A2A' },
  heroBottom: { position: 'absolute', left: 16, right: 16, bottom: 14 },
  chip: { alignSelf: 'flex-start', backgroundColor: 'rgba(139,92,246,0.9)', paddingHorizontal: 10, paddingVertical: 4, borderRadius: 10, marginBottom: 8 },
  chipText: { color: '#fff', fontWeight: '700', fontSize: 12 },
  heroTitle: { color: '#fff', fontSize: 21, fontWeight: '800' },
  credit: { color: 'rgba(255,255,255,0.55)', fontSize: 10, marginTop: 6 },
  progress: { position: 'absolute', left: 0, bottom: 0, height: 3, backgroundColor: VIOLET },
  card: { marginHorizontal: 16, marginTop: 12, paddingHorizontal: 16, paddingVertical: 14, borderRadius: 22, backgroundColor: '#2A2438' },
  guideRow: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 8 },
  round: { width: 34, height: 34, borderRadius: 17, backgroundColor: 'rgba(255,255,255,0.08)', alignItems: 'center', justifyContent: 'center' },
  roundText: { color: '#fff', fontSize: 13, fontWeight: '700' },
  avatar: { width: 34, height: 34, borderRadius: 17, alignItems: 'center', justifyContent: 'center' },
  avatarText: { color: '#fff', fontWeight: '800', fontSize: 16 },
  guideName: { color: '#fff', fontWeight: '700', fontSize: 15 },
  langBadge: { backgroundColor: 'rgba(139,92,246,0.25)', borderRadius: 8, paddingHorizontal: 8, paddingVertical: 3, marginRight: 'auto' },
  langBadgeText: { color: '#D8CCFF', fontSize: 11, fontWeight: '700' },
  wave: { flexDirection: 'row', alignItems: 'center', gap: 3, height: 22 },
  waveBar: { width: 4, height: 22, borderRadius: 2, backgroundColor: '#A855F7' },
  caption: { color: '#F2EEFF', fontSize: 17, lineHeight: 25 },
  captionBox: { height: 76 },
  noteSlot: { height: 56, marginTop: 8, justifyContent: 'center' },
  question: { alignSelf: 'flex-end', maxWidth: '92%', backgroundColor: VIOLET, borderRadius: 16, borderBottomRightRadius: 4, paddingHorizontal: 12, paddingVertical: 8 },
  questionLabel: { color: 'rgba(255,255,255,0.75)', fontSize: 11, fontWeight: '700', marginBottom: 3 },
  questionText: { color: '#fff', fontSize: 14, lineHeight: 19 },
  walk: { backgroundColor: 'rgba(37,99,235,0.18)', borderRadius: 12, padding: 10 },
  walkText: { color: '#BFD3FF', fontSize: 13 },
  mapCard: { marginHorizontal: 16, marginTop: 12, height: 190, borderRadius: 22, overflow: 'hidden', backgroundColor: '#1E1A2A' },
  stops: { paddingHorizontal: 16, paddingTop: 12, gap: 8 },
  stop: { width: 112, paddingHorizontal: 10, paddingVertical: 8, borderRadius: 14, backgroundColor: 'rgba(255,255,255,0.06)' },
  stopOn: { backgroundColor: VIOLET },
  stopDone: { opacity: 0.55 },
  stopN: { color: '#B9A8F5', fontWeight: '800', fontSize: 13 },
  stopName: { color: '#D8D2EA', fontSize: 12, marginTop: 4 },
  controls: { flexDirection: 'row', gap: 10, marginHorizontal: 16, marginTop: 16 },
  ctrl: { flex: 1, paddingVertical: 13, borderRadius: 16, backgroundColor: 'rgba(255,255,255,0.08)', alignItems: 'center' },
  ctrlText: { color: '#fff', fontWeight: '700', fontSize: 14 },
  hint: { color: '#8E87A6', fontSize: 12, textAlign: 'center', marginTop: 12, paddingHorizontal: 24 },
  error: { color: '#F87171', fontSize: 12, textAlign: 'center', marginTop: 8 },
})
