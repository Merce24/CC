terraform {
  cloud {
    organization = "cc-recomendador"

    workspaces {
      name = "cc-terraform-lab"
    }
  }

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.2.0"
    }
  }
}


provider "docker" {}

# Capa de red
resource "docker_network" "app_net" {
  name   = "cc-terraform-lab-net"
  driver = "bridge"
}


# Capa de persistencia

resource "docker_volume" "db_data" {
  name = "cc-terraform-lab-db-data"
}

# Imagen PostgreSQL del seminario
resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

# Contenedor PostgreSQL
resource "docker_container" "db" {
  name  = "cc-terraform-lab-postgres"
  image = docker_image.postgres.image_id

  networks_advanced {
    name = docker_network.app_net.name
  }

  volumes {
    volume_name    = docker_volume.db_data.name
    container_path = "/var/lib/postgresql/data"
  }

  env = [
    "POSTGRES_DB=cc_lab",
    "POSTGRES_USER=cc_lab",
    "POSTGRES_PASSWORD=${var.db_password}"
  ]
}


# Capa de aplicación web - Adminer

resource "docker_image" "adminer" {
  name         = "adminer:4"
  keep_locally = true
}

resource "docker_container" "web_app" {
  name  = "cc-terraform-lab-adminer"
  image = docker_image.adminer.image_id

  ports {
    internal = 8080
    external = 18081
    ip       = "127.0.0.1"
  }

  networks_advanced {
    name = docker_network.app_net.name
  }

  env = [
    "ADMINER_DEFAULT_SERVER=${docker_container.db.name}"
  ]
}
