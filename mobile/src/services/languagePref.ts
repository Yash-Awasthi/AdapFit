/**
 * The language the app writes in. Only languages the safety screening covers are
 * offered: a picker entry in a language where a red flag would not be recognised
 * is a safety hole dressed as a feature (plan m4.6).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';

export interface LanguageOption {
  code: 'en' | 'hi' | 'hinglish';
  label: string;
  note: string;
}

export const LANGUAGES: LanguageOption[] = [
  { code: 'en', label: 'English', note: 'Safety screening covered' },
  { code: 'hi', label: 'हिंदी', note: 'Safety screening covered' },
  { code: 'hinglish', label: 'Hinglish', note: 'Safety screening covered' },
];

const KEY = 'adapfit.language';

export async function loadLanguage(): Promise<LanguageOption> {
  const stored = await AsyncStorage.getItem(KEY);
  return LANGUAGES.find((l) => l.code === stored) ?? LANGUAGES[0];
}

export async function saveLanguage(code: LanguageOption['code']): Promise<void> {
  if (!LANGUAGES.some((l) => l.code === code)) {
    throw new Error(`${code} is not a language the safety screening covers`);
  }
  await AsyncStorage.setItem(KEY, code);
}
