import { useCallback, useEffect, useRef, useState } from 'react'
import * as Location from 'expo-location'
import { Room, RoomEvent, startAudioSession, stopAudioSession } from '../home/lib/livekitRuntime'
import { useVoiceSessionStore } from '../home/stores/voiceSessionStore'
import { setHueGuideActive } from './guideActive'

/**
 * Connects to a "Hương" tour room (hue-guide project, agent "hue-guide") and exposes what the
 * screen shows: tour progress, the line Hương is speaking, the visitor's last question.
 *
 * - token: GET {HUE_GUIDE_URL}/api/token (the hue-guide server creates the room + dispatches Hương)
 * - tour_state (data): progress published by the agent on every line
 * - lk.transcription (text streams): live captions of Hương and of the visitor
 * - visitor_location (data): this phone's GPS, so Hương tells each stop when the visitor gets there
 */

export const HUE_GUIDE_URL = process.env.EXPO_PUBLIC_HUE_GUIDE_URL ?? 'http://127.0.0.1:8790'

export type TourId = 'lang_tu_duc' | 'lang_khai_dinh'
export type NarrationLang = 'vi' | 'en' | 'multi'

export type TourState = {
  tour_id: TourId
  tour: string
  lang: NarrationLang
  stop_index: number
  stop_id: string | null
  stop: string | null
  stops: string[]
  stop_ids: string[]
  coords: [number, number][]
  legs?: [number, number][][]
  visited: number[]
  waiting_arrival: boolean
  gps: boolean
  speaking: string | null
  speaking_lang?: string | null
  progress: number
  finished: boolean
  paused: boolean
}

export type Caption = { from: 'guide' | 'visitor'; text: string; final: boolean; at: number }

type Options = {
  tour: TourId
  lang: NarrationLang
  /** join an existing room (the demo recording shares one room with the AI tourist) */
  room?: string
  /** identity Hương listens to; "tourist" while recording, so this phone only watches */
  listen?: string
}

const SEGMENT_FINAL_ATTR = 'lk.transcription_final'

// Each connect gets a generation number. Leaving the previous room is async and used to finish
// after the new room had started its audio session, so its stopAudioSession() silenced the new
// room (captions kept running, no sound). Only the latest room may stop the audio session.
let generation = 0

