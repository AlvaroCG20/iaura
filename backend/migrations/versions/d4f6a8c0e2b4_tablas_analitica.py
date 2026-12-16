"""crear tablas en esquema analitica

Revision ID: d4f6a8c0e2b4
Revises: c3e5a7b9d1f3
Create Date: 2026-10-07 16:30:00

Crea las tablas de analitica para el perfil individual del estudiante y grupal del curso:
- analitica.snapshots_sesion
- analitica.resumen_estudiante
- analitica.desempeno_estudiante_eje
- analitica.desempeno_estudiante_oa
- analitica.respuesta_estudiante_pregunta
- analitica.resumen_curso
- analitica.desempeno_curso_eje
- analitica.desempeno_curso_oa
- analitica.desempeno_curso_pregunta
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "d4f6a8c0e2b4"
down_revision: Union[str, Sequence[str], None] = "c3e5a7b9d1f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "analitica"


def upgrade() -> None:
    # Asegurarse que el schema analitica existe
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA};")

    # 1. snapshots_sesion
    op.create_table(
        "snapshots_sesion",
        sa.Column("id_snapshot", sa.Integer(), primary_key=True),
        sa.Column("id_sesion", sa.Integer(), sa.ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("id_actividad", sa.Integer(), sa.ForeignKey("evaluacion.actividades.id_actividad"), nullable=False),
        sa.Column("id_curso_anio", sa.Integer(), sa.ForeignKey("academico.cursos_anio.id_curso_anio"), nullable=False),
        sa.Column("calculado_en", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("version_calculo", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("n_matriculados", sa.Integer(), nullable=False),
        sa.Column("n_ingresaron", sa.Integer(), nullable=False),
        sa.Column("n_finalizaron", sa.Integer(), nullable=False),
        sa.Column("total_preguntas", sa.Integer(), nullable=False),
        sa.Column("tasa_participacion", sa.Float(), nullable=False),
        sa.Column("detalle", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        schema=SCHEMA,
    )

    # 2. resumen_estudiante
    op.create_table(
        "resumen_estudiante",
        sa.Column("id_resumen", sa.Integer(), primary_key=True),
        sa.Column("id_snapshot", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.snapshots_sesion.id_snapshot", ondelete="CASCADE"), nullable=False),
        sa.Column("id_participacion", sa.Integer(), sa.ForeignKey("evaluacion.participaciones.id_participacion", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("auth.usuarios.id_usuario"), nullable=False),
        sa.Column("puntaje", sa.Integer(), nullable=False),
        sa.Column("total_preguntas", sa.Integer(), nullable=False),
        sa.Column("porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("tiempo_total_seg", sa.Float(), nullable=True),
        sa.Column("total_correctas", sa.Integer(), nullable=False),
        sa.Column("total_incorrectas", sa.Integer(), nullable=False),
        sa.Column("total_descubiertas_sin_responder", sa.Integer(), nullable=False),
        sa.Column("total_no_encontradas", sa.Integer(), nullable=False),
        sa.Column("finalizo", sa.Boolean(), nullable=False),
        sa.Column("elegible_modo_no", sa.Boolean(), nullable=False),
        sa.Column("cobertura_pct", sa.Float(), nullable=False),
        sa.Column("precision_pct", sa.Float(), nullable=False),
        sa.Column("detalle", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_resumen_est_snapshot", "resumen_estudiante", ["id_snapshot"], schema=SCHEMA)
    op.create_index("ix_resumen_est_usuario", "resumen_estudiante", ["id_usuario"], schema=SCHEMA)

    # 3. desempeno_estudiante_eje
    op.create_table(
        "desempeno_estudiante_eje",
        sa.Column("id_resumen", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.resumen_estudiante.id_resumen", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_eje", sa.Integer(), sa.ForeignKey("evaluacion.ejes_tematicos.id_eje"), primary_key=True),
        sa.Column("n_preguntas", sa.Integer(), nullable=False),
        sa.Column("n_correctas", sa.Integer(), nullable=False),
        sa.Column("porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("nivel_logro", sa.String(30), nullable=False),
        schema=SCHEMA,
    )

    # 4. desempeno_estudiante_oa
    op.create_table(
        "desempeno_estudiante_oa",
        sa.Column("id_resumen", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.resumen_estudiante.id_resumen", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_oa", sa.Integer(), sa.ForeignKey("evaluacion.objetivos_aprendizaje.id_oa"), primary_key=True),
        sa.Column("n_preguntas", sa.Integer(), nullable=False),
        sa.Column("n_correctas", sa.Integer(), nullable=False),
        sa.Column("porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("nivel_logro", sa.String(30), nullable=False),
        schema=SCHEMA,
    )

    # 5. respuesta_estudiante_pregunta (revisión detallada de cada pregunta para el alumno)
    op.create_table(
        "respuesta_estudiante_pregunta",
        sa.Column("id_resumen", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.resumen_estudiante.id_resumen", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_pregunta", sa.Integer(), sa.ForeignKey("evaluacion.preguntas.id_pregunta"), primary_key=True),
        sa.Column("estado", sa.String(30), nullable=False),
        sa.Column("id_alternativa_marcada", sa.Integer(), sa.ForeignKey("evaluacion.alternativas.id_alternativa"), nullable=True),
        sa.Column("id_alternativa_correcta", sa.Integer(), sa.ForeignKey("evaluacion.alternativas.id_alternativa"), nullable=True),
        sa.Column("es_correcta", sa.Boolean(), nullable=False),
        sa.Column("cantidad_aperturas", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("cantidad_intentos_respuesta", sa.Integer(), server_default=sa.text("0"), nullable=False),
        schema=SCHEMA,
    )

    # 6. resumen_curso (una fila por cada modo: incluye_no_finalizados True / False)
    op.create_table(
        "resumen_curso",
        sa.Column("id_resumen_curso", sa.Integer(), primary_key=True),
        sa.Column("id_snapshot", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.snapshots_sesion.id_snapshot", ondelete="CASCADE"), nullable=False),
        sa.Column("incluye_no_finalizados", sa.Boolean(), nullable=False),
        sa.Column("n_alumnos_considerados", sa.Integer(), nullable=False),
        sa.Column("promedio_puntaje", sa.Float(), nullable=False),
        sa.Column("promedio_porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("mediana_porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("desviacion_estandar_logro", sa.Float(), nullable=False),
        sa.Column("min_porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("max_porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("promedio_tiempo_seg", sa.Float(), nullable=False),
        sa.Column("n_alumnos_bajo_50", sa.Integer(), nullable=False),
        sa.Column("n_alumnos_50_a_74", sa.Integer(), nullable=False),
        sa.Column("n_alumnos_75_mas", sa.Integer(), nullable=False),
        sa.Column("detalle", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.UniqueConstraint("id_snapshot", "incluye_no_finalizados", name="uq_resumen_curso_snapshot_modo"),
        schema=SCHEMA,
    )

    # 7. desempeno_curso_eje
    op.create_table(
        "desempeno_curso_eje",
        sa.Column("id_resumen_curso", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.resumen_curso.id_resumen_curso", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_eje", sa.Integer(), sa.ForeignKey("evaluacion.ejes_tematicos.id_eje"), primary_key=True),
        sa.Column("promedio_logro", sa.Float(), nullable=False),
        sa.Column("desviacion_logro", sa.Float(), nullable=False),
        sa.Column("n_alumnos", sa.Integer(), nullable=False),
        schema=SCHEMA,
    )

    # 8. desempeno_curso_oa
    op.create_table(
        "desempeno_curso_oa",
        sa.Column("id_resumen_curso", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.resumen_curso.id_resumen_curso", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_oa", sa.Integer(), sa.ForeignKey("evaluacion.objetivos_aprendizaje.id_oa"), primary_key=True),
        sa.Column("promedio_logro", sa.Float(), nullable=False),
        sa.Column("desviacion_logro", sa.Float(), nullable=False),
        sa.Column("n_alumnos", sa.Integer(), nullable=False),
        schema=SCHEMA,
    )

    # 9. desempeno_curso_pregunta (análisis de ítems)
    op.create_table(
        "desempeno_curso_pregunta",
        sa.Column("id_resumen_curso", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.resumen_curso.id_resumen_curso", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_pregunta", sa.Integer(), sa.ForeignKey("evaluacion.preguntas.id_pregunta"), primary_key=True),
        sa.Column("tasa_acierto_pct", sa.Float(), nullable=False),
        sa.Column("n_correctas", sa.Integer(), nullable=False),
        sa.Column("n_incorrectas", sa.Integer(), nullable=False),
        sa.Column("n_no_respondidas", sa.Integer(), nullable=False),
        sa.Column("id_distractor_mas_frecuente", sa.Integer(), sa.ForeignKey("evaluacion.alternativas.id_alternativa"), nullable=True),
        sa.Column("promedio_aperturas", sa.Float(), nullable=False),
        sa.Column("promedio_intentos_respuesta", sa.Float(), nullable=False),
        schema=SCHEMA,
    )


def downgrade() -> None:
    for tbl in [
        "desempeno_curso_pregunta",
        "desempeno_curso_oa",
        "desempeno_curso_eje",
        "resumen_curso",
        "respuesta_estudiante_pregunta",
        "desempeno_estudiante_oa",
        "desempeno_estudiante_eje",
        "resumen_estudiante",
        "snapshots_sesion",
    ]:
        op.drop_table(tbl, schema=SCHEMA)
