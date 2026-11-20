import { useState } from 'react';
import { View, Text, TouchableOpacity, ScrollView, TextInput, StyleSheet, Alert } from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { Share } from 'react-native';
import * as Haptics from 'expo-haptics';
import { useUserStore, useWorkoutStore } from '../src/stores';
import { useTheme } from '../src/services/theme';
import { api } from '../src/services/api';
import { addSyncMutation } from '../src/services/sync';
import { plural } from '../src/utils/plural';

export default function WorkoutComplete() {
  const { theme } = useTheme();
  const userId = useUserStore((s) => s.userId);
  const { activeWorkout, loggedSets, startedAt, endWorkout } = useWorkoutStore();
  const setRpes = loggedSets.map((x) => x.rpe).filter((x): x is number => typeof x === 'number' && x > 0);
  const [rpe, setRpe] = useState(setRpes.length ? Math.round(setRpes.reduce((a, b) => a + b, 0) / setRpes.length) : 7);
  const [enj, setEnj] = useState(8);
  const [notes, setNotes] = useState('');
  const [done, setDone] = useState(false);
  const router = useRouter();

  const durationMinutes = startedAt ? Math.max(1, Math.round((Date.now() - startedAt) / 60000)) : 45;

  const submit = async () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);

    const loggedExercises = Object.values(
      loggedSets.reduce<Record<string, { exercise_id: string; name: string; sets: any[] }>>((acc, s) => {
        if (!acc[s.exercise_id]) acc[s.exercise_id] = { exercise_id: s.exercise_id, name: s.name, sets: [] };
        acc[s.exercise_id].sets.push({
          set_number: s.set_number,
          weight_kg: s.weight_kg,
          reps_completed: s.reps_completed,
          rpe: s.rpe,
        });
        return acc;
      }, {})
    );

    const workoutId = activeWorkout?.workout_id || (activeWorkout as any)?.id || 'adhoc';
    const payload = {
      user_id: userId,
      actual_duration_minutes: durationMinutes,
      session_rpe: rpe,
      enjoyment: enj,
      logged_exercises: loggedExercises,
      user_feedback_notes: notes,
      // Kept in the queued payload, so a session synced days later still counts on the day it was done.
      completed_at: new Date().toISOString(),
    };

    try {
      await api.completeWorkout(workoutId, payload);
    } catch (err: any) {
      // The server answered and refused: retrying the same payload later would fail the same way.
      if (String(err?.message).startsWith('API error')) {
        Alert.alert('Workout not saved', 'The server could not record this workout. Please try again.');
        return;
      }
      // Offline or server unreachable — queue for the background sync daemon.
      await addSyncMutation({
        table_name: 'workouts',
        record_id: workoutId,
        operation: 'update',
        payload,
      });
    }

    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setDone(true);
    endWorkout();
  };

  const s = makeStyles(theme);

  if (done) {
    return (
      <View style={s.container}>
        <View style={s.doneContainer}>
          <View style={s.trophyContainer}>
            <Ionicons name="trophy-outline" size={64} color={theme.warning} />
          </View>
          <Text style={s.doneTitle}>Workout Complete!</Text>
          <Text style={s.doneSubtitle}>
            Great work! Your ACWR and agent memory have been updated.
          </Text>
          <View style={s.stats}>
            <View style={s.stat}>
              <Text style={s.statValue}>{rpe}</Text>
              <Text style={s.statLabel}>RPE</Text>
            </View>
            <View style={s.stat}>
              <Text style={s.statValue}>{durationMinutes}</Text>
              <Text style={s.statLabel}>Minutes</Text>
            </View>
            <View style={s.stat}>
              <Text style={s.statValue}>{enj}</Text>
              <Text style={s.statLabel}>Enjoyment</Text>
            </View>
          </View>
          <TouchableOpacity
            style={s.shareButton}
            onPress={() => {
              Haptics.selectionAsync();
              Share.share({
                message: `Just completed a workout on AdapFit! RPE: ${rpe}/10, Duration: ${durationMinutes}min. #AdapFit #Fitness`,
              });
            }}
          >
            <Ionicons name="share-social-outline" size={16} color={theme.primaryLight} />
            <Text style={s.shareText}>Share</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={s.homeButton}
            onPress={() => router.replace('/(tabs)')}
          >
            <Text style={s.homeButtonText}>Back to Dashboard</Text>
            <Ionicons name="arrow-forward" size={16} color="#fff" />
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={s.container}>
      <Text style={s.title}>Post-Workout Feedback</Text>
      <Text style={s.subtitle}>
        {plural(loggedSets.length, 'set')} logged · Help the AI learn what works for you
      </Text>

      <Text style={s.label}>Session RPE (1-10)</Text>
      <View style={s.ratingRow}>
        {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((v) => (
          <TouchableOpacity
            key={v}
            accessibilityRole="radio"
            accessibilityLabel={`Session effort ${v} of 10`}
            accessibilityState={{ selected: rpe === v }}
            style={[s.ratingDot, rpe === v && s.ratingDotActive]}
            onPress={() => {
              Haptics.selectionAsync();
              setRpe(v);
            }}
          >
            <Text style={[s.ratingText, rpe === v && s.ratingTextActive]}>
              {v}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={s.label}>Enjoyment (1-10)</Text>
      <View style={s.ratingRow}>
        {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((v) => (
          <TouchableOpacity
            key={v}
            accessibilityRole="radio"
            accessibilityLabel={`Enjoyment ${v} of 10`}
            accessibilityState={{ selected: enj === v }}
            style={[s.ratingDot, enj === v && s.ratingDotActive]}
            onPress={() => {
              Haptics.selectionAsync();
              setEnj(v);
            }}
          >
            <Text style={[s.ratingText, enj === v && s.ratingTextActive]}>
              {v}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={s.label}>Notes</Text>
      <TextInput
        style={s.notesInput}
        multiline
        value={notes}
        onChangeText={setNotes}
        placeholder="Felt great, shoulder tight..."
        placeholderTextColor={theme.textMuted}
      />

      <TouchableOpacity testID="feedback-submit" style={s.submitButton} onPress={submit}>
        <Ionicons name="send" size={20} color="#fff" />
        <Text style={s.submitText}>Submit Feedback</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

function makeStyles(theme: ReturnType<typeof useTheme>['theme']) {
  return StyleSheet.create({
    container: { flex: 1, backgroundColor: theme.background, padding: 20 },
    title: { fontSize: 24, fontWeight: '700', color: theme.text, marginTop: 50, marginBottom: 4 },
    subtitle: { fontSize: 14, color: theme.textMuted, marginBottom: 24 },
    label: { fontSize: 14, fontWeight: '600', color: theme.textSecondary, marginBottom: 8, marginTop: 16 },
    ratingRow: { flexDirection: 'row', gap: 6 },
    // Ten dots share the row width, so they fit narrow phones and large text.
    ratingDot: {
      flex: 1, aspectRatio: 1, maxWidth: 44, borderRadius: 22,
      backgroundColor: theme.surface, alignItems: 'center', justifyContent: 'center',
      borderWidth: 1, borderColor: theme.border,
    },
    ratingDotActive: { backgroundColor: theme.primary, borderColor: theme.primary },
    ratingText: { fontSize: 14, fontWeight: '600', color: theme.textMuted },
    ratingTextActive: { color: '#fff' },
    notesInput: {
      backgroundColor: theme.surface, borderRadius: 12, padding: 16,
      color: theme.text, fontSize: 14, minHeight: 80, textAlignVertical: 'top',
    },
    submitButton: {
      flexDirection: 'row', backgroundColor: theme.primary, borderRadius: 12,
      padding: 16, alignItems: 'center', justifyContent: 'center', gap: 8,
      marginTop: 24, marginBottom: 40,
    },
    submitText: { color: '#fff', fontSize: 16, fontWeight: '700' },
    doneContainer: { flex: 1, alignItems: 'center', justifyContent: 'center' },
    trophyContainer: {
      width: 100, height: 100, borderRadius: 50,
      backgroundColor: 'rgba(234, 179, 8, 0.15)',
      alignItems: 'center', justifyContent: 'center', marginBottom: 24,
    },
    doneTitle: { fontSize: 28, fontWeight: '800', color: theme.text, marginBottom: 8 },
    doneSubtitle: { fontSize: 14, color: theme.textSecondary, textAlign: 'center', marginBottom: 32, paddingHorizontal: 20 },
    stats: { flexDirection: 'row', gap: 24, marginBottom: 32 },
    stat: { alignItems: 'center' },
    statValue: { fontSize: 24, fontWeight: '700', color: theme.text },
    statLabel: { fontSize: 12, color: theme.textMuted, marginTop: 4 },
    shareButton: {
      flexDirection: 'row', alignItems: 'center', gap: 6,
      paddingVertical: 12, paddingHorizontal: 20,
      borderRadius: 12, borderWidth: 1, borderColor: theme.border,
      marginBottom: 12,
    },
    shareText: { color: theme.primaryLight, fontSize: 14, fontWeight: '600' },
    homeButton: {
      flexDirection: 'row', backgroundColor: theme.primary, borderRadius: 12,
      padding: 16, paddingHorizontal: 32, alignItems: 'center', gap: 8,
    },
    homeButtonText: { color: '#fff', fontSize: 16, fontWeight: '700' },
  });
}
