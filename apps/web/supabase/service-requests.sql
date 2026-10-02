-- À exécuter dans Supabase SQL Editor avant de publier le formulaire.
create table if not exists public.service_requests (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  first_name text not null,
  last_name text not null,
  email text not null,
  phone text not null,
  profession text not null,
  organization text,
  request_type text not null check (request_type in ('test', 'demo', 'pilot')),
  subject text not null,
  details text not null,
  timeline text,
  status text not null default 'new' check (status in ('new', 'in_progress', 'completed', 'archived')),
  source text not null default 'pricing-page'
);

alter table public.service_requests enable row level security;

drop policy if exists "Anyone can submit service requests" on public.service_requests;
create policy "Anyone can submit service requests"
  on public.service_requests for insert
  to anon, authenticated
  with check (true);

revoke select, update, delete on public.service_requests from anon, authenticated;
grant insert on public.service_requests to anon, authenticated;
