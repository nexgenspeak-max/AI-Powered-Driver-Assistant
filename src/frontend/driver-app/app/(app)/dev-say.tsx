import { useEffect } from 'react'
import { LogBox } from 'react-native'
import { router, useLocalSearchParams } from 'expo-router'
import { useVoiceSessionStore } from '../../src/features/home/stores/voiceSessionStore'
import { useAssistantChatStore } from '../../src/features/home/stores/assistantChatStore'
import { queryClient } from '../../src/providers/QueryProvider'
import type { Driver } from '../../src/types'

/**
 * DEV-only: send one chat line to Czen through the exact path the composer
 * uses (lk.chat on the live voice session), so demo/QA scripts can ask
 * Vietnamese questions with diacritics — the simulator's HID typing can't.
 *   xcrun simctl openurl booted "driver-app:///(app)/dev-say?text=<urlencoded>"
 * The chat overlay sits above the tab screens, so this empty hidden tab is
 * never seen; it navigates back to the previous tab right away.
 */
export default function DevSayScreen() {
  const { text, logbox, clear, open } = useLocalSearchParams<{
    text?: string
    logbox?: string
    clear?: string
    open?: string
  }>()

  useEffect(() => {
    // Screen recordings: hide the dev warning toast (logbox=off).
    if (__DEV__ && logbox === 'off') LogBox.ignoreAllLogs(true)
    // Fresh chat for a new take (clear=1).
    if (__DEV__ && clear === '1') useAssistantChatStore.setState({ chats: [] })
    // Open a Czen session the way the tab button does (open=1), for run/demo-auto.mjs
    // when the previous session closed on silence.
    if (__DEV__ && open === '1') {
      const voice = useVoiceSessionStore.getState()
      const driver = queryClient.getQueryData<Driver>(['me'])
      if (driver?.phone && voice.status !== 'connected' && voice.status !== 'connecting') {
        useAssistantChatStore.getState().openPanel()
        void voice.connect(driver.phone)
      }
    }
    const line = (Array.isArray(text) ? text[0] : text)?.trim()
    if (__DEV__ && line) {
      const voice = useVoiceSessionStore.getState()
      const chat = useAssistantChatStore.getState()
      if (voice.status === 'connected') {
        chat.upsertStreamingMessage('me', line, true)
        void voice.sendText(line)
      } else {
        chat.addUserMessage(line)
      }
    }
    if (router.canGoBack()) router.back()
    else router.replace('/(app)')
  }, [text, logbox, clear, open])

  return null
}
