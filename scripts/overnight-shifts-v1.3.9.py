from pathlib import Path
import re,subprocess
p=Path("app/src/main/assets/index.html")
s=p.read_text()
assert 'id="att-time-out"' in s
panel='''<div style="padding:14px;background:#eef2ff;border:1px solid #a5b4fc;border-radius:14px;margin:12px 0">
<label style="display:flex;gap:12px;align-items:center;font-weight:800;color:#312e81;font-size:14px">
<input type="checkbox" id="att-next-day" style="width:24px;height:24px;accent-color:#4f46e5" onchange="onNextDayChange()">La salida es al día siguiente
</label>
<p style="font-size:12px;margin-top:7px;color:#4338ca">Ideal para eventos: empiezas el 17 a las 17:00 y terminas el 18 a las 04:00. Un solo registro.</p>
<p id="att-end-date-preview" style="font-weight:700;font-size:13px;margin-top:7px;color:#312e81"></p>
</div>
'''
anchor='<label class="block text-xs font-bold uppercase text-slate-600 mb-1">Tipo de Servicio / Descripción de Labor *</label>'
assert anchor in s
s=s.replace(anchor,panel+anchor,1)

anchor='        function formatDisplayDate(dateStr) {'
assert anchor in s
s=s.replace(anchor,'''        function nextCalendarDate(dateStr) {
            const [y,m,d]=dateStr.split('-').map(Number);
            return new Date(Date.UTC(y,m-1,d+1)).toISOString().slice(0,10);
        }
        function shiftEndDate(rec) {
            if(rec.endDate) return rec.endDate;
            return (rec.crossesMidnight===true ||
              (rec.crossesMidnight!==false && rec.timeOut < rec.timeIn))
              ? nextCalendarDate(rec.date) : rec.date;
        }
'''+anchor,1)
anchor='function calculateShiftPay(timeIn, timeOut, dailyRate8h, overtimeRateOverride) {'
assert anchor in s
s=s.replace(anchor,'function calculateShiftPay(timeIn, timeOut, dailyRate8h, overtimeRateOverride, nextDay = null) {',1)
anchor='if (endMins < startMins) {'
assert anchor in s
s=s.replace(anchor,'if (nextDay === true || (nextDay === null && endMins < startMins)) {',1)

anchor="""                if (timeIn === timeOut) {
                    showToast('La hora de salida debe ser distinta a la de ingreso', 'error');
                    return;
                }

                const calc = calculateShiftPay(timeIn, timeOut, dailyRate8h, (emp.overtimeSameAsNormal === false ? Number(emp.overtimeRateSoles || 0) : (emp.dailyRate8h / 8)));"""
assert anchor in s
s=s.replace(anchor,"""                const crossesMidnight = document.getElementById('att-next-day').checked;
                if (!date || !timeIn || !timeOut) { alert('Selecciona fecha, ingreso y salida'); return; }
                if (!crossesMidnight && timeOut <= timeIn) {
                    alert('Marca "La salida es al día siguiente" para los turnos nocturnos.'); return;
                }
                const endDate = crossesMidnight ? nextCalendarDate(date) : date;
                const calc = calculateShiftPay(timeIn, timeOut, dailyRate8h, (emp.overtimeSameAsNormal === false ? Number(emp.overtimeRateSoles || 0) : (dailyRate8h / 8)), crossesMidnight);""",1)
for spaces in ['                            ','                        ']:
 old=spaces+'timeOut,\n'+spaces+'dailyRate8h,'
 assert old in s,old
 s=s.replace(old,spaces+'timeOut,\n'+spaces+'endDate,\n'+spaces+'crossesMidnight,\n'+spaces+'dailyRate8h,',1)

anchor="            document.getElementById('att-time-out').value = '17:00';"
assert anchor in s
s=s.replace(anchor,anchor+"""
            document.getElementById('att-next-day').checked = false;
            nextDayManuallySet = false;""",1)
