/**
 * Vaccinations — add, list and delete your own records.
 *
 * The list shows the raw record (date, dose, lot) because that is what a clinic
 * asks for; the summary above it says which courses are complete. Deleting asks
 * first and removes exactly one record.
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import { View, Text, ScrollView, TouchableOpacity, StyleSheet, TextInput, Alert } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { colors, spacing } from '../../src/theme';
import { GlassCard, SectionHeaderPremium } from '../../src/components/PremiumComponents';
import { asArray, deleteJson, getJson, postJson } from '../../src/services/http';
import { useUserStore } from '../../src/stores';

const TINT = '#0EA5E9';

interface Record_ { id: string; vaccine_key: string; vaccine_name: string; dose_number: number; date_administered: string; lot_number?: string; provider?: string; valid_until?: string }
interface Status { vaccine_key: string; vaccine: string; doses_received: number; doses_required: number; is_complete: boolean; latest_date: string | null; is_valid: boolean }

export default function VaccinationsScreen() {
  const userId = useUserStore((s) => s.userId);
  const [catalog, setCatalog] = useState<Record<string, { name: string; doses: number }>>({});
  const [records, setRecords] = useState<Record_[]>([]);
  const [status, setStatus] = useState<Status[]>([]);
  const [picked, setPicked] = useState('covid19_pfizer');
  const [dose, setDose] = useState('1');
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [lot, setLot] = useState('');
  const [provider, setProvider] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    if (!userId) return;
    const [cat, recs, stat] = await Promise.all([
      getJson<any>('/passport/vaccines'),
      getJson<any>(`/passport/vaccinations/${userId}/records`),
      getJson<any>(`/passport/vaccinations/${userId}`),
    ]);
    if (cat) setCatalog(cat);
    setRecords(asArray<Record_>(recs));
    setStatus(asArray<Status>(stat));
  }, [userId]);

  useEffect(() => { load(); }, [load]);

  const courses = useMemo(() => status.filter((s) => s.doses_received > 0), [status]);

  const add = async () => {
    if (!userId) return;
    setError('');
    const doseNumber = Number.parseInt(dose, 10);
    if (!Number.isFinite(doseNumber) || doseNumber < 1 || doseNumber > 10) { setError('Dose must be a whole number from 1 to 10.'); return; }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) { setError('Use the date format YYYY-MM-DD.'); return; }
    const result = await postJson<any>('/passport/vaccination/add', {
      user_id: userId, vaccine_key: picked, dose_number: doseNumber, date_administered: date,
      lot_number: lot.trim(), provider: provider.trim(),
    });
    if (result?.error) { setError(String(result.error)); return; }
    setLot('');
    await load();
  };

  const remove = (record: Record_) => {
    Alert.alert(`Delete ${record.vaccine_name} dose ${record.dose_number}?`, 'It is removed from this device and from your account. Your clinic keeps its own copy.', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          const ok = await deleteJson(`/passport/vaccinations/${userId}/${record.id}`);
          if (!ok) Alert.alert('Not deleted', 'The record could not be removed. Check your connection and try again.');
          await load();
        },
      },
    ]);
  };

  return (
    <View style={styles.container}>
      <LinearGradient colors={[TINT, '#0369A1']} style={styles.hero}>
        <Text style={styles.heroTitle}>Vaccinations</Text>
        <Text style={styles.heroMuted}>What you have had, what is due, and the lot numbers a clinic asks for.</Text>
      </LinearGradient>

      <ScrollView contentContainerStyle={{ paddingBottom: 40 }}>
        {courses.length > 0 ? (
          <View style={styles.section}>
            <SectionHeaderPremium title="Courses" icon="shield-checkmark" iconColor={TINT} />
            <View style={styles.chips}>
              {courses.map((s) => (
                <View key={s.vaccine_key} style={[styles.chip, s.is_complete && styles.chipOn]}>
                  <Text style={[styles.chipText, s.is_complete && { color: TINT }]}>
                    {s.vaccine} · {s.doses_received}/{s.doses_required}{s.is_complete ? ' complete' : ''}{!s.is_valid && s.latest_date ? ' · booster due' : ''}
                  </Text>
                </View>
              ))}
            </View>
          </View>
        ) : null}

        <View style={styles.section}>
          <SectionHeaderPremium title="Your records" icon="document-text" iconColor={TINT} />
          {records.length === 0 ? <Text style={styles.sub}>Nothing recorded yet. Add the first dose below.</Text> : null}
          {records.map((r) => (
            <GlassCard key={r.id} style={styles.gap}>
              <Text style={styles.title}>{r.vaccine_name}</Text>
              <Text style={styles.sub}>Dose {r.dose_number} · {r.date_administered}{r.valid_until ? ` · valid until ${String(r.valid_until).slice(0, 10)}` : ''}</Text>
              {r.lot_number || r.provider ? <Text style={styles.sub}>{[r.lot_number && `Lot ${r.lot_number}`, r.provider].filter(Boolean).join(' · ')}</Text> : null}
              <Text style={styles.link} onPress={() => remove(r)} testID={`vaccination-delete-${r.id}`}>Delete this record</Text>
            </GlassCard>
          ))}
        </View>

        <View style={styles.section}>
          <SectionHeaderPremium title="Add a dose" icon="add-circle" iconColor={TINT} />
          <GlassCard>
            <Text style={styles.label}>Vaccine</Text>
            <View style={styles.chips}>
              {Object.entries(catalog).map(([key, info]) => (
                <TouchableOpacity key={key} style={[styles.chip, picked === key && styles.chipOn]} onPress={() => setPicked(key)}>
                  <Text style={[styles.chipText, picked === key && { color: TINT, fontWeight: '700' }]}>{info.name}</Text>
                </TouchableOpacity>
              ))}
            </View>
            <View style={styles.row}>
              <TextInput style={[styles.input, { flex: 1 }]} value={dose} onChangeText={setDose} keyboardType="number-pad" placeholder="Dose" placeholderTextColor={colors.text.muted} />
              <TextInput style={[styles.input, { flex: 2 }]} value={date} onChangeText={setDate} placeholder="YYYY-MM-DD" placeholderTextColor={colors.text.muted} />
            </View>
            <TextInput style={styles.input} value={lot} onChangeText={setLot} placeholder="Lot number (optional)" placeholderTextColor={colors.text.muted} />
            <TextInput style={styles.input} value={provider} onChangeText={setProvider} placeholder="Where you got it (optional)" placeholderTextColor={colors.text.muted} />
            {error ? <Text style={styles.error}>{error}</Text> : null}
            <TouchableOpacity style={styles.btn} onPress={add} testID="vaccination-add"><Text style={styles.btnText}>Save dose</Text></TouchableOpacity>
          </GlassCard>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg.deep },
  hero: { paddingTop: 60, paddingBottom: 24, paddingHorizontal: spacing.screenPadding, borderBottomLeftRadius: 24, borderBottomRightRadius: 24 },
  heroMuted: { paddingLeft: 40, color: 'rgba(255,255,255,0.8)', fontSize: 13, marginTop: 4 },
  heroTitle: { color: '#fff', fontSize: 26, fontWeight: '800', marginTop: 6 },
  section: { paddingHorizontal: spacing.screenPadding, marginTop: spacing.xl },
  gap: { marginBottom: 10 },
  title: { color: colors.text.primary, fontSize: 15, fontWeight: '700' },
  sub: { color: colors.text.muted, fontSize: 12, marginTop: 3 },
  label: { color: colors.text.secondary, fontSize: 13, fontWeight: '600' },
  input: { backgroundColor: colors.bg.card, borderRadius: 12, padding: 12, color: colors.text.primary, borderWidth: 1, borderColor: colors.surface.border, marginTop: 10 },
  row: { flexDirection: 'row', gap: 8 },
  btn: { backgroundColor: TINT, borderRadius: 12, padding: 12, alignItems: 'center', marginTop: 10 },
  btnText: { color: '#fff', fontWeight: '700' },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 10 },
  chip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 20, backgroundColor: colors.bg.card, borderWidth: 1, borderColor: colors.surface.border },
  chipOn: { backgroundColor: TINT + '25', borderColor: TINT },
  chipText: { color: colors.text.muted, fontSize: 12 },
  link: { color: '#F87171', fontSize: 13, marginTop: 10 },
  error: { color: '#F87171', fontSize: 12, marginTop: 8 },
});
