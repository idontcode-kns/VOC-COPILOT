-- Copilot Pulse: initial schema
-- Requires PostgreSQL 14+ with the pgvector extension (Supabase Free provides both).
-- Embedding dimension is 384 (all-MiniLM-L6-v2). Changing it requires a new migration.

create extension if not exists vector;

-- ---------------------------------------------------------------
-- Shared trigger: keep updated_at current
-- ---------------------------------------------------------------
create or replace function set_updated_at() returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

-- ---------------------------------------------------------------
-- products
-- ---------------------------------------------------------------
create table if not exists products (
    id           uuid primary key default gen_random_uuid(),
    slug         text not null unique,
    name         text not null,
    company      text not null,
    description  text,
    category     text,
    is_default   boolean not null default false,
    is_demo      boolean not null default false,
    metadata     jsonb not null default '{}'::jsonb,
    created_at   timestamptz not null default now(),
    updated_at   timestamptz not null default now()
);

-- ---------------------------------------------------------------
-- sources (connector registry; reviews.source references sources.name)
-- ---------------------------------------------------------------
create table if not exists sources (
    name                 text primary key,
    display_name         text not null,
    support_level        text not null
        check (support_level in (
            'SUPPORTED_DIRECTLY', 'SUPPORTED_WITH_USER_API_KEY',
            'SUPPORTED_WITH_AUTHORIZATION', 'OPTIONAL', 'DEMO_ONLY')),
    enabled              boolean not null default true,
    requires_credentials boolean not null default false,
    description          text,
    created_at           timestamptz not null default now(),
    updated_at           timestamptz not null default now()
);

-- ---------------------------------------------------------------
-- themes (AI-created themes allowed: is_ai_generated)
-- ---------------------------------------------------------------
create table if not exists themes (
    id               uuid primary key default gen_random_uuid(),
    product_id       uuid not null references products(id) on delete cascade,
    name             text not null,
    slug             text not null,
    description      text,
    is_ai_generated  boolean not null default false,
    embedding        vector(384),
    metadata         jsonb not null default '{}'::jsonb,
    created_at       timestamptz not null default now(),
    updated_at       timestamptz not null default now(),
    unique (product_id, slug)
);

-- ---------------------------------------------------------------
-- problems
-- ---------------------------------------------------------------
create table if not exists problems (
    id                uuid primary key default gen_random_uuid(),
    product_id        uuid not null references products(id) on delete cascade,
    title             text not null,
    description       text,
    theme_id          uuid references themes(id) on delete set null,
    theme             text,
    severity          text check (severity in ('low', 'medium', 'high', 'critical')),
    frequency         integer not null default 0 check (frequency >= 0),
    growth_rate       real not null default 0,
    source_count      integer not null default 0 check (source_count >= 0),
    recency_score     real not null default 0 check (recency_score between 0 and 1),
    evidence_strength real not null default 0 check (evidence_strength between 0 and 1),
    ai_confidence     real check (ai_confidence between 0 and 1),
    first_seen        timestamptz,
    last_seen         timestamptz,
    status            text not null default 'active'
        check (status in ('emerging', 'active', 'monitoring', 'resolved')),
    centroid          vector(384),
    metadata          jsonb not null default '{}'::jsonb,
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now(),
    unique (product_id, title)
);

