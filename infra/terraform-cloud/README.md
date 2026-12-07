# Hito 3 — Infraestructura como Código (Terraform) y patrón Reconciler

**Proyecto:** CC — Recomendador de juegos de mesa  
**Tecnologías:** Terraform, AWS (EC2, VPC, EBS, IAM), Docker y HCP Terraform  
**Región de AWS:** `eu-north-1` (Estocolmo)  
**Fecha de las pruebas:** 7 de diciembre de 2026

## 1. Objetivo y alcance

El objetivo de este hito es aprovisionar infraestructura en la nube con **Terraform**, definirla mediante módulos, guardar su estado de forma remota y demostrar el funcionamiento del patrón **Reconciler**. Para esto se desplegó infraestructura de red, seguridad, cómputo y almacenamiento en AWS. Después se modificó manualmente un recurso para provocar *drift*, se detectó la diferencia con `terraform plan` y se corrigió mediante `terraform apply`. Finalmente se destruyeron los recursos y se verificó el apagado.

**Alcance de esta implementación:** la instancia EC2 está preparada para ejecutar contenedores Docker y el script de arranque pone en marcha un **Nginx de prueba**. Este hito no despliega los microservicios reales del recomendador ni su base de datos en AWS. El volumen EBS adicional se crea y adjunta, pero el script no lo formatea ni lo monta para almacenar datos de la aplicación. Estas limitaciones se indican para diferenciar el aprovisionamiento demostrado de un despliegue funcional completo.

## 2. Arquitectura aprovisionada

| Capa | Recursos | Configuración principal |
| --- | --- | --- |
| Red | VPC, dos subredes, Internet Gateway, tablas de rutas y asociaciones | VPC `10.40.0.0/16`, subred pública `10.40.1.0/24`, privada `10.40.2.0/24` |
| Seguridad | Security Group y reglas de entrada/salida | Entrada TCP/80 limitada a una IP autorizada `/32`; salida TCP/80 y TCP/443; sin regla de entrada SSH |
| Cómputo | EC2 `t3.micro` con Amazon Linux 2023 | Subred pública, IP pública, Docker y contenedor `nginx:alpine` por `user_data.sh` |
| Administración | Rol IAM, política e Instance Profile | Política `AmazonSSMManagedInstanceCore` para Systems Manager; el acceso por SSM no se verificó de forma independiente en las evidencias |
| Persistencia | EBS adicional y asociación a EC2 | Volumen `gp3` de **2 GiB** cifrado y adjuntado a la instancia |
| Disco del sistema | EBS raíz de EC2 | `gp3` de **8 GiB** cifrado; eliminación al terminar la instancia |
| Estado remoto | HCP Terraform | Organización `cc-recomendador`, workspace `cc-hito3-aws`, ejecución en modo **Local** y estado almacenado remotamente |

```mermaid
flowchart TD
    HCP[HCP Terraform\nEstado remoto] -. gestión mediante Terraform .-> AWS
    AWS[AWS eu-north-1] --> VPC[VPC 10.40.0.0/16]
    VPC --> PUB[Subred pública 10.40.1.0/24]
    VPC --> PRIV[Subred privada 10.40.2.0/24]
    IGW[Internet Gateway] --> PUB
    PUB --> SG[Security Group\nHTTP solo IP /32]
    SG --> EC2[EC2 t3.micro\nDocker + Nginx de prueba]
    EC2 --- EBS[EBS gp3 cifrado\n2 GiB adjunto]
    IAM[IAM + Systems Manager] -. perfil de instancia .-> EC2
```

La subred privada y su tabla de rutas se aprovisionan, pero **no incluyen una ruta de salida a Internet mediante NAT**. En este experimento no se ejecutan recursos dentro de ella.

## 3. Organización del código

```text
infra/terraform-cloud/
├── .gitignore
├── README.md
├── main.tf
├── variables.tf
├── outputs.tf
├── providers.tf
├── modules/
│   ├── network/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── compute/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   └── user_data.sh
│   └── storage/
│       ├── main.tf
│       ├── variables.tf
│       └── outputs.tf
└── evidencias/
    └── [capturas 00 a 16, salvo el número 06]
```

- **`providers.tf`:** versión de Terraform (`>= 1.17.0`), proveedor AWS (`~> 6.0`), región, etiquetas comunes y configuración del workspace remoto.
- **`main.tf`:** conecta los tres módulos; el módulo de almacenamiento recibe la zona y el ID de la instancia.
- **`variables.tf`:** región, prefijo del proyecto y CIDR autorizado para HTTP (obligatoriamente con máscara `/32`).
- **`outputs.tf`:** ID e IP pública de EC2, ID y capacidad del EBS.
- **Módulos:** `network` configura red y seguridad; `compute` configura EC2, Docker e IAM; `storage` crea y adjunta EBS.

## 4. Estado remoto, bloqueo y credenciales

El estado se almacena en **HCP Terraform** mediante el bloque `cloud` de `providers.tf`:

