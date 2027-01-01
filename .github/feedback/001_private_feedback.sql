-- Run once as the project database owner, after reviewing the target project.
-- Do not expose qt_feedback_private in the Supabase Data API settings.
begin;
create schema qt_feedback_private;
revoke all on schema qt_feedback_private from public, anon, authenticated, service_role;
create table qt_feedback_private.responses (
  id bigint generated always as identity primary key,
  received_on date not null default ((now() at time zone 'UTC')::date),
  application text not null check (application = 'chsh'),
  version text not null check (version = '1.0.0'),
  stage text not null,
  screen text not null,
  category text not null check (category in ('confusing','bug','suggestion','helpful','other')),
  comment text not null check (char_length(comment) <= 1000),
  constraint known_screen check (
    (stage='intro' and screen in ('role','teammate','rules')) or
    (stage='classical' and screen in ('plan_b0','plan_b1','plan_a0','plan_a1','plan_ready','separate','deal','answer','referee','result','complete','review')) or
    (stage='single_qubit' and screen in ('practice','measuring','sampled')) or
    (stage='entangled_pair' and screen in ('receive','fresh_pair','alice_measuring','alice_revealed','bob_measuring','pair_revealed','batch')) or
    (stage='quantum_strategy' and screen in ('planner','hint','agreement')) or
    (stage='quantum_game' and screen in ('receive','separate','deal','answer','measuring','result','comparison_ten','comparison_thousand')) or
    (stage='advanced_lab' and screen in ('discovery','quantum'))
  )
);
revoke all on all tables in schema qt_feedback_private from public, anon, authenticated, service_role;
revoke all on all sequences in schema qt_feedback_private from public, anon, authenticated, service_role;
alter table qt_feedback_private.responses enable row level security;
-- No RLS policies: only the owner can inspect rows. The one RPC below writes.
create index responses_received_on_idx on qt_feedback_private.responses(received_on);

create function public.qt_submit_learning_feedback(
  p_application text,p_version text,p_stage text,p_screen text,p_category text,p_comment text
) returns boolean
language plpgsql security definer set search_path = ''
as $$
begin
  -- A bounded global daily cap limits storage without collecting an IP or persistent ID.
  -- Not a substitute for abuse monitoring; a flood can exhaust today's capacity.
  perform pg_catalog.pg_advisory_xact_lock(729034, 1);
  if (select count(*) from qt_feedback_private.responses
      where received_on=(pg_catalog.now() at time zone 'UTC')::date) >= 2000 then
    return false;
  end if;
  insert into qt_feedback_private.responses(application,version,stage,screen,category,comment)
    values(p_application,p_version,p_stage,p_screen,p_category,pg_catalog.btrim(p_comment));
  return true;
exception when check_violation or not_null_violation then
  return false;
end;
$$;
revoke all on function public.qt_submit_learning_feedback(text,text,text,text,text,text)
  from public, anon, authenticated, service_role;
grant execute on function public.qt_submit_learning_feedback(text,text,text,text,text,text) to anon;
commit;
