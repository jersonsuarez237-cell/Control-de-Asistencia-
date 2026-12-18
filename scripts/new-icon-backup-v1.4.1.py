from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math, re, subprocess

base=Path("app/src/main")
N=768
im=Image.new('RGBA',(N,N))
px=im.load()
for y in range(N):
    for x in range(N):
        d=(x+y)/(2*N)
        px[x,y]=(max(0,int(9+9*d)),max(0,int(25+24*d)),max(0,int(56+40*d)),255)
d=ImageDraw.Draw(im)
# Subtle edge glow and layered modern emerald curves, inspired by the new icon concept.
d.ellipse((-260,400,470,990),outline=(17,174,119,155),width=42)
d.ellipse((330,-330,1080,350),outline=(31,226,153,230),width=38)
d.rounded_rectangle((22,22,746,746),radius=176,outline=(39,91,130,255),width=14)
# White calendar top frame and two rings.
d.rounded_rectangle((152,160,622,575),radius=52,fill=(243,248,252,255))
d.rounded_rectangle((152,282,622,575),radius=34,fill=(16,47,76,255))
d.rounded_rectangle((224,116,262,223),radius=17,fill=(48,217,136,255))
d.rounded_rectangle((511,116,549,223),radius=17,fill=(48,217,136,255))
# Calendar grid upper right
for yy in (345,416,487):
    for xx in (424,496,568):
        d.rounded_rectangle((xx-22,yy-22,xx+22,yy+22),radius=10,fill=(75,129,166,255))
# Clock ring lower left; clean hands.
d.ellipse((90,303,464,677),fill=(10,61,73,255),outline=(37,218,129,255),width=33)
for angle in (0,90,180,270):
    cx,cy=277,490
    r=139
    theta=math.radians(angle)
    ix=cx+int(r*math.cos(theta));iy=cy+int(r*math.sin(theta))
    d.ellipse((ix-8,iy-8,ix+8,iy+8),fill='white')
d.line((277,490,277,412),fill='white',width=26)
d.line((277,490,335,450),fill='white',width=26)
d.ellipse((261,474,293,506),fill='white')
# Employee silhouettes on lower band
d.ellipse((345,541,410,606),fill=(245,249,250,255))
d.ellipse((449,520,527,598),fill=(245,249,250,255))
d.ellipse((544,542,609,607),fill=(245,249,250,255))
d.rounded_rectangle((311,600,441,674),radius=35,fill=(245,249,250,255))
d.rounded_rectangle((408,593,553,680),radius=35,fill=(245,249,250,255))
d.rounded_rectangle((523,600,647,671),radius=35,fill=(245,249,250,255))
# Clean check mark in emerald disc lower right.
d.ellipse((516,504,710,698),fill=(0,157,104,255),outline=(94,255,171,255),width=19)
d.line((560,597,590,628,658,554),fill='white',width=25,joint='curve')
d.ellipse((546,585,571,610),fill='white')
d.ellipse((643,542,668,567),fill='white')
icon=im.convert('RGB').resize((192,192),Image.Resampling.LANCZOS)
path=base/'res/drawable/app_icon.png'
path.parent.mkdir(parents=True,exist_ok=True)
icon.save(path,optimize=True)
# Include same asset in WebView header, avoiding external network assets.
assets=base/'assets'
icon.save(assets/'app_icon.png',optimize=True)
html=assets/'index.html'
s=html.read_text(encoding='utf-8')
s=s.replace('<title>Gestión de Personal, Jornadas 8h y Boletas PDF</title>',
'<title>Control de Asistencia · Personal y Boletas</title>\n    <link rel="icon" href="app_icon.png" type="image/png">',1)
# Application branding - do not replace a customer's business logo.
s=s.replace('Control Personal\n','Control de Asistencia\n',1)
# Promote app icon in header on phones and desktop.
needle='''<h1 class="'''
assert needle in s
# No risky structural rewrite: replace first icon in top banner.
header_pos=s.find('Control de Asistencia',s.find('<header'))
# The app_icon is available even when offline.
s=s.replace('<i data-lucide="users" class="w-6 h-6"></i>',
            '<img src="app_icon.png" alt="Control de Asistencia" style="width:33px;height:33px;border-radius:9px;object-fit:cover">',1)

