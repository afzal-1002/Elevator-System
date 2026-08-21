export const DEFAULT_MAP_CENTER = { latitude: 52.2297, longitude: 21.0122 };

export function googleEmbedUrl(latitude: number, longitude: number, zoom = 15) {
  return `https://maps.google.com/maps?q=${latitude},${longitude}&z=${zoom}&output=embed`;
}

export function googleDirectionsUrl(latitude: number, longitude: number) {
  return `https://www.google.com/maps/dir/?api=1&destination=${latitude},${longitude}`;
}
