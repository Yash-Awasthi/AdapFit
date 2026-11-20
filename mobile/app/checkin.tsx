import type React from 'react';
import { useState, useEffect } from 'react';
import { View, Text, ScrollView, TouchableOpacity, StyleSheet, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { Button } from '../src/components';
import * as Haptics from 'expo-haptics';
import { API_BASE_URL } from '../src/services/config';
import { useUserStore } from '../src/stores';
import { useTheme } from '../src/services/theme';
import { fetchHealthData, type HealthBiometrics } from '../src/services/healthBridge';
import { authedFetch } from '../src/services/authToken';
import { localDay } from '../src/utils/date';

const API = API_BASE_URL;
// Body areas the server expands to catalog muscles when it leaves sore ones out of a plan.
const SORE_AREAS = ['chest', 'back', 'shoulders', 'arms', 'core', 'legs'];

function SliderField({
  label,
  value,
  onChange,
  icon: Icon,
  min = 1,
  max = 10,
  leftLabel,
  rightLabel,
  color = '#818CF8',
  accessibilityLabel,
  accessibilityHint,
}: {
  label: string;
  value: number | null;
  onChange: (v: number) => void;
  icon: React.ComponentProps<typeof Ionicons>['name'];
  min?: number;
  max?: number;
  leftLabel: string;
  rightLabel: string;
  color?: string;
  accessibilityLabel?: string;
  accessibilityHint?: string;
}) {
  const { theme } = useTheme();
  const s = makeSliderStyles(theme);
  const values = Array.from({ length: max - min + 1 }, (_, i) => min + i);
  return (
    <View style={s.container} accessibilityLabel={accessibilityLabel} accessibilityHint={accessibilityHint}>
      <View style={s.header}>
        <Ionicons name={Icon} size={18} color={color} />
        <Text style={s.label}>{label}</Text>
        <Text style={[s.value, { color }]}>{value ?? '—'}</Text>
      </View>
      <View style={s.row}>
        <Text style={s.endLabel} numberOfLines={1} adjustsFontSizeToFit>{leftLabel}</Text>
        <View style={s.dots}>
          {values.map((v) => (
            <TouchableOpacity
              key={v}
              accessibilityRole="radio"
              accessibilityLabel={`${label} ${v}`}
              accessibilityState={{ selected: value === v }}
              style={[
                s.dot,
                value === v && [s.dotActive, { backgroundColor: color }],
              ]}
              onPress={() => {
                Haptics.selectionAsync();
                onChange(v);
              }}
            >
              <Text
                style={[
                  s.dotText,
                  value === v && s.dotTextActive,
                ]}
              >
                {v}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
        <Text style={s.endLabel} numberOfLines={1} adjustsFontSizeToFit>{rightLabel}</Text>
      </View>
    </View>
  );
}

export default function CheckinScreen() {
  const { theme } = useTheme();
  const s = makeStyles(theme);
  const userId = useUserStore((s) => s.userId);
  const [sleep, setSleep] = useState(8);
  // Sleep is sent only once the user moves the slider or a device reported it; the starting 8 is not a reading.
  const [sleepSet, setSleepSet] = useState(false);
  const [soreness, setSoreness] = useState(5);
  const [fatigue, setFatigue] = useState(5);
  const [stress, setStress] = useState(5);
  const [soreAreas, setSoreAreas] = useState<string[]>([]);
  const [pain, setPain] = useState(false);
  const [ill, setIll] = useState(false);
  const [loading, setLoading] = useState(false);
  const [health, setHealth] = useState<HealthBiometrics | null>(null);
  const router = useRouter();

  useEffect(() => {
    fetchHealthData().then((data) => {
      setHealth(data);
      // Seed the slider only from a real device reading; sleepHours is absent
      // when the health source is unavailable.
      if ((data.source === 'healthconnect' || data.source === 'healthkit') && typeof data.sleepHours === 'number') {
        setSleep(Math.round(data.sleepHours));
        setSleepSet(true);
      }
    });
  }, []);

  const synced = health?.source === 'healthconnect' || health?.source === 'healthkit';

  async function handleSubmit() {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    setLoading(true);
    try {
      const res = await authedFetch(`${API}/api/v1/recovery-logs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          log_date: localDay(),
          subjective_checkin: {
            soreness,
            fatigue,
            stress,
            sore_muscle_groups: soreAreas,
            pain_flagged: pain,
            illness_flagged: ill,
          },
          wearable_data: {
            sleep_duration_hours: sleepSet ? sleep : undefined,
            sleep_efficiency_pct: synced ? health?.sleepEfficiency : undefined,
            hrv_rmssd: synced ? health?.hrvRmssd : undefined,
            resting_heart_rate: synced ? health?.restingHeartRate : undefined,
            steps: synced ? health?.steps : undefined,
            active_calories: synced ? health?.activeCalories : undefined,
          },
        }),
      });
      if (res.ok) {
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
        router.back();
      } else {
        const detail = await res.text().catch(() => '');
        Alert.alert('Check-in failed', `Server returned ${res.status}.${detail ? ` ${detail.slice(0, 200)}` : ''}`);
      }
    } catch (err: any) {
      Alert.alert('Could not reach the server', `${API}\n\n${err?.message || String(err)}`);
    }
    setLoading(false);
  }

  return (
    <ScrollView style={s.container}>
      <Text style={s.title} accessibilityRole="header">Morning Check-in</Text>
      <Text style={s.subtitle}>Rate how you're feeling right now</Text>

      {synced && health && (
        <View style={s.syncBadge}>
          <Ionicons name="watch-outline" size={14} color={theme.success} />
          <Text style={[s.syncBadgeText, { color: theme.success }]}>
            Synced from {health.source === 'healthconnect' ? 'Health Connect' : 'Apple Health'}
            {health.steps != null ? ` · ${health.steps.toLocaleString()} steps today` : ''}
          </Text>
        </View>
      )}

      <SliderField
        label="Sleep Hours"
        value={sleepSet ? sleep : null}
        onChange={(v) => { setSleep(v); setSleepSet(true); }}
        icon="moon-outline"
        min={3}
        max={12}
        leftLabel="3h"
        rightLabel="12h"
        color={theme.primaryLight}
        accessibilityLabel={sleepSet ? `Sleep hours: ${sleep}` : 'Sleep hours: not set'}
        accessibilityHint="Slider from 3 to 12 hours"
      />

      <SliderField
        label="Soreness"
        value={soreness}
        onChange={setSoreness}
        icon="flame-outline"
        min={1}
        max={10}
        leftLabel="Sore"
        rightLabel="Fresh"
        color={theme.success}
        accessibilityLabel={`Soreness level: ${soreness} out of 10`}
        accessibilityHint="1 is very sore, 10 is completely fresh"
      />

      <SliderField
        label="Energy"
        value={fatigue}
        onChange={setFatigue}
        icon="flash-outline"
        min={1}
        max={10}
        leftLabel="Drained"
        rightLabel="Energized"
        color={theme.warning}
      />

      <SliderField
        label="Stress"
        value={stress}
        onChange={setStress}
        icon="cloud-outline"
        min={1}
        max={10}
        leftLabel="Relaxed"
        rightLabel="Stressed"
        color={theme.danger}
      />

      <Text style={s.sectionLabel}>Sore areas</Text>
      <View style={s.chipRow}>
        {SORE_AREAS.map((area) => {
          const on = soreAreas.includes(area);
          return (
            <TouchableOpacity
              key={area}
              accessibilityRole="checkbox"
              accessibilityState={{ checked: on }}
              style={[s.chip, on && { backgroundColor: theme.danger, borderColor: theme.danger }]}
              onPress={() => {
                Haptics.selectionAsync();
                setSoreAreas((cur) => (on ? cur.filter((a) => a !== area) : [...cur, area]));
              }}
            >
              <Text style={[s.chipText, on && { color: '#fff' }]}>{area}</Text>
            </TouchableOpacity>
          );
        })}
      </View>

      {[
        { label: 'I have pain (not just soreness)', value: pain, set: setPain },
        { label: "I'm feeling ill", value: ill, set: setIll },
      ].map(({ label, value, set }) => (
        <TouchableOpacity
          key={label}
          accessibilityRole="switch"
          accessibilityState={{ checked: value }}
          style={[s.flagRow, value && { borderColor: theme.danger }]}
          onPress={() => { Haptics.selectionAsync(); set(!value); }}
        >
          <Text style={s.flagText}>{label}</Text>
          <Text style={[s.flagValue, value && { color: theme.danger }]}>{value ? 'Yes' : 'No'}</Text>
        </TouchableOpacity>
      ))}

      <Button
        testID="checkin-submit"
        title="Submit Check-in"
        onPress={handleSubmit}
        loading={loading}
      />
    </ScrollView>
  );
}

function makeStyles(theme: ReturnType<typeof useTheme>['theme']) {
  return StyleSheet.create({
    container: { flex: 1, backgroundColor: theme.background, padding: 20 },
    title: { fontSize: 24, fontWeight: '700', color: theme.text, marginTop: 48, marginBottom: 4 },
    subtitle: { fontSize: 14, color: theme.textMuted, marginBottom: 16 },
    syncBadge: { flexDirection: 'row', alignItems: 'center', gap: 6, marginBottom: 20 },
    syncBadgeText: { fontSize: 12, fontWeight: '600' },
    sectionLabel: { fontSize: 15, fontWeight: '600', color: theme.text, marginBottom: 12 },
    chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 24 },
    chip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 16, borderWidth: 1, borderColor: theme.border, backgroundColor: theme.surface },
    chipText: { fontSize: 13, fontWeight: '600', color: theme.textMuted, textTransform: 'capitalize' },
    flagRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 14, borderRadius: 12, borderWidth: 1, borderColor: theme.border, backgroundColor: theme.surface, marginBottom: 12 },
    flagText: { fontSize: 14, color: theme.text, flex: 1 },
    flagValue: { fontSize: 14, fontWeight: '700', color: theme.textMuted },
  });
}

function makeSliderStyles(theme: ReturnType<typeof useTheme>['theme']) {
  return StyleSheet.create({
    container: { marginBottom: 24 },
    header: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 12 },
    label: { fontSize: 15, fontWeight: '600', color: theme.text, flex: 1 },
    value: { fontSize: 18, fontWeight: '700' },
    row: { flexDirection: 'row', alignItems: 'center' },
    endLabel: { fontSize: 10, color: theme.textMuted, width: 40 },
    dots: { flex: 1, flexDirection: 'row', justifyContent: 'space-between' },
    dot: {
      width: 30, height: 30, borderRadius: 15,
      backgroundColor: theme.surface, alignItems: 'center', justifyContent: 'center',
      borderWidth: 1, borderColor: theme.border,
    },
    dotActive: { borderColor: 'transparent' },
    dotText: { fontSize: 11, fontWeight: '600', color: theme.textMuted },
    dotTextActive: { color: '#fff' },
  });
}
