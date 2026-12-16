# app/modules/evaluacion/router_juego.py
# Endpoints del juego (uso del estudiante): login con número de estudiante + código de
# sala, y obtención de todas las preguntas de la actividad.
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.modules.evaluacion import service_juego
from app.modules.evaluacion.schemas_game import (
    ActividadPreguntasOut,
    FinalizarJuegoRequest,
    GameLoginRequest,
    GameLoginResponse,
)
from app.shared.dependencies import get_db, get_current_user
from app.shared.proteccion import (
    crear_token_juego, exigir_clave_admin, exigir_token_actividad, exigir_token_participacion, ip_de,
    limitador_login_juego,
)

from app.modules.auth.ingresos import registrar_ingreso

router = APIRouter()


@router.post("/login", response_model=GameLoginResponse)
def game_login(datos: GameLoginRequest, request: Request, db: Session = Depends(get_db)):
    """Inicio de sesión del estudiante en el juego: número de estudiante + código de sala."""
    clave = f"{ip_de(request)}|{datos.numero_estudiante.strip()}"
    limitador_login_juego.exigir(clave)
    try:
        data = service_juego.login(db, datos)
    except HTTPException as err:
        # Un número que no existe o no es estudiante cuenta como intento fallido (evita recorrer números).
        if err.status_code in (400, 403):
            limitador_login_juego.fallo(clave)
        raise
    limitador_login_juego.exito(clave)
    registrar_ingreso(db, data.id_usuario, "juego", request)
    data.token_juego = crear_token_juego(data.id_usuario, data.id_participacion, data.id_actividad)
    return GameLoginResponse(message="Inicio de sesión exitoso.", data=data)


@router.post("/participaciones/{id_participacion}/finalizar", status_code=status.HTTP_204_NO_CONTENT,
             dependencies=[Depends(exigir_token_participacion)])
def finalizar_partida(id_participacion: int, payload: FinalizarJuegoRequest, db: Session = Depends(get_db)):
    """Recibe y procesa todos los resultados y telemetría al finalizar una partida."""
    service_juego.finalizar_partida(db, id_participacion_url=id_participacion, payload=payload)
    return


@router.get("/actividades/{id_actividad}/preguntas", response_model=ActividadPreguntasOut,
            dependencies=[Depends(exigir_token_actividad)])
def obtener_preguntas_actividad(id_actividad: int, db: Session = Depends(get_db)):
    """
    Retorna todas las preguntas de la actividad (con sus alternativas)
    en el orden definido. No incluye cuál alternativa es correcta.
    """
    return service_juego.obtener_preguntas_de_actividad(db, id_actividad)

