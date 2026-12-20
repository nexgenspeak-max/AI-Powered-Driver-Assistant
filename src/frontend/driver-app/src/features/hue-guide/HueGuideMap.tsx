import { useMemo } from 'react'
import { StyleSheet, Text, View } from 'react-native'
import { Camera, GeoJSONSource, Layer, Map, Marker } from '@maplibre/maplibre-react-native'
import { GOONG_MAPS_KEY, DRIVER_COLOR, boundsFromPoints, type LngLat } from '../home/lib/mapConstants'

// Goong's satellite style (same key as Czen's map) seen at an angle: the tomb looks like the real place.
const SATELLITE_STYLE_URL = `https://tiles.goong.io/assets/goong_satellite.json?api_key=${GOONG_MAPS_KEY}`
const ZOOM = 17.3
const PITCH = 55
const BEARING = -25

/**
 * The tomb on Czen's own map stack (Goong + MapLibre), satellite imagery tilted in 3D: numbered stops
 * along the walking route, visited stops dimmed, the current one highlighted, the visitor's position.
 * The camera flies to the stop being told.
 */
type Props = {
  coords: LngLat[]
  /** walking route from the previous stop, per stop (real paths from OpenStreetMap); legs[0] = [] */
  legs?: LngLat[][]
  current: number
  visited: number[]
  position: { lat: number; lng: number } | null
}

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

export function HueGuideMap({ coords, legs, current, visited, position }: Props) {
  const key = JSON.stringify(coords)
  const valid = useMemo(() => coords.filter((c) => c[0] != null && c[1] != null), [key]) // eslint-disable-line react-hooks/exhaustive-deps
  const bounds = useMemo(() => boundsFromPoints(valid), [valid])
  const route = useMemo(
    () => ({
      type: 'Feature' as const,
      properties: {},
      // follow the real walkways when known, else straight lines between stops
      geometry: { type: 'LineString' as const, coordinates: legs?.some((l) => l.length > 1) ? legs.flat() : valid },
    }),
    [valid, legs],
  )
  if (!bounds) return <View style={styles.empty} />
  const focus = valid[Math.min(current, valid.length - 1)] ?? [(bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2]

  return (
    <View style={StyleSheet.absoluteFill}>
      <Map style={{ flex: 1 }} mapStyle={SATELLITE_STYLE_URL} logo={false} compass={false} attribution={false}>
        <Camera
          initialViewState={{ center: focus, zoom: ZOOM, pitch: PITCH, bearing: BEARING }}
          center={focus}
          zoom={ZOOM}
          pitch={PITCH}
          bearing={BEARING}
          duration={1800}
          easing="fly"
        />
        <GeoJSONSource id="tour-route" data={route}>
          <Layer
            id="tour-route-line"
            type="line"
            layout={{ 'line-cap': 'round', 'line-join': 'round' }}
            paint={{ 'line-color': '#C4B5FD', 'line-width': 4, 'line-opacity': 0.9, 'line-dasharray': [1.5, 1.2] }}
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
