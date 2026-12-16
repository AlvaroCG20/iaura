"""Corrige la clave de respuesta de las preguntas 8 y 9 y recalcula lo que se derivó de ella.

- P8 "15 % de 480": la correcta es 72 (alternativa 27); estaba marcada 28,8 (alternativa 24).
- P9 "$25 + 12 %, 10 minutos": la correcta es $280 (alternativa 30); estaba marcada $370 (alternativa 28).

No se modifican las respuestas de los estudiantes (alternativa seleccionada o final). Solo cambian los valores
derivados de la clave: banderas de acierto, estado "Respondida_Correcta/Incorrecta" y totales de participación.
Los valores previos se guardan en analitica.respaldo_correccion_clave y el downgrade los restaura.
Después de aplicar o revertir, ejecutar `python -m scripts.recalcular_snapshots` para rehacer la analítica.
"""
from alembic import op

revision = 'e1a3c5d7f9b1'
down_revision = 'd9f1a3b5c7e9'
branch_labels = None
depends_on = None

PREGUNTAS = "(8, 9)"


def upgrade():
    op.execute("""
        CREATE TABLE analitica.respaldo_correccion_clave (
            id serial PRIMARY KEY,
            tabla text NOT NULL,
            fila jsonb NOT NULL,
            creado_en timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute(f"""
        INSERT INTO analitica.respaldo_correccion_clave (tabla, fila)
        SELECT 'pregunta_alternativa', to_jsonb(t) FROM evaluacion.pregunta_alternativa t WHERE id_pregunta IN {PREGUNTAS}
        UNION ALL
        SELECT 'intentos_pregunta', to_jsonb(t) FROM evaluacion.intentos_pregunta t WHERE id_pregunta IN {PREGUNTAS}
        UNION ALL
        SELECT 'resultados_pregunta', to_jsonb(t) FROM evaluacion.resultados_pregunta t WHERE id_pregunta IN {PREGUNTAS}
        UNION ALL
        SELECT 'participaciones', to_jsonb(p) FROM evaluacion.participaciones p
        WHERE p.id_participacion IN (SELECT id_participacion FROM evaluacion.resultados_pregunta WHERE id_pregunta IN {PREGUNTAS})
    """)

    # 1. La clave.
    op.execute(f"""
        UPDATE evaluacion.pregunta_alternativa
        SET es_correcta = (id_alternativa = CASE id_pregunta WHEN 8 THEN 27 WHEN 9 THEN 30 END)
        WHERE id_pregunta IN {PREGUNTAS}
    """)
    # 2. Banderas de acierto de cada selección.
    op.execute(f"""
        UPDATE evaluacion.intentos_pregunta i
        SET es_correcta = (i.id_alternativa_seleccionada = pa.id_alternativa)
        FROM evaluacion.pregunta_alternativa pa
        WHERE pa.id_pregunta = i.id_pregunta AND pa.es_correcta
          AND i.id_pregunta IN {PREGUNTAS} AND i.id_alternativa_seleccionada IS NOT NULL
    """)
    # 3. Estado final de cada pregunta respondida.
    op.execute(f"""
        UPDATE evaluacion.resultados_pregunta r
        SET estado = CASE WHEN r.id_alternativa_final = pa.id_alternativa THEN 'Respondida_Correcta' ELSE 'Respondida_Incorrecta' END
        FROM evaluacion.pregunta_alternativa pa
        WHERE pa.id_pregunta = r.id_pregunta AND pa.es_correcta
          AND r.id_pregunta IN {PREGUNTAS} AND r.estado IN ('Respondida_Correcta', 'Respondida_Incorrecta')
    """)
    # 4. Totales y puntaje de las participaciones terminadas (misma fórmula que el cierre del juego).
    op.execute(f"""
        UPDATE evaluacion.participaciones p
        SET total_respondidas_correctas = x.correctas,
            total_respondidas_incorrectas = x.incorrectas,
            puntaje_final = CASE WHEN p.total_preguntas_actividad > 0
                THEN round(x.correctas::numeric / p.total_preguntas_actividad * 100, 2)::double precision ELSE 0 END
        FROM (
            SELECT id_participacion,
                   count(*) FILTER (WHERE estado = 'Respondida_Correcta') AS correctas,
                   count(*) FILTER (WHERE estado = 'Respondida_Incorrecta') AS incorrectas
            FROM evaluacion.resultados_pregunta GROUP BY id_participacion
        ) x
        WHERE x.id_participacion = p.id_participacion AND p.fecha_fin IS NOT NULL
          AND p.id_participacion IN (SELECT id_participacion FROM evaluacion.resultados_pregunta WHERE id_pregunta IN {PREGUNTAS})
    """)


def downgrade():
    op.execute("""
        UPDATE evaluacion.pregunta_alternativa pa SET es_correcta = (r.fila->>'es_correcta')::boolean
        FROM analitica.respaldo_correccion_clave r
        WHERE r.tabla = 'pregunta_alternativa'
          AND (r.fila->>'id_pregunta')::int = pa.id_pregunta AND (r.fila->>'id_alternativa')::int = pa.id_alternativa
    """)
    op.execute("""
        UPDATE evaluacion.intentos_pregunta i SET es_correcta = (r.fila->>'es_correcta')::boolean
        FROM analitica.respaldo_correccion_clave r
        WHERE r.tabla = 'intentos_pregunta' AND (r.fila->>'id_intento')::int = i.id_intento
    """)
    op.execute("""
        UPDATE evaluacion.resultados_pregunta rp SET estado = r.fila->>'estado'
        FROM analitica.respaldo_correccion_clave r
        WHERE r.tabla = 'resultados_pregunta' AND (r.fila->>'id_resultado')::bigint = rp.id_resultado
    """)
    op.execute("""
        UPDATE evaluacion.participaciones p SET
            total_respondidas_correctas = (r.fila->>'total_respondidas_correctas')::int,
            total_respondidas_incorrectas = (r.fila->>'total_respondidas_incorrectas')::int,
            puntaje_final = (r.fila->>'puntaje_final')::double precision
        FROM analitica.respaldo_correccion_clave r
        WHERE r.tabla = 'participaciones' AND (r.fila->>'id_participacion')::int = p.id_participacion
    """)
    op.execute("DROP TABLE analitica.respaldo_correccion_clave")
