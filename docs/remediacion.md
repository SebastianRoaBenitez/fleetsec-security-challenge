# Informe de Remediación de Vulnerabilidades
## FleetSec API

**Fecha:** 26 de diciembre de 2026
**Alcance:** API REST desarrollada con FastAPI
**Resultado:** 10 de 10 vulnerabilidades remediadas y verificadas

### Resumen ejecutivo

Se realizó una revisión de seguridad sobre la API FleetSec, identificándose diez vulnerabilidades que permitían, entre otros impactos, evadir la autenticación, acceder a información de otros usuarios, realizar peticiones a servicios internos, leer archivos del servidor, escalar privilegios, exponer datos personales en los logs y falsificar tokens de administrador.

Cada vulnerabilidad fue corregida y verificada mediante dos pruebas:

1. **Prueba de ataque:** repetición del vector original para confirmar que ya no funciona.
2. **Prueba funcional:** ejecución del flujo legítimo para confirmar que la corrección no rompió la funcionalidad.

| ID | Vulnerabilidad | Resultado del ataque | Flujo legítimo |
| --- | --- | --- | --- |
| V-01 | SQL Injection | invalid credentials | Login de administrador correcto |
| V-02 | IDOR | 403 forbidden | Consulta del perfil propio correcta |
| V-03 | SSRF | forbidden host | Consulta de URL externa correcta |
| V-04 | XXE | Entidad externa no expandida | XML válido procesado correctamente |
| V-05 | Mass Assignment | Rol forzado a driver | Registro de usuario correcto |
| V-06 | Path Traversal | forbidden | Descarga de public.txt correcta |
| V-07 | XSS almacenado | Etiqueta script escapada | Comentario publicado correctamente |
| V-08 | Exposición de PII en logs | email=[EMAIL REDACTED] | Login legítimo correcto |
| V-09 | JWT sin verificación de firma | 401 unauthorized | Token legítimo aceptado |
| V-10 | Secreto JWT hardcodeado | Token firmado con secreto anterior rechazado | Token emitido por el servidor aceptado |

Adicionalmente se verificó y corrigió una inyección de comandos en la función de ping, descrita al final del detalle.

---

## Detalle de remediaciones

### V-01. SQL Injection en el login

**Problema:** la consulta de autenticación se construía concatenando directamente el correo y la contraseña recibidos. Esto permitía inyectar expresiones SQL como ' OR '1'='1 para evadir el inicio de sesión.

**Corrección:** se reemplazó la concatenación por una consulta parametrizada. Los datos del usuario se envían separados de la estructura SQL, por lo que nunca se interpretan como código.

**Verificación:** el intento de inyección devolvió invalid credentials, mientras que el login con credenciales válidas continuó funcionando.

### V-02. IDOR en la consulta de usuarios

**Problema:** cualquier usuario autenticado podía consultar el perfil de otra persona cambiando el identificador en la URL, por ejemplo accediendo a /users/1.

**Corrección:** se agregó una validación de autorización que compara el identificador solicitado con el identificador contenido en el token. Solo el propietario de la cuenta, o un administrador autorizado, puede consultar el perfil.

**Verificación:** al intentar consultar un usuario ajeno se obtuvo 403 forbidden; la consulta del perfil propio funcionó correctamente.

### V-03. Server-Side Request Forgery (SSRF)

**Problema:** el servidor realizaba peticiones a cualquier URL suministrada por el usuario, incluyendo direcciones internas como 127.0.0.1, lo que permitía alcanzar servicios no expuestos públicamente.

**Corrección:** se implementó validación del host de destino, bloqueando direcciones locales, privadas y reservadas antes de realizar la petición.

**Verificación:** la petición hacia un host interno devolvió forbidden host, mientras que una URL externa permitida fue procesada correctamente.

### V-04. XML External Entity (XXE)

**Problema:** el parser XML procesaba entidades externas, permitiendo leer archivos del servidor mediante una declaración como ENTITY xxe SYSTEM "file:///etc/passwd".

**Corrección:** se deshabilitó la resolución de entidades externas y se configuró el parser para no cargar recursos externos.

**Verificación:** la entidad maliciosa no fue expandida y su contenido no apareció en la respuesta. Un documento XML normal continuó siendo procesado correctamente.

### V-05. Mass Assignment en el registro

**Problema:** el endpoint de registro aceptaba el campo role enviado por el cliente. Un atacante podía registrarse directamente como administrador enviando "role": "admin".

