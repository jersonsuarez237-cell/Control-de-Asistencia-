from pathlib import Path
import re, subprocess
p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
needle="""        document.addEventListener('DOMContentLoaded', () => {
            initPWAFeatures();"""
assert needle in s, 'No se encontró el arranque de la app'
s=s.replace(needle,"""        document.addEventListener('DOMContentLoaded', () => {
            // Las ventanas globales deben ser hijas directas del body.
            // El HTML histórico anidaba varias dentro de la boleta oculta;
            // por ello no se veían las confirmaciones ni los avisos de error.
            ['confirm-modal','payslip-delivery-modal','pending-payment-alert','toast-container','company-modal'].forEach(id => {
                const dialog = document.getElementById(id);
                if (dialog && dialog.parentElement !== document.body) document.body.appendChild(dialog);
            });
            initPWAFeatures();""",1)
# Defensive same fix in the two important entry points.
needle="function showPendingPaymentAlert(emp,pending,amount){"
assert needle in s
s=s.replace(needle,needle+"""
 const move=document.getElementById('pending-payment-alert');
 if (move && move.parentElement !== document.body) document.body.appendChild(move);""",1)
needle="        function openConfirmModal(title, desc, onConfirm) {"
assert needle in s
s=s.replace(needle,needle+"""
            const alertLayer=document.getElementById('confirm-modal');
            if (alertLayer && alertLayer.parentElement !== document.body) document.body.appendChild(alertLayer);""",1)
# Improve feedback when no pending days and no worker selected (toast now visible).
needle="showToast('No hay registros pendientes de pago para liquidar', 'error');"
assert needle in s
s=s.replace(needle,"showToast('No hay jornadas pendientes de pago para este trabajador. Si ya pagaste, revisa Boletas Emitidas.', 'error');",1)
# Set toast more elevated to ensure overlays and footers cannot hide it.
s=s.replace('id="toast-container" class="fixed bottom-20 md:bottom-5 right-5 z-50','id="toast-container" style="z-index:200000" class="fixed bottom-20 md:bottom-5 right-5 z-50',1)

# Validate JS and DOM integration invariants in CI.
assert "document.body.appendChild(dialog)" in s
assert "document.body.appendChild(alertLayer)" in s
assert 'showPendingPaymentAlert(emp,pending,amount)' in s
scripts=re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s)
for src in scripts:
 if src.strip():
  test=Path('/tmp/control-v138.js');test.write_text(src,encoding='utf-8')
  r=subprocess.run(['node','--check',str(test)],capture_output=True,text=True)
  if r.returncode:raise RuntimeError(r.stderr)
p.write_text(s,encoding='utf-8')
g=Path("app/build.gradle");v=g.read_text()
assert "versionCode 11" in v
g.write_text(v.replace("versionCode 11","versionCode 12").replace("versionName '1.3.7'","versionName '1.3.8'"),encoding='utf-8')
# Version badge distinguishes this APK from all previously installed builds.
s=p.read_text()
assert '>v1.3.6</span>' in s
p.write_text(s.replace('>v1.3.6</span>','>v1.3.8</span>',1))
print("OK v1.3.8: modales independientes del panel de boleta; avisos visibles")
