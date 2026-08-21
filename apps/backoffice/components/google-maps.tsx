"use client";

import { googleEmbedUrl } from "@/lib/maps";

export function GoogleEmbedMap({
  latitude,
  longitude,
  zoom = 15,
  title = "Google Map",
  className,
}: {
  latitude: number;
  longitude: number;
  zoom?: number;
  title?: string;
  className?: string;
}) {
  return (
    <iframe
      title={title}
      src={googleEmbedUrl(latitude, longitude, zoom)}
      className={className ?? "h-full w-full"}
      style={{ border: 0 }}
      loading="lazy"
      referrerPolicy="no-referrer-when-downgrade"
      allowFullScreen
    />
  );
}

export function LocationMap({ latitude, longitude }: { latitude: number; longitude: number }) {
  return (
    <div className="h-64 w-full overflow-hidden border border-[var(--line)]">
      <GoogleEmbedMap latitude={latitude} longitude={longitude} zoom={16} title="Location" />
    </div>
  );
}
