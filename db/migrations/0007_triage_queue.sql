-- 0007: grouped alerts and the analyst's queue (decision D24).

BEGIN;

-- A rule with a `grouping` block (rules/*.yml) adds repeats to the open alert instead of raising
-- a new one. group_key holds the grouping field values, occurrences the number of failures.
ALTER TABLE alerts ADD COLUMN group_key text;
ALTER TABLE alerts ADD COLUMN occurrences integer NOT NULL DEFAULT 1 CHECK (occurrences >= 1);

CREATE INDEX alerts_group_idx ON alerts (group_key, host, last_event_time)
    WHERE group_key IS NOT NULL;

-- What a person works from. The model never closes or hides an alert: a "likely false positive"
-- that passed every automatic check only lowers the priority shown here. The verdict stops
-- counting when the alert gets worse and goes back to 'new'.
CREATE VIEW alert_queue AS
SELECT a.alert_id, p.priority, a.severity, a.status, a.created_at, a.host, r.title, a.occurrences,
       t.output ->> 'assessment' AS assessment,
       t.output ->> 'explanation' AS explanation,
       t.output -> 'proposed_action' AS proposed_action,
       t.validation_errors, t.triage_id
FROM alerts a
JOIN rules r USING (rule_version_id)
LEFT JOIN LATERAL (
    -- Live triage only: experiment runs have a condition.
    SELECT triage_id, output, validation_errors FROM triage_outputs
    WHERE alert_id = a.alert_id AND condition IS NULL
    ORDER BY triage_id DESC LIMIT 1
) t ON true
CROSS JOIN LATERAL (
    SELECT CASE WHEN a.status <> 'new' AND t.validation_errors = '{}'
                     AND t.output ->> 'assessment' = 'likely_false_positive'
                THEN 'low' ELSE a.severity END AS priority
) p
WHERE a.status <> 'closed'
ORDER BY array_position(ARRAY['critical', 'high', 'medium', 'low', 'informational'], p.priority),
         a.created_at DESC;

INSERT INTO schema_migrations (version) VALUES ('0007_triage_queue');

COMMIT;
