# C. Playbook de respuesta a incidentes

## 1. Contencion inmediata (orden de ejecucion)

    # 1. Desactivar credencial comprometida, preservar evidencia
    aws iam update-access-key --user-name svc-monitoring --access-key-id AKIA_COMPROMETIDA --status Inactive
    # 2. Quitar escalacion de privilegios
    aws iam detach-user-policy --user-name svc-monitoring --policy-arn arn:aws:iam::aws:policy/AdministratorAccess
    # 3. Revocar sesiones con Deny si aws:TokenIssueTime es anterior al incidente
    aws iam put-user-policy --user-name svc-monitoring --policy-name RevokeSessions --policy-document file://revoke.json
    # 4. Aislar instancia con SG de cuarentena
    aws ec2 modify-instance-attribute --instance-id i-0abc1234def56789 --groups sg-quarantine
    # 5. Snapshot forense
    aws ec2 create-snapshot --volume-id vol-xxxx --description "forense i-0abc1234def56789"
    # 6. Detener tarea ECS maliciosa
    aws ecs list-tasks --cluster prod
    aws ecs stop-task --cluster prod --task TASK_ARN --reason "IR exfiltracion"
    aws ecs deregister-task-definition --task-definition TASK_DEF_ARN
    # 7. Bloquear IP atacante en WAF
    aws wafv2 update-ip-set --name blocklist --scope REGIONAL --id ID --lock-token TOKEN --addresses 185.220.101.22/32
    # 8. Rotar KMS key
    aws kms disable-key --key-id prod-data-key
    aws kms create-key --description "rotacion post-incidente"
    # 9. Preservar evidencia en bucket forense con Object Lock
    aws s3 sync s3://bucket-cloudtrail s3://bucket-forense/incidente-2026-12-27/

## 2. Mapeo MITRE ATT&CK

| Hora UTC | Accion | Tactica | Tecnica |
| --- | --- | --- | --- |
| 02:14 | Login svc-monitoring desde Tor | Initial Access | T1078 Valid Accounts |
| 02:17 | AttachUserPolicy AdministratorAccess | Privilege Escalation | T1098 Account Manipulation |
| 02:20 | ListBuckets | Discovery | T1619 Cloud Storage Object Discovery |
| 02:25 | 387 GetObject/min 45.7 GB | Collection | T1530 Data from Cloud Storage |
| 02:30 | 12 KMS Decrypt | Defense Evasion | T1552.001 Unsecured Credentials |
| 02:35 | Egreso 49 GB a 185.220.101.22:443 | Exfiltration | T1567 Exfiltration Over Web Service |
| 02:50 | ECS attacker/exfiltrate:latest | Persistence | T1525 Implant Internal Image |
| 03:10 | DeleteTrail bloqueado por SCP | Defense Evasion | T1562.008 Impair Cloud Logs |

## 3. RCA

Vector inicial: credencial IAM de larga duracion de svc-monitoring
filtrada, sin MFA y sin restriccion por IP, usada desde Tor fuera
de horario sin alerta accionable.

- Sin condicion aws:SourceIp en la politica del usuario.
- Usuario de servicio con AttachUserPolicy, viola minimo privilegio.
- GuardDuty detecto pero sin SOAR ni on-call nadie respondio.
- Sin alerta por volumen GetObject ni por horario.
- Lo que funciono: la SCP bloqueo DeleteTrail y preservo auditoria.

## 4. Resumen ejecutivo

El 27 de diciembre, entre 02:14 y 03:10 UTC, un atacante uso una
credencial robada para descargar 45.7 GB del bucket de conductores,
con datos personales. Bajo la Ley 1581 de 2012, FleetPay debe
notificar a la Superintendencia de Industria y Comercio dentro de
los 15 dias habiles siguientes a la deteccion e informar a los
titulares. Riesgo: sanciones SIC, demandas y dano reputacional.

## 5. Plan de remediacion

| Prioridad | Accion | Plazo |
| --- | --- | --- |
| P1 | Revocar credenciales largas, roles temporales, MFA | 24 h |
| P1 | aws:SourceIp en politicas, SCP contra AdministratorAccess | 48 h |
| P1 | Notificacion SIC Ley 1581 y a titulares | 15 dias habiles |
| P2 | Reglas Sigma en SIEM, GuardDuty a Lambda de aislamiento | 2 semanas |
| P2 | Rotacion KMS, Access Analyzer en S3 | 2 semanas |
| P3 | Simulacro IR trimestral y capacitacion | 1 mes |

