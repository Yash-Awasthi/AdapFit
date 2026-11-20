-- Erasure completeness: a user's own workout templates must not survive the account.
--
-- 001 created workout_templates.user_id with ON DELETE SET NULL, so deleting an
-- account left its custom templates behind, ownerless. A builtin template has
-- user_id NULL already and is unaffected by this change, which is why CASCADE is
-- safe here. Found by tests/test_erasure_coverage.py, which enumerates every
-- table that carries a user_id.
ALTER TABLE workout_templates DROP CONSTRAINT IF EXISTS workout_templates_user_id_fkey;
ALTER TABLE workout_templates
    ADD CONSTRAINT workout_templates_user_id_fkey
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
