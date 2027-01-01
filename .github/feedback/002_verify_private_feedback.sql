-- Run as owner AFTER migration in the target project. Rolls back synthetic feedback.
begin;
do $$
begin
  if has_schema_privilege('anon','qt_feedback_private','USAGE')
     or has_schema_privilege('authenticated','qt_feedback_private','USAGE')
     or has_schema_privilege('service_role','qt_feedback_private','USAGE') then
    raise exception 'Feedback schema is accessible to an API role';
  end if;
  if not (select relrowsecurity from pg_class where oid='qt_feedback_private.responses'::regclass) then
    raise exception 'RLS is not enabled';
  end if;
  if exists(select 1 from pg_policies where schemaname='qt_feedback_private' and tablename='responses') then
    raise exception 'Unexpected RLS policy';
  end if;
  if not has_function_privilege('anon','public.qt_submit_learning_feedback(text,text,text,text,text,text)','EXECUTE')
     or has_function_privilege('authenticated','public.qt_submit_learning_feedback(text,text,text,text,text,text)','EXECUTE')
     or has_function_privilege('service_role','public.qt_submit_learning_feedback(text,text,text,text,text,text)','EXECUTE') then
    raise exception 'Unexpected RPC permissions';
  end if;
end $$;
set local role anon;
do $$
begin
  if not public.qt_submit_learning_feedback('chsh','1.0.0','single_qubit','sampled','helpful','synthetic verification') then
    raise exception 'Valid feedback not accepted';
  end if;
  if public.qt_submit_learning_feedback('chsh','1.0.0','single_qubit','answer','helpful','invalid stage/screen') then
    raise exception 'Invalid context accepted';
  end if;
  if public.qt_submit_learning_feedback('chsh','1.0.0','single_qubit','sampled','helpful',repeat('x',1001)) then
    raise exception 'Oversize comment accepted';
  end if;
  begin
    perform * from qt_feedback_private.responses;
    raise exception 'Anonymous read allowed';
  exception when insufficient_privilege then null;
  end;
  begin
    update qt_feedback_private.responses set category='other';
    raise exception 'Anonymous update allowed';
  exception when insufficient_privilege then null;
  end;
  begin
    delete from qt_feedback_private.responses;
    raise exception 'Anonymous delete allowed';
  exception when insufficient_privilege then null;
  end;
  begin
    insert into qt_feedback_private.responses(application,version,stage,screen,category,comment)
      values('chsh','1.0.0','intro','role','other','direct insert');
    raise exception 'Anonymous direct insert allowed';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
do $$
begin
  if not exists(select 1 from qt_feedback_private.responses where comment='synthetic verification') then
    raise exception 'Owner cannot verify receipt';
  end if;
end $$;
rollback;
