import { useEffect, useRef, useState } from 'react'
import { Animated, Easing, Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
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
  const [tour, setTour] = useState<TourId>(params.tour === 'lang_khai_dinh' ? 'lang_khai_dinh' : 'lang_tu_duc')
  const [lang, setLang] = useState<NarrationLang>(params.lang === 'en' ? 'en' : 'vi')
  const [credits, setCredits] = useState<Credit[]>([])
  const g = useHueGuide({ tour, lang, room: params.room, listen: params.listen })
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
            <Text style={styles.title}>Thuyết minh Huế</Text>
            <Text style={styles.subtitle}>Hương · hướng dẫn viên AI</Text>
          </View>
          <View style={styles.langPill}>
            {(['vi', 'en'] as const).map((l) => (
              <Pressable key={l} onPress={() => switchLang(l)} style={[styles.langBtn, lang === l && styles.langOn]}>
                <Text style={[styles.langText, lang === l && { color: '#fff' }]}>{l.toUpperCase()}</Text>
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
            <Wave active={g.guideSpeaking} />
          </View>
          <Text style={styles.caption}>{caption || (g.status === 'connected' ? '…' : 'Đang mời Hương vào đoàn…')}</Text>
          {asking ? (
            <View style={styles.question}>
              <Text style={styles.questionLabel}>Khách hỏi</Text>
              <Text style={styles.questionText}>{asking.text}</Text>
            </View>
          ) : null}
          {st?.waiting_arrival ? (
            <View style={styles.walk}>
              <Text style={styles.walkText}>
                🚶 Đang đi tới {st.stops[idx]} — Hương sẽ kể tiếp khi bạn tới nơi
              </Text>
            </View>
          ) : null}
        </View>

        {/* map */}
        <View style={styles.mapCard}>
          {st?.coords?.length ? (
            <HueGuideMap coords={st.coords} current={idx} visited={st.visited ?? []} position={g.position} />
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

        {/* controls */}
        <View style={styles.controls}>
          <Pressable
            style={styles.ctrl}
            onPress={() => void g.command({ cmd: st?.paused ? 'resume' : 'pause' })}
          >
            <Text style={styles.ctrlText}>{st?.paused ? '▶︎  Tiếp tục' : '❚❚  Tạm dừng'}</Text>
          </Pressable>
          <Pressable style={styles.ctrl} onPress={() => void g.command({ cmd: 'skip' })}>
            <Text style={styles.ctrlText}>Điểm tiếp ›</Text>
          </Pressable>
        </View>
        <Text style={styles.hint}>
          {params.listen
            ? 'Chế độ quay demo: khách AI đặt câu hỏi'
            : 'Cứ hỏi Hương bất cứ lúc nào — tiếng Việt, English, Français, 中文'}
        </Text>
        {g.error ? <Text style={styles.error}>Lỗi kết nối: {g.error}</Text> : null}
      </ScrollView>
    </LinearGradient>
  )
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 16, gap: 12 },
  back: { width: 40, height: 40, borderRadius: 20, backgroundColor: 'rgba(255,255,255,0.08)', alignItems: 'center', justifyContent: 'center' },
  backText: { color: '#fff', fontSize: 28, lineHeight: 30, marginTop: -2 },
  title: { color: '#fff', fontSize: 22, fontWeight: '800' },
  subtitle: { color: '#B9A8F5', fontSize: 13, marginTop: 2 },
  langPill: { flexDirection: 'row', backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: 18, padding: 3 },
  langBtn: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: 15 },
  langOn: { backgroundColor: VIOLET },
  langText: { color: '#A39CB8', fontWeight: '700', fontSize: 12 },
  segment: { flexDirection: 'row', marginHorizontal: 16, marginTop: 14, backgroundColor: 'rgba(255,255,255,0.06)', borderRadius: 14, padding: 4 },
  segBtn: { flex: 1, paddingVertical: 9, borderRadius: 11, alignItems: 'center' },
  segOn: { backgroundColor: '#2A2438' },
  segText: { color: '#A39CB8', fontWeight: '700', fontSize: 14 },
  hero: { marginHorizontal: 16, marginTop: 14, height: 230, borderRadius: 22, overflow: 'hidden', backgroundColor: '#1E1A2A' },
  heroBottom: { position: 'absolute', left: 16, right: 16, bottom: 14 },
  chip: { alignSelf: 'flex-start', backgroundColor: 'rgba(139,92,246,0.9)', paddingHorizontal: 10, paddingVertical: 4, borderRadius: 10, marginBottom: 8 },
  chipText: { color: '#fff', fontWeight: '700', fontSize: 12 },
  heroTitle: { color: '#fff', fontSize: 24, fontWeight: '800' },
  credit: { color: 'rgba(255,255,255,0.55)', fontSize: 10, marginTop: 6 },
  progress: { position: 'absolute', left: 0, bottom: 0, height: 3, backgroundColor: VIOLET },
  card: { marginHorizontal: 16, marginTop: 14, padding: 16, borderRadius: 22, backgroundColor: '#2A2438' },
  guideRow: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 10 },
  avatar: { width: 34, height: 34, borderRadius: 17, alignItems: 'center', justifyContent: 'center' },
  avatarText: { color: '#fff', fontWeight: '800', fontSize: 16 },
  guideName: { color: '#fff', fontWeight: '700', fontSize: 15, flex: 1 },
  wave: { flexDirection: 'row', alignItems: 'center', gap: 3, height: 22 },
  waveBar: { width: 4, height: 22, borderRadius: 2, backgroundColor: '#A855F7' },
  caption: { color: '#F2EEFF', fontSize: 17, lineHeight: 25 },
  question: { marginTop: 14, alignSelf: 'flex-end', maxWidth: '88%', backgroundColor: VIOLET, borderRadius: 16, borderBottomRightRadius: 4, padding: 12 },
  questionLabel: { color: 'rgba(255,255,255,0.75)', fontSize: 11, fontWeight: '700', marginBottom: 3 },
  questionText: { color: '#fff', fontSize: 15, lineHeight: 21 },
  walk: { marginTop: 14, backgroundColor: 'rgba(37,99,235,0.18)', borderRadius: 12, padding: 10 },
  walkText: { color: '#BFD3FF', fontSize: 13 },
  mapCard: { marginHorizontal: 16, marginTop: 14, height: 200, borderRadius: 22, overflow: 'hidden', backgroundColor: '#1E1A2A' },
  stops: { paddingHorizontal: 16, paddingTop: 14, gap: 8 },
  stop: { width: 116, padding: 10, borderRadius: 14, backgroundColor: 'rgba(255,255,255,0.06)' },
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
