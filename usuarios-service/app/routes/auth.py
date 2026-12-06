import os
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Autenticación"],
)

password_hasher = PasswordHasher()
bearer_scheme = HTTPBearer(auto_error=False)


class Credenciales(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1)


def credenciales_invalidas():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Correo o contraseña incorrectos",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post("/login")
def iniciar_sesion(credenciales: Credenciales):
    """Autentica al administrador y genera un JWT."""

    email = credenciales.email.strip().lower()

    with (
        psycopg.connect(os.environ["DATABASE_URL"]) as conexion,
        conexion.cursor() as cursor,
    ):
        cursor.execute(
            """
            SELECT id, password_hash, rol, activo
            FROM usuarios
            WHERE email = %s
            """,
            (email,),
        )
        usuario = cursor.fetchone()

    # Por ahora solo permitimos el acceso de administradores
    if usuario is None or usuario[2] != "admin" or not usuario[3]:
        raise credenciales_invalidas()

    try:
        password_valida = password_hasher.verify(
            usuario[1],
            credenciales.password,
        )
    except (VerificationError, InvalidHashError):
        password_valida = False

    if not password_valida:
        raise credenciales_invalidas()

    # Crear un token válido durante 30 minutos
    ahora = datetime.now(UTC)
    expiracion = ahora + timedelta(minutes=30)

    token = jwt.encode(
        {
            "sub": str(usuario[0]),
            "iat": ahora,
            "exp": expiracion,
            "iss": "cc-usuarios",
        },
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 1800,
    }


def obtener_admin_actual(
    credenciales: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
):
    """Verifica el JWT y los permisos del administrador."""

    error_credenciales = HTTPException(
        status_code=401,
        detail="Token inválido o caducado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credenciales is None:
        raise error_credenciales

    try:
        datos = jwt.decode(
            credenciales.credentials,
            os.environ["JWT_SECRET"],
            algorithms=["HS256"],
            issuer="cc-usuarios",
            options={"require": ["sub", "exp", "iat", "iss"]},
        )

        usuario_id = int(datos["sub"])

        if usuario_id <= 0:
            raise ValueError("ID inválido")

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise error_credenciales from None

    # Consultar al usuario real en PostgreSQL
    with (
        psycopg.connect(os.environ["DATABASE_URL"]) as conexion,
        conexion.cursor() as cursor,
    ):
        cursor.execute(
            """
            SELECT id, nombre, email, rol, activo
            FROM usuarios
            WHERE id = %s
            """,
            (usuario_id,),
        )

        usuario = cursor.fetchone()

    if usuario is None or not usuario[4] or usuario[3] != "admin":
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos de administrador",
        )

    return {
        "id": usuario[0],
        "nombre": usuario[1],
        "email": usuario[2],
        "rol": usuario[3],
    }


@router.get("/me")
def obtener_mi_perfil(
    administrador: Annotated[
        dict,
        Depends(obtener_admin_actual),
    ],
):
    return administrador
