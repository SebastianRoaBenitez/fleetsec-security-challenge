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