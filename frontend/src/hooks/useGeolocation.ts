import { useCallback, useRef, useState } from 'react';
import type { LocationSuggestion, ZoneId } from '../types/api';

interface LocationState {
  zone_id: ZoneId | null;
  lat: number | null;
  lng: number | null;
  location_label: string | null;
  status: 'idle' | 'locating' | 'granted' | 'selected' | 'fallback';
}

export function useGeolocation() {
  const [location, setLocation] = useState<LocationState>({
    zone_id: 'G_SECTORS',
    lat: null,
    lng: null,
    location_label: null,
    status: 'idle',
  });
  const latestRequest = useRef(0);

  const requestLocation = useCallback(() => {
    const request = ++latestRequest.current;
    const fallBack = () => {
      if (request === latestRequest.current) {
        setLocation((current) => {
          if (current.lat !== null && current.lng !== null) {
            return { ...current, status: current.location_label ? 'selected' : 'granted' };
          }
          return { ...current, status: 'fallback' };
        });
      }
    };

    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      fallBack();
      return;
    }

    setLocation((current) => ({ ...current, status: 'locating' }));
    try {
      navigator.geolocation.getCurrentPosition(
        ({ coords }) => {
          if (request === latestRequest.current) {
            setLocation({ zone_id: null, lat: coords.latitude, lng: coords.longitude, location_label: null, status: 'granted' });
          }
        },
        fallBack,
        { enableHighAccuracy: false, timeout: 5000, maximumAge: 60000 },
      );
    } catch {
      fallBack();
    }
  }, []);

  const selectManualZone = useCallback((zoneId: ZoneId) => {
    latestRequest.current += 1;
    setLocation({ zone_id: zoneId, lat: null, lng: null, location_label: null, status: 'idle' });
  }, []);

  const selectArea = useCallback((area: LocationSuggestion) => {
    latestRequest.current += 1;
    setLocation({
      zone_id: null,
      lat: area.lat,
      lng: area.lng,
      location_label: area.label,
      status: 'selected',
    });
  }, []);

  return { ...location, requestLocation, selectManualZone, selectArea };
}
