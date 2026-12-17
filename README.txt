CONTROL DE ASISTENCIA - PROYECTO ANDROID
Versión fuente: 1.2.0 (versionCode 3)

Este proyecto empaqueta el HTML original como una aplicación Android mediante WebView.
La información que el sistema guarda en localStorage permanece en el almacenamiento local de la aplicación en ese dispositivo.

NOVEDADES 1.2.0:
- Horas extras configurables en soles por hora; por defecto se pagan al mismo valor de la hora normal (jornada de 8 horas / 8).
- Opción de establecer un importe personalizado en soles por hora extra.
- Búsqueda de trabajadores por nombre o DNI al registrar asistencia.
- Selectores nativos modernos de calendario y hora en Android.
- Carga y guardado local del logo de empresa para incluirlo en las boletas PDF.

IMPORTANTE:
- El proyecto fuente NO es todavía un APK compilado.
- Para generar el APK se necesita Android Studio (o Android SDK + Gradle) en una computadora.
- La pantalla y el guardado local funcionan dentro de la app; las bibliotecas de Tailwind, Lucide y jsPDF se cargan desde CDN, por lo que esas funciones externas requieren internet.

CÓMO GENERAR EL APK:
1. Instala Android Studio en una computadora.
2. Abre esta carpeta como proyecto existente (Open).
3. Espera a que Gradle termine la sincronización.
4. Menú Build > Build Bundle(s) / APK(s) > Build APK(s).
5. Android Studio generará app-debug.apk dentro de app/build/outputs/apk/debug/.
6. Copia ese APK al teléfono Android e instálalo. Si Android lo solicita, autoriza instalar aplicaciones desde esa fuente.

No es necesario publicar la aplicación en Play Store ni alojarla en una web.


ACTUALIZAR UNA VERSION YA INSTALADA:
- Mantén el mismo applicationId (com.controlasistencia.app) y firma de compilación que usaste en la versión anterior.
- En Android Studio abre este proyecto y genera un nuevo APK.
- Instala el nuevo APK encima del anterior. No desinstales la versión anterior, porque eso puede borrar los datos locales.
- Si Android rechaza la actualización por firma distinta, debes compilar con el mismo keystore de la primera versión.

VERSION 1.3.0: Interfaz de asistencia con tarjetas, calendario personalizado y selección de hora con columnas.
GITHUB ACTIONS: subir todo el CONTENIDO de esta carpeta a la raíz de tu repositorio, abrir Actions > Compilar APK Android > Run workflow; descargar artifact.
IMPORTANTE: APK debug firmado con clave de prueba del runner; no actualiza una app instalada con otra firma. No desinstales la versión antigua antes de hacer copia de seguridad.
