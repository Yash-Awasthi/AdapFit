/**
 * Peer support — find a partner, join a circle, post anonymously, report.
 *
 * Two rules the screen keeps: a circle's member list is never shown (the API
 * does not send it), and every report carries a reason before it is sent.
 */
import { useCallback, useEffect, useState } from 'react';
import { View, Text, ScrollView, TouchableOpacity, StyleSheet, TextInput, Alert } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { colors, spacing } from '../../src/theme';
import { GlassCard, SectionHeaderPremium } from '../../src/components/PremiumComponents';
import { asArray, getJson, postJson } from '../../src/services/http';
import { plural } from '../../src/utils/plural';
import { useUserStore } from '../../src/stores';

const TINT = '#14B8A6';
const REASONS = ['harassment', 'spam', 'unsafe advice', 'other'];

interface Circle { circle_id: string; name: string; topic: string; members: number; max_members: number; daily_prompt: string }
interface Message { id: string; name: string; text: string; created_at: number }

export default function PeerSupportScreen() {
  const userId = useUserStore((s) => s.userId);
  const [partner, setPartner] = useState<any>(null);
  const [circles, setCircles] = useState<Circle[]>([]);
  const [openCircle, setOpenCircle] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState('');
  const [name, setName] = useState('');
  const [topic, setTopic] = useState('general');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!userId) return;
    const [p, c] = await Promise.all([getJson<any>(`/peer-support/find-peer/${userId}`), getJson<any>('/peer-support/circles')]);
    setPartner(p?.match ?? p?.data?.match ?? null);
    setCircles(asArray<Circle>(c?.data));
  }, [userId]);

  useEffect(() => { load(); }, [load]);

  const open = async (circleId: string) => {
    if (openCircle === circleId) { setOpenCircle(null); return; }
    setOpenCircle(circleId);
    const body = await getJson<any>(`/peer-support/circles/${circleId}/messages`);
    setMessages(asArray<Message>(body?.data));
  };

  const join = async (circleId: string) => {
    if (!userId) return;
    await postJson(`/peer-support/circle/${circleId}/join?user_id=${userId}`);
    await load();
    await open(circleId);
  };

  const post = async () => {
    if (!userId || !openCircle || !draft.trim()) return;
    setBusy(true);
    const result = await postJson<any>('/peer-support/messages', { user_id: userId, circle_id: openCircle, text: draft.trim(), anonymous: true });
    setBusy(false);
    if (result && result.success === false) {
      Alert.alert('Not posted', String(result.error || 'Try again in a moment.'));
      return;
    }
    setDraft('');
    const body = await getJson<any>(`/peer-support/circles/${openCircle}/messages`);
    setMessages(asArray<Message>(body?.data));
  };

  const create = async () => {
    if (!userId || !name.trim()) return;
    await postJson('/peer-support/circle', { user_id: userId, data: { name: name.trim(), topic: topic.trim() || 'general' } });
    setName('');
    await load();
  };

  const report = (person: any) => {
    if (!userId || !person?.user_id) return;
    Alert.alert(
      `Report ${person.anonymous_name || 'this member'}?`,
      'A moderator sees your account id and the reason. The other person is not told.',
      [
        { text: 'Cancel', style: 'cancel' },
        ...REASONS.map((reason) => ({
          text: reason,
          onPress: async () => {
            const result = await postJson<any>('/peer-support/report', {
              reporter_id: userId, reported_id: person.user_id, reason, circle_id: null,
            });
            Alert.alert('Reported', result?.data?.duplicate ? 'You already reported this member — nothing was sent twice.' : 'Thank you. A moderator will look at it.');
          },
        })),
      ],
    );
  };

  const crisis = async () => {
    if (!userId) return;
    const result = await postJson<any>('/peer-support/crisis?user_id=' + userId);
    const lines = asArray<any>(result?.data?.resources).map((r: any) => `${r.name || r.region}: ${r.number || r.phone || ''}`).join('\n');
    Alert.alert('Help now', lines || 'Please call your local emergency number.', [{ text: 'Close' }]);
  };

  return (
    <View style={styles.container}>
      <LinearGradient colors={[TINT, '#0F766E']} style={styles.hero}>
        <Text style={styles.heroTitle}>Peer support</Text>
        <Text style={styles.heroMuted}>Someone who has been where you are. Not a clinician.</Text>
      </LinearGradient>

      <ScrollView contentContainerStyle={{ paddingBottom: 40 }}>
        <View style={styles.section}>
          <SectionHeaderPremium title="Your partner" icon="people" iconColor={TINT} />
          <GlassCard>
            {partner ? (
              <>
                <Text style={styles.title}>{partner.anonymous_name || 'A peer'}</Text>
                <Text style={styles.sub}>{partner.compatibility_score ?? 0}% match · {plural(asArray(partner.shared_goals).length, 'shared goal')}</Text>
                <Text style={styles.link} onPress={() => report(partner)}>Report this member</Text>
              </>
            ) : (
              <Text style={styles.sub}>No match yet. Circles below are open to everyone — that is often the faster way in.</Text>
            )}
            <TouchableOpacity style={[styles.btn, styles.ghost]} onPress={crisis} testID="peer-crisis">
              <Text style={[styles.btnText, { color: TINT }]}>I need help right now</Text>
            </TouchableOpacity>
          </GlassCard>
        </View>

        <View style={styles.section}>
          <SectionHeaderPremium title="Circles" icon="people-circle" iconColor={TINT} />
          {circles.length === 0 ? <Text style={styles.sub}>No circles yet. Start the first one.</Text> : null}
          {circles.map((c) => (
            <GlassCard key={c.circle_id} style={styles.gap}>
              <TouchableOpacity onPress={() => open(c.circle_id)} testID={`circle-${c.circle_id}`}>
                <Text style={styles.title}>{c.name}</Text>
                <Text style={styles.sub}>{c.topic} · {c.members}/{c.max_members} members</Text>
                <Text style={styles.body}>{c.daily_prompt}</Text>
              </TouchableOpacity>
              {openCircle === c.circle_id ? (
                <View style={styles.box}>
                  {messages.length === 0 ? <Text style={styles.sub}>No posts yet. Yours would be first.</Text> : null}
                  {messages.map((m) => (
                    <View key={m.id} style={styles.gap}>
                      <Text style={styles.sub}>{m.name}</Text>
                      <Text style={styles.body}>{m.text}</Text>
                    </View>
                  ))}
                  <TextInput style={styles.input} value={draft} onChangeText={setDraft} placeholder="Share what is true today"
                    placeholderTextColor={colors.text.muted} multiline testID="circle-message" />
                  <TouchableOpacity style={styles.btn} onPress={post} disabled={busy} testID="circle-post">
                    <Text style={styles.btnText}>{busy ? 'Posting…' : 'Post anonymously'}</Text>
                  </TouchableOpacity>
                </View>
              ) : (
                <TouchableOpacity style={styles.btn} onPress={() => join(c.circle_id)} testID={`circle-join-${c.circle_id}`}>
                  <Text style={styles.btnText}>Join</Text>
                </TouchableOpacity>
              )}
            </GlassCard>
          ))}
        </View>

        <View style={styles.section}>
          <SectionHeaderPremium title="Start a circle" icon="add-circle" iconColor={TINT} />
          <GlassCard>
            <TextInput style={styles.input} value={name} onChangeText={setName} placeholder="Name, e.g. Morning crew" placeholderTextColor={colors.text.muted} />
            <TextInput style={[styles.input, { marginTop: 8 }]} value={topic} onChangeText={setTopic} placeholder="Topic, e.g. knee rehab" placeholderTextColor={colors.text.muted} />
            <TouchableOpacity style={styles.btn} onPress={create} testID="circle-create"><Text style={styles.btnText}>Create circle</Text></TouchableOpacity>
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
  body: { color: colors.text.secondary, fontSize: 14, marginTop: 4 },
  box: { borderWidth: 1, borderColor: colors.surface.border, borderRadius: 10, padding: 10, marginTop: 10 },
  input: { backgroundColor: colors.bg.card, borderRadius: 12, padding: 12, color: colors.text.primary, borderWidth: 1, borderColor: colors.surface.border, marginTop: 10 },
  btn: { backgroundColor: TINT, borderRadius: 12, padding: 12, alignItems: 'center', marginTop: 10 },
  ghost: { backgroundColor: 'transparent', borderWidth: 1, borderColor: TINT },
  btnText: { color: '#fff', fontWeight: '700' },
  link: { color: '#F87171', fontSize: 13, marginTop: 12 },
});
