from pathlib import Path
import re, subprocess
p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
guard="""
#att-custom-picker.hidden,#payslip-delivery-modal.hidden,#confirm-modal.hidden,
#payslip-modal.hidden,#company-modal.hidden {display:none !important}
#att-custom-picker:not(.hidden){z-index:100000}
"""
assert "</style>" in s
s=s.replace("</style>",guard+"</style>",1)
modal="""
<div id="pending-payment-alert" role="alertdialog" aria-modal="true" style="display:none;position:fixed;inset:0;z-index:999999;background:rgba(15,23,42,.85);padding:16px;align-items:center;justify-content:center">
<div style="background:white;color:#0f172a;border-radius:24px;padding:24px;width:100%;max-width:420px">
<div style="font-size:32px;margin-bottom:9px">⚠️</div>
<h3 style="font-weight:800;font-size:21px;margin:0 0 10px">No se puede eliminar al empleado</h3>
<p id="pending-payment-text" style="font-size:14px;line-height:1.5;color:#334155;margin:0 0 20px"></p>
<button type="button" onclick="closePendingPaymentAlert()" style="background:#0f172a;color:white;border-radius:14px;padding:13px;width:100%;font-weight:750">Entendido</button></div></div>
"""
assert "</body>" in s
s=s.replace("</body>",modal+"</body>",1)
inject="""
function showPendingPaymentAlert(emp,pending,amount){
 const el=document.getElementById('pending-payment-alert');
 const cur=(appState.company&&appState.company.currency)||'S/';
 document.getElementById('pending-payment-text').textContent=
 emp.name+' tiene '+pending.length+' jornada(s) sin pagar, por un total de '+cur+' '+amount.toFixed(2)+'. Primero paga estas jornadas.';
 el.style.display='flex';
}
function closePendingPaymentAlert(){document.getElementById('pending-payment-alert').style.display='none';}
"""
pos=s.rfind("</script>")
assert pos>0
s=s[:pos]+inject+s[pos:]
# Match only pending shift notification
start=s.index("function promptDeleteEmployee(empId)")
end=s.index("function promptDeleteAttendance(attId)",start)
chunk=s[start:end]
key=chunk.index("showToast(",chunk.index("if (pending.length > 0)"))
close=chunk.index(";",key)
chunk=chunk[:key]+"showPendingPaymentAlert(emp,pending,amount)"+chunk[close:]
s=s[:start]+chunk+s[end:]
s=s.replace("document.getElementById('confirm-modal').classList.remove('hidden');",
            "document.getElementById('confirm-modal').classList.remove('hidden'); document.getElementById('confirm-modal').style.display='flex';",1)
s=s.replace("document.getElementById('confirm-modal').classList.add('hidden');",
            "document.getElementById('confirm-modal').classList.add('hidden'); document.getElementById('confirm-modal').style.display='none';",1)
assert "document.getElementById('payslip-modal').classList.remove('hidden');" in s
s=s.replace("document.getElementById('payslip-modal').classList.remove('hidden');",
            "document.getElementById('payslip-modal').classList.remove('hidden'); document.getElementById('payslip-modal').style.display='flex';")
s=s.replace("document.getElementById('payslip-modal').classList.add('hidden');",
            "document.getElementById('payslip-modal').classList.add('hidden'); document.getElementById('payslip-modal').style.display='none';")
needle="""        function confirmPaymentAndDownloadPDF(deliveryMode = 'download', whatsappNumber = '') {
            if (!currentPaySlipDraft) return;"""
assert needle in s
s=s.replace(needle,"""        function confirmPaymentAndDownloadPDF(deliveryMode = 'download', whatsappNumber = '') {
            if (!currentPaySlipDraft) { alert('Selecciona la boleta primero.'); return; }
            if (!window.jspdf || !window.jspdf.jsPDF || !window.jspdf.jsPDF.API.autoTable) {
                alert('No se cargó el generador PDF. El pago no se ha registrado.');
                return;
            }""",1)
needle="""        function openPaySlipPreviewModal() {
            const emp = appState.employees.find(e => e.id === selectedEmployeeId);
            if (!emp) return;"""
assert needle in s
s=s.replace(needle,needle.replace("if (!emp) return;","if (!emp) { alert('Selecciona un trabajador.'); return; }"),1)
scripts=re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s)
for src in scripts:
 if src.strip():
  fp=Path("/tmp/verifyapp.js")
  fp.write_text(src)
  result=subprocess.run(['node','--check',str(fp)],capture_output=True,text=True)
  if result.returncode:raise RuntimeError(result.stderr)
vendor=Path("app/src/main/assets/vendor")
vendor.mkdir(exist_ok=True)
for old,new in [
 ('<script src="https://cdn.tailwindcss.com"></script>','<link rel="stylesheet" href="vendor/tailwind.css">'),
 ('<script src="https://unpkg.com/lucide@latest"></script>','<script src="vendor/lucide.min.js"></script>'),
 ('<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>','<script src="vendor/jspdf.umd.min.js"></script>'),
 ('<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js"></script>','<script src="vendor/jspdf.plugin.autotable.min.js"></script>')
]:
 assert old in s, old
 s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
(vendor/"tailwind-input.css").write_text('@tailwind base;\n@tailwind components;\n@tailwind utilities;\n')
g=Path("app/build.gradle")
v=g.read_text()
assert "versionCode 10" in v
g.write_text(v.replace("versionCode 10","versionCode 11").replace("versionName '1.3.6'","versionName '1.3.7'"))
print('OK version 1.3.7')