-- ---------------------------------------------------------------
-- reviews (canonical normalized feedback record)
-- ---------------------------------------------------------------
create table if not exists reviews (
    id                uuid primary key default gen_random_uuid(),
    product_id        uuid not null references products(id) on delete cascade,
    source            text not null references sources(name),
    source_id         text not null,
    source_url        text check (source_url is null or source_url ~* '^https?://'),
    company           text,
    product           text,
    title             text,
    text              text not null check (length(btrim(text)) > 0),
    rating            smallint check (rating between 1 and 5),
    author            text,
    published_at      timestamptz,
    collected_at      timestamptz not null default now(),
    language          text not null default 'en',
    sentiment         text check (sentiment in ('positive', 'negative', 'neutral', 'mixed')),
    sentiment_score   real check (sentiment_score between -1 and 1),
    theme_id          uuid references themes(id) on delete set null,
    theme             text,
    problem_id        uuid references problems(id) on delete set null,
    problem           text,
    severity          text check (severity in ('low', 'medium', 'high', 'critical')),
    feature           text,
    intent            text,
    confidence        real check (confidence between 0 and 1),
    evidence_strength real check (evidence_strength between 0 and 1),
    version           text,
    country           text,
    platform          text,
    helpful_count     integer not null default 0 check (helpful_count >= 0),
    review_hash       text not null,
    duplicate_group   uuid,
    is_duplicate      boolean not null default false,
    is_demo           boolean not null default false,
    embedding         vector(384),
    embedding_model   text,
    metadata          jsonb not null default '{}'::jsonb,
    search_tsv        tsvector generated always as (
                          to_tsvector('english', coalesce(title, '') || ' ' || text)
                      ) stored,
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now(),
    unique (product_id, source, source_id)
);

create index if not exists reviews_product_published_idx on reviews (product_id, published_at desc);
create index if not exists reviews_source_idx            on reviews (source);
create index if not exists reviews_sentiment_idx         on reviews (sentiment);
create index if not exists reviews_severity_idx          on reviews (severity);
create index if not exists reviews_theme_idx             on reviews (theme_id);
create index if not exists reviews_problem_idx           on reviews (problem_id);
create index if not exists reviews_hash_idx              on reviews (review_hash);
create index if not exists reviews_dupgroup_idx          on reviews (duplicate_group);
create index if not exists reviews_language_idx          on reviews (language);
create index if not exists reviews_tsv_idx               on reviews using gin (search_tsv);
create index if not exists reviews_embedding_hnsw_idx
    on reviews using hnsw (embedding vector_cosine_ops);

-- ---------------------------------------------------------------
-- review_duplicates (stored duplicate relationships; nothing is deleted)
-- ---------------------------------------------------------------
create table if not exists review_duplicates (
    review_id       uuid not null references reviews(id) on delete cascade,
    duplicate_of_id uuid not null references reviews(id) on delete cascade,
    method          text not null check (method in ('exact_hash', 'semantic')),
    similarity      real check (similarity between 0 and 1),
    created_at      timestamptz not null default now(),
    primary key (review_id, duplicate_of_id),
    check (review_id <> duplicate_of_id)
);

-- ---------------------------------------------------------------
-- problem_reviews (evidence links: problem -> supporting reviews)
-- ---------------------------------------------------------------
create table if not exists problem_reviews (
    problem_id  uuid not null references problems(id) on delete cascade,
    review_id   uuid not null references reviews(id) on delete cascade,
    similarity  real check (similarity between 0 and 1),
    created_at  timestamptz not null default now(),
    primary key (problem_id, review_id)
);
create index if not exists problem_reviews_review_idx on problem_reviews (review_id);

-- ---------------------------------------------------------------
-- product_events (official announcements; NOT customer feedback)
-- ---------------------------------------------------------------
create table if not exists product_events (
    id            uuid primary key default gen_random_uuid(),
    product_id    uuid not null references products(id) on delete cascade,
    title         text not null,
    description   text,
    event_type    text not null
        check (event_type in (
            'launch', 'feature_release', 'ui_redesign', 'pricing_change',
            'policy_change', 'model_update', 'outage', 'integration_release', 'other')),
    published_at  timestamptz not null,
    source_url    text check (source_url is null or source_url ~* '^https?://'),
    source_name   text,
    is_demo       boolean not null default false,
    metadata      jsonb not null default '{}'::jsonb,
    created_at    timestamptz not null default now(),
    updated_at    timestamptz not null default now(),
    unique (product_id, title, published_at)
);
create index if not exists product_events_product_date_idx on product_events (product_id, published_at desc);

