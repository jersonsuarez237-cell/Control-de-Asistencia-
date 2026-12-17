from pathlib import Path
import re

p = Path("app/src/main/assets/index.html")
s = p.read_text(encoding="utf-8")

# Primero se aplica fix-config-v1.3.3.py; este cambio sustituye el modal
# de la empresa por una vista permanente de configuración.
assert 'id="company-modal"' in s
assert 'function openCompanySettingsModal()' in s
assert 'function navigateTo(view)' in s

# Nueva pantalla integrada en el flujo de navegación, no superpuesta a boletas.
marker = '    <!-- Contenedor Principal -->'
assert marker in s
s=s.replace(marker, marker, 1)
main_marker = '    <main class="flex-grow max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">'
assert main_marker in s
settings_view = '''
        <!-- Configuración de mi negocio: pantalla independiente, nunca modal de boleta -->
        <section id="view-settings" class="hidden pb-24">
            <div class="flex flex-wrap items-center justify-between gap-3 mb-5">
                <div>
                    <h2 class="text-2xl font-extrabold text-slate-900">Mi negocio</h2>
                    <p class="text-sm text-slate-500">Estos datos se guardan una vez y se utilizan automáticamente al emitir las boletas A4.</p>
                </div>
                <button type="button" onclick="navigateTo('employees')" class="px-4 py-2 rounded-xl border border-slate-300 bg-white text-slate-700 font-semibold text-sm">Volver a empleados</button>
            </div>
            <div id="company-settings-slot" class="w-full max-w-2xl mx-auto"></div>
        </section>
'''
s=s.replace(main_marker,main_marker+settings_view,1)

# Eliminar dependencia de popup: trasladar el formulario y su cabecera a la pantalla.
init='''            loadState();
            updateCurrencyLabels();'''
assert init in s
s=s.replace(init, '''            loadState();
            mountCompanySettingsPage();
            updateCurrencyLabels();''',1)

nav='''            document.getElementById('view-receipts').classList.add('hidden');'''
assert nav in s
s=s.replace(nav,nav+'''
            document.getElementById('view-settings').classList.add('hidden');''',1)
nav2="            const mobRec = document.getElementById('mobile-nav-receipts');"
assert nav2 in s
s=s.replace(nav2,nav2+'''
            const mobSettings = document.getElementById('mobile-nav-settings');''',1)
nav3="            if (mobRec) mobRec.className = 'flex flex-col items-center justify-center gap-1 text-slate-400 font-semibold text-[11px] active:bg-slate-800 transition';"
assert nav3 in s
s=s.replace(nav3,nav3+'''
            if (mobSettings) mobSettings.className = 'flex flex-col items-center justify-center gap-1 text-slate-400 font-semibold text-[11px] active:bg-slate-800 transition';''',1)
nav4="""            window.scrollTo({ top: 0, behavior: 'smooth' });"""
assert nav4 in s
s=s.replace(nav4,'''            if (view === 'settings') {
                document.getElementById('view-settings').classList.remove('hidden');
                if (mobSettings) mobSettings.className = 'flex flex-col items-center justify-center gap-1 text-emerald-400 font-bold text-[11px] active:bg-slate-800 transition';
            }
'''+nav4,1)

# Configuración navegable desde cabecera y menú inferior.
s=s.replace('onclick="return openCompanySettingsModal()" aria-label="Abrir configuración de empresa"',
            'onclick="openCompanySettingsModal()" id="mobile-nav-settings" aria-label="Abrir Mi negocio"',1)
s=s.replace('onclick="return openCompanySettingsModal()"\\n                    class="p-2.5',
            'onclick="openCompanySettingsModal()"\\n                    class="p-2.5',1)
s=s.replace('<span>Mi negocio</span>','<span>Mi negocio</span>',1) # conserva etiqueta

