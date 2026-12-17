from pathlib import Path
import re
p=Path("app/src/main/assets/index.html")
s=p.read_text(encoding="utf-8")
assert 'function confirmPaymentAndDownloadPDF()' in s
assert "generateLetterPDF(currentPaySlipDraft);" in s
assert 'function generateLetterPDF(data) {' in s

# Dialog is independent from payslip preview. Don't mark payment until action chosen.
modal = """
    <!-- Selección de entrega de boleta: acciones claras, accesibles y adaptadas a Android -->
    <div id="payslip-delivery-modal" class="hidden" role="dialog" aria-modal="true" aria-labelledby="delivery-title"
         style="position:fixed;inset:0;z-index:999999;background:rgba(15,23,42,.80);align-items:center;justify-content:center;padding:16px">
        <div style="width:100%;max-width:420px;border-radius:24px;background:#fff;padding:24px;box-shadow:0 24px 60px rgba(0,0,0,.25);max-height:90vh;overflow-y:auto">
            <div style="width:52px;height:52px;border-radius:16px;background:#d1fae5;color:#047857;display:flex;align-items:center;justify-content:center;font-size:24px;margin-bottom:14px">▣</div>
            <h2 id="delivery-title" style="font-size:21px;font-weight:800;color:#0f172a;margin:0 0 6px">¿Cómo deseas entregar la boleta?</h2>
            <p style="font-size:13px;color:#64748b;margin:0 0 18px" id="delivery-subtitle">Selecciona qué hacer con el PDF A4.</p>
            <button type="button" onclick="completePayslipDelivery('download')" style="width:100%;display:flex;align-items:center;justify-content:space-between;border:1px solid #cbd5e1;border-radius:16px;padding:16px;background:#f8fafc;color:#0f172a;font-size:15px;font-weight:750;margin-bottom:10px">
              <span>↓ &nbsp; Solo descargar PDF</span><span>›</span>
            </button>
            <button type="button" onclick="toggleWhatsAppDelivery()" style="width:100%;display:flex;align-items:center;justify-content:space-between;border:1px solid #86efac;border-radius:16px;padding:16px;background:#ecfdf5;color:#065f46;font-size:15px;font-weight:750">
              <span>◉ &nbsp; Enviar por WhatsApp</span><span>›</span>
            </button>
            <div id="delivery-whatsapp-fields" class="hidden" style="margin-top:16px;padding:14px;border-radius:14px;background:#f8fafc">
                <label for="delivery-phone" style="font-weight:700;font-size:13px;color:#334155;display:block;margin-bottom:8px">Número de WhatsApp del destinatario</label>
                <input type="tel" id="delivery-phone" inputmode="tel" autocomplete="tel" placeholder="+51 987 654 321"
                    style="width:100%;border:1px solid #cbd5e1;border-radius:12px;padding:13px;font-size:16px;color:#0f172a;background:white">
                <p style="font-size:11px;line-height:1.5;color:#64748b;margin-top:8px">Incluye el código de país. WhatsApp abrirá el archivo PDF para que confirmes el contacto y pulses Enviar.</p>
                <p id="delivery-error" role="alert" class="hidden" style="font-size:12px;color:#b91c1c;margin-top:6px"></p>
                <button type="button" onclick="completePayslipDelivery('whatsapp')" style="width:100%;margin-top:12px;padding:14px;border-radius:12px;background:#059669;color:white;font-weight:800;font-size:14px">Continuar a WhatsApp</button>
            </div>
            <button type="button" onclick="closePayslipDelivery()" style="width:100%;padding:13px;margin-top:10px;color:#64748b;font-size:14px;font-weight:650">Cancelar · No registrar pago</button>
        </div>
    </div>
"""
needle='    <!-- Modal de Confirmación Genérico (Sin alert/confirm nativo) -->'
assert needle in s
s=s.replace(needle,modal+"\n"+needle,1)

# Change button from marking payment immediately to asking how to deliver
s=s.replace('id="btn-confirm-and-download-pdf" onclick="confirmPaymentAndDownloadPDF()"',
            'id="btn-confirm-and-download-pdf" onclick="openPayslipDelivery()"',1)

needle='''        function confirmPaymentAndDownloadPDF() {
            if (!currentPaySlipDraft) return;'''
