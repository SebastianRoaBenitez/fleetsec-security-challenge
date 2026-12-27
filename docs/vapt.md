# Reporte VAPT: FleetSec

## 1. Resumen ejecutivo

Se evaluó la aplicación de FleetSec en un entorno local controlado. El riesgo global es **crítico**: una persona sin autorización o con una cuenta común puede llegar a actuar como administrador, ver información de otros usuarios, leer archivos internos del servidor y obtener claves que deberían ser secretas.

**Top 3 hallazgos:**
- **V-01 Inyección SQL:** permite manipular la consulta de ingreso y extraer información.
- **V-09 Token de sesión sin verificación:** permite inventar una sesión de administrador sin conocer ninguna clave.
- **V-10 Secreto escrito en el código:** quien vea el código obtiene una clave sensible del sistema.

**Acción inmediata recomendada:** Cambiar el secreto expuesto, corregir la verificación de sesiones, proteger el ingreso contra ataques repetidos y dejar de guardar contraseñas en los registros. Después, repetir las mismas pruebas para comprobar que ya son rechazadas sin romper el uso normal.

## 2. Ficha por hallazgo

### V-01 SQL Injection en /login
- **CVSSv3:** 9.8 Critical, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H
- **OWASP Top 10 2021:** A03 Injection
- **CWE:** CWE-89
- **PoC funcional:** En el campo de correo del login se envió el payload ' OR '1'='1 y la aplicación aceptó el ingreso sin credenciales válidas, al interpretarse el dato como parte de la consulta SQL.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta, integridad alta, disponibilidad alta. Exposición masiva de datos personales de conductores y administradores.
- **Remediación detallada:** Consultas parametrizadas en todas las operaciones, validación de tipos, cuenta de base de datos con mínimo privilegio y errores genéricos sin detalle SQL.

### V-02 IDOR en /users/{id}
- **CVSSv3:** 6.5 Medium, CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N
- **OWASP:** A01 Broken Access Control
- **CWE:** CWE-639
- **PoC funcional:** Siendo driver id 2, GET /users/1 devolvió id 1, email admin@fleetsec.co, role admin.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta sobre datos de terceros, sin autorización del titular.
- **Remediación:** Verificar propiedad del recurso y rol en servidor en cada petición, respuesta 403 o 404 sin filtrar existencia.

### V-03 SSRF en /fetch
- **CVSSv3:** 8.8 High, CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:L/A:N
- **OWASP:** A10 Server-Side Request Forgery
- **CWE:** CWE-918
- **PoC funcional:** curl.exe "http://127.0.0.1:8000/fetch?url=http://127.0.0.1:8000/health" devolvió status ok y vulnerable_mode true. El servidor hizo la llamada interna.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta, integridad baja. Acceso a servicios internos y posible robo de credenciales, con riesgo indirecto sobre datos personales.
- **Remediación:** Lista blanca de dominios y rutas, bloqueo de IP privadas y link-local, validación después de redirecciones y timeout corto.

### V-04 XXE en /parse-xml
- **CVSSv3:** 8.6 High, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:N/A:N
- **OWASP:** A05 Security Misconfiguration
- **CWE:** CWE-611
- **PoC funcional:** curl.exe -X POST http://127.0.0.1:8000/parse-xml -H "Content-Type: application/xml" --data-binary @xxe.xml devolvió el contenido de C:/Windows/win.ini.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta. Lectura de archivos del sistema y posible SSRF interno, con exposición potencial de datos personales almacenados en el servidor.
- **Remediación:** Deshabilitar DTD y entidades externas, parser XML seguro, límite de tamaño y preferir JSON.

### V-05 Mass Assignment en /register
- **CVSSv3:** 8.1 High, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:H/A:N
- **OWASP:** A01 Broken Access Control
- **CWE:** CWE-915
- **PoC funcional:** Al registrar una cuenta nueva se incluyó el campo role con valor admin y la cuenta quedó creada con privilegios de administrador.
- **Impacto C/I/D + Ley 1581:** Integridad alta. Un usuario común se convierte en administrador y accede a datos personales de todos los usuarios.
- **Remediación:** DTOs con lista blanca de campos, ignorar role desde el cliente y asignar privilegios solo en servidor.

### V-06 Path Traversal en /download
- **CVSSv3:** 7.5 High, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N
- **OWASP:** A01 Broken Access Control
- **CWE:** CWE-22
- **PoC funcional:** La petición a /download con la ruta ../app/main.py devolvió todo el código de la aplicación, revelando además V-09 y V-10.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta. Divulgación de código, configuración y secretos que protegen datos personales.
- **Remediación:** Normalizar rutas, validar directorio base, lista blanca de archivos descargables e IDs opacos en vez de rutas.