## Anexo contencion: desactivar el usuario

Adicional a desactivar la access key, se desactiva el usuario:

    aws iam delete-login-profile --user-name svc-monitoring
    aws iam list-access-keys --user-name svc-monitoring
    # desactivar cada key listada, no borrarlas, son evidencia

## Rollback por paso de contencion

| Paso | Rollback |
| --- | --- |
| Access key inactiva | update-access-key --status Active, solo tras rotar el secreto |
| Detach AdministratorAccess | attach-user-policy, no recomendado, restaurar solo permisos minimos |
| RevokeSessions | delete-user-policy --policy-name RevokeSessions |
| Login profile borrado | create-login-profile con clave temporal y MFA |
| SG cuarentena en EC2 | modify-instance-attribute con el SG original |
| Snapshot forense | delete-snapshot tras cerrar el caso |
| Tarea ECS detenida | run-task desde la task definition legitima |
| IP bloqueada en WAF | update-ip-set removiendo 185.220.101.22/32 |
| KMS key deshabilitada | enable-key, solo si se descarta compromiso |
| Evidencia en bucket forense | Sin rollback, Object Lock impide borrado |

## Mapeo MITRE: control de mitigacion por tecnica

| Tecnica | Manifestacion en el incidente | Control que la mitigaria |
| --- | --- | --- |
| T1078 Valid Accounts | Login svc-monitoring desde Tor 02:14 | MFA, aws:SourceIp, credenciales temporales |
| T1098 Account Manipulation | AttachUserPolicy AdministratorAccess | SCP que niegue AdministratorAccess, permission boundary |
| T1619 Cloud Storage Discovery | ListBuckets 02:20 | Minimo privilegio, sin s3:ListAllMyBuckets |
| T1530 Data from Cloud Storage | 387 GetObject/min, 45.7 GB | Bucket policy por VPCE, alerta por volumen |
| T1552.001 Unsecured Credentials | 12 KMS Decrypt con credencial robada | KMS key policy por rol, sin Decrypt a usuarios |
| T1567 Exfiltration Over Web | Egreso 49 GB a IP Tor | Egress filtering, DNS firewall, GuardDuty |
| T1525 Implant Internal Image | ECS attacker/exfiltrate:latest | ECR privado firmado, SCP contra imagenes externas |
| T1562.008 Impair Cloud Logs | DeleteTrail 03:10 | SCP, funciono, mantuvo la auditoria |

## Resumen ejecutivo (formato 3 secciones)

### Que ocurrio
El 27 de diciembre, entre 02:14 y 03:10 UTC, un atacante con una
credencial robada del usuario de servicio svc-monitoring ingreso
desde un nodo Tor, se otorgo permisos de administrador y descargo
datos durante 56 minutos. Un control preventivo impidio que
borrara la auditoria, por lo que tenemos registro completo.

### Datos expuestos
45.7 GB del bucket fleetpay-prod-drivers, con datos personales de
conductores. Egreso confirmado de 49 GB hacia la IP del atacante.

### Impacto legal Ley 1581
FleetPay es responsable del tratamiento. Debe notificar el
incidente a la Superintendencia de Industria y Comercio dentro de
los 15 dias habiles siguientes a la deteccion e informar a los
titulares afectados. Riesgo de sanciones, reclamaciones y dano
reputacional si la notificacion se retrasa.

## Plan de remediacion: esfuerzo y responsable

| Prioridad | Accion | Esfuerzo | Responsable |
| --- | --- | --- | --- |
| P1 | Revocar credenciales largas, MFA | 4 h | Seguridad / IAM |
| P1 | aws:SourceIp y SCP anti AdministratorAccess | 8 h | Seguridad / Plataforma |
| P1 | Notificacion SIC y titulares Ley 1581 | 2 dias | Legal / DPO |
| P2 | Sigma en SIEM y respuesta automatica GuardDuty | 1 semana | SOC |
| P2 | Rotacion KMS y Access Analyzer | 2 dias | Plataforma |
| P3 | Simulacro IR y capacitacion | 2 dias | Seguridad / RRHH |