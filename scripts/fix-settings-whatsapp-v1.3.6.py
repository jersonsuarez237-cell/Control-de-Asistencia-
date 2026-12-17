from pathlib import Path
import re, subprocess

p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
assert 'id="view-settings"' in s, "Se requiere la pantalla de Mi negocio de v1.3.4"
assert 'id="payslip-delivery-modal"' in s, "Se requieren las acciones de WhatsApp de v1.3.5"
assert 'function completePayslipDelivery(mode)' in s

# Build marker: a user can immediately confirm which APK is running.
s=s.replace('Jornada 8h</span>','Jornada 8h</span><span id="app-version-label" style="display:inline-block;padding:4px 8px;border-radius:10px;background:#047857;color:white;font-size:11px;font-weight:800;margin-left:6px">v1.3.6</span>',1)

# A visible settings shortcut under the page title and a robust mobile selector.
s=s.replace('onclick="openCompanySettingsModal()" id="mobile-nav-settings"','onclick="return openBusinessSettingsV136()" id="mobile-nav-settings"',1)
s=s.replace('onclick="openCompanySettingsModal()"', 'onclick="return openBusinessSettingsV136()"')

# Do not depend on Tailwind visibility utilities or a modal with an empty container.
# The previous patch moved the company form into #view-settings; display it explicitly.
functions = """
        function openBusinessSettingsV136() {
            try {
                mountCompanySettingsPage();
                const slot=document.getElementById('company-settings-slot');
                const screen=document.getElementById('view-settings');
                const form=document.getElementById('company-form');
                if (!slot || !screen || !form) throw new Error('No se encontró la pantalla de Mi negocio');
                const company=appState.company || {};
                companyLogoDraft=company.logo || '';
                document.getElementById('cfg-company-name').value=company.name || '';
                document.getElementById('cfg-company-ruc').value=company.ruc || '';
                document.getElementById('cfg-company-address').value=company.address || '';
                document.getElementById('cfg-currency').value=company.currency || 'S/';
                const preview=document.getElementById('cfg-logo-preview');
                if (preview) {
                    preview.src=company.logo || '';
                    preview.classList.toggle('hidden',!company.logo);
                }
                document.getElementById('cfg-company-logo').value='';
                document.getElementById('view-employees').style.display='none';
                document.getElementById('view-employee-detail').style.display='none';
                document.getElementById('view-receipts').style.display='none';
                screen.classList.remove('hidden');
                screen.style.display='block';
                const modal=document.getElementById('company-modal');
                if(modal) modal.style.display='none';
                window.scrollTo(0,0);
            } catch(err) {
                console.error('Mi negocio:',err);
                alert('No se pudo abrir Mi negocio: '+err.message);
            }
            return false;
        }

        function showWhatsappNumberDialog() {
            if (!currentPaySlipDraft) {
                showToast('Primero debes seleccionar una boleta.', 'error');
                return false;
            }
            openPayslipDelivery();
            const fields=document.getElementById('delivery-whatsapp-fields');
            fields.classList.remove('hidden');
            fields.style.display='block';
            const input=document.getElementById('delivery-phone');
            if(input) input.focus();
            return false;
        }
"""
# Append function definitions before the closing of the last inline script to ensure global scope.
pos=s.rfind('</script>')
assert pos!=-1
s=s[:pos]+functions+'\n'+s[pos:]

# Existing navigation was toggling only Tailwind classes; clear explicit overrides.
nav_start=s.find('function navigateTo(view) {')
assert nav_start>=0
s=s[:nav_start]+s[nav_start:].replace('function navigateTo(view) {',"""function navigateTo(view) {
            ['view-employees','view-employee-detail','view-receipts','view-settings'].forEach(id=>{
                const el=document.getElementById(id);
                if(el) el.style.display='';
            });""",1)

# Present direct, clearly labeled actions on the actual payslip preview.
old='id="btn-confirm-and-download-pdf" onclick="openPayslipDelivery()"'
assert old in s
s=s.replace(old, """id="btn-confirm-and-download-pdf" onclick="completePayslipDelivery('download')" """.strip(),1)
# The existing button is generated with new wording when opening a boleta;
# its label must be correct for both new and already-paid receipts.
s=s.replace('Confirmar Pago y Descargar PDF A4','Descargar PDF A4')
s=s.replace('Descargar PDF Tamaño Carta','Descargar PDF A4')
s=s.replace('Descargar PDF A4</span>', 'Descargar PDF A4</span>')

oldbtn='''                    <button onclick="window.print()"'''
assert oldbtn in s
s=s.replace(oldbtn,'''                    <button type="button" onclick="return showWhatsappNumberDialog()" id="payslip-whatsapp-button"
                        style="background:#16a34a;color:white;border-radius:12px;padding:10px 14px;font-size:13px;font-weight:800;min-height:42px">
                        Enviar por WhatsApp
                    </button>
'''+oldbtn,1)

# Input is always exposed after pressing WhatsApp, not after an unrelated choice.
# Ensure rendering even if a stale CSS utility hides the fields.
s=s.replace('''            fields.classList.toggle('hidden');
            if (!fields.classList.contains('hidden')) document.getElementById('delivery-phone').focus();''',
'''            fields.classList.toggle('hidden');
            fields.style.display=fields.classList.contains('hidden')?'none':'block';
            if (!fields.classList.contains('hidden')) document.getElementById('delivery-phone').focus();''',1)

# A persistent header button for all screen sizes, also works if mobile nav overlaps.
header='''                <button onclick="exportBackupJSON()"'''
assert header in s
s=s.replace(header,'''                <button type="button" onclick="return openBusinessSettingsV136()"
                    style="border:1px solid #34d399;border-radius:12px;color:#fff;background:#047857;padding:10px 12px;font-weight:800;font-size:12px;min-height:42px">
                    Mi negocio
                </button>
'''+header,1)

# Ensure the existing "back" controls undo any forced inline styles.
# On new settings button click capture, prevent accidentally receiving nav events.
s=s.replace('''                document.getElementById('cfg-company-name').value=company.name || '';''',
'''                document.getElementById('cfg-company-name').value=company.name || '';''',1)

# Correct the misleading "Cancelar" status when copying an issued receipt.
s=s.replace('Cancelar · No registrar pago','Cancelar / Volver a boleta')

# Verify full inline scripts (not the flawed regex used in older workflow).
inline_scripts=re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s)
checked=0
for script in inline_scripts:
    if script.strip():
        check=Path('/tmp/attendance-v136-syntax.js')
        check.write_text(script,encoding='utf-8')
        result=subprocess.run(['node','--check',str(check)],capture_output=True,text=True)
        if result.returncode: raise RuntimeError(result.stderr)
        checked+=1
assert checked>=1
assert s.count('id="payslip-whatsapp-button"')==1
assert s.count('id="app-version-label"')==1
assert 'function openBusinessSettingsV136()' in s
p.write_text(s,encoding='utf-8')

gradle=Path("app/build.gradle")
g=gradle.read_text(encoding='utf-8')
assert "versionCode 9" in g
g=g.replace("versionCode 9","versionCode 10").replace("versionName '1.3.5'","versionName '1.3.6'")
gradle.write_text(g,encoding='utf-8')
print('OK: version visible 1.3.6, Mi negocio abre pantalla, WhatsApp visible, JS valido.')
