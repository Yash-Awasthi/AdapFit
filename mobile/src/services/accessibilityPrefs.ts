/**
 * Accessibility preferences, stored on the device and mirrored to the account.
 *
 * The device copy is what the UI reads: a phone in a gym basement still honours
 * large text and a reduced-motion choice with no network. The server copy is
 * best effort — it is what another device picks up, and it must never block a
 * toggle from taking effect.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { getJson, postJson } from './http';

export interface AccessibilityPrefs {
  fontScale: number;
  highContrast: boolean;
  reducedMotion: boolean;
  largeTouchTargets: boolean;
  /** Movement limits, e.g. ["knee"]; the Today card and workout swaps read these. */
  limitations: string[];
}

export const DEFAULT_PREFS: AccessibilityPrefs = {
  fontScale: 1,
  highContrast: false,
  reducedMotion: false,
  largeTouchTargets: false,
  limitations: [],
};

const KEY = 'adapfit:accessibility';

let current: AccessibilityPrefs | null = null;
const listeners = new Set<(prefs: AccessibilityPrefs) => void>();

/** The last value read or written in this session; null until `loadPrefs` runs. */
export function cachedPrefs(): AccessibilityPrefs | null {
  return current;
}

export function subscribePrefs(listener: (prefs: AccessibilityPrefs) => void): () => void {
  listeners.add(listener);
  if (current) listener(current);
  return () => listeners.delete(listener);
}

function publish(prefs: AccessibilityPrefs) {
  current = prefs;
  for (const l of listeners) l(prefs);
}

function coerce(raw: unknown): AccessibilityPrefs {
  const value = (raw ?? {}) as Partial<AccessibilityPrefs>;
  const scale = Number(value.fontScale);
  return {
    fontScale: Number.isFinite(scale) && scale >= 0.85 && scale <= 1.5 ? scale : DEFAULT_PREFS.fontScale,
    highContrast: value.highContrast === true,
    reducedMotion: value.reducedMotion === true,
    largeTouchTargets: value.largeTouchTargets === true,
    limitations: Array.isArray(value.limitations) ? value.limitations.filter((l): l is string => typeof l === 'string') : [],
  };
}

export async function loadPrefs(userId?: string): Promise<AccessibilityPrefs> {
  let local: AccessibilityPrefs = DEFAULT_PREFS;
  try {
    const text = await AsyncStorage.getItem(KEY);
    if (text) local = coerce(JSON.parse(text));
  } catch {
    // A corrupt cache is not an error the user can act on; fall back to defaults.
  }
  publish(local);
  if (userId) {
    const remote = await getJson<any>(`/accessibility/preferences/${userId}`);
    if (remote && typeof remote === 'object' && !Array.isArray(remote)) {
      // The account copy wins only for keys it actually carries.
      const merged = coerce({ ...local, ...remote });
      publish(merged);
      await AsyncStorage.setItem(KEY, JSON.stringify(merged)).catch(() => {});
    }
  }
  return current ?? DEFAULT_PREFS;
}

export async function savePrefs(patch: Partial<AccessibilityPrefs>, userId?: string): Promise<AccessibilityPrefs> {
  const next = coerce({ ...(current ?? DEFAULT_PREFS), ...patch });
  publish(next);
  await AsyncStorage.setItem(KEY, JSON.stringify(next)).catch(() => {});
  if (userId) void postJson('/accessibility/preferences', { user_id: userId, preferences: next });
  return next;
}
