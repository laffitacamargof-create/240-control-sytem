-- Despierta el backend a las 06:00 de Cuba para la revisión diaria de
-- tasas elTOQUE: 10:00 UTC en horario de verano (UTC-4) y 11:00 UTC en
-- horario estándar (UTC-5). El backend solo revisa si ya son las 06:00
-- en America/Havana y aún no hubo revisión correcta hoy, así que la
-- llamada que cae a las 05:00/07:00 es inocua o de respaldo. Las de
-- 12:00/13:00 UTC despiertan a las 08:00 de Cuba para el corte nuevo
-- del espejo público cuando la revisión de las 06:00 usó ese respaldo.
-- Reutiliza el comando del keepalive existente (misma URL y cabeceras)
-- sin copiar ninguna clave en esta migración.
do $$
declare
  v_command text;
begin
  select command into v_command
  from cron.job
  where jobname = 'cs240-hf-space-keepalive';
  if v_command is null then
    raise notice 'keepalive no encontrado; no se programa el despertar elTOQUE';
    return;
  end if;
  if exists (select 1 from cron.job where jobname = 'cs240-eltoque-daily-6am-cuba') then
    perform cron.unschedule('cs240-eltoque-daily-6am-cuba');
  end if;
  perform cron.schedule('cs240-eltoque-daily-6am-cuba', '0 10,11,12,13 * * *', v_command);
end $$;
