from pathlib import Path
import re, subprocess
p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
assert 'id="att-next-day"' in s
assert 'id="att-end-date-preview"' in s

# Date chooser, independent from the two existing minute-by-minute time pickers.
start=s.index('<div style="padding:14px;background:#eef2ff;border:1px solid #a5b4fc;border-radius:14px;margin:12px 0">')
end=s.index('</div>',start)+len('</div>')
panel='''<div style="padding:14px;background:#eef2ff;border:1px solid #a5b4fc;border-radius:14px;margin:12px 0">
 <label style="font-weight:800;color:#312e81;font-size:14px">Fecha de salida *</label>
 <input type="date" id="att-end-date" required class="sr-only" tabindex="-1" aria-label="Fecha de salida">
 <button type="button" onclick="openAttEndDatePicker()" class="att-value-button" style="width:100%;background:white;border:1px solid #a5b4fc;margin-top:7px">
 <i data-lucide="calendar-days" class="w-5 h-5 text-indigo-600"></i><span id="att-end-date-label">Elegir fecha de salida</span><i data-lucide="chevron-right" class="w-4 h-4 ml-auto"></i></button>
 <input type="checkbox" id="att-next-day" tabindex="-1" aria-hidden="true" style="display:none">
 <p style="font-size:12px;color:#4338ca;margin-top:9px">Selecciona el día real de salida. La hora se elige por separado: 04:30, 02:15 o cualquier otra.</p>
 <p id="att-end-date-preview" style="font-weight:750;font-size:13px;color:#312e81;margin-top:7px"></p>
</div>'''
s=s[:start]+panel+s[end:]
s=s.replace('Fecha de Labor *','Fecha de ingreso *',1)

old="function openAttDatePicker(){openAttPicker('date');}"
assert old in s
s=s.replace(old,old+"\n        function openAttEndDatePicker(){openAttPicker('end-date');}",1)
old="if(st.kind==='date'){\n                const raw=st.date||document.getElementById('att-date').value||getTodayStr();"
assert old in s
s=s.replace(old,"if(st.kind==='date'||st.kind==='end-date'){\n                const inputId=st.kind==='end-date'?'att-end-date':'att-date';\n                const raw=st.date||document.getElementById(inputId).value||getTodayStr();",1)
old="document.getElementById('att-picker-title').textContent='Seleccionar fecha';"
assert old in s
s=s.replace(old,"document.getElementById('att-picker-title').textContent=st.kind==='end-date'?'Fecha de salida':'Fecha de ingreso';",1)
old="const input=document.getElementById(st.kind==='date'?'att-date':'att-time-'+st.kind);"
assert old in s
s=s.replace(old,"const input=document.getElementById(st.kind==='date'?'att-date':st.kind==='end-date'?'att-end-date':'att-time-'+st.kind);\n            const oldStart=document.getElementById('att-date').value;\n            const oldEnd=document.getElementById('att-end-date').value;",1)
old="input.value=st.kind==='date'?st.date:"
assert old in s
s=s.replace(old,"input.value=(st.kind==='date'||st.kind==='end-date')?st.date:",1)
# Update end date only when it had been kept in sync with the old start date.
old="            input.dispatchEvent(new Event('input',{bubbles:true}));"
assert old in s
s=s.replace(old,"            if(st.kind==='date'&&(!oldEnd||oldEnd===oldStart))document.getElementById('att-end-date').value=st.date;\n"+old,1)

old="document.getElementById('att-date').value = getTodayStr();"
assert old in s
s=s.replace(old,old+"\n            document.getElementById('att-end-date').value = getTodayStr();",1)
old="document.getElementById('att-date').value = rec.date;"
assert old in s
s=s.replace(old,old+"\n            document.getElementById('att-end-date').value = shiftEndDate(rec);",1)

old="""            if (!nextDayManuallySet && timeIn && timeOut) checked.checked = timeOut < timeIn;
            const date = document.getElementById('att-date').value;
            document.getElementById('att-end-date-preview').textContent = date
                ? 'Fecha de salida: ' + formatDisplayDate(checked.checked ? nextCalendarDate(date) : date)
                : 'Selecciona la fecha de inicio';"""
