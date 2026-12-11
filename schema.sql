create table if not exists ia_mensagens (
  id bigint generated always as identity primary key,
  texto text not null,
  resposta text,
  respondido boolean not null default false,
  criado_em timestamptz not null default now()
);
create table if not exists ia_status (id int primary key, visto_em timestamptz);
alter table ia_mensagens enable row level security;  -- so o service_role (gateway) acessa
alter table ia_status enable row level security;
revoke delete, truncate on ia_mensagens, ia_status from service_role;
create table if not exists ia_conhecimento (
  id bigint generated always as identity primary key,
  licao text not null,
  criado_em timestamptz not null default now()
);
alter table ia_conhecimento enable row level security;
revoke delete, truncate on ia_conhecimento from service_role;
