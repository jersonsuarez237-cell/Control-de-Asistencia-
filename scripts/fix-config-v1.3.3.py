from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")
assert 'function openCompanySettingsModal()' in s
assert 'id="company-modal"' in s
assert 'function closeCompanySettingsModal()' in s

# Avoid relying on Tailwind utility generation for the settings overlay.
s = s.replace('id="company-modal" role="dialog"', 'id="company-modal" style="display:none;position:fixed;inset:0;z-index:99999;align-items:center;justify-content:center;background:rgba(15,23,42,.78);padding:12px;" role="dialog"', 1)

old = '''        function openCompanySettingsModal() {
            companyLogoDraft = appState.company.logo || '';
            document.getElementById('cfg-company-name').value = appState.company.name;
            document.getElementById('cfg-company-ruc').value = appState.company.ruc;
            document.getElementById('cfg-company-address').value = appState.company.address;
            document.getElementById('cfg-currency').value = appState.company.currency;
            const logoPreview = document.getElementById('cfg-logo-preview');
            logoPreview.src = appState.company.logo || '';
            logoPreview.classList.toggle('hidden', !appState.company.logo);
            document.getElementById('cfg-company-logo').value = '';
            const modal = document.getElementById('company-modal');
            modal.classList.remove('hidden');
            modal.scrollTop = 0;
        }

        function closeCompanySettingsModal() {
            document.getElementById('company-modal').classList.add('hidden');
        }'''
new = '''        function openCompanySettingsModal() {
            const modal = document.getElementById('company-modal');
            if (!modal) { showToast('No se encontró la pantalla de configuración', 'error'); return false; }
            try {
                const company = appState.company || (appState.company = {name:'',ruc:'',address:'',currency:'S/',logo:''});
                companyLogoDraft = company.logo || '';
                document.getElementById('cfg-company-name').value = company.name || '';
                document.getElementById('cfg-company-ruc').value = company.ruc || '';
                document.getElementById('cfg-company-address').value = company.address || '';
                document.getElementById('cfg-currency').value = company.currency || 'S/';
                const logoPreview = document.getElementById('cfg-logo-preview');
                logoPreview.src = company.logo || '';
                logoPreview.classList.toggle('hidden', !company.logo);
                document.getElementById('cfg-company-logo').value = '';
                modal.classList.remove('hidden');
                modal.style.display = 'flex';
                modal.style.visibility = 'visible';
                modal.style.opacity = '1';
                modal.style.zIndex = '99999';
                modal.scrollTop = 0;
                const panel = modal.firstElementChild;
                if (panel) { panel.style.maxHeight = 'calc(100dvh - 24px)'; panel.style.overflowY = 'auto'; }
                setTimeout(() => document.getElementById('cfg-company-name').focus(), 40);
            } catch (e) {
                console.error('Error abriendo configuración',e);
                modal.classList.remove('hidden');
                modal.style.display = 'flex';
                showToast('Configuración abierta. Revisa los datos del negocio.', 'info');
            }
            return false;
        }

        function closeCompanySettingsModal() {
            const modal = document.getElementById('company-modal');
            modal.style.display = 'none';
            modal.classList.add('hidden');
            return false;
        }'''
if old not in s:
    raise SystemExit('No coincide la función de configuración original; se requiere revisión manual.')
s = s.replace(old,new,1)
# Large tactile shortcut near mobile navigation, stays accessible.
anchor = '<button type="button" onclick="openCompanySettingsModal()" aria-label="Abrir configuración de empresa"'
assert anchor in s
s = s.replace(anchor, '<button type="button" onclick="return openCompanySettingsModal()" aria-label="Abrir configuración de empresa"', 1)
# Keep existing settings button but add a prominent textual entry in desktop/mobile header.
anchor2 = '<button onclick="openCompanySettingsModal()"\n                    class="p-2.5'
assert anchor2 in s
s = s.replace(anchor2, '<button type="button" onclick="return openCompanySettingsModal()"\n                    class="p-2.5',1)
# Ensure settings entry is discoverable in mobile bottom navigation.
s = s.replace('<span>Configuración</span>', '<span>Mi negocio</span>',1)
p.write_text(s,encoding="utf-8")

gradle=Path("app/build.gradle")
g=gradle.read_text(encoding="utf-8")
assert 'versionCode 6' in g
gradle.write_text(g.replace('versionCode 6','versionCode 7').replace("versionName '1.3.2'","versionName '1.3.3'"),encoding="utf-8")
print('Configuracion corregida y version 1.3.3 preparada')
