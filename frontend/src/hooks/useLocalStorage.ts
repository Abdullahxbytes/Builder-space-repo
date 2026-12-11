import { useCallback, useEffect, useState } from 'react';
import type { Dispatch, SetStateAction } from 'react';

function readStoredValue<T>(key: string, initialValue: T): T {
  if (typeof window === 'undefined') {
    return initialValue;
  }

  try {
    const storedValue = window.localStorage.getItem(key);
    return storedValue === null ? initialValue : JSON.parse(storedValue) as T;
  } catch {
    return initialValue;
  }
}

export function useLocalStorage<T>(key: string, initialValue: T): [T, Dispatch<SetStateAction<T>>] {
  const [stored, setStored] = useState(() => ({ key, value: readStoredValue(key, initialValue) }));

  if (stored.key !== key) {
    setStored({ key, value: readStoredValue(key, initialValue) });
  }

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }

    try {
      const serialized = JSON.stringify(stored.value);
      if (serialized === undefined) {
        window.localStorage.removeItem(stored.key);
      } else {
        window.localStorage.setItem(stored.key, serialized);
      }
    } catch {
      // Keep the current value in React state if browser storage is unavailable.
    }
  }, [stored]);

  const setValue: Dispatch<SetStateAction<T>> = useCallback((update) => {
    setStored((current) => {
      if (current.key !== key) {
        return current;
      }

      const value = typeof update === 'function' ? (update as (previous: T) => T)(current.value) : update;
      return Object.is(value, current.value) ? current : { key, value };
    });
  }, [key]);

  return [stored.value, setValue];
}
