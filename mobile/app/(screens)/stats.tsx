/**
 * Workout Stats Dashboard — comprehensive stats with volume charts,
 * personal records, muscle distribution, and monthly comparison.
 */

import { useEffect, useState, useCallback } from 'react';
import { TextInput } from 'react-native';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  Dimensions,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { API_BASE_URL as API } from '../../src/services/config';
import { useTheme } from '../../src/services/theme';
import { authedFetch } from '../../src/services/authToken';
import { getJson } from '../../src/services/http';
import { client, type ResponseOf } from '../../src/api/client';
import { useUserStore } from '../../src/stores';
const SCREEN_WIDTH = Dimensions.get('window').width - 40;

interface WorkoutStats {
  total_workouts: number;
  total_volume_kg: number;
  total_duration_minutes: number;
  avg_session_rpe: number;
  personal_records: { exercise_id: string; weight_kg: number; reps: number; date: string }[];
  muscle_distribution: Record<string, number>;
  monthly_comparison: { month: string; workouts: number; duration: number; volume: number }[];
  top_exercises: { exercise_id: string; total_volume: number }[];
}

const MUSCLE_COLORS: Record<string, string> = {
  chest: '#EF4444',
  back: '#3B82F6',
  quadriceps: '#22C55E',
  shoulders: '#F59E0B',
  hamstrings: '#A855F7',
  biceps: '#EC4899',
  triceps: '#06B6D4',
  core: '#F97316',
  glutes: '#8B5CF6',
  full_body: '#6366F1',
  unknown: '#64748B',
};

interface FormResponse {
  today: { fitness: number; fatigue: number; form: number; zone: string; recommendation: string } | null;
  series: { date: string; fitness: number; fatigue: number; form: number }[];
  sessions_used: number;
  sessions_without_rpe: number;
}
interface IntensityResponse {
  distribution: { easy: number; moderate: number; hard: number } | null;
  pattern?: string;
  description?: string;
}

function OneRepMax({ s }: { s: any }) {
  const [lift, setLift] = useState('bench press');
  const [weight, setWeight] = useState('');
  const [reps, setReps] = useState('');
  const [body, setBody] = useState('');
  const [out, setOut] = useState<ResponseOf<'POST /api/v1/fitness/one-rm'> | null>(null);
  const run = async () => {
    const w = Number(weight), r = Number(reps), b = Number(body);
    if (!(w > 0 && r > 0 && r <= 12)) return;
    setOut(await client.post('POST /api/v1/fitness/one-rm', { exercise: lift, weight_kg: w, reps: r, bodyweight_kg: b > 0 ? b : undefined }));
  };
  return (
    <View style={s.section}>
      <Text style={s.sectionTitle}>Estimated 1-Rep Max</Text>
      {[['Lift', lift, setLift, 'default'], ['Weight lifted (kg)', weight, setWeight, 'decimal-pad'], ['Reps (1-12)', reps, setReps, 'number-pad'], ['Your bodyweight (kg, optional)', body, setBody, 'decimal-pad']].map(([ph, v, set, kb]: any) => (
        <TextInput key={ph} style={s.oneRmInput} placeholder={ph} placeholderTextColor="#888" value={v} onChangeText={set} keyboardType={kb} />
      ))}
      <Text style={s.oneRmBtn} onPress={run} accessibilityRole="button">Estimate</Text>
      {!!out && (
        <Text style={s.emptySubtext}>
          About {Math.round(out.estimated_1rm)} kg for one rep (Epley){out.level ? ` · ${out.level} for your bodyweight` : ''}. Test a true max only with a spotter.
        </Text>
      )}
    </View>
  );
}