-- ---------------------------------------------------------------
-- insights + evidence
-- ---------------------------------------------------------------
create table if not exists insights (
    id                uuid primary key default gen_random_uuid(),
    product_id        uuid not null references products(id) on delete cascade,
    title             text not null,
    body              text not null,
    insight_type      text not null default 'problem'
        check (insight_type in ('problem', 'theme', 'trend', 'event_comparison', 'source_divergence')),
    theme_id          uuid references themes(id) on delete set null,
    problem_id        uuid references problems(id) on delete set null,
    ai_confidence     real check (ai_confidence between 0 and 1),
    evidence_strength real check (evidence_strength between 0 and 1),
    time_range_start  timestamptz,
    time_range_end    timestamptz,
    limitations       text,
    status            text not null default 'proposed'
        check (status in ('proposed', 'accepted', 'dismissed', 'verified')),
    pm_decision       text,
    metadata          jsonb not null default '{}'::jsonb,
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now()
);
create index if not exists insights_product_idx on insights (product_id, created_at desc);

create table if not exists insight_evidence (
    insight_id  uuid not null references insights(id) on delete cascade,
    review_id   uuid not null references reviews(id) on delete cascade,
    relevance   real check (relevance between 0 and 1),
    created_at  timestamptz not null default now(),
    primary key (insight_id, review_id)
);

-- ---------------------------------------------------------------
-- investigations (optional PM workflow: DECISION -> VERIFY)
-- ---------------------------------------------------------------
create table if not exists investigations (
    id          uuid primary key default gen_random_uuid(),
    product_id  uuid not null references products(id) on delete cascade,
    insight_id  uuid references insights(id) on delete set null,
    question    text not null,
    status      text not null default 'open' check (status in ('open', 'in_progress', 'closed')),
    findings    jsonb not null default '{}'::jsonb,
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now()
);

-- ---------------------------------------------------------------
-- ingestion_runs (one row per connector run)
-- ---------------------------------------------------------------
create table if not exists ingestion_runs (
    id                  uuid primary key default gen_random_uuid(),
    source              text not null,
    status              text not null
        check (status in ('running', 'success', 'partial', 'failed', 'disabled')),
    started_at          timestamptz not null default now(),
    finished_at         timestamptz,
    records_discovered  integer not null default 0,
    records_inserted    integer not null default 0,
    records_skipped     integer not null default 0,
    duplicates          integer not null default 0,
    errors              integer not null default 0,
    message             text,
    details             jsonb not null default '{}'::jsonb
);
create index if not exists ingestion_runs_started_idx on ingestion_runs (started_at desc);

-- ---------------------------------------------------------------
-- updated_at triggers
-- ---------------------------------------------------------------
do $$
declare
    t text;
begin
    foreach t in array array[
        'products', 'sources', 'themes', 'problems', 'reviews',
        'product_events', 'insights', 'investigations'
    ]
    loop
        execute format('drop trigger if exists trg_%s_updated_at on %I', t, t);
        execute format(
            'create trigger trg_%s_updated_at before update on %I
             for each row execute function set_updated_at()', t, t);
    end loop;
end
$$;

-- ---------------------------------------------------------------
-- Row Level Security: enabled with NO policies. Supabase exposes the public
-- schema through its REST API using the anon key; with RLS on and no policies
-- that key can read nothing. The backend connects as the postgres role, which
-- bypasses RLS.
-- ---------------------------------------------------------------
do $$
declare
    t text;
begin
    foreach t in array array[
        'products', 'sources', 'themes', 'problems', 'reviews', 'review_duplicates',
        'problem_reviews', 'product_events', 'insights', 'insight_evidence',
        'investigations', 'ingestion_runs'
    ]
    loop
        execute format('alter table %I enable row level security', t);
    end loop;
end
$$;