assert needle in s
script="""
        function openPayslipDelivery() {
            if (!currentPaySlipDraft) return;
            const m = document.getElementById('payslip-delivery-modal');
            document.getElementById('delivery-whatsapp-fields').classList.add('hidden');
            document.getElementById('delivery-phone').value = '+51 ';
            document.getElementById('delivery-error').classList.add('hidden');
            document.getElementById('delivery-subtitle').textContent = viewingExistingReceipt
                ? 'Descarga o comparte una copia de la boleta ya emitida.'
                : 'El pago solo se registrará cuando elijas descargar o compartir.';
            m.classList.remove('hidden');
            m.style.display='flex';
        }

        function closePayslipDelivery() {
            const m=document.getElementById('payslip-delivery-modal');
            m.style.display='none';
            m.classList.add('hidden');
        }

        function toggleWhatsAppDelivery() {
            const fields=document.getElementById('delivery-whatsapp-fields');
            fields.classList.toggle('hidden');
            if (!fields.classList.contains('hidden')) document.getElementById('delivery-phone').focus();
        }

        function completePayslipDelivery(mode) {
            let phone='';
            if (mode === 'whatsapp') {
                phone=document.getElementById('delivery-phone').value.replace(/[^0-9]/g,'');
                const error=document.getElementById('delivery-error');
                if (phone.length < 9 || phone.length > 15) {
                    error.textContent='Escribe un número válido con código de país (ejemplo: +51 987654321).';
                    error.classList.remove('hidden');
                    return;
                }
                if (!window.AndroidBridge || typeof window.AndroidBridge.sharePdfWhatsApp !== 'function') {
                    error.textContent='Esta versión no tiene la función de compartir PDF. Actualiza la aplicación Android.';
                    error.classList.remove('hidden');
                    return;
                }
            }
            closePayslipDelivery();
            confirmPaymentAndDownloadPDF(mode,phone);
        }

"""
s=s.replace(needle,script+'''        function confirmPaymentAndDownloadPDF(deliveryMode = 'download', whatsappNumber = '') {
            if (!currentPaySlipDraft) return;''',1)
s=s.replace('''            generateLetterPDF(currentPaySlipDraft);
        }

        /**
         * Genera y descarga un PDF''','''            generateLetterPDF(currentPaySlipDraft, deliveryMode, whatsappNumber);
        }

        /**
         * Genera y descarga un PDF''',1)
s=s.replace('function generateLetterPDF(data) {',"function generateLetterPDF(data, deliveryMode = 'download', whatsappNumber = '') {",1)
needle="""            if (window.AndroidBridge && typeof window.AndroidBridge.savePdf === 'function') {
                window.AndroidBridge.savePdf(doc.output('datauristring'), fileName);
            } else {
                doc.save(fileName);
            }"""
assert needle in s
s=s.replace(needle,"""            const pdfData = doc.output('datauristring');
            if (deliveryMode === 'whatsapp') {
                window.AndroidBridge.sharePdfWhatsApp(pdfData, fileName, whatsappNumber);
            } else if (window.AndroidBridge && typeof window.AndroidBridge.savePdf === 'function') {
                window.AndroidBridge.savePdf(pdfData, fileName);
            } else {
                doc.save(fileName);
            }""",1)
p.write_text(s,encoding='utf-8')

