/**
 * Settings: appearance, notification preferences, password, privacy and data export.
 */

import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  Switch,
  StyleSheet,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { useTheme, type AccentName } from '../../src/services/theme';
import { NotificationSetup } from '../../src/components/NotificationSetup';
import { ChangePassword } from '../../src/components/ChangePassword';
import { LANGUAGES, loadLanguage, saveLanguage, type LanguageOption } from '../../src/services/languagePref';

export default function SettingsScreen() {
  const router = useRouter();
  const { theme, isDark, toggle, accent, setAccent, accents } = useTheme();
  const [language, setLanguage] = useState<LanguageOption['code']>('en');
  useEffect(() => {
    loadLanguage().then((option) => setLanguage(option.code));
  }, []);

  async function pickLanguage(code: LanguageOption['code']) {
    Haptics.selectionAsync();
    setLanguage(code);
    await saveLanguage(code);
  }

  function toggleDarkMode() {
    Haptics.selectionAsync();
    toggle();
  }

  function pickAccent(name: AccentName) {
    Haptics.selectionAsync();
    setAccent(name);
  }

  const s = makeStyles(theme);

  return (
    <ScrollView style={s.container} contentContainerStyle={{ paddingBottom: 100 }}>
      <Text style={s.title}>Settings</Text>

      {/* Appearance */}
      <View style={s.section}>
        <Text style={s.sectionTitle}>Appearance</Text>
        <View style={s.card}>
          {isDark ? <Ionicons name="moon-outline" size={20} color={theme.primaryLight} /> : <Ionicons name="sunny-outline" size={20} color={theme.warning} />}
          <View style={s.cardContent}>
            <Text style={s.cardTitle}>Dark Mode</Text>
            <Text style={s.cardDesc}>{isDark ? 'On — easier in low light' : 'Off — bright surroundings'}</Text>
          </View>
          <Switch
            value={isDark}
            onValueChange={toggleDarkMode}
            trackColor={{ false: theme.border, true: theme.primary }}
            thumbColor="#fff"
          />
        </View>
        <View style={[s.card, { flexDirection: 'column', alignItems: 'stretch' }]}>
          <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 12 }}>
            <Ionicons name="color-palette-outline" size={20} color={theme.primaryLight} />
            <View style={s.cardContent}>
              <Text style={s.cardTitle}>Accent Color</Text>
              <Text style={s.cardDesc}>Choose the app's highlight color</Text>
            </View>
          </View>
          <View style={{ flexDirection: 'row', gap: 12, paddingLeft: 4 }}>
            {(Object.keys(accents) as AccentName[]).map((name) => (
              <TouchableOpacity
                key={name}
                onPress={() => pickAccent(name)}
                accessibilityRole="radio"
                accessibilityLabel={`${name} accent`}
                accessibilityState={{ selected: accent === name }}
                style={[
                  s.swatch,
                  { backgroundColor: accents[name].primary },
                  accent === name && { borderWidth: 3, borderColor: theme.text },
                ]}
              />
            ))}
          </View>
        </View>
      </View>

      {/* Language: only the languages the safety screening covers */}
      <View style={s.section}>
        <Text style={s.sectionTitle}>Language</Text>
        <View style={[s.card, { flexDirection: 'column', alignItems: 'stretch' }]}>
          <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 12 }}>
            <Ionicons name="language-outline" size={20} color={theme.primaryLight} />
            <View style={s.cardContent}>
              <Text style={s.cardTitle}>What the coach writes in</Text>
              <Text style={s.cardDesc}>
                Only languages where an emergency phrase is recognised are listed.
              </Text>
            </View>
          </View>
          <View style={{ flexDirection: 'row', gap: 8, paddingLeft: 4, flexWrap: 'wrap' }}>
            {LANGUAGES.map((option) => (
              <TouchableOpacity
                key={option.code}
                onPress={() => pickLanguage(option.code)}
                accessibilityRole="radio"
                accessibilityLabel={`${option.label}, ${option.note}`}
                accessibilityState={{ selected: language === option.code }}
                style={{
                  paddingHorizontal: 14,
                  paddingVertical: 10,
                  borderRadius: 999,
                  backgroundColor: language === option.code ? theme.primary : theme.surface,
                }}
              >
                <Text style={{ color: language === option.code ? '#fff' : theme.text, fontWeight: '600' }}>
                  {option.label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      </View>

      {/* Notifications */}
      <View style={s.section}>
        <Text style={s.sectionTitle}>Notifications</Text>
        <NotificationSetup />
      </View>

      {/* Privacy and data */}
      <View style={s.section}>
        <Text style={s.sectionTitle}>Privacy & Data</Text>
        <ChangePassword />
        <TouchableOpacity style={s.exportBtn} onPress={() => router.push('/privacy' as any)}>
          <Ionicons name="shield-outline" size={18} color={theme.success} />
          <Text style={s.exportText}>Consent, sign out, delete account</Text>
          <Ionicons name="chevron-forward" size={16} color={theme.textMuted} />
        </TouchableOpacity>
        <TouchableOpacity style={s.exportBtn} onPress={() => router.push('/data-export' as any)}>
          <Ionicons name="download-outline" size={18} color={theme.primary} />
          <Text style={s.exportText}>Export my data</Text>
          <Ionicons name="chevron-forward" size={16} color={theme.textMuted} />
        </TouchableOpacity>
      </View>

      {/* App Info */}
      <View style={s.section}>
        <Text style={s.sectionTitle}>About</Text>
        <View style={s.card}>
          <Ionicons name="globe-outline" size={20} color={theme.primaryLight} />
          <View style={s.cardContent}>
            <Text style={s.cardTitle}>AdapFit v2.0.0</Text>
            <Text style={s.cardDesc}>AI-Powered Adaptive Fitness Engine</Text>
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

function makeStyles(theme: ReturnType<typeof useTheme>['theme']) {
  return StyleSheet.create({
    container: { flex: 1, backgroundColor: theme.background, padding: 20 },
    title: { fontSize: 28, fontWeight: '700', color: theme.text, marginTop: 104, marginBottom: 24 },
    section: { marginBottom: 24 },
    sectionTitle: { fontSize: 14, fontWeight: '600', color: theme.textMuted, marginBottom: 8, textTransform: 'uppercase' },
    card: {
      flexDirection: 'row',
      alignItems: 'center',
      backgroundColor: theme.surface,
      borderRadius: 12,
      padding: 14,
      marginBottom: 8,
    },
    cardContent: { flex: 1, marginLeft: 12 },
    cardTitle: { fontSize: 14, fontWeight: '600', color: theme.text },
    cardDesc: { fontSize: 12, color: theme.textMuted, marginTop: 2 },
    actionBtn: { padding: 8 },
    copyBtn: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
      padding: 8,
    },
    copyText: { fontSize: 12, color: theme.primaryLight, fontWeight: '600' },
    exportBtn: {
      flexDirection: 'row',
      alignItems: 'center',
      backgroundColor: theme.surface,
      borderRadius: 12,
      padding: 14,
      marginBottom: 8,
    },
    exportText: { flex: 1, marginLeft: 12, fontSize: 14, color: theme.text, fontWeight: '500' },
    swatch: { width: 36, height: 36, borderRadius: 18 },
  });
}
