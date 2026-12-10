-- Measurement-to-model evidence ledger.
-- Apply through the project's reviewed Supabase migration process before enabling the API.
create table if not exists public.measurement_trace_events (
  event_id uuid primary key default gen_random_uuid(),
  trace_id uuid not null,
  owner_id uuid not null,
  sequence integer not null check (sequence >= 0),
  event_type text not null check (char_length(event_type) between 1 and 80),
  source_id text,
  measurement_id text,
  payload jsonb not null,
  -- Keep the original RFC3339 representation; timestamptz would normalize it
  -- on round-trip and change the canonical bytes covered by event_hash.
  occurred_at text not null,
  previous_event_hash text,
  event_hash text not null check (event_hash ~ '^[0-9a-f]{64}$'),
  created_at timestamptz not null default now(),
  unique (trace_id, sequence),
  unique (event_hash)
);

create index if not exists measurement_trace_owner_trace_sequence_idx
  on public.measurement_trace_events (owner_id, trace_id, sequence);

create unique index if not exists measurement_trace_source_measurement_once_idx
  on public.measurement_trace_events (source_id, measurement_id)
  where event_type = 'quality_checks_passed'
    and source_id is not null and measurement_id is not null;

alter table public.measurement_trace_events enable row level security;
alter table public.measurement_trace_events force row level security;

revoke update, delete, truncate on public.measurement_trace_events from anon, authenticated, service_role;
grant select, insert on public.measurement_trace_events to service_role;

-- Access is backend-only through SUPABASE_SERVICE_ROLE_KEY. No end-user policy
-- is granted; operator access is mediated by the authenticated Next.js proxy.

drop policy if exists measurement_trace_events_client_select on public.measurement_trace_events;
drop policy if exists measurement_trace_events_client_insert on public.measurement_trace_events;
drop policy if exists measurement_trace_events_client_update on public.measurement_trace_events;
drop policy if exists measurement_trace_events_client_delete on public.measurement_trace_events;

create or replace function public.reject_measurement_trace_event_mutation()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
  raise exception 'measurement_trace_events is append-only';
end;
$$;

drop trigger if exists measurement_trace_events_immutable on public.measurement_trace_events;
create trigger measurement_trace_events_immutable
before update or delete on public.measurement_trace_events
for each row execute function public.reject_measurement_trace_event_mutation();

comment on table public.measurement_trace_events is
  'Append-only evidence chain from received measurement to model execution and operator record';
comment on column public.measurement_trace_events.event_hash is
  'SHA-256 over canonical JSON for this event, including the previous event hash';