# Android own ContentProvider: avoid third-party dependency, support pre-Android 10 and permissioned URI.
provider=Path("app/src/main/java/com/controlasistencia/app/PdfShareProvider.java")
provider.parent.mkdir(parents=True,exist_ok=True)
provider.write_text(r'''package com.controlasistencia.app;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;

public class PdfShareProvider extends ContentProvider {
    @Override public boolean onCreate() { return true; }
    private File fileFor(Uri uri) {
        String name = uri.getLastPathSegment();
        if (name == null || !name.matches("[a-zA-Z0-9._-]+\\\\.pdf")) return null;
        return new File(getContext().getCacheDir(), name);
    }
    @Override public String getType(Uri uri) { return "application/pdf"; }
    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws java.io.FileNotFoundException {
        if (!"r".equals(mode)) throw new java.io.FileNotFoundException("Only read supported");
        File f=fileFor(uri);
        if (f == null || !f.isFile()) throw new java.io.FileNotFoundException("PDF unavailable");
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
    }
    @Override public Cursor query(Uri uri,String[] projection,String selection,String[] selectionArgs,String sortOrder) {
        File f=fileFor(uri);
        if(f==null || !f.exists()) return null;
        MatrixCursor c=new MatrixCursor(new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE});
        c.addRow(new Object[]{f.getName(),f.length()});
        return c;
    }
    @Override public Uri insert(Uri uri,ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri,ContentValues values,String selection,String[] selectionArgs) { return 0; }
    @Override public int delete(Uri uri,String selection,String[] selectionArgs) { return 0; }
}'''.replace('\\\\\\\\.pdf','\\\\.pdf'),encoding='utf-8')
java=Path("app/src/main/java/com/controlasistencia/app/MainActivity.java")
j=java.read_text(encoding='utf-8')
assert 'private class PdfBridge {' in j
needle='''        @JavascriptInterface public void savePdf(String dataUri, String fileName) {'''
assert needle in j
addition='''        @JavascriptInterface public void sharePdfWhatsApp(String dataUri, String fileName, String phone) {
            runOnUiThread(() -> {
                try {
                    String digits = phone == null ? "" : phone.replaceAll("[^0-9]", "");
                    if (digits.length() < 9 || digits.length() > 15) {
                        Toast.makeText(MainActivity.this,"Ingresa un número de WhatsApp con código de país.",Toast.LENGTH_LONG).show();
                        return;
                    }
                    String clean = fileName == null ? "Boleta_pago.pdf" : fileName.replaceAll("[^a-zA-Z0-9._-]","_");
                    if (!clean.endsWith(".pdf")) clean += ".pdf";
                    String encoded = dataUri.substring(dataUri.indexOf(',') + 1);
                    byte[] pdf = Base64.decode(encoded,Base64.DEFAULT);
                    File f=new File(getCacheDir(),clean);
                    try(FileOutputStream out=new FileOutputStream(f)) {out.write(pdf);}
                    Uri uri=Uri.parse("content://com.controlasistencia.app.pdfshare/pdf/"+clean);
                    Intent send=new Intent(Intent.ACTION_SEND);
                    send.setType("application/pdf");
                    send.putExtra(Intent.EXTRA_STREAM,uri);
                    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    send.setClipData(android.content.ClipData.newUri(getContentResolver(),clean,uri));
                    // WhatsApp puede ignorar "jid"; en ese caso el usuario elige el destinatario.
                    send.putExtra("jid",digits+"@s.whatsapp.net");
                    try {
                        send.setPackage("com.whatsapp");
                        startActivity(send);
                    } catch(android.content.ActivityNotFoundException unavailable) {
                        try {send.setPackage("com.whatsapp.w4b");startActivity(send);}
                        catch(android.content.ActivityNotFoundException unavailableBusiness) {
                            send.setPackage(null);
                            startActivity(Intent.createChooser(send,"Compartir boleta PDF"));
                        }
                    }
                    Toast.makeText(MainActivity.this,"Confirma el contacto y pulsa Enviar en WhatsApp.",Toast.LENGTH_LONG).show();
                } catch(Exception e) {
                    Toast.makeText(MainActivity.this,"No se pudo compartir el PDF: "+e.getMessage(),Toast.LENGTH_LONG).show();
                }
            });
        }
'''
j=j.replace(needle,addition+needle,1)
java.write_text(j,encoding='utf-8')

manifest=Path('app/src/main/AndroidManifest.xml')
m=manifest.read_text(encoding='utf-8')
assert '</application>' in m
m=m.replace('</application>','''    <provider
            android:name=".PdfShareProvider"
            android:authorities="com.controlasistencia.app.pdfshare"
            android:exported="false"
            android:grantUriPermissions="true" />
    </application>''',1)
manifest.write_text(m,encoding='utf-8')
gradle=Path("app/build.gradle")
g=gradle.read_text(encoding="utf-8")
assert 'versionCode 8' in g
gradle.write_text(g.replace('versionCode 8','versionCode 9').replace("versionName '1.3.4'","versionName '1.3.5'"),encoding="utf-8")

print("Aplicado modal moderno entrega de boletas, Android WhatsApp PDF adjunto, v1.3.5")
