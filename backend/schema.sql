DROP TABLE IF EXISTS owner_codes, dues, promises, visits, billing, visit_log, outlets, bdms, settings CASCADE;

CREATE TABLE bdms (
    code      text PRIMARY KEY,
    name      text NOT NULL,
    territory text NOT NULL,
    phone     text,
    joined    date
);

CREATE TABLE outlets (
    code               text PRIMARY KEY,
    name               text NOT NULL,
    type               text NOT NULL,
    town               text NOT NULL,
    owner_name         text,
    phone              text,
    onboarded          date,
    credit_days        integer NOT NULL,
    latitude           double precision,
    longitude          double precision,
    status             text,
    duplicate_of       text REFERENCES outlets(code),
    possible_duplicate boolean NOT NULL DEFAULT false
);
CREATE INDEX ON outlets (town);

CREATE TABLE billing (
    outlet_code text NOT NULL REFERENCES outlets(code),
    month       text NOT NULL,
    units       integer NOT NULL,
    value       bigint NOT NULL,
    PRIMARY KEY (outlet_code, month)
);

CREATE TABLE visit_log (
    id            text PRIMARY KEY,
    bdm_code      text NOT NULL REFERENCES bdms(code),
    outlet_code   text NOT NULL REFERENCES outlets(code),
    visit_date    date NOT NULL,
    check_in      time,
    duration_mins integer,
    purpose       text,
    remarks       text
);
CREATE INDEX ON visit_log (outlet_code, visit_date);

CREATE TABLE settings (
    key   text PRIMARY KEY,
    value text NOT NULL
);

-- Everything below is created by the app. visit_date is the demo date;
-- visited_at and code expiry use the real clock.
CREATE TABLE visits (
    id                 serial PRIMARY KEY,
    bdm_code           text NOT NULL REFERENCES bdms(code),
    outlet_code        text NOT NULL REFERENCES outlets(code),
    visit_date         date NOT NULL,
    visited_at         timestamptz NOT NULL DEFAULT now(),
    confirmed          boolean NOT NULL,
    unconfirmed_reason text,
    answers            jsonb NOT NULL,
    collected          bigint NOT NULL,
    phones             integer NOT NULL,
    order_value        bigint NOT NULL,
    paid_now           bigint NOT NULL,
    UNIQUE (outlet_code, visit_date)
);

CREATE TABLE promises (
    id          serial PRIMARY KEY,
    visit_id    integer NOT NULL REFERENCES visits(id),
    outlet_code text NOT NULL REFERENCES outlets(code),
    bdm_code    text NOT NULL REFERENCES bdms(code),
    help        text NOT NULL,
    note        text,
    due_date    date NOT NULL,
    status      text NOT NULL DEFAULT 'open',  -- open, done, not_done
    reason      text,                          -- why it was not done
    closed_on   date
);

CREATE TABLE dues (
    id          serial PRIMARY KEY,
    visit_id    integer NOT NULL REFERENCES visits(id),
    outlet_code text NOT NULL REFERENCES outlets(code),
    amount      bigint NOT NULL,
    remaining   bigint NOT NULL,
    pay_by      date NOT NULL
);

CREATE TABLE owner_codes (
    id          serial PRIMARY KEY,
    outlet_code text NOT NULL REFERENCES outlets(code),
    code        text NOT NULL,
    draft_hash  text NOT NULL,
    expires_at  timestamptz NOT NULL,
    tries       integer NOT NULL DEFAULT 0,
    used        boolean NOT NULL DEFAULT false
);