export function useHueGuide({ tour, lang, room: roomName, listen }: Options) {
  const [status, setStatus] = useState<'idle' | 'connecting' | 'connected' | 'error'>('idle')
  const [error, setError] = useState<string | null>(null)
  const [state, setState] = useState<TourState | null>(null)
  const [guideLine, setGuideLine] = useState<Caption | null>(null)
  const [question, setQuestion] = useState<Caption | null>(null)
  const [position, setPosition] = useState<{ lat: number; lng: number } | null>(null)
  const [guideSpeaking, setGuideSpeaking] = useState(false)
  const roomRef = useRef<Room | null>(null)
  const watchRef = useRef<Location.LocationSubscription | null>(null)
  const viewer = !!listen

  const send = useCallback(async (topic: string, payload: object) => {
    const r = roomRef.current
    if (!r) return
    await r.localParticipant
      .publishData(new TextEncoder().encode(JSON.stringify(payload)), { reliable: true, topic })
      .catch(() => {})
  }, [])

  const command = useCallback((cmd: object) => send('tour_cmd', cmd), [send])

  // While this screen is open Czen's driver session stays closed (see guideActive.ts).
  useEffect(() => {
    setHueGuideActive(true)
    return () => setHueGuideActive(false)
  }, [])

  useEffect(() => {
    let cancelled = false
    const myGeneration = ++generation
    const r = new Room()
    roomRef.current = r

    const connect = async () => {
      setStatus('connecting')
      setError(null)
      setState(null) // a new room starts clean: no caption or progress left from the previous one
      setGuideLine(null)
      setQuestion(null)
      // One voice room at a time: close Czen's driver session if it is open.
      useVoiceSessionStore.getState().disconnect()
      try {
        // unique identity: two "viewer"s in one room kicked each other (DUPLICATE_IDENTITY)
        const who = `${viewer ? 'viewer' : 'visitor'}-${Math.random().toString(36).slice(2, 7)}`
        const q = new URLSearchParams({ tour, lang, identity: who })
        if (roomName) q.set('room', roomName)
        if (listen) q.set('listen', listen)
        const res = await fetch(`${HUE_GUIDE_URL}/api/token?${q.toString()}`)
        if (!res.ok) throw new Error(`token ${res.status}`)
        const { url, token } = (await res.json()) as { url: string; token: string }
        if (cancelled) return

        r.on(RoomEvent.DataReceived, (payload, _p, _k, topic) => {
          if (topic !== 'tour_state') return
          try {
            setState(JSON.parse(new TextDecoder().decode(payload)) as TourState)
          } catch {
            // ignore a malformed packet
          }
        })
        r.on(RoomEvent.ActiveSpeakersChanged, (speakers) => {
          setGuideSpeaking(speakers.some((s) => s.identity.startsWith('agent')))
        })
        r.on(RoomEvent.Disconnected, () => !cancelled && setStatus('idle'))

        r.registerTextStreamHandler('lk.transcription', async (reader, info) => {
          const from: Caption['from'] =
            info.identity === r.localParticipant.identity || info.identity === 'tourist' ? 'visitor' : 'guide'
          let text = ''
          for await (const chunk of reader) {
            text += chunk
            const cap = { from, text, final: false, at: Date.now() }
            if (from === 'guide') setGuideLine(cap)
            else setQuestion(cap)
          }
          const cap = { from, text, final: reader.info.attributes?.[SEGMENT_FINAL_ATTR] !== 'false', at: Date.now() }
          if (from === 'guide') setGuideLine(cap)
          else setQuestion(cap)
        })

        await startAudioSession()
        await r.connect(url, token)
        if (!viewer) await r.localParticipant.setMicrophoneEnabled(true)
        if (cancelled) return
        setStatus('connected')
      } catch (e) {
        if (cancelled) return
        setStatus('error')
        setError(e instanceof Error ? e.message : String(e))
      }
    }

    void connect()
    return () => {
      cancelled = true
      void r.disconnect().then(() => {
        if (myGeneration === generation) void stopAudioSession()
      })
      roomRef.current = null
    }
  }, [tour, lang, roomName, listen, viewer])

  // GPS → Hương (and the map dot). The simulator's location is set with `simctl location`.
  useEffect(() => {
    if (status !== 'connected') return
    let alive = true
    let last = ''
    let lastSent = 0
    const report = (lat: number, lng: number) => {
      const key = `${lat.toFixed(6)},${lng.toFixed(6)}`
      // Resend every 5 s even when standing still: a position sent before Hương joined the room
      // is lost, and she would never learn where the visitor is.
      if (key === last && Date.now() - lastSent < 5000) return
      if (key !== last) setPosition({ lat, lng })
      last = key
      lastSent = Date.now()
      void send('visitor_location', { lat, lng })
    }
    let poll: ReturnType<typeof setInterval> | null = null
    void (async () => {
      const perm = await Location.requestForegroundPermissionsAsync()
      if (!perm.granted || !alive) return
      watchRef.current = await Location.watchPositionAsync(
        { accuracy: Location.Accuracy.BestForNavigation, distanceInterval: 2, timeInterval: 1500 },
        (loc) => report(loc.coords.latitude, loc.coords.longitude),
      )
      // The watch only fired once for `simctl location set` moves in the simulator: poll as well.
      poll = setInterval(() => {
        Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High })
          .then((loc) => alive && report(loc.coords.latitude, loc.coords.longitude))
          .catch(() => {})
      }, 2000)
    })()
    return () => {
      alive = false
      if (poll) clearInterval(poll)
      watchRef.current?.remove()
      watchRef.current = null
    }
  }, [status, send])

  return { status, error, state, guideLine, question, position, guideSpeaking, command }
}
