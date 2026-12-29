DROP TABLE IF EXISTS billing, visit_log, outlets, bdms, settings CASCADE;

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
