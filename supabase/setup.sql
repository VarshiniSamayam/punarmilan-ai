begin;

create table if not exists public.punarmilan_workspaces (
    id text primary key check (id ~ '^[a-f0-9]{16}$'),
    state jsonb not null,
    revision bigint not null default 1 check (revision > 0)
);

alter table public.punarmilan_workspaces enable row level security;
revoke all on public.punarmilan_workspaces from public, anon, authenticated;
grant select, insert, update on public.punarmilan_workspaces to service_role;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('punarmilan-images', 'punarmilan-images', false, 4194304, array['image/jpeg'])
on conflict (id) do update set public = false;

commit;
