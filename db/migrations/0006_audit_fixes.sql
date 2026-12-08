-- 0006: two fixes from the 2026-11-23 ponytail audit.
--
-- 1. Drop detect.watermarks. Detection runs inline at ingest, one writer, in the same
--    transaction as the event (decision D11), so no polling loop reads a watermark. A loop
--    built later (only if the F2 load test needs SQL views) must not trust identity order
--    with several writers; see docs/design/postgresql-storage.md.
-- 2. An approval must cite a playbook for one of the alert's own ATT&CK techniques, so a
--    "log cleared" alert cannot be closed by approving the brute-force playbook's block_ip.

BEGIN;

DROP TABLE IF EXISTS detect.watermarks;

CREATE OR REPLACE FUNCTION approvals_check() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    step_action text;
    triage_alert bigint;
    playbook_technique text;
    alert_techniques text[];
BEGIN
    IF TG_OP = 'UPDATE' THEN
        -- A decision is final; only the execution result may be filled in, once.
        IF (NEW.triage_id, NEW.alert_id, NEW.playbook_version_id, NEW.step_id,
            NEW.response_action, NEW.target, NEW.decision, NEW.decided_by, NEW.decided_at,
            NEW.reason)
           IS DISTINCT FROM
           (OLD.triage_id, OLD.alert_id, OLD.playbook_version_id, OLD.step_id,
            OLD.response_action, OLD.target, OLD.decision, OLD.decided_by, OLD.decided_at,
            OLD.reason) THEN
            RAISE EXCEPTION 'approval % is final; only execution fields can change',
                OLD.approval_id;
        END IF;
        IF OLD.executed_at IS NOT NULL THEN
            RAISE EXCEPTION 'approval % was already executed', OLD.approval_id;
        END IF;
        RETURN NEW;
    END IF;

    SELECT response_action INTO step_action
    FROM playbook_steps
    WHERE playbook_version_id = NEW.playbook_version_id AND step_id = NEW.step_id;
    IF step_action IS DISTINCT FROM NEW.response_action THEN
        RAISE EXCEPTION 'playbook step % does not allow action %', NEW.step_id,
            NEW.response_action;
    END IF;

    SELECT alert_id INTO triage_alert FROM triage_outputs WHERE triage_id = NEW.triage_id;
    IF triage_alert IS DISTINCT FROM NEW.alert_id THEN
        RAISE EXCEPTION 'triage output % belongs to alert %, not %', NEW.triage_id,
            triage_alert, NEW.alert_id;
    END IF;

    SELECT technique INTO playbook_technique
    FROM playbooks WHERE playbook_version_id = NEW.playbook_version_id;
    SELECT technique_ids INTO alert_techniques FROM alerts WHERE alert_id = NEW.alert_id;
    IF (playbook_technique = ANY (alert_techniques)) IS NOT TRUE THEN
        RAISE EXCEPTION 'playbook for % does not cover alert % (techniques %)',
            playbook_technique, NEW.alert_id, alert_techniques;
    END IF;
    RETURN NEW;
END;
$$;

INSERT INTO schema_migrations (version) VALUES ('0006_audit_fixes');

COMMIT;
