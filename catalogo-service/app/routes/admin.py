
import json
import os
from typing import Annotated
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer_scheme = HTTPBearer(auto_error=False)


def validar_administrador(
    credenciales: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
):
    """Comprueba los permisos mediante usuarios-service."""

    if credenciales is None:
        raise HTTPException(
            status_code=401,
            detail="Se requiere autenticación",
            headers={"WWW-Authenticate": "Bearer"},
        )

    usuarios_url = os.getenv("USUARIOS_URL")

    if not usuarios_url:
        raise HTTPException(
            status_code=503,
            detail="Servicio de autenticación no configurado",
        )

    peticion = Request(
        f"{usuarios_url.rstrip('/')}/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {credenciales.credentials}",
        },
    )

    try:
        with urlopen(peticion, timeout=5) as respuesta:
            usuario = json.load(respuesta)

    except HTTPError as error:
        if error.code == 401:
            raise HTTPException(
                status_code=401,
                detail="Token inválido o caducado",
                headers={"WWW-Authenticate": "Bearer"},
            ) from None

        if error.code == 403:
            raise HTTPException(
                status_code=403,
                detail="No tienes permisos de administrador",
            ) from None

        raise HTTPException(
            status_code=503,
            detail="Error al verificar la autenticación",
        ) from error

    except (URLError, TimeoutError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail="Servicio de autenticación no disponible",
        ) from error

    if not isinstance(usuario, dict) or usuario.get("rol") != "admin":
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos de administrador",
        )

    return usuario


# Todas las rutas de este router requieren administrador
router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administración"],
    dependencies=[Depends(validar_administrador)],
)


@router.get("/whoami")
def comprobar_admin(
    administrador: Annotated[
        dict,
        Depends(validar_administrador),
    ],
):
    """Comprueba el acceso administrativo."""

    return {
        "id": administrador["id"],
        "rol": administrador["rol"],
        "autenticado": True,
    }
