/**
 * Accessible workouts — pick a movement, say what hurts, get a swap with a reason.
 *
 * Nothing here decides what is safe for you: the screen offers the alternative
 * the table records and says which entry it came from. When the table has no
 * entry, it says so instead of inventing one.
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import { View, Text, ScrollView, TouchableOpacity, StyleSheet, TextInput } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { colors, spacing } from '../../src/theme';
import { GlassCard, SectionHeaderPremium } from '../../src/components/PremiumComponents';
import { asArray, getJson, postJson } from '../../src/services/http';

const TINT = '#8B5CF6';
const LIMITS = ['knee', 'lower_back', 'shoulder', 'wheelchair', 'pregnancy'];

interface Exercise { id: string; name: string; category: string; primary_muscles: string[]; equipment: string }
interface Alternative { id: string; name: string; accessibility: string[]; reason: string; table_entry: string }

export default function AccessibleWorkoutsScreen() {
  const [catalog, setCatalog] = useState<Exercise[]>([]);
  const [query, setQuery] = useState('');
  const [picked, setPicked] = useState<Exercise | null>(null);
  const [limits, setLimits] = useState<string[]>([]);
  const [result, setResult] = useState<{ alternatives: Alternative[]; matched_table_entry: string | null } | null>(null);
  const [score, setScore] = useState<number | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      const first = await getJson<any>('/exercises?page_size=100&page=1');
      const second = await getJson<any>('/exercises?page_size=100&page=2');
      setCatalog([...asArray<Exercise>(first?.items), ...asArray<Exercise>(second?.items)]);
    })();
  }, []);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (q ? catalog.filter((e) => e.name.toLowerCase().includes(q)) : catalog).slice(0, 25);
  }, [catalog, query]);

  const lookup = useCallback(async (exercise: Exercise, limitations: string[]) => {
    setError('');
    const payload = {
      exercise_id: exercise.id,
      limitations,
      exercises: catalog.map((e) => ({
        id: e.id,
        name: e.name,
        muscle_group: (e.primary_muscles || [])[0] || 'full_body',
        difficulty: 3,
        equipment: e.equipment ? [e.equipment] : [],
        accessibility: ['standing'],
        alternatives: [],
      })),
    };
    const [alts, scored] = await Promise.all([
      postJson<any>('/workouts/adaptive/accessible-alternatives', payload),
      postJson<any>('/workouts/adaptive/accessibility/score', {
        id: exercise.id,
        name: exercise.name,
        muscle_group: (exercise.primary_muscles || [])[0] || 'full_body',
        difficulty: 3,
        equipment: exercise.equipment ? [exercise.equipment] : [],
        accessibility: ['standing'],
        alternatives: [],
      }),
    ]);
    if (!alts) { setError('Could not reach the alternatives service. Try again when you are back online.'); return; }
    setResult({ alternatives: asArray<Alternative>(alts.alternatives), matched_table_entry: alts.matched_table_entry ?? null });
    setScore(typeof scored?.score === 'number' ? scored.score : null);
  }, [catalog]);

  const pick = (exercise: Exercise) => {
    setPicked(exercise);
    lookup(exercise, limits);
  };

  const toggleLimit = (limit: string) => {
    const next = limits.includes(limit) ? limits.filter((l) => l !== limit) : [...limits, limit];
    setLimits(next);
    if (picked) lookup(picked, next);
  };

  return (
    <View style={styles.container}>
      <LinearGradient colors={[TINT, '#5B21B6']} style={styles.hero}>
        <Text style={styles.heroTitle}>Accessible workouts</Text>
        <Text style={styles.heroMuted}>A swap for the movement you cannot do today — with the reason it is offered.</Text>
      </LinearGradient>

      <ScrollView contentContainerStyle={{ paddingBottom: 40 }}>
        <View style={styles.section}>
          <SectionHeaderPremium title="What is limiting you" icon="body" iconColor={TINT} />
          <View style={styles.chips}>
            {LIMITS.map((l) => (
              <TouchableOpacity key={l} style={[styles.chip, limits.includes(l) && styles.chipOn]} onPress={() => toggleLimit(l)}>
                <Text style={[styles.chipText, limits.includes(l) && { color: TINT, fontWeight: '700' }]}>{l.replace('_', ' ')}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.section}>
          <SectionHeaderPremium title="Pick the movement" icon="search" iconColor={TINT} />
          <TextInput style={styles.input} value={query} onChangeText={setQuery} placeholder="Search, e.g. squat" placeholderTextColor={colors.text.muted} testID="alternative-search" />
          {shown.map((e) => (
            <TouchableOpacity key={e.id} style={[styles.row, picked?.id === e.id && styles.rowOn]} onPress={() => pick(e)} testID={`alternative-pick-${e.id}`}>
              <Text style={styles.title}>{e.name}</Text>
              <Text style={styles.sub}>{e.equipment || 'bodyweight'} · {(e.primary_muscles || []).join(', ')}</Text>
            </TouchableOpacity>
          ))}
        </View>

        {picked ? (
          <View style={styles.section}>
            <SectionHeaderPremium title={`Instead of ${picked.name}`} icon="swap-horizontal" iconColor={TINT} />
            <GlassCard>
              {score !== null ? <Text style={styles.sub}>Accessibility score {score}/100</Text> : null}
              {error ? <Text style={styles.error}>{error}</Text> : null}
              {result && result.alternatives.length === 0 ? (
                <Text style={styles.body}>
                  No recorded alternative for this movement{result.matched_table_entry ? ` (table entry ${result.matched_table_entry})` : ''}. Ask a physiotherapist what to do instead — the app will not guess.
                </Text>
              ) : null}
              {asArray<Alternative>(result?.alternatives).map((a) => (
                <View key={a.id} style={styles.alt}>
                  <Text style={styles.title}>{a.name}</Text>
                  <Text style={styles.sub}>{a.reason} · {asArray(a.accessibility).join(', ')}</Text>
                </View>
              ))}
            </GlassCard>
          </View>
        ) : null}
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
  title: { color: colors.text.primary, fontSize: 15, fontWeight: '700' },
  sub: { color: colors.text.muted, fontSize: 12, marginTop: 3 },
  body: { color: colors.text.secondary, fontSize: 14, marginTop: 6 },
  error: { color: '#F87171', fontSize: 12, marginTop: 8 },
  input: { backgroundColor: colors.bg.card, borderRadius: 12, padding: 12, color: colors.text.primary, borderWidth: 1, borderColor: colors.surface.border },
  row: { borderWidth: 1, borderColor: colors.surface.border, borderRadius: 10, padding: 10, marginTop: 8 },
  rowOn: { borderColor: TINT, backgroundColor: TINT + '18' },
  alt: { borderTopWidth: 1, borderTopColor: colors.surface.border, paddingTop: 10, marginTop: 10 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 10 },
  chip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 20, backgroundColor: colors.bg.card, borderWidth: 1, borderColor: colors.surface.border },
  chipOn: { backgroundColor: TINT + '25', borderColor: TINT },
  chipText: { color: colors.text.muted, fontSize: 12, textTransform: 'capitalize' },
});