# Ocultar título modal, usar título de sección y permitir scroll en el formulario.
# Mover el panel, en lugar de duplicarlo, garantiza un único company-form.
helper = '''
        function mountCompanySettingsPage() {
            const modal = document.getElementById('company-modal');
            const slot = document.getElementById('company-settings-slot');
            if (!modal || !slot) return;
            const panel = modal.firstElementChild;
            if (panel && panel.parentElement !== slot) {
                slot.appendChild(panel);
                panel.classList.remove('max-w-md');
                panel.classList.add('max-w-2xl');
                panel.style.maxHeight = 'none';
                panel.style.overflowY = 'visible';
                const header = panel.firstElementChild;
                if (header) {
                    header.classList.remove('sticky', 'top-0');
                    const title = header.querySelector('h3 span');
                    if (title) title.textContent = 'Datos de mi negocio';
                }
            }
            modal.style.display = 'none';
        }
'''
# Reemplazar funciones en conjunto, sin afectar otras funciones
pattern=r"        function openCompanySettingsModal\(\) \{[\s\S]*?\n        function closeCompanySettingsModal\(\) \{[\s\S]*?\n        \}\n(?=\n        function exportBackupJSON\(\))"
replacement=helper+'''
        function openCompanySettingsModal() {
            mountCompanySettingsPage();
            const company = appState.company || {};
            companyLogoDraft = company.logo || '';
            document.getElementById('cfg-company-name').value = company.name || '';
            document.getElementById('cfg-company-ruc').value = company.ruc || '';
            document.getElementById('cfg-company-address').value = company.address || '';
            document.getElementById('cfg-currency').value = company.currency || 'S/';
            const preview = document.getElementById('cfg-logo-preview');
            preview.src = company.logo || '';
            preview.classList.toggle('hidden', !company.logo);
            document.getElementById('cfg-company-logo').value = '';
            navigateTo('settings');
            return false;
        }

        function closeCompanySettingsModal() {
            navigateTo('employees');
            return false;
        }
'''
s,n=re.subn(pattern,lambda m:replacement,s,count=1)
assert n==1, 'No se pudo reemplazar modal de Configuración'

# El botón "Guardar Datos" guarda y redirige al directorio (sin confundir con boleta).
assert 'closeCompanySettingsModal();' in s
# El único closeCompanySettingsModal() dentro del manejador del formulario queda con
# navegación al directorio mediante la función nueva.

# La boleta guarda una instantánea de los datos fiscales del negocio.
needle='''                currency: appState.company.currency,
                records: unpaidRecords'''
assert needle in s
s=s.replace(needle,'''                currency: appState.company.currency,
                company: { ...appState.company },
                records: unpaidRecords''',1)

# Emisión usa datos ya guardados: nunca abre formulario de Configuración.
open_guard='''            const emp = appState.employees.find(e => e.id === selectedEmployeeId);
            if (!emp) return;

            const dateFrom = document.getElementById('detail-filter-from').value;'''
assert open_guard in s
s=s.replace(open_guard,'''            const emp = appState.employees.find(e => e.id === selectedEmployeeId);
            if (!emp) return;
            // Solo se consultan los datos guardados. La emisión nunca abre Configuración.
            if (!String(appState.company.name || '').trim()) {
                showToast('Configura el nombre de tu negocio en Mi negocio antes de emitir boletas.', 'error');
                return;
            }

            const dateFrom = document.getElementById('detail-filter-from').value;''',1)

# Actualizar encabezados de vista previa y PDF para usar datos de la boleta.
needle='''        function populateLetterSheet(data) {
            const cur = data.currency;'''
assert needle in s
s=s.replace(needle,'''        function populateLetterSheet(data) {
            const cur = data.currency;
            const receiptCompany = data.company || appState.company;''',1)
start=s.index('        function populateLetterSheet(data) {')
end=s.index('        function closePaySlipModal()',start)
chunk=s[start:end].replace('appState.company.name','receiptCompany.name').replace('appState.company.ruc','receiptCompany.ruc').replace('appState.company.address','receiptCompany.address').replace('appState.company.logo','receiptCompany.logo')
s=s[:start]+chunk+s[end:]

start=s.index('        function generateLetterPDF(data) {')
end=s.index('        // =========================================================================\n        // HISTORIAL DE BOLETAS EMITIDAS', start)
chunk=s[start:end]
chunk=chunk.replace('''            const cur = data.currency;''','''            const cur = data.currency;
            const receiptCompany = data.company || appState.company;''',1)
chunk=chunk.replace('appState.company.name','receiptCompany.name').replace('appState.company.ruc','receiptCompany.ruc').replace('appState.company.address','receiptCompany.address').replace('appState.company.logo','receiptCompany.logo')
s=s[:start]+chunk+s[end:]

# No dejar datos ficticios en instalaciones nuevas; usuarios existentes conservan su configuración.
s=s.replace("name: 'SERVICIOS GENERALES Y PROYECTOS S.A.C.',","name: '',",1)
s=s.replace("ruc: '20601234567',","ruc: '',",1)
s=s.replace("address: 'Jr. Comercio 450, Moyobamba',","address: '',",1)

p.write_text(s,encoding='utf-8')
gradle=Path("app/build.gradle")
g=gradle.read_text(encoding='utf-8')
assert "versionCode 7" in g
g=g.replace("versionCode 7","versionCode 8").replace("versionName '1.3.3'","versionName '1.3.4'")
gradle.write_text(g,encoding='utf-8')

# Pruebas básicas de regresión de estructura antes de compilar.
assert s.count('id="company-form"') == 1
assert s.count('id="view-settings"') == 1
assert 'mountCompanySettingsPage();' in s
assert 'company: { ...appState.company }' in s
assert 'navigateTo(\'settings\')' in s
print('OK - pantalla Mi negocio independiente, boletas con datos guardados, version 1.3.4')