### V-07 XSS almacenado en comentarios
- **CVSSv3:** 6.1 Medium, CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N
- **OWASP:** A03 Injection
- **CWE:** CWE-79
- **PoC funcional:** Se publicó un comentario con una etiqueta script de alerta y el contenido quedó almacenado y se devolvió sin escapar a quien consultaba los comentarios.
- **Impacto C/I/D + Ley 1581:** Confidencialidad e integridad bajas en el navegador de la víctima. Permite robar sesiones y actuar en nombre de otro usuario, exponiendo sus datos personales.
- **Remediación:** Escapar el contenido al devolverlo, sanitizar HTML, validar entradas y aplicar una política CSP restrictiva.

### V-08 Logging de PII
- **CVSSv3:** 7.5 High, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N
- **OWASP:** A09 Security Logging and Monitoring Failures
- **CWE:** CWE-359
- **PoC funcional:** app/main.py registra correo, documento y contraseña. Log real: email=admin@fleetsec.co doc=1020304050 password=MiClaveSecreta123.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta. Credenciales y datos personales persistidos en logs, con implicación directa Ley 1581.
- **Remediación:** Sanitizer que redacte PII en todos los niveles, nunca registrar contraseñas, acceso restringido a logs y rotación de credenciales expuestas.

### V-09 JWT sin verificación de firma
- **CVSSv3:** 9.1 Critical, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N
- **OWASP:** A07 Identification and Authentication Failures
- **CWE:** CWE-345
- **PoC funcional:** El servidor decodificaba el token sin verificar la firma. Un token inventado firmado con firmafalsa devolvió id 1, email admin@fleetsec.co, role admin.
- **Impacto C/I/D + Ley 1581:** Confidencialidad e integridad altas. Suplantación total del administrador y acceso a datos personales.
- **Remediación:** Verificar firma siempre, lista blanca de algoritmos, rechazar alg none, secreto fuerte desde variable de entorno y expiración corta.

### V-10 Hardcoded Credentials
- **CVSSv3:** 9.0 Critical, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N
- **OWASP:** A07 Identification and Authentication Failures
- **CWE:** CWE-798
- **PoC funcional:** El secreto de firma JWT estaba escrito en el código fuente y fue revelado además por V-06.
- **Impacto C/I/D + Ley 1581:** Confidencialidad e integridad altas si el repositorio se filtra, con acceso total a datos personales.
- **Remediación:** Migrar a JWT_SECRET por variable de entorno o gestor de secretos, rotar el valor y purgar historial.

### Hallazgo adicional: Command Injection en ping
- **CVSSv3:** 9.8 Critical, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H
- **OWASP:** A03 Injection
- **CWE:** CWE-78
- **PoC funcional:** El host recibido para ping se insertaba en un comando del sistema, permitiendo agregar comandos con caracteres como & o ;.
- **Impacto C/I/D + Ley 1581:** Control total del servidor y de los datos personales que procesa.
- **Remediación:** Validación estricta del formato del host y ejecución sin shell.

### Hallazgo adicional: Missing Rate Limiting en /login
- **CVSSv3:** 7.5 High, CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N
- **OWASP:** A07 Identification and Authentication Failures
- **CWE:** CWE-307
- **PoC funcional:** poc_rate_limit.py hizo 20 intentos contra admin@fleetsec.co, todos respondieron 401 y ninguno 429.
- **Impacto C/I/D + Ley 1581:** Confidencialidad alta por fuerza bruta sobre cuentas con datos personales.
- **Remediación:** Límite por cuenta e IP, retardo progresivo, bloqueo temporal, respuesta 429 y alerta por intentos repetidos.

## 3. Mapa de superficie de ataque

| Endpoint | Autenticación requerida | Estado |
| --- | --- | --- |
| POST /login | No | Vulnerable, V-01, V-08, rate limiting |
| POST /register | No | Vulnerable, V-05 |
| GET /users/{id} | Bearer JWT | Vulnerable, V-02, V-09 |
| GET /fetch | No | Vulnerable, V-03 |
| POST /parse-xml | No | Vulnerable, V-04 |
| GET /download | No | Vulnerable, V-06 |
| Comentarios | No | Vulnerable, V-07 |
| Ping | No | Vulnerable, command injection |
| GET /health | No | Expuesto, usado en SSRF |
| GET /docs | No | Expuesto, reconocimiento |
| Repositorio | Acceso al código | Vulnerable, V-10 |