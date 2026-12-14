ALTER TABLE doctors ADD COLUMN status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active','Inactive'));
ALTER TABLE doctors ADD COLUMN registered TEXT;
ALTER TABLE doctors ADD COLUMN registered_by INTEGER REFERENCES users(user_id);
UPDATE doctors SET status='Inactive',availability='Unavailable' WHERE availability='Inactive';
ALTER TABLE medical ADD COLUMN symptoms TEXT;
ALTER TABLE medical ADD COLUMN medication TEXT;
ALTER TABLE medical ADD COLUMN appointment_id TEXT REFERENCES appointments(id);
ALTER TABLE bills ADD COLUMN appointment_id TEXT REFERENCES appointments(id);
ALTER TABLE bills ADD COLUMN cancelled INTEGER NOT NULL DEFAULT 0 CHECK(cancelled IN (0,1) AND (cancelled=0 OR paid=0));
CREATE TABLE payments (
    id INTEGER PRIMARY KEY, bill_id TEXT NOT NULL REFERENCES bills(id),
    amount INTEGER NOT NULL CHECK(typeof(amount)='integer' AND amount>0),
    method TEXT CHECK(method IN ('Cash','Bank Transfer','Mobile Payment','Other')),
    paid_on TEXT, recorded_by INTEGER REFERENCES users(user_id), recorded_at TEXT,
    opening INTEGER NOT NULL DEFAULT 0 CHECK(opening IN (0,1)),
    CHECK(opening=1 OR (paid_on IS NOT NULL AND method IS NOT NULL AND recorded_by IS NOT NULL AND recorded_at IS NOT NULL))
);
INSERT INTO payments(bill_id,amount,opening) SELECT id,paid,1 FROM bills WHERE paid>0;
CREATE INDEX payments_by_bill ON payments(bill_id);
CREATE INDEX payments_by_day ON payments(paid_on);
CREATE INDEX visits_by_appointment ON medical(appointment_id);
CREATE INDEX bills_by_appointment ON bills(appointment_id);
CREATE INDEX appointments_by_time ON appointments(starts,status);
ALTER TABLE logs ADD COLUMN module TEXT NOT NULL DEFAULT 'Legacy';
ALTER TABLE logs ADD COLUMN result TEXT NOT NULL DEFAULT 'Success';
UPDATE logs SET result='Failure' WHERE action LIKE '%failed%';
INSERT INTO settings VALUES ('lock_minutes','5');
PRAGMA user_version=2;
