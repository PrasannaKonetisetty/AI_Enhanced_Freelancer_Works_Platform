-- Additive migration for existing Phase 1 PostgreSQL databases.
ALTER TABLE freelancer_profiles
    ADD COLUMN IF NOT EXISTS preferred_categories TEXT NOT NULL DEFAULT '';
ALTER TABLE freelancer_profiles
    ADD COLUMN IF NOT EXISTS budget_min NUMERIC(10,2);
ALTER TABLE freelancer_profiles
    ADD COLUMN IF NOT EXISTS budget_max NUMERIC(10,2);
