CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) UNIQUE NOT NULL,
    industry VARCHAR(100) NOT NULL,
    tier VARCHAR(30) NOT NULL,
    account_owner VARCHAR(120) NOT NULL
);

CREATE TABLE IF NOT EXISTS issues (
    id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL
        REFERENCES customers(id)
        ON DELETE CASCADE,
    title VARCHAR(250) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(30) NOT NULL,
    priority VARCHAR(30) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS issue_updates (
    id SERIAL PRIMARY KEY,
    issue_id INT NOT NULL
        REFERENCES issues(id)
        ON DELETE CASCADE,
    updated_by VARCHAR(120) NOT NULL,
    comment TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS next_actions (
    id SERIAL PRIMARY KEY,
    issue_id INT NOT NULL
        REFERENCES issues(id)
        ON DELETE CASCADE,
    action TEXT NOT NULL,
    owner VARCHAR(120),
    status VARCHAR(30) DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS next_actions (
    id SERIAL PRIMARY KEY,

    issue_id INT NOT NULL
        REFERENCES issues(id)
        ON DELETE CASCADE,

    action TEXT NOT NULL,
    owner VARCHAR(120),
    status VARCHAR(30) NOT NULL
        DEFAULT 'pending',

    created_by VARCHAR(120) NOT NULL,

    created_at TIMESTAMPTZ
        DEFAULT NOW(),

    updated_at TIMESTAMPTZ
        DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_events (
    id SERIAL PRIMARY KEY,
    request_id VARCHAR(64),
    username VARCHAR(120) NOT NULL,
    roles TEXT[] NOT NULL DEFAULT '{}',
    action VARCHAR(120) NOT NULL,
    resource_type VARCHAR(80) NOT NULL,
    resource_identifier VARCHAR(250),
    conversation_id VARCHAR(120),
    tool_name VARCHAR(120),
    success BOOLEAN NOT NULL,
    duration_ms NUMERIC(12, 2),
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);





INSERT INTO customers(name,industry,tier,account_owner) VALUES
('Client X','Financial Services','Gold','John Doe'),
('Globex Ltd','Manufacturing','Silver','Daniel Fields'),
('Initech','Technology','Gold','Priya Nair') ON CONFLICT DO NOTHING;

INSERT INTO issues(customer_id,title,description,status,priority,created_at,updated_at)
SELECT id,'API timeout in production','Intermittent timeouts affect account lookups.','open','critical',NOW()-INTERVAL '5 days',NOW()-INTERVAL '2 hours'
FROM customers WHERE name='Client X' AND NOT EXISTS(SELECT 1 FROM issues WHERE title='API timeout in production');
INSERT INTO issues(customer_id,title,description,status,priority,created_at,updated_at)
SELECT id,'Incorrect monthly invoice','Customer disputes June usage charges.','open','high',NOW()-INTERVAL '8 days',NOW()-INTERVAL '1 day'
FROM customers WHERE name='Client X' AND NOT EXISTS(SELECT 1 FROM issues WHERE title='Incorrect monthly invoice');
INSERT INTO issues(customer_id,title,description,status,priority,created_at,updated_at)
SELECT id,'SSO configuration request','Help required configuring SAML SSO.','open','medium',NOW()-INTERVAL '3 days',NOW()-INTERVAL '4 hours'
FROM customers WHERE name='Globex Ltd' AND NOT EXISTS(SELECT 1 FROM issues WHERE title='SSO configuration request');

INSERT INTO issue_updates(issue_id,updated_by,comment,created_at)
SELECT id,'bob','Reproduced timeout and collected correlation IDs.',NOW()-INTERVAL '1 day'
FROM issues WHERE title='API timeout in production' AND NOT EXISTS(SELECT 1 FROM issue_updates WHERE issue_id=issues.id);
INSERT INTO issue_updates(issue_id,updated_by,comment,created_at)
SELECT id,'bob','Engineering found connection-pool exhaustion; patch is under test.',NOW()-INTERVAL '2 hours'
FROM issues WHERE title='API timeout in production' AND (SELECT COUNT(*) FROM issue_updates WHERE issue_id=issues.id)<2;

