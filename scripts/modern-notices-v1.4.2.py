from pathlib import Path
import re,subprocess
p=Path('app/src/main/assets/index.html')
s=p.read_text(encoding='utf-8')
assert 'id="att-end-date"' in s
assert 'function nextCalendarDate(' in s
assert "versionCode 15" in Path('app/build.gradle').read_text()

# Date of arrival and departure start identical, but allow a one-tap next-day option.
needle=''' <input type="checkbox" id="att-next-day" tabindex="-1" aria-hidden="true" style="display:none">'''
assert needle in s
s=s.replace(needle,''' <button type="button" id="att-next-day-button" onclick="toggleNextDayExit()"
 style="display:flex;width:100%;margin-top:10px;align-items:center;justify-content:center;gap:8px;border-radius:13px;border:1px solid #818cf8;background:#e0e7ff;color:#312e81;font-weight:800;font-size:13px;padding:12px">
   🌙 Sale al día siguiente
 </button>
'''+needle,1)
# Replace generic explanatory text with concise instructions.
s=s.replace('Selecciona el día real de salida. La hora se elige por separado: 04:30, 02:15 o cualquier otra.',
            'Por defecto, la salida es el mismo día. Si termina de madrugada, pulsa el botón de arriba o elige otra fecha. La hora la eliges tú.',1)

# Make a polished centered lightweight alert; append to body at runtime (avoid hidden parent).
anchor='        function showToast(msg, type = \'success\') {'
assert anchor in s
helper='''        function showActionNotice(message, kind='success', emoji='✅') {
            let layer=document.getElementById('action-notice-layer');
            if(!layer) {
                layer=document.createElement('div');
                layer.id='action-notice-layer';
                layer.setAttribute('aria-live','polite');
                layer.style.cssText='position:fixed;inset:0;z-index:9999999;display:flex;justify-content:center;align-items:center;padding:22px;pointer-events:none;';
                document.body.appendChild(layer);
            }
            layer.innerHTML='';
            const box=document.createElement('div');
            box.style.cssText='max-width:360px;width:100%;background:white;color:#0f172a;border:1px solid #e2e8f0;border-radius:26px;padding:30px 24px;text-align:center;box-shadow:0 22px 75px rgba(15,23,42,.28);font-weight:800;font-size:17px;line-height:1.5;transform:scale(.88);opacity:0;transition:transform .2s ease,opacity .2s ease';
            const face=document.createElement('div');
            face.style.cssText='font-size:49px;margin-bottom:10px';
            face.textContent=emoji;
            const label=document.createElement('div');
            label.textContent=message;
            box.appendChild(face);box.appendChild(label);layer.appendChild(box);
            requestAnimationFrame(()=>{box.style.transform='scale(1)';box.style.opacity='1';});
            if(window.__actionNoticeTimeout) clearTimeout(window.__actionNoticeTimeout);
            window.__actionNoticeTimeout=setTimeout(()=>{
                box.style.opacity='0';box.style.transform='scale(.94)';
                setTimeout(()=>{if(box.parentNode===layer)layer.removeChild(box);},230);
            },2100);
        }
        function toggleNextDayExit() {
            const from=document.getElementById('att-date').value;
            const end=document.getElementById('att-end-date');
            if(!from){showActionNotice('Selecciona primero la fecha de ingreso','info','📅');return;}
            const next=nextCalendarDate(from);
            end.value=end.value===next?from:next;
            updateAttendanceCalculationPreview();
            showActionNotice(end.value===next?
                'Salida configurada para el día siguiente. Elige la hora exacta.':
                'Salida configurada para el mismo día.','info','📅');
        }
'''
s=s.replace(anchor,helper+anchor,1)

# Make centered feedback for ordinary toasts, while keeping warning dialogs explicit.
needle="""        function showToast(msg, type = 'success') {
            const container = document.getElementById('toast-container');"""
assert needle in s
s=s.replace(needle,"""        function showToast(msg, type = 'success') {
            if(type==='success') {
                showActionNotice(msg, 'success', '😊');
                return;
            }
            const container = document.getElementById('toast-container');""",1)
# Employee add success includes name and friendly wording.
s=s.replace("showToast(\`Empleado \${name} registrado\`, 'success');",
            "showActionNotice('¡Se agregó a ' + name + ' correctamente!', 'success', '🎉');",1)
s=s.replace("showToast('Registro de asistencia actualizado', 'success');",
            "showActionNotice('¡Asistencia actualizada correctamente!', 'success', '✅');",1)
s=s.replace("showToast(\`Asistencia guardada para \${emp.name}\`, 'success');",
            "showActionNotice('¡Asistencia guardada para ' + emp.name + '!', 'success', '😊');",1)
s=s.replace("showToast('Configuración guardada', 'success');",
            "showActionNotice('¡Los datos de tu negocio se guardaron!', 'success', '🏪');",1)

# The exit date is an independent control. Show selected day state in the one-tap control.
anchor="""            if(label)label.textContent=endDate?formatDisplayDate(endDate):'Elegir fecha de salida';"""
assert anchor in s
s=s.replace(anchor,anchor+"""
            const shortcut=document.getElementById('att-next-day-button');
            if(shortcut) {
                const next=Boolean(date&&endDate===nextCalendarDate(date));
                shortcut.textContent=next?'☀️ Volver a salida el mismo día':'🌙 Sale al día siguiente';
                shortcut.style.background=next?'#d1fae5':'#e0e7ff';
            }""",1)

# Alert for date change by calendar: only when selected a different day, not on normal render.
old="""            input.dispatchEvent(new Event('input',{bubbles:true}));input.dispatchEvent(new Event('change',{bubbles:true}));"""
assert old in s
s=s.replace(old,old+"""
            if(st.kind==='end-date' && oldEnd!==st.date) {
                showActionNotice(st.date===oldStart?
                    'La salida quedó para el mismo día.':'La fecha de salida se actualizó. Revisa las horas.','info','📅');
            }""",1)

# Keep payment confirmation behaviour unchanged; only positive feedback centralized.
# Existing receipt records, pay slips, WhatsApp and pending-payment alerts are untouched.
s=s.replace('>v1.4.1</span>','>v1.4.2</span>',1)
for js in re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s):
 if js.strip():
  check=Path('/tmp/control142.js');check.write_text(js,encoding='utf-8')
  r=subprocess.run(['node','--check',str(check)],capture_output=True,text=True)
  if r.returncode:raise RuntimeError(r.stderr)
p.write_text(s,encoding='utf-8')
g=Path('app/build.gradle')
v=g.read_text(encoding='utf-8')
assert 'versionCode 15' in v
g.write_text(v.replace('versionCode 15','versionCode 16').replace("versionName '1.4.1'","versionName '1.4.2'"),encoding='utf-8')
print('OK: v1.4.2 - same-day default, night toggle, modern success notices, receipts unchanged')
