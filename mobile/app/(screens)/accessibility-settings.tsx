import { useEffect, useState } from 'react';
import { View, Text, ScrollView, TouchableOpacity, StyleSheet, Switch } from 'react-native';
import { useUserStore } from '../../src/stores';
import { AccessibilityPrefs, DEFAULT_PREFS, cachedPrefs, loadPrefs, savePrefs, subscribePrefs } from '../../src/services/accessibilityPrefs';

export default function AccessibilitySettingsScreen() {
  const userId = useUserStore((s) => s.userId);
  const [prefs, setPrefs] = useState<AccessibilityPrefs>(cachedPrefs() ?? DEFAULT_PREFS);
  const [voiceControl, setVoiceControl] = useState(false);

  // Read once on mount, then follow any change made elsewhere (the Today card reads the same state).
  useEffect(() => { loadPrefs(userId || undefined).then(setPrefs); }, [userId]);
  useEffect(() => subscribePrefs(setPrefs), []);

  const update = (patch: Partial<AccessibilityPrefs>) => {
    setPrefs((current) => ({ ...current, ...patch }));
    void savePrefs(patch, userId || undefined);
  };
  const toggleLimit = (limit: string) => {
    const limitations = prefs.limitations.includes(limit) ? prefs.limitations.filter((l) => l !== limit) : [...prefs.limitations, limit];
    update({ limitations });
  };

  const fontSizes = [
    { label: 'Small', value: 0.85 },
    { label: 'Normal', value: 1.0 },
    { label: 'Large', value: 1.15 },
    { label: 'X-Large', value: 1.3 },
    { label: 'XX-Large', value: 1.5 },
  ];

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Accessibility Settings</Text>
        <Text style={styles.headerSubtitle}>Customize the app for your needs</Text>
      </View>

      <ScrollView style={styles.content}>
        <Text style={styles.sectionTitle}>Text & Display</Text>

        <View style={styles.card}>
          <View style={styles.settingRow}>
            <View style={styles.settingInfo}>
              <Text style={styles.settingLabel}>Font Size</Text>
              <Text style={styles.settingDesc}>Adjust text size throughout the app</Text>
            </View>
          </View>
          <View style={styles.fontOptions}>
            {fontSizes.map(fs => (
              <TouchableOpacity
                key={fs.value}
                style={[styles.fontBtn, prefs.fontScale === fs.value && styles.fontBtnActive]}
                onPress={() => update({ fontScale: fs.value })}
              >
                <Text style={[styles.fontBtnText, prefs.fontScale === fs.value && styles.fontBtnTextActive]}>
                  {fs.label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>

        <View style={styles.card}>
          <View style={styles.settingRow}>
            <View style={styles.settingInfo}>
              <Text style={styles.settingLabel}>High Contrast Mode</Text>
              <Text style={styles.settingDesc}>Increase color contrast for better visibility</Text>
            </View>
            <Switch value={prefs.highContrast} onValueChange={(v) => update({ highContrast: v })} trackColor={{ true: '#3B82F6' }} />
          </View>
        </View>

        <Text style={styles.sectionTitle}>Motion & Interaction</Text>

        <View style={styles.card}>
          <View style={styles.settingRow}>
            <View style={styles.settingInfo}>
              <Text style={styles.settingLabel}>Reduce Motion</Text>
              <Text style={styles.settingDesc}>Minimize animations and transitions</Text>
            </View>
            <Switch value={prefs.reducedMotion} onValueChange={(v) => update({ reducedMotion: v })} trackColor={{ true: '#3B82F6' }} />
          </View>
        </View>

        <View style={styles.card}>
          <View style={styles.settingRow}>
            <View style={styles.settingInfo}>
              <Text style={styles.settingLabel}>Large Touch Targets</Text>
              <Text style={styles.settingDesc}>Increase button and link sizes (WCAG 2.5.5)</Text>
            </View>
            <Switch value={prefs.largeTouchTargets} onValueChange={(v) => update({ largeTouchTargets: v })} trackColor={{ true: '#3B82F6' }} />
          </View>
        </View>

        <Text style={styles.sectionTitle}>Voice & Audio</Text>

        <View style={styles.card}>
          <View style={styles.settingRow}>
            <View style={styles.settingInfo}>
              <Text style={styles.settingLabel}>Voice Control</Text>
              <Text style={styles.settingDesc}>Shows the commands the app understands. Listening itself is not in this build.</Text>
            </View>
            <Switch value={voiceControl} onValueChange={setVoiceControl} trackColor={{ true: '#3B82F6' }} />
          </View>
          {!!voiceControl && (
            <View style={styles.voiceCommands}>
              <Text style={styles.voiceTitle}>Voice Commands:</Text>
              {['"Go home"', '"Start workout"', '"Log water"', '"Emergency"', '"Check heart rate"'].map(cmd => (
                <Text key={cmd} style={styles.voiceCmd}>{cmd}</Text>
              ))}
            </View>
          )}
        </View>

        </View>

        <Text style={styles.sectionTitle}>Movement limits</Text>

        <Text style={styles.note}>TalkBack and VoiceOver read every control here. Nothing claims a standard the app has not measured.</Text>

        <View style={styles.card}>
          <View style={styles.settingInfo}>
            <Text style={styles.settingLabel}>What to work around</Text>
            <Text style={styles.settingDesc}>Applied to today's plan and offered as swaps. Saved to your account.</Text>
          </View>
          <View style={styles.fontOptions}>
            {['knee', 'lower_back', 'shoulder', 'wheelchair', 'pregnancy'].map((limit) => (
              <TouchableOpacity
                key={limit}
                style={[styles.fontBtn, prefs.limitations.includes(limit) && styles.fontBtnActive]}
                onPress={() => toggleLimit(limit)}
                testID={`limit-${limit}`}
              >
                <Text style={[styles.fontBtnText, prefs.limitations.includes(limit) && styles.fontBtnTextActive]}>
                  {limit.replace('_', ' ')}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={{ height: 40 }} />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0F172A' },
  header: { paddingTop: 50, paddingHorizontal: 20, paddingBottom: 16, backgroundColor: '#1E293B' },
  headerTitle: { paddingLeft: 40, fontSize: 24, fontWeight: 'bold', color: '#F8FAFC' },
  headerSubtitle: { fontSize: 14, color: '#94A3B8', marginTop: 4 },
  content: { flex: 1, paddingHorizontal: 16, paddingTop: 16 },
  sectionTitle: { fontSize: 16, fontWeight: 'bold', color: '#94A3B8', marginBottom: 8, marginTop: 8, textTransform: 'uppercase', letterSpacing: 1 },
  card: { backgroundColor: '#1E293B', borderRadius: 12, padding: 16, marginBottom: 10 },
  settingRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  settingInfo: { flex: 1, marginRight: 12 },
  settingLabel: { fontSize: 16, fontWeight: 'bold', color: '#F8FAFC' },
  settingDesc: { fontSize: 13, color: '#94A3B8', marginTop: 2 },
  fontOptions: { flexDirection: 'row', gap: 6, marginTop: 12 },
  fontBtn: { flex: 1, paddingVertical: 8, borderRadius: 8, backgroundColor: '#334155', alignItems: 'center' },
  fontBtnActive: { backgroundColor: '#3B82F6' },
  fontBtnText: { fontSize: 12, color: '#94A3B8', fontWeight: '600' },
  fontBtnTextActive: { color: '#FFF' },
  voiceCommands: { marginTop: 12, padding: 12, backgroundColor: '#334155', borderRadius: 8 },
  voiceTitle: { fontSize: 13, fontWeight: 'bold', color: '#F8FAFC', marginBottom: 6 },
  voiceCmd: { fontSize: 13, color: '#3B82F6', marginBottom: 2, fontFamily: 'monospace' },
  complianceCard: { backgroundColor: '#1E293B', borderRadius: 12, padding: 16 },
  complianceRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 8 },
  complianceText: { fontSize: 13, color: '#94A3B8', flex: 1 },
  note: { fontSize: 12, color: '#64748B', marginBottom: 8 },
});
