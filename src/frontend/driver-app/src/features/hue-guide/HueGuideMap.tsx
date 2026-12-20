import { useMemo } from 'react'
import { StyleSheet, Text, View } from 'react-native'
import { Camera, GeoJSONSource, Layer, Map, Marker } from '@maplibre/maplibre-react-native'
import { GOONG_STYLE_URL, DRIVER_COLOR, boundsFromPoints, type LngLat } from '../home/lib/mapConstants'

/**
 * The tomb on Czen's own map (Goong style, MapLibre): numbered stops along the walking route,
 * visited stops dimmed, the current one highlighted, and the visitor's position.
 */
type Props = {
  coords: LngLat[]
  current: number
  visited: number[]
  position: { lat: number; lng: number } | null
}

const PAD = { top: 36, right: 36, bottom: 36, left: 36 }

function StopPin({ n, state }: { n: number; state: 'current' | 'visited' | 'next' }) {
  const bg = state === 'current' ? DRIVER_COLOR : state === 'visited' ? '#4B4560' : '#ffffff'
  const fg = state === 'next' ? '#2A2438' : '#ffffff'
  return (
    <View style={[styles.pin, { backgroundColor: bg, transform: [{ scale: state === 'current' ? 1.15 : 1 }] }]}>
      <Text style={[styles.pinText, { color: fg }]}>{n}</Text>
    </View>
  )
}

function VisitorDot() {
  return (
    <View style={styles.halo}>
      <View style={styles.dot} />
    </View>
  )
}

export function HueGuideMap({ coords, current, visited, position }: Props) {
  const key = JSON.stringify(coords)
  const valid = useMemo(() => coords.filter((c) => c[0] != null && c[1] != null), [key]) // eslint-disable-line react-hooks/exhaustive-deps
  const bounds = useMemo(() => boundsFromPoints(valid), [valid])
  const route = useMemo(
    () => ({
      type: 'Feature' as const,
      properties: {},
      geometry: { type: 'LineString' as const, coordinates: valid },
    }),
    [valid],
  )
  if (!bounds) return <View style={styles.empty} />

  return (
    <View style={StyleSheet.absoluteFill}>
      <Map style={{ flex: 1 }} mapStyle={GOONG_STYLE_URL} logo={false} compass={false} attribution={false}>
        <Camera initialViewState={{ bounds, padding: PAD }} bounds={bounds} padding={PAD} duration={600} easing="ease" />
        <GeoJSONSource id="tour-route" data={route}>
          <Layer
            id="tour-route-line"
            type="line"
            layout={{ 'line-cap': 'round', 'line-join': 'round' }}
            paint={{ 'line-color': DRIVER_COLOR, 'line-width': 3, 'line-opacity': 0.7, 'line-dasharray': [1.5, 1.5] }}
          />
        </GeoJSONSource>
        {valid.map((c, i) => (
          <Marker key={`stop-${i}`} id={`stop-${i}`} lngLat={c} anchor="center">
            <StopPin n={i + 1} state={i === current ? 'current' : visited.includes(i) ? 'visited' : 'next'} />
          </Marker>
        ))}
        {position && (
          <Marker id="visitor" lngLat={[position.lng, position.lat]} anchor="center">
            <VisitorDot />
          </Marker>
        )}
      </Map>
    </View>
  )
}

const styles = StyleSheet.create({
  empty: { ...StyleSheet.absoluteFillObject, backgroundColor: '#1E1A2A' },
  pin: {
    width: 26,
    height: 26,
    borderRadius: 13,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 2,
    borderColor: '#ffffff',
    shadowColor: '#000',
    shadowOpacity: 0.35,
    shadowRadius: 4,
    shadowOffset: { width: 0, height: 2 },
  },
  pinText: { fontSize: 12, fontWeight: '800' },
  halo: {
    width: 30,
    height: 30,
    borderRadius: 15,
    backgroundColor: 'rgba(37,99,235,0.25)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  dot: { width: 14, height: 14, borderRadius: 7, backgroundColor: '#2563EB', borderWidth: 2.5, borderColor: '#ffffff' },
})