```hcl
terraform {
  cloud {
    organization = "cc-recomendador"
    workspaces {
      name = "cc-hito3-aws"
    }
  }
}
```

El workspace está configurado con **ejecución Local**: los comandos se lanzan desde el equipo, pero el estado se mantiene sincronizado en HCP Terraform. HCP Terraform ofrece **bloqueo del estado** durante las operaciones que lo modifican para evitar escrituras concurrentes. Se comprobó visualmente la evolución del workspace desde **0 recursos** al inicio hasta **21 entradas** después del aprovisionamiento, y de nuevo **0** tras el desmontaje. No se realizó una prueba deliberada de concurrencia del bloqueo.

![Workspace remoto inicial, sin recursos](evidencias/02-estado-remoto-inicial.png)

![Workspace con 21 entradas en el estado](evidencias/10-estado-remoto-actual.png)

En el estado intermedio había **18 recursos administrados** y **3 fuentes de datos (`data`)**. Por eso HCP Terraform mostraba 21 entradas, mientras que el plan de destrucción indicaba 18 recursos.

### Gestión de credenciales y secretos

- Las credenciales de AWS y el acceso a HCP Terraform **no se escriben directamente en los archivos `.tf`**; se deben configurar en el entorno local mediante los mecanismos de autenticación de cada herramienta.
- `allowed_http_cidr` es una variable de entrada; no se publica una IP personal fija dentro del código.
- `.gitignore` excluye `.terraform/`, `*.tfstate`, `*.tfstate.*`, `*.tfvars`, `*.tfvars.json`, planes y archivos de bloqueo temporales.
- **No subir** tokens, claves de AWS ni estados que puedan contener información sensible a Git. El código aportado en este proyecto no incluye claves AWS incrustadas.
- Como mejora de reproducibilidad, conviene incluir en el repositorio el archivo **`.terraform.lock.hcl`**, generado por `terraform init`, si está disponible; no venía en el ZIP revisado.

## 5. Control de costes

Se trabajó con una cuenta que mostraba el aviso de créditos del plan gratuito y se creó el presupuesto `CC-Hito3-Budget` de **5 USD** en AWS Budgets. Este presupuesto sirve para supervisar el consumo, **no es un límite duro que impida generar cargos**.

![Información de acceso a créditos del plan gratuito](evidencias/00-plan-gratuito-aws.png)

![Presupuesto de 5 USD](evidencias/01-presupuesto-aws.png)

Se utilizó una EC2 `t3.micro` y un EBS adicional de 2 GiB para reducir el alcance del laboratorio. El coste real dependerá de la cuenta, la región, los créditos y las tarifas vigentes. Al concluir se eliminó la infraestructura gestionada por Terraform para evitar que siguiera consumiendo recursos.

## 6. Aprovisionamiento declarativo

Comandos del flujo de trabajo utilizados desde `infra/terraform-cloud`:

```powershell
terraform init
terraform plan
terraform apply
```

La variable obligatoria `allowed_http_cidr` debe proporcionarse mediante un `.tfvars` local ignorado por Git, `TF_VAR_allowed_http_cidr` o la opción `-var`; tiene formato de IPv4 con máscara `/32`. Antes de ejecutar estos comandos es necesario disponer de autenticación válida de AWS y HCP Terraform.

### 6.1 Plan inicial

El primer plan indicaba:

```text
Plan: 15 to add, 0 to change, 0 to destroy.
```

![Plan inicial, 15 recursos](evidencias/03-plan-inicial-aws.png)

### 6.2 Aplicación inicial y comprobación de EC2

```text
Apply complete! Resources: 15 added, 0 changed, 0 destroyed.
```

![Resultado del apply inicial](evidencias/04-apply-inicial-aws.png)

Se comprobó en la consola de AWS que la instancia `cc-hito3-ec2` estaba en ejecución en `eu-north-1a`, con tipo `t3.micro` e ID `i-03e00503758dc6af6`. La IP pública temporal observada durante el experimento fue `13.60.253.181`.

![Instancia EC2 desplegada](evidencias/05-ec2-desplegada.png)

Posteriormente se añadieron los recursos IAM necesarios para Systems Manager. Terraform aplicó **3 creaciones y 1 modificación en el sitio** (asociación del perfil IAM a EC2), sin destruir la instancia. El estado acabó conteniendo **18 recursos gestionados** y 3 fuentes de datos.

## 7. Experimento práctico: Reconciler Pattern

Terraform compara el **estado deseado** del código `.tf` con el **estado real** consultado al proveedor. Si alguien modifica manualmente un recurso gestionado, `terraform plan` puede identificar la diferencia (*drift*) y `terraform apply` puede reconciliarla con la declaración original.

### 7.1 Estado deseado

En `modules/compute/main.tf`, el recurso `aws_instance.web` define:

```hcl
tags = {
  Name = "${var.project_name}-ec2"
}
```

Como `project_name = "cc-hito3"`, el nombre deseado es **`cc-hito3-ec2`**.

### 7.2 Inducción manual del drift

Desde la **consola web de AWS EC2**, se cambió exclusivamente el valor de la etiqueta `Name` de la misma instancia:

