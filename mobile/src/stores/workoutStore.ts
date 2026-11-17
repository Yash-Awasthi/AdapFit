import { create } from 'zustand';
import { api } from '../services/api';
import { localDay } from '../utils/date';

export interface Exercise {
  exercise_id: string;
  name: string;
  target_muscle: string;
  sets: number;
  target_reps: string;
  target_rpe?: number;
  gif_url?: string;
  rest_seconds?: number;
}

interface Workout {
  workout_id: string;
  title: string;
  exercises: Exercise[];
  adaptation_rationale: string;
}

export interface LoggedSet {
  exercise_id: string;
  name: string;
  set_number: number;
  weight_kg: number;
  reps_completed: number;
  rpe: number;
}

interface WorkoutStore {
  workouts: Workout[];
  loading: boolean;
  generating: boolean;
  error: string | null;
  fetchWorkouts: (userId: string) => Promise<void>;
  generateWorkout: (userId: string, duration?: number) => Promise<Workout | null>;
  clear: () => void;

  // Active session — the workout currently being logged in workout-active.tsx
  activeWorkout: Workout | null;
  loggedSets: LoggedSet[];
  startedAt: number | null;
  startWorkout: (workout: Workout) => void;
  logSet: (set: LoggedSet) => void;
  endWorkout: () => void;
}

export const useWorkoutStore = create<WorkoutStore>((set, _get) => ({
  workouts: [],
  loading: false,
  generating: false,
  error: null,
  activeWorkout: null,
  loggedSets: [],
  startedAt: null,

  fetchWorkouts: async (userId: string) => {
    set({ loading: true, error: null });
    try {
      const res = await api.getWorkouts(userId, 7);
      set({ workouts: res.items || [], loading: false });
    } catch (_e) {
      set({ error: 'Failed to fetch workouts', loading: false });
    }
  },

  generateWorkout: async (userId: string, duration = 45) => {
    set({ generating: true, error: null });
    try {
      const workout = await api.generateWorkout({
        user_id: userId,
        target_date: localDay(),
        target_duration_minutes: duration,
      });
      set((state) => ({
        workouts: [workout, ...state.workouts],
        generating: false,
      }));
      return workout;
    } catch (_e) {
      set({ error: 'Failed to generate workout', generating: false });
      return null;
    }
  },

  clear: () => set({ workouts: [], loading: false, generating: false, error: null }),

  startWorkout: (workout: Workout) =>
    set({ activeWorkout: workout, loggedSets: [], startedAt: Date.now() }),

  logSet: (loggedSet: LoggedSet) =>
    set((state) => ({ loggedSets: [...state.loggedSets, loggedSet] })),

  endWorkout: () => set({ activeWorkout: null, loggedSets: [], startedAt: null }),
}));