**Corrección:** el servidor dejó de aceptar el rol desde la petición y asigna automáticamente el rol predeterminado driver a todos los registros nuevos.

**Verificación:** al enviar role: admin, la cuenta fue creada con rol driver. El registro legítimo funcionó sin inconvenientes.

### V-06. Path Traversal en la descarga de archivos

**Problema:** el parámetro de descarga permitía usar secuencias como ../ para salir del directorio público y leer archivos internos, incluido el código fuente main.py.

**Corrección:** la ruta solicitada se resuelve de forma absoluta y se verifica que permanezca dentro del directorio permitido app/files. Cualquier ruta fuera de ese directorio es rechazada.

**Verificación:** la solicitud de ../app/main.py devolvió forbidden. La descarga legítima de public.txt funcionó correctamente.

### V-07. Cross-Site Scripting almacenado (XSS)

**Problema:** los comentarios se almacenaban y devolvían sin sanitizar, permitiendo guardar código HTML y JavaScript como script alert(1).

**Corrección:** el contenido se escapa antes de devolverlo, convirtiendo caracteres especiales en entidades HTML seguras.

**Verificación:** la etiqueta script apareció escapada en la respuesta y no se ejecutó. Los comentarios normales continuaron publicándose correctamente.

### V-08. Exposición de PII en logs

**Problema:** el login registraba en los logs el correo, el documento y la contraseña del usuario en texto claro. En modo seguro la contraseña y el documento ya no se registraban, pero el correo electrónico seguía apareciendo sin redactar.

**Corrección:** se implementó un filtro de logging, PIISanitizer, aplicado al logger de la aplicación. El filtro redacta correos electrónicos y los valores de password, doc y token en todos los niveles de log, antes de que el mensaje se escriba.

**Verificación:** tras un intento de login, el log del servidor mostró login attempt email=[EMAIL REDACTED], sin correo, documento ni contraseña. El login legítimo del administrador funcionó correctamente y devolvió su token.

### V-09. JWT sin verificación de firma

**Problema:** el servidor decodificaba el token JWT sin comprobar su firma. Un atacante podía modificar el contenido, cambiar su rol a admin y ser aceptado.

**Corrección:** se activó la verificación criptográfica de la firma utilizando el algoritmo HS256 y el secreto configurado en el servidor.

**Verificación:** el token alterado devolvió 401 unauthorized. El token legítimo emitido durante el login fue aceptado correctamente.

### V-10. Secreto JWT hardcodeado

**Problema:** la clave utilizada para firmar los tokens estaba escrita directamente en el código fuente. Cualquier persona con acceso al repositorio podía generar tokens válidos de administrador.

**Corrección:** el secreto se trasladó a la variable de entorno JWT_SECRET, fuera del código fuente y del repositorio. Adicionalmente, el secreto anterior dejó de ser válido.

**Verificación:** un token de administrador firmado con el secreto anterior fue rechazado con 401 unauthorized. Los tokens emitidos por el servidor con el nuevo secreto funcionaron correctamente.

### Corrección adicional: Command Injection

**Problema:** el host recibido para realizar ping se insertaba directamente en un comando del sistema operativo, permitiendo agregar comandos adicionales mediante caracteres como & o ;.

**Corrección:** se validó estrictamente el formato del host y se evitó la interpretación de caracteres especiales del shell.

**Verificación:** el intento de inyección devolvió invalid host. El ping a un host válido continuó funcionando.

---

## Configuración segura de ejecución

La aplicación se ejecuta en modo seguro mediante variables de entorno. En PowerShell:

    $env:VULNERABLE_MODE="0"
    $env:JWT_SECRET="secreto-largo-y-aleatorio"
    uvicorn app.main:app --reload

En cmd:

    set VULNERABLE_MODE=0
    set JWT_SECRET=secreto-largo-y-aleatorio
    uvicorn app.main:app --reload

Las variables deben definirse en la misma terminal desde la que se lanza el servidor. El valor real de JWT_SECRET no debe incluirse en el código fuente, en el repositorio ni en este informe.

## Conclusión

Las diez vulnerabilidades identificadas fueron remediadas, junto con la inyección de comandos detectada adicionalmente. En todos los casos, el vector de ataque original dejó de funcionar y la funcionalidad legítima asociada continuó operando correctamente, cumpliendo el criterio de doble prueba por corrección.

Se recomienda mantener las variables de entorno fuera del repositorio, ejecutar la aplicación siempre con VULNERABLE_MODE=0 en ambientes reales y realizar pruebas de regresión de seguridad antes de cada despliegue.