```text
Antes:    cc-hito3-ec2
Después:  cc-hito3-ec2-drift
```

No se modificaron los archivos Terraform. La instancia continuó en ejecución.

![Cambio manual del nombre de EC2](evidencias/07-drift-manual.png)

### 7.3 Observación: terraform plan

Se ejecutó:

```powershell
terraform plan
```

Terraform detectó la diferencia y propuso actualizar el recurso en el sitio:

```text
# module.compute.aws_instance.web will be updated in-place
~ "Name" = "cc-hito3-ec2-drift" -> "cc-hito3-ec2"

Plan: 0 to add, 1 to change, 0 to destroy.
```

![Detección del drift en el plan](evidencias/08-plan-drift-detectado.png)

### 7.4 Reconciliación: terraform apply

Sin cambiar el código declarativo, se ejecutó:

```powershell
terraform apply
```

Salida obtenida:

```text
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
```

Esto corrigió la etiqueta y restauró el nombre deseado **`cc-hito3-ec2`**, conservando la misma instancia.

![Aplicación que reconcilia el nombre](evidencias/09-apply-reconciliacion.png)

### 7.5 Verificación posterior

Al ejecutar de nuevo `terraform plan`, se obtuvo:

```text
No changes. Your infrastructure matches the configuration.
```

![Plan final sin diferencias](evidencias/11-plan-final-sin-cambios.png)

**Resultado:** el experimento demuestra las cuatro fases requeridas: declaración inicial, modificación manual, detección del *drift* y reconciliación al estado declarado.

## 8. Teardown Verification: destrucción y verificación

### 8.1 Plan de destrucción

Antes de destruir se comprobó el alcance con:

```powershell
terraform plan -destroy
```

```text
Plan: 0 to add, 0 to change, 18 to destroy.
```

![Plan de destrucción](evidencias/12-plan-destroy.png)

### 8.2 Destrucción efectiva

Se ejecutó y confirmó:

```powershell
terraform destroy
```

```text
Destroy complete! Resources: 18 destroyed.
```

![Destrucción ejecutada](evidencias/13-destroy-ejecutado.png)

### 8.3 Verificación de ausencia de recursos

Se comprobó el estado desde PowerShell:

```powershell
terraform state list
```

La ejecución **no devolvió ninguna entrada**.

![Estado de Terraform vacío](evidencias/14-verificacion-destroy.png)

Además, en AWS se verificó que la instancia `i-03e00503758dc6af6` aparecía como **Terminada**. También se comprobó manualmente que el volumen EBS adicional `vol-070cda9a614e7f804` ya no aparecía en la lista de volúmenes.

![EC2 terminada en la consola AWS](evidencias/15-aws-recursos-eliminados.png)

En HCP Terraform el workspace terminó mostrando **0 recursos**:

![Workspace con cero recursos al finalizar](evidencias/16-estado-remoto-final.png)

La destrucción de estos 18 recursos no implica automáticamente que toda la cuenta de AWS carezca de otros recursos ajenos al proyecto. El presupuesto de AWS y el workspace de HCP Terraform, gestionados fuera de esta configuración, pueden permanecer creados.

## 9. Resultado y conclusiones

| Requisito del Hito 3 | Resultado |
| --- | --- |
| Código Terraform en `main.tf`, `variables.tf`, `outputs.tf` y `providers.tf` | Completado |
| Modularización de red, cómputo y almacenamiento | Completado |
| VPC, subredes pública/privada, rutas y grupo de seguridad restringido | Completado |
| EC2 preparada para ejecutar contenedores | Completado (Nginx de prueba) |
| Persistencia con EBS | Aprovisionado y adjuntado; **no montado para uso de la aplicación** |
| Estado remoto en HCP Terraform | Completado (ejecución Local, estado remoto) |
| Protección de credenciales y `.tfvars` | Configuración sin claves incrustadas; `.gitignore` presente |
| Evidencias del patrón Reconciler | Completado |
| `terraform destroy` y comprobación de apagado | Completado |

Con este trabajo se ha demostrado que Terraform permite describir una infraestructura, desplegarla de forma repetible, identificar desviaciones frente a la configuración declarada y corregirlas. También se ha comprobado la destrucción de los recursos del laboratorio para controlar los costes.

**Posibles mejoras para una siguiente fase:** sustituir Nginx por los contenedores reales del recomendador; montar y utilizar el EBS para persistencia, comprobando los datos; guardar `.terraform.lock.hcl`; y documentar una prueba específica de acceso mediante AWS Systems Manager.

## 10. Referencias técnicas

- [Terraform — Workflow, plan, apply y destroy](https://developer.hashicorp.com/terraform/cli/run)
- [Terraform — Gestión de estado y bloqueo](https://developer.hashicorp.com/terraform/language/state/locking)
- [HCP Terraform — CLI y ejecución Local](https://developer.hashicorp.com/terraform/cli/cloud)
- [AWS — Preparar un volumen EBS para su uso](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-using-volumes.html)
