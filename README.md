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
