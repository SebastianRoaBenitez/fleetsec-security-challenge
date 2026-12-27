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

Resultado: **208 checks pasados, 0 fallidos, 11 omitidos** con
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
- CIS AWS Foundations Benchmark v1.2.0
- NIST 800-53 Rev. 5

AWS Config con recorder y reglas administradas para detectar
desviaciones: cifrado EBS, SSH abierto, MFA de root, CloudTrail
activo, versionado y cifrado de S3, y VPC Flow Logs.