
variable "aws_region" {
  description = "Region de AWS donde se desplegara la infraestructura"
  type        = string
  default     = "eu-north-1"
}

variable "project_name" {
  description = "Nombre del proyecto"
  type        = string
  default     = "cc-hito3"
}


variable "allowed_http_cidr" {
  description = "Direccion IPv4 autorizada a acceder por HTTP"
  type        = string

  validation {
    condition = (
      can(cidrhost(var.allowed_http_cidr, 0)) &&
      endswith(var.allowed_http_cidr, "/32")
    )
    error_message = "Introduce una direccion IPv4 con mascara /32."
  }
}
