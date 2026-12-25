-- All fixture roots belong to one versioned batch. Existing application tables are independent.
CREATE TABLE IF NOT EXISTS demo2_batch (
    id TEXT PRIMARY KEY, source TEXT NOT NULL, as_of TEXT NOT NULL, size INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS demo2_org (
    id TEXT PRIMARY KEY, batch TEXT NOT NULL REFERENCES demo2_batch ON DELETE CASCADE,
    name TEXT NOT NULL, kind TEXT NOT NULL, province TEXT NOT NULL, registration TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS demo2_product (
    model TEXT PRIMARY KEY, batch TEXT NOT NULL REFERENCES demo2_batch ON DELETE CASCADE,
    sector TEXT NOT NULL, name TEXT NOT NULL, brand TEXT NOT NULL, origin TEXT NOT NULL,
    unit TEXT NOT NULL, reference_net INTEGER NOT NULL, distributor TEXT NOT NULL REFERENCES demo2_org,
    specification TEXT NOT NULL, documents TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS demo2_profile (
    id TEXT PRIMARY KEY, batch TEXT NOT NULL REFERENCES demo2_batch ON DELETE CASCADE,
    kind TEXT NOT NULL, sector TEXT NOT NULL, province TEXT NOT NULL, revenue INTEGER NOT NULL,
    hours INTEGER NOT NULL, capital INTEGER NOT NULL, evidence TEXT NOT NULL, org TEXT NOT NULL REFERENCES demo2_org
);
CREATE TABLE IF NOT EXISTS demo2_stock (
    profile TEXT NOT NULL REFERENCES demo2_profile ON DELETE CASCADE, model TEXT NOT NULL REFERENCES demo2_product,
    quantity INTEGER NOT NULL, pack_size INTEGER NOT NULL, technical_group TEXT, PRIMARY KEY(profile,model)
);
CREATE TABLE IF NOT EXISTS demo2_tender (
    code TEXT PRIMARY KEY, batch TEXT NOT NULL REFERENCES demo2_batch ON DELETE CASCADE,
    title TEXT NOT NULL, sector TEXT NOT NULL, province TEXT NOT NULL,
    buyer TEXT NOT NULL REFERENCES demo2_org, inviter TEXT NOT NULL REFERENCES demo2_org,
    published TEXT NOT NULL, closes TEXT NOT NULL, status TEXT NOT NULL,
    method TEXT NOT NULL, budget INTEGER NOT NULL, award_date TEXT, contract_end TEXT,
    hours INTEGER NOT NULL, capital INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS demo2_revision (
    code TEXT NOT NULL REFERENCES demo2_tender ON DELETE CASCADE, version TEXT NOT NULL,
    issued TEXT NOT NULL, requirements TEXT NOT NULL, filename TEXT NOT NULL, hsmt_html TEXT NOT NULL,
    PRIMARY KEY(code,version)
);
CREATE TABLE IF NOT EXISTS demo2_line (
    code TEXT NOT NULL REFERENCES demo2_tender ON DELETE CASCADE, line INTEGER NOT NULL,
    model TEXT NOT NULL REFERENCES demo2_product, lot INTEGER NOT NULL, quantity INTEGER NOT NULL,
    unit TEXT NOT NULL, base_units INTEGER NOT NULL, vat_pct INTEGER, tax_basis TEXT NOT NULL,
    estimate_unit INTEGER NOT NULL, awarded_unit INTEGER, winner TEXT REFERENCES demo2_org,
    cost_unit INTEGER NOT NULL, match_expected TEXT NOT NULL, requested_spec TEXT NOT NULL,
    PRIMARY KEY(code,line)
);
CREATE TABLE IF NOT EXISTS demo2_offer (
    code TEXT NOT NULL, lot INTEGER NOT NULL, bidder TEXT NOT NULL REFERENCES demo2_org,
    price INTEGER NOT NULL, technical_score INTEGER NOT NULL, won INTEGER NOT NULL,
    FOREIGN KEY(code) REFERENCES demo2_tender ON DELETE CASCADE, PRIMARY KEY(code,lot,bidder)
);
CREATE TABLE IF NOT EXISTS demo2_review (
    code TEXT NOT NULL, version TEXT NOT NULL, profile TEXT NOT NULL REFERENCES demo2_profile,
    decision TEXT NOT NULL, reason TEXT NOT NULL, due TEXT NOT NULL, source_clause TEXT NOT NULL,
    FOREIGN KEY(code,version) REFERENCES demo2_revision ON DELETE CASCADE, PRIMARY KEY(code,version,profile)
);
CREATE TABLE IF NOT EXISTS demo2_asset (
    id TEXT PRIMARY KEY, batch TEXT NOT NULL REFERENCES demo2_batch ON DELETE CASCADE,
    name TEXT NOT NULL, category TEXT NOT NULL, province TEXT NOT NULL,
    organizer TEXT NOT NULL REFERENCES demo2_org, source_type TEXT NOT NULL, risk_clause TEXT NOT NULL,
    comparison_vnd INTEGER, image_name TEXT NOT NULL REFERENCES demo2_file
);
CREATE TABLE IF NOT EXISTS demo2_session (
    asset TEXT NOT NULL REFERENCES demo2_asset ON DELETE CASCADE, round INTEGER NOT NULL,
    sale_on TEXT NOT NULL, registration_until TEXT NOT NULL, deposit_until TEXT NOT NULL, opening INTEGER NOT NULL,
    deposit INTEGER NOT NULL, step INTEGER NOT NULL, outcome TEXT NOT NULL, final_vnd INTEGER,
    rules_html TEXT NOT NULL, PRIMARY KEY(asset,round)
);
CREATE TABLE IF NOT EXISTS demo2_file (
    name TEXT PRIMARY KEY, batch TEXT NOT NULL REFERENCES demo2_batch ON DELETE CASCADE,
    code TEXT REFERENCES demo2_tender ON DELETE CASCADE, purpose TEXT NOT NULL, content BLOB NOT NULL
);
