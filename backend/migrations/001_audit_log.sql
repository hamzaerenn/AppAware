-- YGB 3.2.1.3 — Tüm başarılı/başarısız giriş denemeleri için Audit Log tablosu
CREATE TABLE IF NOT EXISTS audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,           -- LOGIN_SUCCESS, LOGIN_FAILED, LOGIN_LOCKED
    username VARCHAR(150),
    user_id INTEGER,
    ip_address VARCHAR(64),
    user_agent VARCHAR(255),
    detail TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_log_created ON audit_log(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_log_username ON audit_log(username);
