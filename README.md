# FleetSec Security Baseline

Modulo de Terraform que despliega una linea base de seguridad en AWS:
red privada, cifrado centralizado, auditoria y deteccion.

## Que despliega

- **Red**: VPC con subnets publicas y privadas en 2 AZ, NAT gateway,
  VPC Flow Logs a CloudWatch, security group de aplicacion sin ingreso
  publico y grupo por defecto de la VPC restringido.
- **Cifrado**: llave KMS con rotacion automatica y politica de minimo
  privilegio, usada por S3, CloudTrail, CloudWatch Logs y SNS.
- **Auditoria**: CloudTrail multi-region con validacion de integridad,
  logs a S3 y CloudWatch, y alertas por SNS. AWS Config con grabadora
  y reglas administradas.
- **Almacenamiento**: bucket de logs con versionado, bloqueo de acceso
  publico, cifrado KMS, politica que exige TLS y ciclo de vida con
  retencion de 365 dias.
- **Deteccion**: GuardDuty y Security Hub habilitados.

## Uso

```powershell
cd envs\dev
Copy-Item terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
```

## Variables principales

| Variable | Descripcion | Default |
| --- | --- | --- |
| `environment` | Nombre del entorno | `dev` |
| `aws_region` | Region de despliegue | `us-east-1` |
| `vpc_cidr` | CIDR de la VPC | `10.0.0.0/16` |
| `allowed_ssh_cidr` | CIDR autorizado para SSH, nunca `0.0.0.0/0` | - |
| `log_retention_days` | Retencion de logs en dias | `365` |

## Seguridad verificada

Escaneo con Checkov sobre el modulo:

```powershell
python -m checkov.main -d modules/security-baseline --framework terraform --compact
```

Resultado: **253 checks pasados, 0 fallidos, 17 omitidos** con
justificacion documentada en el codigo (bucket destino de logs sin
access logging propio, replicacion cross-region fuera de alcance,
sin consumidores de eventos S3, AZ dinamicas por diseno y security
group exportado como output).

## Estructura

```text
modules/security-baseline/   Modulo reutilizable
envs/dev/                    Entorno de desarrollo que lo consume
```

## Cumplimiento (compliance)

Security Hub habilitado con tres estandares:

- AWS Foundational Security Best Practices v1.0.0
- CIS AWS Foundations Benchmark v1.4.0
- NIST 800-53 Rev. 5

AWS Config con recorder y reglas administradas para detectar
desviaciones: cifrado EBS, SSH abierto, MFA de root, CloudTrail
activo, versionado y cifrado de S3, y VPC Flow Logs.

Objetivo de Security Hub: score de cumplimiento **>= 80%** en FSBP y
CIS v1.4 tras el despliegue. Sin despliegue el score real es N/A y se
mide en la primera semana, priorizando hallazgos CRITICAL y HIGH.

### Tabla de cumplimiento

| Control | CIS v1.4 | ISO 27001:2022 | Ley 1581 de 2012 | Estado |
| --- | --- | --- | --- | --- |
| MFA en cuenta root | 1.5 | A.5.17 | Art. 4 seguridad | PASS |
| Politica de contrasenas 14+ | 1.8 | A.5.17 | Art. 4 seguridad | PASS |
| CloudTrail multi-region | 3.1 | A.8.15 | Art. 17 deberes responsable | PASS |
| Validacion de logs CloudTrail | 3.2 | A.8.15 | Art. 4 integridad | PASS |
| Cifrado S3 con KMS | 2.1.1 | A.8.24 | Art. 4 confidencialidad | PASS |
| S3 sin acceso publico | 2.1.5 | A.5.15 | Art. 4 confidencialidad | PASS |
| VPC Flow Logs activos | 3.9 | A.8.16 | Art. 17 deberes responsable | PASS |
| Alarmas uso de root | 4.3 | A.8.16 | Art. 18 deberes encargado | PASS |
| SSH no abierto a Internet | 5.2 | A.8.20 | Art. 4 seguridad | PASS |
| RDS cifrado y privado | 2.3.1 | A.8.24 | Art. 4 confidencialidad | PASS |
| GuardDuty habilitado | 4.15 | A.8.16 | Art. 17 deberes responsable | PASS |
| Certificado ACM propio CloudFront | N/A | A.8.24 | Art. 4 seguridad | FAIL |
| Score Security Hub >= 80% | N/A | A.5.35 | Art. 17 deberes responsable | N/A |

El FAIL es conocido: en dev se usa certificado por defecto de
CloudFront, en prod se requiere ACM con dominio propio. El N/A se
resuelve al desplegar y medir el score real.

## Decisiones WAF

- SQLi y KnownBadInputs en **BLOCK**: patrones de ataque sin uso
  legitimo, incluye cobertura Log4j RCE.
- CommonRuleSet en **COUNT**: es el grupo con mas falsos positivos
  (tamanos de body, user agents), se observa en logs 1 a 2 semanas y
  luego se pasa a BLOCK por sub-regla.
- Rate limit 1000 req / 5 min por IP acotado a `/auth`, donde el
  abuso es credential stuffing, sin castigar el trafico normal.
- Geo-restriccion allowlist **CO, PE, US** en WAF regional, WAF
  CloudFront y geo restriction de CloudFront.
- Impacto VPN: un usuario legitimo con VPN saliendo por otro pais
  sera bloqueado. Excepciones: IP allowlist temporal aprobada por
  seguridad con vencimiento, o VPN corporativa con salida en CO/US.
  No se abre el pais completo por un caso puntual.