# Android WebView native backup to Downloads, preserves payroll and payslip data.
java=base/'java/com/controlasistencia/app/MainActivity.java'
j=java.read_text(encoding='utf-8')
needle='''        @JavascriptInterface public void savePdf(String dataUri, String fileName) {'''
assert needle in j
native='''        @JavascriptInterface public void saveBackup(String jsonContent, String fileName) {
            runOnUiThread(() -> {
                try {
                    String clean = fileName == null ? "Respaldo_Control_Asistencia.json" :
                            fileName.replaceAll("[^a-zA-Z0-9._-]", "_");
                    byte[] bytes = jsonContent.getBytes(java.nio.charset.StandardCharsets.UTF_8);
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                        ContentValues values = new ContentValues();
                        values.put(MediaStore.Downloads.DISPLAY_NAME, clean);
                        values.put(MediaStore.Downloads.MIME_TYPE, "application/json");
                        values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                        values.put(MediaStore.Downloads.IS_PENDING, 1);
                        Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                        if (uri == null) throw new Exception("No se pudo crear el respaldo");
                        try (OutputStream stream = getContentResolver().openOutputStream(uri)) {
                            stream.write(bytes);
                        }
                        values.clear();
                        values.put(MediaStore.Downloads.IS_PENDING, 0);
                        getContentResolver().update(uri, values, null, null);
                    } else {
                        File dir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
                        if (!dir.exists()) dir.mkdirs();
                        try (FileOutputStream stream=new FileOutputStream(new File(dir,clean))) {
                            stream.write(bytes);
                        }
                    }
                    Toast.makeText(MainActivity.this,
                            "Respaldo JSON guardado en Descargas",Toast.LENGTH_LONG).show();
                } catch(Exception ex) {
                    Toast.makeText(MainActivity.this,
                            "Error guardando respaldo: "+ex.getMessage(),Toast.LENGTH_LONG).show();
                }
            });
        }
'''
j=j.replace(needle,native+needle,1)
java.write_text(j,encoding='utf-8')
# Existing backup function: prefer the native Android bridge instead of blob URLs.
needle='''        function exportBackupJSON() {'''
assert needle in s
s=s.replace(needle,needle+'''
            if (window.AndroidBridge && typeof window.AndroidBridge.saveBackup === 'function') {
                window.AndroidBridge.saveBackup(
                    JSON.stringify(appState, null, 2),
                    'Respaldo_Control_Asistencia_' + getTodayStr() + '.json'
                );
                return;
            }
''',1)
# Make backup visible to user in business settings.
slot='<div id="company-settings-slot" class="w-full max-w-2xl mx-auto"></div>'
assert slot in s
s=s.replace(slot,slot+'''
            <button type="button" onclick="exportBackupJSON()"
              style="display:block;width:100%;max-width:672px;margin:18px auto;background:#047857;color:white;border-radius:14px;padding:15px;font-weight:800">
              Descargar copia de seguridad de empleados y boletas
            </button>
            <p style="max-width:672px;margin:auto;font-size:12px;color:#64748b">
              Guarda este archivo fuera del teléfono antes de reinstalar la aplicación.
            </p>
''',1)
s=s.replace('>v1.4.0</span>','>v1.4.1</span>',1)
html.write_text(s,encoding='utf-8')
gradle=Path('app/build.gradle')
g=gradle.read_text(encoding='utf-8')
assert 'versionCode 14' in g
g=g.replace('versionCode 14','versionCode 15').replace("versionName '1.4.0'","versionName '1.4.1'")
gradle.write_text(g,encoding='utf-8')
for block in re.findall(r'<script\b[^>]*>([\s\S]*?)</script>',s):
 if block.strip():
  file=Path('/tmp/control-141.js');file.write_text(block,encoding='utf-8')
  check=subprocess.run(['node','--check',str(file)],capture_output=True,text=True)
  if check.returncode:raise RuntimeError(check.stderr)
print('OK v1.4.1: redesigned icon, assets integrated, reliable native JSON backup')