export default function StatsScreen() {
  const { theme } = useTheme();
  const s = makeStyles(theme);
  const userId = useUserStore((st) => st.userId);
  const [stats, setStats] = useState<WorkoutStats | null>(null);
  const [form, setForm] = useState<FormResponse | null>(null);
  const [tid, setTid] = useState<IntensityResponse | null>(null);
  const [loading, setLoading] = useState(true);


  const fetchStats = useCallback(async () => {
    try {
      const [res, f, t] = await Promise.all([
        authedFetch(`${API}/api/v1/workout-stats/${userId}?days=365`),
        getJson<FormResponse>(`/training/form?user_id=${userId}&days=90`),
        getJson<IntensityResponse>(`/training/intensity?user_id=${userId}&days=28`),
      ]);
      if (res.ok) setStats(await res.json());
      setForm(f);
      setTid(t);
    } catch {}
    setLoading(false);
  }, [userId]);
  useEffect(() => { fetchStats(); }, [fetchStats]);

  if (loading) {
    return <View style={s.container}><Text style={s.loadingText}>Loading stats...</Text></View>;
  }

  if (!stats || stats.total_workouts === 0) {
    return (
      <View style={s.container}>
        <Text style={s.title}>Workout Stats</Text>
        <View style={s.emptyCard}>
          <Ionicons name="barbell-outline" size={40} color={theme.border} />
          <Text style={s.emptyText}>No workouts yet</Text>
          <Text style={s.emptySubtext}>Complete workouts to see your stats here</Text>
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={s.container} contentContainerStyle={{ paddingBottom: 100 }}>
      <Text style={s.title}>Workout Stats</Text>

      {/* Summary Cards */}
      <View style={s.summaryGrid}>
        <View style={s.summaryCard}>
          <Ionicons name="barbell-outline" size={20} color={theme.primaryLight} />
          <Text style={s.summaryValue}>{stats.total_workouts}</Text>
          <Text style={s.summaryLabel}>Workouts</Text>
        </View>
        <View style={s.summaryCard}>
          <Ionicons name="trending-up" size={20} color={theme.success} />
          <Text style={s.summaryValue}>{(stats.total_volume_kg / 1000).toFixed(1)}k</Text>
          <Text style={s.summaryLabel}>kg Volume</Text>
        </View>
        <View style={s.summaryCard}>
          <Ionicons name="time-outline" size={20} color={theme.warning} />
          <Text style={s.summaryValue}>{Math.round(stats.total_duration_minutes / 60)}h</Text>
          <Text style={s.summaryLabel}>Total Time</Text>
        </View>
        <View style={s.summaryCard}>
          <Ionicons name="flash-outline" size={20} color={theme.danger} />
          <Text style={s.summaryValue}>{stats.avg_session_rpe}</Text>
          <Text style={s.summaryLabel}>Avg RPE</Text>
        </View>
      </View>

      {/* Muscle Distribution */}
      <View style={s.section}>
        <Text style={s.sectionTitle}>Muscle Distribution</Text>
        <View style={s.muscleChart}>
          {Object.entries(stats.muscle_distribution).slice(0, 8).map(([muscle, pct]) => (
            <View key={muscle} style={s.muscleRow}>
              <View style={[s.muscleDot, { backgroundColor: MUSCLE_COLORS[muscle] || '#64748B' }]} />
              <Text style={s.muscleName}>{muscle}</Text>
              <View style={s.muscleBarBg}>
                <View style={[s.muscleBarFill, { width: `${pct}%`, backgroundColor: MUSCLE_COLORS[muscle] || '#64748B' }]} />
              </View>
              <Text style={s.musclePct}>{pct}%</Text>
            </View>
          ))}
        </View>
      </View>

      {/* Personal Records */}
      {stats.personal_records.length > 0 && (
        <View style={s.section}>
          <Text style={s.sectionTitle}>Personal Records</Text>
          {stats.personal_records.slice(0, 5).map((pr, i) => (
            <View key={`${pr.exercise_id}-${pr.date}`} style={s.prRow}>
              <Ionicons name="trophy-outline" size={16} color={i === 0 ? theme.warning : i === 1 ? theme.textSecondary : '#CD7F32'} />
              <View style={s.prInfo}>
                <Text style={s.prExercise}>{pr.exercise_id.replace(/-/g, ' ')}</Text>
                <Text style={s.prDate}>{pr.date}</Text>
              </View>
              <Text style={s.prWeight}>{pr.weight_kg}kg × {pr.reps}</Text>
            </View>
          ))}
        </View>
      )}

      {/* Monthly Comparison */}
      {stats.monthly_comparison.length > 0 && (
        <View style={s.section}>
          <Text style={s.sectionTitle}>Monthly Trend</Text>
          <View style={s.monthlyChart}>
            {stats.monthly_comparison.slice(0, 6).reverse().map((m, _i) => {
              const maxWorkouts = Math.max(...stats.monthly_comparison.map(x => x.workouts), 1);
              const barHeight = (m.workouts / maxWorkouts) * 80;
              return (
                <View key={m.month} style={s.monthBar}>
                  <Text style={s.monthValue}>{m.workouts}</Text>
                  <View style={[s.monthFill, { height: barHeight }]} />
                  <Text style={s.monthLabel}>{m.month.slice(5)}</Text>
                </View>
              );
            })}
          </View>
        </View>
      )}

      {!!form?.today && (
        <View style={s.section}>
          <Text style={s.sectionTitle}>Fitness, Fatigue & Form</Text>
          <View style={s.summaryGrid}>
            <View style={s.summaryCard}><Text style={s.summaryValue}>{Math.round(form.today.fitness)}</Text><Text style={s.summaryLabel}>Fitness</Text></View>
            <View style={s.summaryCard}><Text style={s.summaryValue}>{Math.round(form.today.fatigue)}</Text><Text style={s.summaryLabel}>Fatigue</Text></View>
            <View style={s.summaryCard}><Text style={s.summaryValue}>{form.today.form > 0 ? '+' : ''}{Math.round(form.today.form)}</Text><Text style={s.summaryLabel}>Form</Text></View>
          </View>
          <Text style={s.emptySubtext}>{form.today.recommendation}</Text>
          <Text style={s.emptySubtext}>
            From {form.sessions_used} sessions with RPE{form.sessions_without_rpe ? `; ${form.sessions_without_rpe} without RPE were left out` : ''}.
          </Text>
        </View>
      )}

      {!!tid?.distribution && (
        <View style={s.section}>
          <Text style={s.sectionTitle}>Intensity Mix (last 4 weeks)</Text>
          {(['easy', 'moderate', 'hard'] as const).map((k) => (
            <View key={k} style={s.topExRow}>
              <Text style={s.topExName}>{k}</Text>
              <Text style={s.topExVol}>{tid.distribution![k]}%</Text>
            </View>
          ))}
          {tid.description ? <Text style={s.emptySubtext}>{tid.description}</Text> : null}
        </View>
      )}

      <OneRepMax s={s} />

      {/* Top Exercises */}
      {stats.top_exercises.length > 0 && (
        <View style={s.section}>
          <Text style={s.sectionTitle}>Top Exercises by Volume</Text>
          {stats.top_exercises.map((ex, i) => (
            <View key={ex.exercise_id} style={s.topExRow}>
              <Text style={s.topExRank}>#{i + 1}</Text>
              <Text style={s.topExName}>{ex.exercise_id.replace(/-/g, ' ')}</Text>
              <Text style={s.topExVol}>{(ex.total_volume / 1000).toFixed(1)}k kg</Text>
            </View>
          ))}
        </View>
      )}
    </ScrollView>
  );
}

function makeStyles(theme: ReturnType<typeof useTheme>['theme']) {
  return StyleSheet.create({
    container: { flex: 1, backgroundColor: theme.background, padding: 20 },
    oneRmInput: { backgroundColor: theme.surface, color: theme.text, borderRadius: 10, padding: 10, marginBottom: 8 },
    oneRmBtn: { backgroundColor: theme.primary, color: '#fff', textAlign: 'center', padding: 12, borderRadius: 10, fontWeight: '700', overflow: 'hidden' },
    title: { fontSize: 28, fontWeight: '700', color: theme.text, marginTop: 104, marginBottom: 16 },
    loadingText: { color: theme.textMuted, textAlign: 'center', marginTop: 100 },

    // Empty state
    emptyCard: { backgroundColor: theme.surface, borderRadius: 16, padding: 40, alignItems: 'center' },
    emptyText: { fontSize: 18, fontWeight: '600', color: theme.text, marginTop: 12 },
    emptySubtext: { fontSize: 13, color: theme.textMuted, marginTop: 4 },

    // Summary grid
    summaryGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 20 },
    summaryCard: {
      width: (SCREEN_WIDTH - 8) / 2,
      backgroundColor: theme.surface,
      borderRadius: 12,
      padding: 14,
      alignItems: 'center',
    },
    summaryValue: { fontSize: 22, fontWeight: '800', color: theme.text, marginTop: 6 },
    summaryLabel: { fontSize: 11, color: theme.textMuted, marginTop: 2 },

    // Sections
    section: { marginBottom: 20 },
    sectionTitle: { fontSize: 16, fontWeight: '600', color: theme.text, marginBottom: 10 },

    // Muscle distribution
    muscleChart: { backgroundColor: theme.surface, borderRadius: 12, padding: 14 },
    muscleRow: { flexDirection: 'row', alignItems: 'center', marginBottom: 8 },
    muscleDot: { width: 8, height: 8, borderRadius: 4, marginRight: 8 },
    muscleName: { fontSize: 12, color: theme.textSecondary, width: 80, textTransform: 'capitalize' },
    muscleBarBg: { flex: 1, height: 8, backgroundColor: theme.surfaceHover, borderRadius: 4, overflow: 'hidden' },
    muscleBarFill: { height: 8, borderRadius: 4 },
    musclePct: { fontSize: 11, color: theme.textMuted, width: 40, textAlign: 'right' },

    // PRs
    prRow: {
      flexDirection: 'row',
      alignItems: 'center',
      backgroundColor: theme.surface,
      borderRadius: 8,
      padding: 10,
      marginBottom: 6,
      gap: 8,
    },
    prInfo: { flex: 1 },
    prExercise: { fontSize: 13, fontWeight: '600', color: theme.text, textTransform: 'capitalize' },
    prDate: { fontSize: 10, color: theme.textMuted },
    prWeight: { fontSize: 14, fontWeight: '700', color: theme.warning },

    // Monthly chart
    monthlyChart: {
      flexDirection: 'row',
      alignItems: 'flex-end',
      justifyContent: 'space-between',
      backgroundColor: theme.surface,
      borderRadius: 12,
      padding: 14,
      height: 130,
    },
    monthBar: { alignItems: 'center', flex: 1 },
    monthValue: { fontSize: 10, color: theme.textMuted, marginBottom: 4 },
    monthFill: { width: 24, backgroundColor: theme.primaryLight, borderRadius: 4, minHeight: 4 },
    monthLabel: { fontSize: 10, color: theme.textMuted, marginTop: 4 },

    // Top exercises
    topExRow: {
      flexDirection: 'row',
      alignItems: 'center',
      backgroundColor: theme.surface,
      borderRadius: 8,
      padding: 10,
      marginBottom: 4,
    },
    topExRank: { fontSize: 14, fontWeight: '700', color: theme.primaryLight, width: 30 },
    topExName: { flex: 1, fontSize: 13, color: theme.textSecondary, textTransform: 'capitalize' },
    topExVol: { fontSize: 12, fontWeight: '600', color: theme.text },
  });
}