## Rotacion de secretos

La credencial maestra de RDS la gestiona AWS en Secrets Manager
(`manage_master_user_password`), con rotacion automatica administrada
y cifrado KMS dedicado. El secreto de configuracion de la app no
contiene credenciales rotables.

## GuardDuty y regiones

Detector con S3 Protection, EBS Malware Protection, EKS Audit Logs y
RDS Login Events. Hallazgos de severidad HIGH o superior (>= 7) van
por EventBridge a SNS. En cuenta unica se habilita por region de
despliegue; con AWS Organizations se recomienda delegado
administrador y auto-enable en todas las regiones.

## Reporte de uso de IA

### Herramientas y tareas

Se uso un asistente de IA conversacional como apoyo en: estructura
de documentos de IR, redaccion de reglas Sigma, mapeo MITRE ATT&CK,
comandos AWS CLI del playbook, organizacion del informe VAPT y
revision contra la rubrica. La ejecucion, verificacion en terminal,
capturas de evidencia y decisiones finales fueron del autor.

### Errores de la IA detectados y corregidos

1. Bloque de PowerShell que dejo la terminal esperando en el prompt
   de continuacion: la IA propuso crear el playbook con un here-string
   que contenia fences de codigo adentro y el pegado se corto. Se
   detecto porque el prompt no volvia, se salio cerrando el bloque
   y se cambio el metodo a crear los archivos en el Bloc de notas.
2. Archivo de IOCs borrado por un reemplazo automatico: al actualizar
   el enriquecimiento de la IP con una expresion regular, el archivo
   01-iocs.md quedo de 2 bytes. Se detecto listando la carpeta con
   Get-ChildItem y revisando tamanos, y se reconstruyo el documento
   completo verificando el resultado antes de commitear.
3. Playbook incompleto frente a la rubrica: la primera version no
   incluia rollback por paso, desactivacion del usuario, control de
   mitigacion por tecnica MITRE, resumen ejecutivo en 3 secciones ni
   esfuerzo y responsable en la remediacion. Se detecto releyendo la
   rubrica linea por linea y se agregaron los anexos faltantes.
4. Dato del escenario no verificado: el enunciado indicaba AS213151
   para la IP atacante, pero VirusTotal, AbuseIPDB y Shodan muestran
   AS60729, Tor exit node en Berlin. Se documento la discrepancia en
   vez de copiar el dato del escenario como hecho.
5. Supuestos de entorno incorrectos: la IA indico guardar con Ctrl+S
   y abrir VS Code con el comando code, pero el Bloc de notas en
   espanol guarda con Ctrl+G y code no estaba en el PATH. Se corrigio
   verificando en la maquina real.

La leccion: toda salida de la IA se verifico contra la rubrica, el
sistema de archivos y fuentes externas antes de darla por buena.

### Tareas que no delegaria a IA sin supervision

No delegaria sin supervision: ejecutar comandos contra una cuenta
AWS real, revocar credenciales o aislar instancias en produccion,
firmar el informe VAPT, notificar a la SIC bajo Ley 1581, ni decidir
que un hallazgo esta remediado. La IA puede proponer el comando o el
texto, pero el impacto operativo y legal lo asume una persona que
verifica alcance, evidencia y consecuencias antes de ejecutar.

## Diagrama: estado actual vs objetivo

Estado actual: API FastAPI con 10 vulnerabilidades confirmadas en
VAPT, secreto hardcodeado, logs con PII y sin deteccion.

Estado objetivo: API remediada, pipeline DevSecOps con gates,
infraestructura AWS endurecida con Terraform, deteccion Sigma y
playbook de respuesta a incidentes.

```mermaid
flowchart LR
  A[Actual: API vulnerable] --> B[VAPT y remediacion]
  B --> C[Pipeline DevSecOps]
  C --> D[AWS endurecido: VPC, WAF, KMS, CloudTrail]
  D --> E[Objetivo: deteccion Sigma e IR]


```

## ADRs

- ADR-001: WAF en modo COUNT antes de BLOCK para validar falsos
  positivos con trafico real antes de bloquear.
- ADR-002: secreto JWT fuera del codigo, en variable de entorno,
  con rotacion del secreto expuesto.
- ADR-003: CloudTrail multi-region con validacion de integridad y
  logs cifrados con KMS.
- ADR-004: deteccion con reglas Sigma sobre CloudTrail en vez de
  depender solo de alertas nativas.
- ADR-005: remediacion verificada con doble prueba, ataque rechazado
  y flujo legitimo funcionando.

## Video de sustentacion

https://youtu.be/3I3XlhOCPBM

## Desafios y proximos pasos

Desafios: diferencias entre el escenario y datos reales de la IP
atacante, herramientas no disponibles en el PATH de Windows,
archivos que quedaron vacios por reemplazos automaticos y lectura
fina de la rubrica para no dejar anexos por fuera.

Proximos pasos: pasar WAF de COUNT a BLOCK tras validar falsos
positivos, automatizar la rotacion de secretos, llevar las reglas
Sigma a un SIEM y repetir el VAPT tras cada despliegue.

## Documentos

- [Reporte VAPT (PDF)](docs/vapt.pdf)
- [Reporte VAPT (Markdown)](docs/vapt.md)
- [Informe de remediación de vulnerabilidades](docs/remediacion.md)