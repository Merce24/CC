
variable "project_name" {
  description = "Nombre del proyecto"
  type        = string
}

variable "public_subnet_id" {
  description = "Subred publica donde se ejecutara EC2"
  type        = string
}

variable "security_group_id" {
  description = "Grupo de seguridad de la instancia"
  type        = string
}