assert old in s
new="""            const date = document.getElementById('att-date').value;
            const endDate=document.getElementById('att-end-date').value;
            checked.checked=Boolean(date&&endDate&&endDate>date);
            const label=document.getElementById('att-end-date-label');
            if(label)label.textContent=endDate?formatDisplayDate(endDate):'Elegir fecha de salida';
            const note=document.getElementById('att-end-date-preview');
            if(!date||!endDate)note.textContent='Selecciona ambas fechas';
            else if(endDate<date)note.textContent='⚠ La salida no puede ser antes del ingreso';
            else if(endDate>nextCalendarDate(date))note.textContent='⚠ Selecciona el mismo día o el día siguiente';
            else if(endDate===date&&timeOut<=timeIn)note.textContent='⚠ La salida debe ser posterior al ingreso';
            else note.textContent='Ingreso: '+formatDisplayDate(date)+' / Salida: '+formatDisplayDate(endDate);"""
s=s.replace(old,new,1)
old="""            const c = calculateShiftPay(timeIn, timeOut, dailyRate,
                emp ? (emp.overtimeSameAsNormal === false ? Number(emp.overtimeRateSoles || 0) : (dailyRate / 8)) : (dailyRate / 8),
                checked.checked);"""
assert old in s
new="""            const valid=date&&endDate&&endDate>=date&&endDate<=nextCalendarDate(date)&&(endDate>date||timeOut>timeIn);
            const c=valid?calculateShiftPay(timeIn,timeOut,dailyRate,
                emp ? (emp.overtimeSameAsNormal === false ? Number(emp.overtimeRateSoles || 0) : (dailyRate / 8)) : (dailyRate / 8),
                checked.checked):calculateShiftPay('','',dailyRate);"""
s=s.replace(old,new,1)

old="""                const crossesMidnight = document.getElementById('att-next-day').checked;
                if (!date || !timeIn || !timeOut) { alert('Selecciona fecha, ingreso y salida'); return; }
                if (!crossesMidnight && timeOut <= timeIn) {
                    alert('Marca "La salida es al día siguiente" para los turnos nocturnos.'); return;
                }
                const endDate = crossesMidnight ? nextCalendarDate(date) : date;"""
assert old in s
new="""                const endDate=document.getElementById('att-end-date').value;
                if(!date||!endDate||!timeIn||!timeOut){alert('Selecciona ambas fechas y ambas horas.');return;}
                if(endDate<date||endDate>nextCalendarDate(date)){alert('La salida debe ser el mismo día o el día siguiente.');return;}
                if(endDate===date&&timeOut<=timeIn){alert('La hora de salida debe ser posterior a la de ingreso. Si terminó de madrugada, selecciona la fecha siguiente.');return;}
                const crossesMidnight=endDate!==date;"""
s=s.replace(old,new,1)

old="            ['in','out'].forEach(k=>"
assert old in s
s=s.replace(old,"            const ed=document.getElementById('att-end-date').value;\n            const endLabel=document.getElementById('att-end-date-label');\n            if(endLabel)endLabel.textContent=ed?formatDisplayDate(ed):'Elegir fecha de salida';\n"+old,1)

for src in re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s):
 if src.strip():
  f=Path('/tmp/v140js.js');f.write_text(src,encoding='utf-8')
  proc=subprocess.run(['node','--check',str(f)],capture_output=True,text=True)
  if proc.returncode:raise RuntimeError(proc.stderr)
p.write_text(s.replace('>v1.3.9</span>','>v1.4.0</span>',1),encoding='utf-8')
g=Path('app/build.gradle')
v=g.read_text()
assert 'versionCode 13' in v
g.write_text(v.replace('versionCode 13','versionCode 14').replace("versionName '1.3.9'","versionName '1.4.0'"),encoding='utf-8')
print('OK 1.4.0: fechas de ingreso y salida independientes, horas libres por minutos')