anchor="            document.getElementById('att-time-out').value = rec.timeOut;"
assert anchor in s
s=s.replace(anchor,anchor+"""
            document.getElementById('att-next-day').checked =
              rec.crossesMidnight===true || (rec.crossesMidnight!==false && rec.timeOut<rec.timeIn);
            nextDayManuallySet = true;""",1)

anchor='        function updateAttendanceCalculationPreview() {'
assert anchor in s
s=s.replace(anchor,'''        let nextDayManuallySet = false;
        function onNextDayChange(){ nextDayManuallySet=true; updateAttendanceCalculationPreview(); }
'''+anchor,1)
anchor="""            const dailyRate = parseFloat(document.getElementById('att-daily-rate').value) || 0;

            const c = calculateShiftPay(timeIn, timeOut, dailyRate, emp ? (emp.overtimeSameAsNormal === false ? Number(emp.overtimeRateSoles || 0) : (dailyRate / 8)) : (dailyRate / 8));"""
assert anchor in s
s=s.replace(anchor,"""            const dailyRate = parseFloat(document.getElementById('att-daily-rate').value) || 0;
            const checked = document.getElementById('att-next-day');
            if (!nextDayManuallySet && timeIn && timeOut) checked.checked = timeOut < timeIn;
            const date = document.getElementById('att-date').value;
            document.getElementById('att-end-date-preview').textContent = date
                ? 'Fecha de salida: ' + formatDisplayDate(checked.checked ? nextCalendarDate(date) : date)
                : 'Selecciona la fecha de inicio';
            const c = calculateShiftPay(timeIn, timeOut, dailyRate,
                emp ? (emp.overtimeSameAsNormal === false ? Number(emp.overtimeRateSoles || 0) : (dailyRate / 8)) : (dailyRate / 8),
                checked.checked);""",1)
anchor='        function syncAttDisplay() {'
assert anchor in s
s=s.replace(anchor,anchor+'''
            if(document.getElementById('att-end-date-preview')) updateAttendanceCalculationPreview();''',1)

# Show end-date under record and put (+1 día) after clock times in PDF.
anchor='<span class="block text-[11px] text-slate-400 mt-0.5">Total: '
assert anchor in s
s=s.replace(anchor,'<span class="block text-[11px] text-indigo-600">Salida: '+ '$'+'{formatDisplayDate(shiftEndDate(rec))}'+'</span>\n                            '+anchor,1)
anchor='$'+'{r.timeIn} - $'+'{r.timeOut}'
assert anchor in s
s=s.replace(anchor,anchor+'$'+"{shiftEndDate(r) !== r.date ? ' (+1 día)' : ''}")

# Test calculations directly using Node.
srcmatch=re.search(r'function calculateShiftPay\([\s\S]*?\n        \}',s)
assert srcmatch
js=srcmatch.group(0)+"""
const a=calculateShiftPay('17:00','04:00',80,null,true);
const b=calculateShiftPay('19:00','03:00',80,null,true);
if(a.totalHours!==11 || a.regularHours!==8 || a.overtimeHours!==3 || b.totalHours!==8)process.exit(1);
"""
check=Path('/tmp/overnight-tests.js');check.write_text(js)
r=subprocess.run(['node',str(check)],capture_output=True,text=True)
if r.returncode:raise RuntimeError('Overnight calculation regression: '+r.stderr)
for block in re.findall(r'<script\\b[^>]*>([\\s\\S]*?)</script>',s):
 if block.strip():
  check.write_text(block)
  r=subprocess.run(['node','--check',str(check)],capture_output=True,text=True)
  if r.returncode:raise RuntimeError(r.stderr)
p.write_text(s.replace('>v1.3.8</span>','>v1.3.9</span>',1))
g=Path('app/build.gradle')
v=g.read_text()
assert 'versionCode 12' in v
g.write_text(v.replace('versionCode 12','versionCode 13').replace("versionName '1.3.8'","versionName '1.3.9'"))
print('OK: 17:00 a 04:00 = 11 horas, 3 extras, todo en una jornada')
