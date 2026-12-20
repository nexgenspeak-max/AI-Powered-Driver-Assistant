/**
 * True while the Huế guide screen is open. Czen's own driver session must not start then:
 * a pending nudge (useAutoConnectOnNudge) or the "Czen" wake word heard in Hương's voice opened
 * the driver assistant over the tour and unmounted it mid-recording.
 */
let active = false

export function setHueGuideActive(on: boolean): void {
  active = on
}

export function isHueGuideActive(): boolean {
  return active
}
