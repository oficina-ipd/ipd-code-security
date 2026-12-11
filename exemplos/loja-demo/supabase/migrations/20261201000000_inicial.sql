-- Loja do Zé: estrutura inicial.

-- Papel de cada pessoa na loja (cliente ou admin).
create table public.perfis (
  id uuid primary key references auth.users (id) on delete cascade,
  papel text not null default 'cliente' check (papel in ('cliente', 'admin'))
);
alter table public.perfis enable row level security;
create policy "perfis: cada um lê o seu" on public.perfis
  for select to authenticated using (id = (select auth.uid()));

-- Ficha do cliente para entrega e nota fiscal.
create table public.clientes (
  id uuid primary key references auth.users (id) on delete cascade,
  nome text not null default '',
  email text not null,
  cpf text not null default '',
  telefone text,
  endereco jsonb,
  criado_em timestamptz not null default now()
);

-- Cria perfil e ficha quando alguém se cadastra pelo link mágico.
create function public.novo_usuario() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.perfis (id) values (new.id);
  insert into public.clientes (id, email, nome)
  values (new.id, new.email, coalesce(new.raw_user_meta_data ->> 'nome', ''));
  return new;
end;
$$;

create trigger ao_cadastrar
  after insert on auth.users
  for each row execute function public.novo_usuario();

create table public.produtos (
  id bigint generated always as identity primary key,
  slug text not null unique,
  nome text not null,
  descricao text,
  preco_centavos integer not null check (preco_centavos > 0),
  estoque integer not null default 0,
  ativo boolean not null default true
);
alter table public.produtos enable row level security;
create policy "produtos: vitrine aberta" on public.produtos
  for select using (ativo);

-- Cupons: só o servidor lê e grava (sem políticas de propósito).
create table public.cupons (
  id bigint generated always as identity primary key,
  codigo text not null unique,
  percentual integer not null check (percentual between 1 and 100),
  valido_ate date not null,
  usos integer not null default 0,
  limite_usos integer not null default 100
);
alter table public.cupons enable row level security;

create table public.pedidos (
  id bigint generated always as identity primary key,
  cliente_id uuid not null references public.clientes (id),
  itens jsonb not null,
  total_centavos integer not null,
  cupom text,
  status text not null default 'aguardando_pagamento',
  cobranca_id text,
  criado_em timestamptz not null default now()
);
alter table public.pedidos enable row level security;
create policy "pedidos: cada um vê os seus" on public.pedidos
  for select to authenticated using (cliente_id = (select auth.uid()));

create table public.pagamentos (
  id bigint generated always as identity primary key,
  pedido_id bigint not null references public.pedidos (id),
  gateway_id text not null,
  status text not null,
  valor_centavos integer not null,
  recebido_em timestamptz not null default now()
);
alter table public.pagamentos enable row level security;

create table public.avaliacoes (
  id bigint generated always as identity primary key,
  produto_id bigint not null references public.produtos (id),
  nome text not null,
  nota integer not null check (nota between 1 and 5),
  comentario text not null,
  criado_em timestamptz not null default now()
);
alter table public.avaliacoes enable row level security;
create policy "avaliacoes: leitura aberta" on public.avaliacoes
  for select using (true);
create policy "avaliacoes: qualquer um comenta" on public.avaliacoes
  for insert to anon, authenticated with check (true);
