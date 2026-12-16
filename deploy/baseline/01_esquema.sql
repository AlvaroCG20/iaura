--
-- PostgreSQL database dump
--

-- Dumped from database version 16.4
-- Dumped by pg_dump version 16.4

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: academico; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA academico;


--
-- Name: analitica; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA analitica;


--
-- Name: auth; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA auth;


--
-- Name: evaluacion; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA evaluacion;


--
-- Name: ia; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA ia;


--
-- Name: refuerzo; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA refuerzo;


--
-- Name: reportes; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA reportes;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: cursos; Type: TABLE; Schema: academico; Owner: -
--

CREATE TABLE academico.cursos (
    id_curso integer NOT NULL,
    curso character varying(100) NOT NULL,
    id_institucion integer,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: cursos_anio; Type: TABLE; Schema: academico; Owner: -
--

CREATE TABLE academico.cursos_anio (
    id_curso_anio integer NOT NULL,
    id_curso integer,
    anio integer NOT NULL,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: cursos_anio_id_curso_anio_seq; Type: SEQUENCE; Schema: academico; Owner: -
--

CREATE SEQUENCE academico.cursos_anio_id_curso_anio_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cursos_anio_id_curso_anio_seq; Type: SEQUENCE OWNED BY; Schema: academico; Owner: -
--

ALTER SEQUENCE academico.cursos_anio_id_curso_anio_seq OWNED BY academico.cursos_anio.id_curso_anio;


--
-- Name: cursos_id_curso_seq; Type: SEQUENCE; Schema: academico; Owner: -
--

CREATE SEQUENCE academico.cursos_id_curso_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cursos_id_curso_seq; Type: SEQUENCE OWNED BY; Schema: academico; Owner: -
--

ALTER SEQUENCE academico.cursos_id_curso_seq OWNED BY academico.cursos.id_curso;


--
-- Name: docentes_cursos; Type: TABLE; Schema: academico; Owner: -
--

CREATE TABLE academico.docentes_cursos (
    id_curso_anio integer NOT NULL,
    id_usuario integer NOT NULL,
    asignatura character varying(100) DEFAULT 'Matemática'::character varying
);


--
-- Name: instituciones; Type: TABLE; Schema: academico; Owner: -
--

CREATE TABLE academico.instituciones (
    id_institucion integer NOT NULL,
    nombre character varying(200) NOT NULL,
    ciudad character varying(100) NOT NULL,
    comuna character varying(100),
    region character varying(100)
);


--
-- Name: instituciones_id_institucion_seq; Type: SEQUENCE; Schema: academico; Owner: -
--

CREATE SEQUENCE academico.instituciones_id_institucion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: instituciones_id_institucion_seq; Type: SEQUENCE OWNED BY; Schema: academico; Owner: -
--

ALTER SEQUENCE academico.instituciones_id_institucion_seq OWNED BY academico.instituciones.id_institucion;


--
-- Name: matriculas; Type: TABLE; Schema: academico; Owner: -
--

CREATE TABLE academico.matriculas (
    id_matricula integer NOT NULL,
    id_curso_anio integer,
    id_usuario integer,
    fecha_ingreso timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    activa boolean DEFAULT true
);


--
-- Name: matriculas_id_matricula_seq; Type: SEQUENCE; Schema: academico; Owner: -
--

CREATE SEQUENCE academico.matriculas_id_matricula_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: matriculas_id_matricula_seq; Type: SEQUENCE OWNED BY; Schema: academico; Owner: -
--

ALTER SEQUENCE academico.matriculas_id_matricula_seq OWNED BY academico.matriculas.id_matricula;


--
-- Name: desempeno_curso_eje; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.desempeno_curso_eje (
    id_resumen_curso integer NOT NULL,
    id_eje integer NOT NULL,
    promedio_logro double precision NOT NULL,
    desviacion_logro double precision NOT NULL,
    n_alumnos integer NOT NULL
);


--
-- Name: desempeno_curso_oa; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.desempeno_curso_oa (
    id_resumen_curso integer NOT NULL,
    id_oa integer NOT NULL,
    promedio_logro double precision NOT NULL,
    desviacion_logro double precision NOT NULL,
    n_alumnos integer NOT NULL
);


--
-- Name: desempeno_curso_pregunta; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.desempeno_curso_pregunta (
    id_resumen_curso integer NOT NULL,
    id_pregunta integer NOT NULL,
    tasa_acierto_pct double precision NOT NULL,
    n_correctas integer NOT NULL,
    n_incorrectas integer NOT NULL,
    n_no_respondidas integer NOT NULL,
    id_distractor_mas_frecuente integer,
    promedio_aperturas double precision NOT NULL,
    promedio_intentos_respuesta double precision NOT NULL
);


--
-- Name: desempeno_estudiante_eje; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.desempeno_estudiante_eje (
    id_resumen integer NOT NULL,
    id_eje integer NOT NULL,
    n_preguntas integer NOT NULL,
    n_correctas integer NOT NULL,
    porcentaje_logro double precision NOT NULL,
    nivel_logro character varying(30) NOT NULL
);


--
-- Name: desempeno_estudiante_oa; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.desempeno_estudiante_oa (
    id_resumen integer NOT NULL,
    id_oa integer NOT NULL,
    n_preguntas integer NOT NULL,
    n_correctas integer NOT NULL,
    porcentaje_logro double precision NOT NULL,
    nivel_logro character varying(30) NOT NULL
);


--
-- Name: explicaciones_pregunta; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.explicaciones_pregunta (
    id integer NOT NULL,
    id_pregunta integer NOT NULL,
    version integer NOT NULL,
    contenido_hash character varying(64) NOT NULL,
    procedimiento text NOT NULL,
    fuente text NOT NULL,
    validada_por integer,
    validada_en timestamp with time zone
);


--
-- Name: explicaciones_pregunta_id_seq; Type: SEQUENCE; Schema: analitica; Owner: -
--

CREATE SEQUENCE analitica.explicaciones_pregunta_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: explicaciones_pregunta_id_seq; Type: SEQUENCE OWNED BY; Schema: analitica; Owner: -
--

ALTER SEQUENCE analitica.explicaciones_pregunta_id_seq OWNED BY analitica.explicaciones_pregunta.id;


--
-- Name: historial_snapshots; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.historial_snapshots (
    id integer NOT NULL,
    id_sesion integer NOT NULL,
    id_snapshot_original integer NOT NULL,
    archivado_en timestamp with time zone DEFAULT now() NOT NULL,
    contenido jsonb NOT NULL
);


--
-- Name: historial_snapshots_id_seq; Type: SEQUENCE; Schema: analitica; Owner: -
--

CREATE SEQUENCE analitica.historial_snapshots_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: historial_snapshots_id_seq; Type: SEQUENCE OWNED BY; Schema: analitica; Owner: -
--

ALTER SEQUENCE analitica.historial_snapshots_id_seq OWNED BY analitica.historial_snapshots.id;


--
-- Name: respaldo_correccion_clave; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.respaldo_correccion_clave (
    id integer NOT NULL,
    tabla text NOT NULL,
    fila jsonb NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: respaldo_correccion_clave_id_seq; Type: SEQUENCE; Schema: analitica; Owner: -
--

CREATE SEQUENCE analitica.respaldo_correccion_clave_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: respaldo_correccion_clave_id_seq; Type: SEQUENCE OWNED BY; Schema: analitica; Owner: -
--

ALTER SEQUENCE analitica.respaldo_correccion_clave_id_seq OWNED BY analitica.respaldo_correccion_clave.id;


--
-- Name: respuesta_estudiante_pregunta; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.respuesta_estudiante_pregunta (
    id_resumen integer NOT NULL,
    id_pregunta integer NOT NULL,
    estado character varying(30) NOT NULL,
    id_alternativa_marcada integer,
    id_alternativa_correcta integer,
    es_correcta boolean NOT NULL,
    cantidad_aperturas integer DEFAULT 0 NOT NULL,
    cantidad_intentos_respuesta integer DEFAULT 0 NOT NULL
);


--
-- Name: resumen_curso; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.resumen_curso (
    id_resumen_curso integer NOT NULL,
    id_snapshot integer NOT NULL,
    incluye_no_finalizados boolean NOT NULL,
    n_alumnos_considerados integer NOT NULL,
    promedio_puntaje double precision NOT NULL,
    promedio_porcentaje_logro double precision NOT NULL,
    mediana_porcentaje_logro double precision NOT NULL,
    desviacion_estandar_logro double precision NOT NULL,
    min_porcentaje_logro double precision NOT NULL,
    max_porcentaje_logro double precision NOT NULL,
    promedio_tiempo_seg double precision NOT NULL,
    n_alumnos_bajo_50 integer NOT NULL,
    n_alumnos_50_a_74 integer NOT NULL,
    n_alumnos_75_mas integer NOT NULL,
    detalle jsonb DEFAULT '{}'::jsonb NOT NULL
);


--
-- Name: resumen_curso_id_resumen_curso_seq; Type: SEQUENCE; Schema: analitica; Owner: -
--

CREATE SEQUENCE analitica.resumen_curso_id_resumen_curso_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: resumen_curso_id_resumen_curso_seq; Type: SEQUENCE OWNED BY; Schema: analitica; Owner: -
--

ALTER SEQUENCE analitica.resumen_curso_id_resumen_curso_seq OWNED BY analitica.resumen_curso.id_resumen_curso;


--
-- Name: resumen_estudiante; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.resumen_estudiante (
    id_resumen integer NOT NULL,
    id_snapshot integer NOT NULL,
    id_participacion integer NOT NULL,
    id_usuario integer NOT NULL,
    puntaje integer NOT NULL,
    total_preguntas integer NOT NULL,
    porcentaje_logro double precision NOT NULL,
    tiempo_total_seg double precision,
    total_correctas integer NOT NULL,
    total_incorrectas integer NOT NULL,
    total_descubiertas_sin_responder integer NOT NULL,
    total_no_encontradas integer NOT NULL,
    finalizo boolean NOT NULL,
    elegible_modo_no boolean NOT NULL,
    cobertura_pct double precision NOT NULL,
    precision_pct double precision NOT NULL,
    detalle jsonb DEFAULT '{}'::jsonb NOT NULL
);


--
-- Name: resumen_estudiante_id_resumen_seq; Type: SEQUENCE; Schema: analitica; Owner: -
--

CREATE SEQUENCE analitica.resumen_estudiante_id_resumen_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: resumen_estudiante_id_resumen_seq; Type: SEQUENCE OWNED BY; Schema: analitica; Owner: -
--

ALTER SEQUENCE analitica.resumen_estudiante_id_resumen_seq OWNED BY analitica.resumen_estudiante.id_resumen;


--
-- Name: snapshots_sesion; Type: TABLE; Schema: analitica; Owner: -
--

CREATE TABLE analitica.snapshots_sesion (
    id_snapshot integer NOT NULL,
    id_sesion integer NOT NULL,
    id_actividad integer NOT NULL,
    id_curso_anio integer NOT NULL,
    calculado_en timestamp with time zone DEFAULT now() NOT NULL,
    version_calculo integer DEFAULT 1 NOT NULL,
    n_matriculados integer NOT NULL,
    n_ingresaron integer NOT NULL,
    n_finalizaron integer NOT NULL,
    total_preguntas integer NOT NULL,
    tasa_participacion double precision NOT NULL,
    detalle jsonb DEFAULT '{}'::jsonb NOT NULL
);


--
-- Name: snapshots_sesion_id_snapshot_seq; Type: SEQUENCE; Schema: analitica; Owner: -
--

CREATE SEQUENCE analitica.snapshots_sesion_id_snapshot_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: snapshots_sesion_id_snapshot_seq; Type: SEQUENCE OWNED BY; Schema: analitica; Owner: -
--

ALTER SEQUENCE analitica.snapshots_sesion_id_snapshot_seq OWNED BY analitica.snapshots_sesion.id_snapshot;


--
-- Name: roles; Type: TABLE; Schema: auth; Owner: -
--

CREATE TABLE auth.roles (
    id_rol integer NOT NULL,
    nombre character varying(50),
    descripcion text
);


--
-- Name: roles_id_rol_seq; Type: SEQUENCE; Schema: auth; Owner: -
--

CREATE SEQUENCE auth.roles_id_rol_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: roles_id_rol_seq; Type: SEQUENCE OWNED BY; Schema: auth; Owner: -
--

ALTER SEQUENCE auth.roles_id_rol_seq OWNED BY auth.roles.id_rol;


--
-- Name: usuarios; Type: TABLE; Schema: auth; Owner: -
--

CREATE TABLE auth.usuarios (
    id_usuario integer NOT NULL,
    numero_estudiante character varying(50) NOT NULL,
    nombre_usuario character varying(100) NOT NULL,
    email character varying(150),
    password_hash text NOT NULL,
    id_rol integer,
    activo boolean DEFAULT true,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: usuarios_id_usuario_seq; Type: SEQUENCE; Schema: auth; Owner: -
--

CREATE SEQUENCE auth.usuarios_id_usuario_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: usuarios_id_usuario_seq; Type: SEQUENCE OWNED BY; Schema: auth; Owner: -
--

ALTER SEQUENCE auth.usuarios_id_usuario_seq OWNED BY auth.usuarios.id_usuario;


--
-- Name: actividad_preguntas; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.actividad_preguntas (
    id_actividad integer NOT NULL,
    id_pregunta integer NOT NULL,
    orden integer NOT NULL
);


--
-- Name: actividades; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.actividades (
    id_actividad integer NOT NULL,
    nombre character varying(200) NOT NULL,
    descripcion text,
    tiempo_limite integer,
    max_intentos integer,
    creada_por integer,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: actividades_id_actividad_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.actividades_id_actividad_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: actividades_id_actividad_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.actividades_id_actividad_seq OWNED BY evaluacion.actividades.id_actividad;


--
-- Name: alternativas; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.alternativas (
    id_alternativa integer NOT NULL,
    texto text NOT NULL
);


--
-- Name: alternativas_id_alternativa_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.alternativas_id_alternativa_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: alternativas_id_alternativa_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.alternativas_id_alternativa_seq OWNED BY evaluacion.alternativas.id_alternativa;


--
-- Name: ejes_tematicos; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.ejes_tematicos (
    id_eje integer NOT NULL,
    nombre character varying(100) NOT NULL,
    descripcion text,
    nivel character varying(50),
    asignatura character varying(100) DEFAULT 'Matemática'::character varying
);


--
-- Name: ejes_tematicos_id_eje_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.ejes_tematicos_id_eje_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: ejes_tematicos_id_eje_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.ejes_tematicos_id_eje_seq OWNED BY evaluacion.ejes_tematicos.id_eje;


--
-- Name: estados_sesion; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.estados_sesion (
    id_estados_sesion integer NOT NULL,
    estado character varying(20)
);


--
-- Name: estados_sesion_id_estados_sesion_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.estados_sesion_id_estados_sesion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: estados_sesion_id_estados_sesion_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.estados_sesion_id_estados_sesion_seq OWNED BY evaluacion.estados_sesion.id_estados_sesion;


--
-- Name: intentos_pregunta; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.intentos_pregunta (
    id_intento integer NOT NULL,
    id_participacion integer,
    id_pregunta integer,
    es_correcta boolean,
    id_alternativa_seleccionada integer,
    ocurrio_al_segundo double precision,
    intento_nro_global integer,
    intento_nro_por_pregunta integer,
    fecha_registro timestamp with time zone DEFAULT now(),
    duracion_segundos double precision,
    CONSTRAINT ck_intentos_duracion_no_negativa CHECK (((duracion_segundos IS NULL) OR (duracion_segundos >= (0)::double precision)))
);


--
-- Name: intentos_pregunta_id_intento_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.intentos_pregunta_id_intento_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: intentos_pregunta_id_intento_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.intentos_pregunta_id_intento_seq OWNED BY evaluacion.intentos_pregunta.id_intento;


--
-- Name: objetivos_aprendizaje; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.objetivos_aprendizaje (
    id_oa integer NOT NULL,
    codigo character varying(50),
    descripcion text NOT NULL,
    asignatura character varying(100) DEFAULT 'Matemática'::character varying,
    nivel character varying(50),
    id_eje integer NOT NULL,
    nombre_sencillo character varying(80),
    explicacion_sencilla character varying(300)
);


--
-- Name: objetivos_aprendizaje_id_oa_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.objetivos_aprendizaje_id_oa_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: objetivos_aprendizaje_id_oa_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.objetivos_aprendizaje_id_oa_seq OWNED BY evaluacion.objetivos_aprendizaje.id_oa;


--
-- Name: participaciones; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.participaciones (
    id_participacion integer NOT NULL,
    id_sesion integer,
    id_usuario integer,
    fecha_inicio timestamp without time zone,
    fecha_fin timestamp without time zone,
    tiempo_demorado_total_segundos double precision,
    puntaje_final double precision,
    total_preguntas_actividad integer,
    total_descubiertas integer,
    total_respondidas_correctas integer,
    total_respondidas_incorrectas integer
);


--
-- Name: participaciones_id_participacion_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.participaciones_id_participacion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: participaciones_id_participacion_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.participaciones_id_participacion_seq OWNED BY evaluacion.participaciones.id_participacion;


--
-- Name: pregunta_alternativa; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.pregunta_alternativa (
    id_pregunta integer NOT NULL,
    id_alternativa integer NOT NULL,
    es_correcta boolean DEFAULT false,
    orden integer,
    nota_error text,
    nota_error_autor integer
);


--
-- Name: pregunta_eje; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.pregunta_eje (
    id_pregunta integer NOT NULL,
    id_eje integer NOT NULL
);


--
-- Name: pregunta_oa; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.pregunta_oa (
    id_pregunta integer NOT NULL,
    id_oa integer NOT NULL
);


--
-- Name: preguntas; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.preguntas (
    id_pregunta integer NOT NULL,
    enunciado text NOT NULL,
    tipo character varying(30) DEFAULT 'alternativas'::character varying,
    dificultad character varying(20),
    activa boolean DEFAULT true,
    creada_por integer,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: preguntas_id_pregunta_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.preguntas_id_pregunta_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: preguntas_id_pregunta_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.preguntas_id_pregunta_seq OWNED BY evaluacion.preguntas.id_pregunta;


--
-- Name: resultados_pregunta; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.resultados_pregunta (
    id_resultado bigint NOT NULL,
    id_participacion integer NOT NULL,
    id_pregunta integer NOT NULL,
    estado character varying(30) NOT NULL,
    id_alternativa_final integer,
    cantidad_intentos integer,
    tiempo_total_vista_segundos double precision
);


--
-- Name: resultados_pregunta_id_resultado_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.resultados_pregunta_id_resultado_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: resultados_pregunta_id_resultado_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.resultados_pregunta_id_resultado_seq OWNED BY evaluacion.resultados_pregunta.id_resultado;


--
-- Name: sesiones; Type: TABLE; Schema: evaluacion; Owner: -
--

CREATE TABLE evaluacion.sesiones (
    id_sesion integer NOT NULL,
    codigo_sesion character varying(10) NOT NULL,
    id_actividad integer,
    id_curso_anio integer NOT NULL,
    id_docente integer,
    grupo_exp character varying(100),
    fecha_inicio timestamp without time zone,
    fecha_fin timestamp without time zone
);


--
-- Name: sesiones_id_sesion_seq; Type: SEQUENCE; Schema: evaluacion; Owner: -
--

CREATE SEQUENCE evaluacion.sesiones_id_sesion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: sesiones_id_sesion_seq; Type: SEQUENCE OWNED BY; Schema: evaluacion; Owner: -
--

ALTER SEQUENCE evaluacion.sesiones_id_sesion_seq OWNED BY evaluacion.sesiones.id_sesion;


--
-- Name: asignaciones_contextualizacion; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.asignaciones_contextualizacion (
    id_asignacion bigint NOT NULL,
    id_sesion integer NOT NULL,
    id_usuario integer NOT NULL,
    id_pregunta integer NOT NULL,
    id_contextualizacion integer,
    id_categoria integer,
    id_detalle integer,
    fue_contextualizada boolean DEFAULT false NOT NULL,
    enunciado_renderizado text NOT NULL,
    alternativas_renderizadas jsonb,
    fecha_creacion timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: asignaciones_contextualizacion_id_asignacion_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.asignaciones_contextualizacion_id_asignacion_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: asignaciones_contextualizacion_id_asignacion_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.asignaciones_contextualizacion_id_asignacion_seq OWNED BY ia.asignaciones_contextualizacion.id_asignacion;


--
-- Name: categorias_interes; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.categorias_interes (
    id_categoria integer NOT NULL,
    nombre character varying(100) NOT NULL,
    descripcion text
);


--
-- Name: categorias_interes_id_categoria_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.categorias_interes_id_categoria_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: categorias_interes_id_categoria_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.categorias_interes_id_categoria_seq OWNED BY ia.categorias_interes.id_categoria;


--
-- Name: contextualizacion_alternativas; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.contextualizacion_alternativas (
    id_ctx_alt integer NOT NULL,
    id_contextualizacion integer NOT NULL,
    id_alternativa integer NOT NULL,
    texto_ctx text NOT NULL,
    orden integer
);


--
-- Name: contextualizacion_alternativas_id_ctx_alt_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.contextualizacion_alternativas_id_ctx_alt_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: contextualizacion_alternativas_id_ctx_alt_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.contextualizacion_alternativas_id_ctx_alt_seq OWNED BY ia.contextualizacion_alternativas.id_ctx_alt;


--
-- Name: contextualizaciones; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.contextualizaciones (
    id_contextualizacion integer NOT NULL,
    id_pregunta integer NOT NULL,
    id_categoria integer,
    pregunta_ctx text NOT NULL,
    id_prompt_usado integer,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    id_actividad integer,
    tipo_detalle character varying(50),
    estado character varying(30) DEFAULT 'generada'::character varying NOT NULL,
    motivo_rechazo text,
    es_contextualizable boolean DEFAULT true NOT NULL,
    modelo_usado character varying(100),
    tokens_usados integer,
    meta_evaluacion jsonb,
    fecha_actualizacion timestamp with time zone DEFAULT now(),
    CONSTRAINT ck_ctx_global_sin_tipo_detalle CHECK (((id_categoria IS NOT NULL) OR (tipo_detalle IS NULL)))
);


--
-- Name: contextualizaciones_id_contextualizacion_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.contextualizaciones_id_contextualizacion_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: contextualizaciones_id_contextualizacion_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.contextualizaciones_id_contextualizacion_seq OWNED BY ia.contextualizaciones.id_contextualizacion;


--
-- Name: detalles_interes; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.detalles_interes (
    id_detalle integer NOT NULL,
    nombre_detalle character varying(100) NOT NULL,
    id_categoria integer,
    tipo_detalle character varying(50),
    articulo character varying(20),
    genero character varying(10),
    descripcion text
);


--
-- Name: detalles_interes_id_detalle_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.detalles_interes_id_detalle_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: detalles_interes_id_detalle_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.detalles_interes_id_detalle_seq OWNED BY ia.detalles_interes.id_detalle;


--
-- Name: perfil_detalles; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.perfil_detalles (
    id_perfil integer NOT NULL,
    id_detalle integer NOT NULL
);


--
-- Name: perfiles_interes; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.perfiles_interes (
    id_perfil integer NOT NULL,
    id_usuario integer,
    id_categoria integer,
    fecha_registro timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: perfiles_interes_id_perfil_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.perfiles_interes_id_perfil_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: perfiles_interes_id_perfil_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.perfiles_interes_id_perfil_seq OWNED BY ia.perfiles_interes.id_perfil;


--
-- Name: prompts_contextualizacion; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.prompts_contextualizacion (
    id_prompt integer NOT NULL,
    nombre character varying(100),
    plantilla text NOT NULL,
    version_prompt character varying(20),
    activo boolean DEFAULT true,
    fecha_creacion timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: prompts_contextualizacion_id_prompt_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.prompts_contextualizacion_id_prompt_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: prompts_contextualizacion_id_prompt_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.prompts_contextualizacion_id_prompt_seq OWNED BY ia.prompts_contextualizacion.id_prompt;


--
-- Name: recomendaciones_ia; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.recomendaciones_ia (
    id bigint NOT NULL,
    id_sesion integer NOT NULL,
    id_usuario integer,
    contenido jsonb NOT NULL,
    modelo character varying(100),
    tokens_usados integer DEFAULT 0 NOT NULL,
    estado character varying(20) DEFAULT 'generada'::character varying NOT NULL,
    error text,
    generado_en timestamp with time zone DEFAULT now() NOT NULL,
    id_trabajo bigint,
    CONSTRAINT ck_reco_ia_estado CHECK (((estado)::text = ANY ((ARRAY['generada'::character varying, 'fallida'::character varying])::text[])))
);


--
-- Name: recomendaciones_ia_id_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.recomendaciones_ia_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: recomendaciones_ia_id_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.recomendaciones_ia_id_seq OWNED BY ia.recomendaciones_ia.id;


--
-- Name: registro_costos_actividad; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.registro_costos_actividad (
    id_registro_costo bigint NOT NULL,
    id_sesion integer NOT NULL,
    id_actividad integer NOT NULL,
    id_trabajo bigint,
    modelo_usado character varying(100) NOT NULL,
    total_llamadas_ia integer DEFAULT 0 NOT NULL,
    total_input_tokens integer DEFAULT 0 NOT NULL,
    total_output_tokens integer DEFAULT 0 NOT NULL,
    total_cached_tokens integer DEFAULT 0 NOT NULL,
    total_tokens integer DEFAULT 0 NOT NULL,
    costo_estimado_usd numeric(10,6) DEFAULT 0.000000 NOT NULL,
    costo_estimado_ai_credits numeric(10,4) DEFAULT 0.0000 NOT NULL,
    duracion_total_segundos double precision,
    metadata_consumo jsonb,
    fecha_registro timestamp with time zone DEFAULT now() NOT NULL,
    tipo character varying(30) DEFAULT 'contextualizacion'::character varying NOT NULL,
    id_trabajo_recomendaciones bigint,
    proveedor character varying(40),
    total_cache_write_tokens integer DEFAULT 0 NOT NULL,
    nano_aiu bigint,
    estimacion_inexacta boolean DEFAULT false NOT NULL,
    id_actividad_refuerzo bigint,
    id_usuario integer,
    origen character varying(40),
    CONSTRAINT ck_costos_tipo CHECK (((tipo)::text = ANY ((ARRAY['contextualizacion'::character varying, 'recomendaciones'::character varying, 'refuerzo'::character varying, 'glosario'::character varying, 'notas_error'::character varying])::text[])))
);


--
-- Name: registro_costos_actividad_id_registro_costo_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.registro_costos_actividad_id_registro_costo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: registro_costos_actividad_id_registro_costo_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.registro_costos_actividad_id_registro_costo_seq OWNED BY ia.registro_costos_actividad.id_registro_costo;


--
-- Name: trabajos_contextualizacion; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.trabajos_contextualizacion (
    id_trabajo bigint NOT NULL,
    id_sesion integer NOT NULL,
    id_actividad integer NOT NULL,
    estado character varying(30) DEFAULT 'en_progreso'::character varying NOT NULL,
    etapa character varying(50) DEFAULT 'analizando_intereses'::character varying NOT NULL,
    mensaje character varying(255),
    total_preguntas integer DEFAULT 0 NOT NULL,
    preguntas_procesadas integer DEFAULT 0 NOT NULL,
    pregunta_actual_num integer,
    total_plantillas_esperadas integer DEFAULT 0 NOT NULL,
    plantillas_listas integer DEFAULT 0 NOT NULL,
    plantillas_fallidas integer DEFAULT 0 NOT NULL,
    asignaciones_creadas integer DEFAULT 0 NOT NULL,
    tiempo_inicio timestamp with time zone DEFAULT now() NOT NULL,
    tiempo_fin timestamp with time zone,
    error_detalle text,
    id_usuario integer
);


--
-- Name: trabajos_contextualizacion_id_trabajo_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.trabajos_contextualizacion_id_trabajo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: trabajos_contextualizacion_id_trabajo_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.trabajos_contextualizacion_id_trabajo_seq OWNED BY ia.trabajos_contextualizacion.id_trabajo;


--
-- Name: trabajos_recomendaciones; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.trabajos_recomendaciones (
    id_trabajo bigint NOT NULL,
    id_sesion integer NOT NULL,
    estado character varying(30) DEFAULT 'en_progreso'::character varying NOT NULL,
    mensaje character varying(255),
    total integer DEFAULT 0 NOT NULL,
    procesados integer DEFAULT 0 NOT NULL,
    fallidos integer DEFAULT 0 NOT NULL,
    tiempo_inicio timestamp with time zone DEFAULT now() NOT NULL,
    tiempo_fin timestamp with time zone,
    error_detalle text,
    id_usuario integer
);


--
-- Name: trabajos_recomendaciones_id_trabajo_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.trabajos_recomendaciones_id_trabajo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: trabajos_recomendaciones_id_trabajo_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.trabajos_recomendaciones_id_trabajo_seq OWNED BY ia.trabajos_recomendaciones.id_trabajo;


--
-- Name: valoraciones_recomendacion; Type: TABLE; Schema: ia; Owner: -
--

CREATE TABLE ia.valoraciones_recomendacion (
    id bigint NOT NULL,
    id_recomendacion bigint NOT NULL,
    indice_item integer NOT NULL,
    id_usuario integer NOT NULL,
    util boolean NOT NULL,
    creada_en timestamp with time zone DEFAULT now() NOT NULL,
    generacion timestamp with time zone NOT NULL,
    item jsonb
);


--
-- Name: valoraciones_recomendacion_id_seq; Type: SEQUENCE; Schema: ia; Owner: -
--

CREATE SEQUENCE ia.valoraciones_recomendacion_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: valoraciones_recomendacion_id_seq; Type: SEQUENCE OWNED BY; Schema: ia; Owner: -
--

ALTER SEQUENCE ia.valoraciones_recomendacion_id_seq OWNED BY ia.valoraciones_recomendacion.id;


--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: actividades; Type: TABLE; Schema: refuerzo; Owner: -
--

CREATE TABLE refuerzo.actividades (
    id bigint NOT NULL,
    id_usuario integer NOT NULL,
    id_participacion_origen integer,
    id_sesion_origen integer,
    id_actividad_origen integer,
    nombre character varying(200) NOT NULL,
    config jsonb NOT NULL,
    nivel_estudiante character varying(50),
    estado character varying(20) DEFAULT 'generando'::character varying NOT NULL,
    tiempo_limite_seg integer,
    creada_en timestamp with time zone DEFAULT now() NOT NULL,
    iniciada_en timestamp with time zone,
    expira_en timestamp with time zone,
    finalizada_en timestamp with time zone,
    puntaje integer,
    total integer DEFAULT 0 NOT NULL,
    tiempo_usado_seg double precision,
    modelo character varying(100),
    tokens_usados integer DEFAULT 0 NOT NULL,
    error text,
    CONSTRAINT ck_refuerzo_estado CHECK (((estado)::text = ANY ((ARRAY['generando'::character varying, 'lista'::character varying, 'en_curso'::character varying, 'finalizada'::character varying, 'error'::character varying])::text[])))
);


--
-- Name: actividades_id_seq; Type: SEQUENCE; Schema: refuerzo; Owner: -
--

CREATE SEQUENCE refuerzo.actividades_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: actividades_id_seq; Type: SEQUENCE OWNED BY; Schema: refuerzo; Owner: -
--

ALTER SEQUENCE refuerzo.actividades_id_seq OWNED BY refuerzo.actividades.id;


--
-- Name: ejercicios; Type: TABLE; Schema: refuerzo; Owner: -
--

CREATE TABLE refuerzo.ejercicios (
    id bigint NOT NULL,
    id_actividad bigint NOT NULL,
    numero integer NOT NULL,
    id_pregunta_origen integer,
    id_oa integer,
    tema character varying(120),
    enunciado text NOT NULL,
    alternativas jsonb NOT NULL,
    pasos jsonb NOT NULL,
    verificado_numericamente boolean DEFAULT false NOT NULL,
    respuesta_marcada integer,
    respondida_en timestamp with time zone,
    es_correcta boolean
);


--
-- Name: ejercicios_id_seq; Type: SEQUENCE; Schema: refuerzo; Owner: -
--

CREATE SEQUENCE refuerzo.ejercicios_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: ejercicios_id_seq; Type: SEQUENCE OWNED BY; Schema: refuerzo; Owner: -
--

ALTER SEQUENCE refuerzo.ejercicios_id_seq OWNED BY refuerzo.ejercicios.id;


--
-- Name: historial; Type: TABLE; Schema: reportes; Owner: -
--

CREATE TABLE reportes.historial (
    id integer NOT NULL,
    id_docente integer NOT NULL,
    tipo character varying(30) NOT NULL,
    formato character varying(10) NOT NULL,
    alcance jsonb NOT NULL,
    titulo character varying(200) NOT NULL,
    incluye_numero boolean DEFAULT false NOT NULL,
    creado_en timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: historial_id_seq; Type: SEQUENCE; Schema: reportes; Owner: -
--

CREATE SEQUENCE reportes.historial_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: historial_id_seq; Type: SEQUENCE OWNED BY; Schema: reportes; Owner: -
--

ALTER SEQUENCE reportes.historial_id_seq OWNED BY reportes.historial.id;


--
-- Name: cursos id_curso; Type: DEFAULT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos ALTER COLUMN id_curso SET DEFAULT nextval('academico.cursos_id_curso_seq'::regclass);


--
-- Name: cursos_anio id_curso_anio; Type: DEFAULT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos_anio ALTER COLUMN id_curso_anio SET DEFAULT nextval('academico.cursos_anio_id_curso_anio_seq'::regclass);


--
-- Name: instituciones id_institucion; Type: DEFAULT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.instituciones ALTER COLUMN id_institucion SET DEFAULT nextval('academico.instituciones_id_institucion_seq'::regclass);


--
-- Name: matriculas id_matricula; Type: DEFAULT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.matriculas ALTER COLUMN id_matricula SET DEFAULT nextval('academico.matriculas_id_matricula_seq'::regclass);


--
-- Name: explicaciones_pregunta id; Type: DEFAULT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.explicaciones_pregunta ALTER COLUMN id SET DEFAULT nextval('analitica.explicaciones_pregunta_id_seq'::regclass);


--
-- Name: historial_snapshots id; Type: DEFAULT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.historial_snapshots ALTER COLUMN id SET DEFAULT nextval('analitica.historial_snapshots_id_seq'::regclass);


--
-- Name: respaldo_correccion_clave id; Type: DEFAULT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respaldo_correccion_clave ALTER COLUMN id SET DEFAULT nextval('analitica.respaldo_correccion_clave_id_seq'::regclass);


--
-- Name: resumen_curso id_resumen_curso; Type: DEFAULT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_curso ALTER COLUMN id_resumen_curso SET DEFAULT nextval('analitica.resumen_curso_id_resumen_curso_seq'::regclass);


--
-- Name: resumen_estudiante id_resumen; Type: DEFAULT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_estudiante ALTER COLUMN id_resumen SET DEFAULT nextval('analitica.resumen_estudiante_id_resumen_seq'::regclass);


--
-- Name: snapshots_sesion id_snapshot; Type: DEFAULT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.snapshots_sesion ALTER COLUMN id_snapshot SET DEFAULT nextval('analitica.snapshots_sesion_id_snapshot_seq'::regclass);


--
-- Name: roles id_rol; Type: DEFAULT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.roles ALTER COLUMN id_rol SET DEFAULT nextval('auth.roles_id_rol_seq'::regclass);


--
-- Name: usuarios id_usuario; Type: DEFAULT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.usuarios ALTER COLUMN id_usuario SET DEFAULT nextval('auth.usuarios_id_usuario_seq'::regclass);


--
-- Name: actividades id_actividad; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.actividades ALTER COLUMN id_actividad SET DEFAULT nextval('evaluacion.actividades_id_actividad_seq'::regclass);


--
-- Name: alternativas id_alternativa; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.alternativas ALTER COLUMN id_alternativa SET DEFAULT nextval('evaluacion.alternativas_id_alternativa_seq'::regclass);


--
-- Name: ejes_tematicos id_eje; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.ejes_tematicos ALTER COLUMN id_eje SET DEFAULT nextval('evaluacion.ejes_tematicos_id_eje_seq'::regclass);


--
-- Name: estados_sesion id_estados_sesion; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.estados_sesion ALTER COLUMN id_estados_sesion SET DEFAULT nextval('evaluacion.estados_sesion_id_estados_sesion_seq'::regclass);


--
-- Name: intentos_pregunta id_intento; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.intentos_pregunta ALTER COLUMN id_intento SET DEFAULT nextval('evaluacion.intentos_pregunta_id_intento_seq'::regclass);


--
-- Name: objetivos_aprendizaje id_oa; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.objetivos_aprendizaje ALTER COLUMN id_oa SET DEFAULT nextval('evaluacion.objetivos_aprendizaje_id_oa_seq'::regclass);


--
-- Name: participaciones id_participacion; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.participaciones ALTER COLUMN id_participacion SET DEFAULT nextval('evaluacion.participaciones_id_participacion_seq'::regclass);


--
-- Name: preguntas id_pregunta; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.preguntas ALTER COLUMN id_pregunta SET DEFAULT nextval('evaluacion.preguntas_id_pregunta_seq'::regclass);


--
-- Name: resultados_pregunta id_resultado; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.resultados_pregunta ALTER COLUMN id_resultado SET DEFAULT nextval('evaluacion.resultados_pregunta_id_resultado_seq'::regclass);


--
-- Name: sesiones id_sesion; Type: DEFAULT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.sesiones ALTER COLUMN id_sesion SET DEFAULT nextval('evaluacion.sesiones_id_sesion_seq'::regclass);


--
-- Name: asignaciones_contextualizacion id_asignacion; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion ALTER COLUMN id_asignacion SET DEFAULT nextval('ia.asignaciones_contextualizacion_id_asignacion_seq'::regclass);


--
-- Name: categorias_interes id_categoria; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.categorias_interes ALTER COLUMN id_categoria SET DEFAULT nextval('ia.categorias_interes_id_categoria_seq'::regclass);


--
-- Name: contextualizacion_alternativas id_ctx_alt; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizacion_alternativas ALTER COLUMN id_ctx_alt SET DEFAULT nextval('ia.contextualizacion_alternativas_id_ctx_alt_seq'::regclass);


--
-- Name: contextualizaciones id_contextualizacion; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizaciones ALTER COLUMN id_contextualizacion SET DEFAULT nextval('ia.contextualizaciones_id_contextualizacion_seq'::regclass);


--
-- Name: detalles_interes id_detalle; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.detalles_interes ALTER COLUMN id_detalle SET DEFAULT nextval('ia.detalles_interes_id_detalle_seq'::regclass);


--
-- Name: perfiles_interes id_perfil; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfiles_interes ALTER COLUMN id_perfil SET DEFAULT nextval('ia.perfiles_interes_id_perfil_seq'::regclass);


--
-- Name: prompts_contextualizacion id_prompt; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.prompts_contextualizacion ALTER COLUMN id_prompt SET DEFAULT nextval('ia.prompts_contextualizacion_id_prompt_seq'::regclass);


--
-- Name: recomendaciones_ia id; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.recomendaciones_ia ALTER COLUMN id SET DEFAULT nextval('ia.recomendaciones_ia_id_seq'::regclass);


--
-- Name: registro_costos_actividad id_registro_costo; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad ALTER COLUMN id_registro_costo SET DEFAULT nextval('ia.registro_costos_actividad_id_registro_costo_seq'::regclass);


--
-- Name: trabajos_contextualizacion id_trabajo; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_contextualizacion ALTER COLUMN id_trabajo SET DEFAULT nextval('ia.trabajos_contextualizacion_id_trabajo_seq'::regclass);


--
-- Name: trabajos_recomendaciones id_trabajo; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_recomendaciones ALTER COLUMN id_trabajo SET DEFAULT nextval('ia.trabajos_recomendaciones_id_trabajo_seq'::regclass);


--
-- Name: valoraciones_recomendacion id; Type: DEFAULT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.valoraciones_recomendacion ALTER COLUMN id SET DEFAULT nextval('ia.valoraciones_recomendacion_id_seq'::regclass);


--
-- Name: actividades id; Type: DEFAULT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.actividades ALTER COLUMN id SET DEFAULT nextval('refuerzo.actividades_id_seq'::regclass);


--
-- Name: ejercicios id; Type: DEFAULT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.ejercicios ALTER COLUMN id SET DEFAULT nextval('refuerzo.ejercicios_id_seq'::regclass);


--
-- Name: historial id; Type: DEFAULT; Schema: reportes; Owner: -
--

ALTER TABLE ONLY reportes.historial ALTER COLUMN id SET DEFAULT nextval('reportes.historial_id_seq'::regclass);


--
-- Name: cursos_anio cursos_anio_id_curso_anio_key; Type: CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos_anio
    ADD CONSTRAINT cursos_anio_id_curso_anio_key UNIQUE (id_curso, anio);


--
-- Name: cursos_anio cursos_anio_pkey; Type: CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos_anio
    ADD CONSTRAINT cursos_anio_pkey PRIMARY KEY (id_curso_anio);


--
-- Name: cursos cursos_pkey; Type: CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos
    ADD CONSTRAINT cursos_pkey PRIMARY KEY (id_curso);


--
-- Name: docentes_cursos docentes_cursos_pkey; Type: CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.docentes_cursos
    ADD CONSTRAINT docentes_cursos_pkey PRIMARY KEY (id_curso_anio, id_usuario);


--
-- Name: instituciones instituciones_pkey; Type: CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.instituciones
    ADD CONSTRAINT instituciones_pkey PRIMARY KEY (id_institucion);


--
-- Name: matriculas matriculas_pkey; Type: CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.matriculas
    ADD CONSTRAINT matriculas_pkey PRIMARY KEY (id_matricula);


--
-- Name: desempeno_curso_eje desempeno_curso_eje_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_eje
    ADD CONSTRAINT desempeno_curso_eje_pkey PRIMARY KEY (id_resumen_curso, id_eje);


--
-- Name: desempeno_curso_oa desempeno_curso_oa_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_oa
    ADD CONSTRAINT desempeno_curso_oa_pkey PRIMARY KEY (id_resumen_curso, id_oa);


--
-- Name: desempeno_curso_pregunta desempeno_curso_pregunta_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_pregunta
    ADD CONSTRAINT desempeno_curso_pregunta_pkey PRIMARY KEY (id_resumen_curso, id_pregunta);


--
-- Name: desempeno_estudiante_eje desempeno_estudiante_eje_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_estudiante_eje
    ADD CONSTRAINT desempeno_estudiante_eje_pkey PRIMARY KEY (id_resumen, id_eje);


--
-- Name: desempeno_estudiante_oa desempeno_estudiante_oa_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_estudiante_oa
    ADD CONSTRAINT desempeno_estudiante_oa_pkey PRIMARY KEY (id_resumen, id_oa);


--
-- Name: explicaciones_pregunta explicaciones_pregunta_id_pregunta_version_key; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.explicaciones_pregunta
    ADD CONSTRAINT explicaciones_pregunta_id_pregunta_version_key UNIQUE (id_pregunta, version);


--
-- Name: explicaciones_pregunta explicaciones_pregunta_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.explicaciones_pregunta
    ADD CONSTRAINT explicaciones_pregunta_pkey PRIMARY KEY (id);


--
-- Name: historial_snapshots historial_snapshots_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.historial_snapshots
    ADD CONSTRAINT historial_snapshots_pkey PRIMARY KEY (id);


--
-- Name: respaldo_correccion_clave respaldo_correccion_clave_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respaldo_correccion_clave
    ADD CONSTRAINT respaldo_correccion_clave_pkey PRIMARY KEY (id);


--
-- Name: respuesta_estudiante_pregunta respuesta_estudiante_pregunta_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respuesta_estudiante_pregunta
    ADD CONSTRAINT respuesta_estudiante_pregunta_pkey PRIMARY KEY (id_resumen, id_pregunta);


--
-- Name: resumen_curso resumen_curso_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_curso
    ADD CONSTRAINT resumen_curso_pkey PRIMARY KEY (id_resumen_curso);


--
-- Name: resumen_estudiante resumen_estudiante_id_participacion_key; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_estudiante
    ADD CONSTRAINT resumen_estudiante_id_participacion_key UNIQUE (id_participacion);


--
-- Name: resumen_estudiante resumen_estudiante_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_estudiante
    ADD CONSTRAINT resumen_estudiante_pkey PRIMARY KEY (id_resumen);


--
-- Name: snapshots_sesion snapshots_sesion_id_sesion_key; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.snapshots_sesion
    ADD CONSTRAINT snapshots_sesion_id_sesion_key UNIQUE (id_sesion);


--
-- Name: snapshots_sesion snapshots_sesion_pkey; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.snapshots_sesion
    ADD CONSTRAINT snapshots_sesion_pkey PRIMARY KEY (id_snapshot);


--
-- Name: resumen_curso uq_resumen_curso_snapshot_modo; Type: CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_curso
    ADD CONSTRAINT uq_resumen_curso_snapshot_modo UNIQUE (id_snapshot, incluye_no_finalizados);


--
-- Name: roles roles_nombre_rol_key; Type: CONSTRAINT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.roles
    ADD CONSTRAINT roles_nombre_rol_key UNIQUE (nombre);


--
-- Name: roles roles_pkey; Type: CONSTRAINT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.roles
    ADD CONSTRAINT roles_pkey PRIMARY KEY (id_rol);


--
-- Name: usuarios usuarios_email_key; Type: CONSTRAINT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.usuarios
    ADD CONSTRAINT usuarios_email_key UNIQUE (email);


--
-- Name: usuarios usuarios_pkey; Type: CONSTRAINT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.usuarios
    ADD CONSTRAINT usuarios_pkey PRIMARY KEY (id_usuario);


--
-- Name: actividad_preguntas actividad_preguntas_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.actividad_preguntas
    ADD CONSTRAINT actividad_preguntas_pkey PRIMARY KEY (id_actividad, id_pregunta);


--
-- Name: actividades actividades_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.actividades
    ADD CONSTRAINT actividades_pkey PRIMARY KEY (id_actividad);


--
-- Name: alternativas alternativas_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.alternativas
    ADD CONSTRAINT alternativas_pkey PRIMARY KEY (id_alternativa);


--
-- Name: ejes_tematicos ejes_tematicos_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.ejes_tematicos
    ADD CONSTRAINT ejes_tematicos_pkey PRIMARY KEY (id_eje);


--
-- Name: estados_sesion estados_sesion_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.estados_sesion
    ADD CONSTRAINT estados_sesion_pkey PRIMARY KEY (id_estados_sesion);


--
-- Name: intentos_pregunta intentos_pregunta_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.intentos_pregunta
    ADD CONSTRAINT intentos_pregunta_pkey PRIMARY KEY (id_intento);


--
-- Name: objetivos_aprendizaje objetivos_aprendizaje_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.objetivos_aprendizaje
    ADD CONSTRAINT objetivos_aprendizaje_pkey PRIMARY KEY (id_oa);


--
-- Name: participaciones participaciones_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.participaciones
    ADD CONSTRAINT participaciones_pkey PRIMARY KEY (id_participacion);


--
-- Name: pregunta_alternativa pregunta_alternativa_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_alternativa
    ADD CONSTRAINT pregunta_alternativa_pkey PRIMARY KEY (id_pregunta, id_alternativa);


--
-- Name: pregunta_eje pregunta_eje_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_eje
    ADD CONSTRAINT pregunta_eje_pkey PRIMARY KEY (id_pregunta, id_eje);


--
-- Name: pregunta_oa pregunta_oa_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_oa
    ADD CONSTRAINT pregunta_oa_pkey PRIMARY KEY (id_pregunta, id_oa);


--
-- Name: preguntas preguntas_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.preguntas
    ADD CONSTRAINT preguntas_pkey PRIMARY KEY (id_pregunta);


--
-- Name: resultados_pregunta resultados_pregunta_id_participacion_id_pregunta_key; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.resultados_pregunta
    ADD CONSTRAINT resultados_pregunta_id_participacion_id_pregunta_key UNIQUE (id_participacion, id_pregunta);


--
-- Name: resultados_pregunta resultados_pregunta_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.resultados_pregunta
    ADD CONSTRAINT resultados_pregunta_pkey PRIMARY KEY (id_resultado);


--
-- Name: sesiones sesiones_codigo_sesion_key; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.sesiones
    ADD CONSTRAINT sesiones_codigo_sesion_key UNIQUE (codigo_sesion);


--
-- Name: sesiones sesiones_pkey; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.sesiones
    ADD CONSTRAINT sesiones_pkey PRIMARY KEY (id_sesion);


--
-- Name: participaciones uq_participacion_sesion_usuario; Type: CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.participaciones
    ADD CONSTRAINT uq_participacion_sesion_usuario UNIQUE (id_sesion, id_usuario);


--
-- Name: asignaciones_contextualizacion asignaciones_contextualizacion_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT asignaciones_contextualizacion_pkey PRIMARY KEY (id_asignacion);


--
-- Name: categorias_interes categorias_interes_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.categorias_interes
    ADD CONSTRAINT categorias_interes_pkey PRIMARY KEY (id_categoria);


--
-- Name: contextualizacion_alternativas contextualizacion_alternativas_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizacion_alternativas
    ADD CONSTRAINT contextualizacion_alternativas_pkey PRIMARY KEY (id_ctx_alt);


--
-- Name: contextualizaciones contextualizaciones_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizaciones
    ADD CONSTRAINT contextualizaciones_pkey PRIMARY KEY (id_contextualizacion);


--
-- Name: detalles_interes detalles_interes_nombre_detalle_id_categoria_key; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.detalles_interes
    ADD CONSTRAINT detalles_interes_nombre_detalle_id_categoria_key UNIQUE (nombre_detalle, id_categoria);


--
-- Name: detalles_interes detalles_interes_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.detalles_interes
    ADD CONSTRAINT detalles_interes_pkey PRIMARY KEY (id_detalle);


--
-- Name: perfil_detalles perfil_detalles_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfil_detalles
    ADD CONSTRAINT perfil_detalles_pkey PRIMARY KEY (id_perfil, id_detalle);


--
-- Name: perfiles_interes perfiles_interes_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfiles_interes
    ADD CONSTRAINT perfiles_interes_pkey PRIMARY KEY (id_perfil);


--
-- Name: prompts_contextualizacion prompts_contextualizacion_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.prompts_contextualizacion
    ADD CONSTRAINT prompts_contextualizacion_pkey PRIMARY KEY (id_prompt);


--
-- Name: recomendaciones_ia recomendaciones_ia_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.recomendaciones_ia
    ADD CONSTRAINT recomendaciones_ia_pkey PRIMARY KEY (id);


--
-- Name: registro_costos_actividad registro_costos_actividad_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT registro_costos_actividad_pkey PRIMARY KEY (id_registro_costo);


--
-- Name: trabajos_contextualizacion trabajos_contextualizacion_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_contextualizacion
    ADD CONSTRAINT trabajos_contextualizacion_pkey PRIMARY KEY (id_trabajo);


--
-- Name: trabajos_recomendaciones trabajos_recomendaciones_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_recomendaciones
    ADD CONSTRAINT trabajos_recomendaciones_pkey PRIMARY KEY (id_trabajo);


--
-- Name: asignaciones_contextualizacion uq_asig_sesion_usr_preg; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT uq_asig_sesion_usr_preg UNIQUE (id_sesion, id_usuario, id_pregunta);


--
-- Name: valoraciones_recomendacion uq_valoracion_reco_gen_item_usuario; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.valoraciones_recomendacion
    ADD CONSTRAINT uq_valoracion_reco_gen_item_usuario UNIQUE (id_recomendacion, generacion, indice_item, id_usuario);


--
-- Name: valoraciones_recomendacion valoraciones_recomendacion_pkey; Type: CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.valoraciones_recomendacion
    ADD CONSTRAINT valoraciones_recomendacion_pkey PRIMARY KEY (id);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: actividades actividades_pkey; Type: CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.actividades
    ADD CONSTRAINT actividades_pkey PRIMARY KEY (id);


--
-- Name: ejercicios ejercicios_pkey; Type: CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.ejercicios
    ADD CONSTRAINT ejercicios_pkey PRIMARY KEY (id);


--
-- Name: ejercicios uq_ejercicio_numero; Type: CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.ejercicios
    ADD CONSTRAINT uq_ejercicio_numero UNIQUE (id_actividad, numero);


--
-- Name: historial historial_pkey; Type: CONSTRAINT; Schema: reportes; Owner: -
--

ALTER TABLE ONLY reportes.historial
    ADD CONSTRAINT historial_pkey PRIMARY KEY (id);


--
-- Name: ix_historial_snapshots_sesion; Type: INDEX; Schema: analitica; Owner: -
--

CREATE INDEX ix_historial_snapshots_sesion ON analitica.historial_snapshots USING btree (id_sesion);


--
-- Name: ix_resumen_est_snapshot; Type: INDEX; Schema: analitica; Owner: -
--

CREATE INDEX ix_resumen_est_snapshot ON analitica.resumen_estudiante USING btree (id_snapshot);


--
-- Name: ix_resumen_est_usuario; Type: INDEX; Schema: analitica; Owner: -
--

CREATE INDEX ix_resumen_est_usuario ON analitica.resumen_estudiante USING btree (id_usuario);


--
-- Name: ux_usuarios_numero_estudiante; Type: INDEX; Schema: auth; Owner: -
--

CREATE UNIQUE INDEX ux_usuarios_numero_estudiante ON auth.usuarios USING btree (numero_estudiante);


--
-- Name: idx_asig_ctx_sesion_usr; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_asig_ctx_sesion_usr ON ia.asignaciones_contextualizacion USING btree (id_sesion, id_usuario);


--
-- Name: idx_costos_usuario; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_costos_usuario ON ia.registro_costos_actividad USING btree (id_usuario);


--
-- Name: idx_ctx_act_preg_cat_tipo; Type: INDEX; Schema: ia; Owner: -
--

CREATE UNIQUE INDEX idx_ctx_act_preg_cat_tipo ON ia.contextualizaciones USING btree (id_actividad, id_pregunta, id_categoria, tipo_detalle);


--
-- Name: idx_ctx_alt_ctx_alt; Type: INDEX; Schema: ia; Owner: -
--

CREATE UNIQUE INDEX idx_ctx_alt_ctx_alt ON ia.contextualizacion_alternativas USING btree (id_contextualizacion, id_alternativa);


--
-- Name: idx_reg_costo_sesion_act; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_reg_costo_sesion_act ON ia.registro_costos_actividad USING btree (id_sesion, id_actividad);


--
-- Name: idx_trabajo_ctx_usuario; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_trabajo_ctx_usuario ON ia.trabajos_contextualizacion USING btree (id_usuario);


--
-- Name: idx_trabajo_reco_usuario; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_trabajo_reco_usuario ON ia.trabajos_recomendaciones USING btree (id_usuario);


--
-- Name: idx_trabajos_ctx_sesion; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_trabajos_ctx_sesion ON ia.trabajos_contextualizacion USING btree (id_sesion);


--
-- Name: idx_trabajos_reco_sesion; Type: INDEX; Schema: ia; Owner: -
--

CREATE INDEX idx_trabajos_reco_sesion ON ia.trabajos_recomendaciones USING btree (id_sesion);


--
-- Name: uq_ctx_global_por_pregunta; Type: INDEX; Schema: ia; Owner: -
--

CREATE UNIQUE INDEX uq_ctx_global_por_pregunta ON ia.contextualizaciones USING btree (id_actividad, id_pregunta) WHERE (id_categoria IS NULL);


--
-- Name: uq_reco_ia_sesion_usuario; Type: INDEX; Schema: ia; Owner: -
--

CREATE UNIQUE INDEX uq_reco_ia_sesion_usuario ON ia.recomendaciones_ia USING btree (id_sesion, COALESCE(id_usuario, 0));


--
-- Name: idx_refuerzo_sesion_origen; Type: INDEX; Schema: refuerzo; Owner: -
--

CREATE INDEX idx_refuerzo_sesion_origen ON refuerzo.actividades USING btree (id_sesion_origen);


--
-- Name: idx_refuerzo_usuario; Type: INDEX; Schema: refuerzo; Owner: -
--

CREATE INDEX idx_refuerzo_usuario ON refuerzo.actividades USING btree (id_usuario);


--
-- Name: idx_reportes_historial_docente; Type: INDEX; Schema: reportes; Owner: -
--

CREATE INDEX idx_reportes_historial_docente ON reportes.historial USING btree (id_docente, creado_en);


--
-- Name: cursos_anio cursos_anio_id_curso_fkey; Type: FK CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos_anio
    ADD CONSTRAINT cursos_anio_id_curso_fkey FOREIGN KEY (id_curso) REFERENCES academico.cursos(id_curso);


--
-- Name: cursos cursos_id_institucion_fkey; Type: FK CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.cursos
    ADD CONSTRAINT cursos_id_institucion_fkey FOREIGN KEY (id_institucion) REFERENCES academico.instituciones(id_institucion);


--
-- Name: docentes_cursos docentes_cursos_id_curso_anio_fkey; Type: FK CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.docentes_cursos
    ADD CONSTRAINT docentes_cursos_id_curso_anio_fkey FOREIGN KEY (id_curso_anio) REFERENCES academico.cursos_anio(id_curso_anio);


--
-- Name: docentes_cursos docentes_cursos_id_usuario_fkey; Type: FK CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.docentes_cursos
    ADD CONSTRAINT docentes_cursos_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario);


--
-- Name: matriculas matriculas_id_curso_anio_fkey; Type: FK CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.matriculas
    ADD CONSTRAINT matriculas_id_curso_anio_fkey FOREIGN KEY (id_curso_anio) REFERENCES academico.cursos_anio(id_curso_anio);


--
-- Name: matriculas matriculas_id_usuario_fkey; Type: FK CONSTRAINT; Schema: academico; Owner: -
--

ALTER TABLE ONLY academico.matriculas
    ADD CONSTRAINT matriculas_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario);


--
-- Name: desempeno_curso_eje desempeno_curso_eje_id_eje_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_eje
    ADD CONSTRAINT desempeno_curso_eje_id_eje_fkey FOREIGN KEY (id_eje) REFERENCES evaluacion.ejes_tematicos(id_eje);


--
-- Name: desempeno_curso_eje desempeno_curso_eje_id_resumen_curso_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_eje
    ADD CONSTRAINT desempeno_curso_eje_id_resumen_curso_fkey FOREIGN KEY (id_resumen_curso) REFERENCES analitica.resumen_curso(id_resumen_curso) ON DELETE CASCADE;


--
-- Name: desempeno_curso_oa desempeno_curso_oa_id_oa_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_oa
    ADD CONSTRAINT desempeno_curso_oa_id_oa_fkey FOREIGN KEY (id_oa) REFERENCES evaluacion.objetivos_aprendizaje(id_oa);


--
-- Name: desempeno_curso_oa desempeno_curso_oa_id_resumen_curso_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_oa
    ADD CONSTRAINT desempeno_curso_oa_id_resumen_curso_fkey FOREIGN KEY (id_resumen_curso) REFERENCES analitica.resumen_curso(id_resumen_curso) ON DELETE CASCADE;


--
-- Name: desempeno_curso_pregunta desempeno_curso_pregunta_id_distractor_mas_frecuente_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_pregunta
    ADD CONSTRAINT desempeno_curso_pregunta_id_distractor_mas_frecuente_fkey FOREIGN KEY (id_distractor_mas_frecuente) REFERENCES evaluacion.alternativas(id_alternativa);


--
-- Name: desempeno_curso_pregunta desempeno_curso_pregunta_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_pregunta
    ADD CONSTRAINT desempeno_curso_pregunta_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: desempeno_curso_pregunta desempeno_curso_pregunta_id_resumen_curso_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_curso_pregunta
    ADD CONSTRAINT desempeno_curso_pregunta_id_resumen_curso_fkey FOREIGN KEY (id_resumen_curso) REFERENCES analitica.resumen_curso(id_resumen_curso) ON DELETE CASCADE;


--
-- Name: desempeno_estudiante_eje desempeno_estudiante_eje_id_eje_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_estudiante_eje
    ADD CONSTRAINT desempeno_estudiante_eje_id_eje_fkey FOREIGN KEY (id_eje) REFERENCES evaluacion.ejes_tematicos(id_eje);


--
-- Name: desempeno_estudiante_eje desempeno_estudiante_eje_id_resumen_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_estudiante_eje
    ADD CONSTRAINT desempeno_estudiante_eje_id_resumen_fkey FOREIGN KEY (id_resumen) REFERENCES analitica.resumen_estudiante(id_resumen) ON DELETE CASCADE;


--
-- Name: desempeno_estudiante_oa desempeno_estudiante_oa_id_oa_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_estudiante_oa
    ADD CONSTRAINT desempeno_estudiante_oa_id_oa_fkey FOREIGN KEY (id_oa) REFERENCES evaluacion.objetivos_aprendizaje(id_oa);


--
-- Name: desempeno_estudiante_oa desempeno_estudiante_oa_id_resumen_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.desempeno_estudiante_oa
    ADD CONSTRAINT desempeno_estudiante_oa_id_resumen_fkey FOREIGN KEY (id_resumen) REFERENCES analitica.resumen_estudiante(id_resumen) ON DELETE CASCADE;


--
-- Name: explicaciones_pregunta explicaciones_pregunta_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.explicaciones_pregunta
    ADD CONSTRAINT explicaciones_pregunta_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: explicaciones_pregunta explicaciones_pregunta_validada_por_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.explicaciones_pregunta
    ADD CONSTRAINT explicaciones_pregunta_validada_por_fkey FOREIGN KEY (validada_por) REFERENCES auth.usuarios(id_usuario);


--
-- Name: respuesta_estudiante_pregunta respuesta_estudiante_pregunta_id_alternativa_correcta_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respuesta_estudiante_pregunta
    ADD CONSTRAINT respuesta_estudiante_pregunta_id_alternativa_correcta_fkey FOREIGN KEY (id_alternativa_correcta) REFERENCES evaluacion.alternativas(id_alternativa);


--
-- Name: respuesta_estudiante_pregunta respuesta_estudiante_pregunta_id_alternativa_marcada_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respuesta_estudiante_pregunta
    ADD CONSTRAINT respuesta_estudiante_pregunta_id_alternativa_marcada_fkey FOREIGN KEY (id_alternativa_marcada) REFERENCES evaluacion.alternativas(id_alternativa);


--
-- Name: respuesta_estudiante_pregunta respuesta_estudiante_pregunta_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respuesta_estudiante_pregunta
    ADD CONSTRAINT respuesta_estudiante_pregunta_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: respuesta_estudiante_pregunta respuesta_estudiante_pregunta_id_resumen_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.respuesta_estudiante_pregunta
    ADD CONSTRAINT respuesta_estudiante_pregunta_id_resumen_fkey FOREIGN KEY (id_resumen) REFERENCES analitica.resumen_estudiante(id_resumen) ON DELETE CASCADE;


--
-- Name: resumen_curso resumen_curso_id_snapshot_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_curso
    ADD CONSTRAINT resumen_curso_id_snapshot_fkey FOREIGN KEY (id_snapshot) REFERENCES analitica.snapshots_sesion(id_snapshot) ON DELETE CASCADE;


--
-- Name: resumen_estudiante resumen_estudiante_id_participacion_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_estudiante
    ADD CONSTRAINT resumen_estudiante_id_participacion_fkey FOREIGN KEY (id_participacion) REFERENCES evaluacion.participaciones(id_participacion) ON DELETE CASCADE;


--
-- Name: resumen_estudiante resumen_estudiante_id_snapshot_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_estudiante
    ADD CONSTRAINT resumen_estudiante_id_snapshot_fkey FOREIGN KEY (id_snapshot) REFERENCES analitica.snapshots_sesion(id_snapshot) ON DELETE CASCADE;


--
-- Name: resumen_estudiante resumen_estudiante_id_usuario_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.resumen_estudiante
    ADD CONSTRAINT resumen_estudiante_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario);


--
-- Name: snapshots_sesion snapshots_sesion_id_actividad_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.snapshots_sesion
    ADD CONSTRAINT snapshots_sesion_id_actividad_fkey FOREIGN KEY (id_actividad) REFERENCES evaluacion.actividades(id_actividad);


--
-- Name: snapshots_sesion snapshots_sesion_id_curso_anio_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.snapshots_sesion
    ADD CONSTRAINT snapshots_sesion_id_curso_anio_fkey FOREIGN KEY (id_curso_anio) REFERENCES academico.cursos_anio(id_curso_anio);


--
-- Name: snapshots_sesion snapshots_sesion_id_sesion_fkey; Type: FK CONSTRAINT; Schema: analitica; Owner: -
--

ALTER TABLE ONLY analitica.snapshots_sesion
    ADD CONSTRAINT snapshots_sesion_id_sesion_fkey FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: usuarios usuarios_id_rol_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: -
--

ALTER TABLE ONLY auth.usuarios
    ADD CONSTRAINT usuarios_id_rol_fkey FOREIGN KEY (id_rol) REFERENCES auth.roles(id_rol);


--
-- Name: actividad_preguntas actividad_preguntas_id_actividad_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.actividad_preguntas
    ADD CONSTRAINT actividad_preguntas_id_actividad_fkey FOREIGN KEY (id_actividad) REFERENCES evaluacion.actividades(id_actividad);


--
-- Name: actividad_preguntas actividad_preguntas_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.actividad_preguntas
    ADD CONSTRAINT actividad_preguntas_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: actividades actividades_creada_por_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.actividades
    ADD CONSTRAINT actividades_creada_por_fkey FOREIGN KEY (creada_por) REFERENCES auth.usuarios(id_usuario);


--
-- Name: objetivos_aprendizaje fk_objetivos_aprendizaje_id_eje; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.objetivos_aprendizaje
    ADD CONSTRAINT fk_objetivos_aprendizaje_id_eje FOREIGN KEY (id_eje) REFERENCES evaluacion.ejes_tematicos(id_eje) ON DELETE RESTRICT;


--
-- Name: intentos_pregunta intentos_pregunta_id_alternativa_seleccionada_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.intentos_pregunta
    ADD CONSTRAINT intentos_pregunta_id_alternativa_seleccionada_fkey FOREIGN KEY (id_alternativa_seleccionada) REFERENCES evaluacion.alternativas(id_alternativa);


--
-- Name: intentos_pregunta intentos_pregunta_id_participacion_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.intentos_pregunta
    ADD CONSTRAINT intentos_pregunta_id_participacion_fkey FOREIGN KEY (id_participacion) REFERENCES evaluacion.participaciones(id_participacion);


--
-- Name: intentos_pregunta intentos_pregunta_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.intentos_pregunta
    ADD CONSTRAINT intentos_pregunta_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: participaciones participaciones_id_sesion_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.participaciones
    ADD CONSTRAINT participaciones_id_sesion_fkey FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion);


--
-- Name: participaciones participaciones_id_usuario_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.participaciones
    ADD CONSTRAINT participaciones_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario);


--
-- Name: pregunta_alternativa pregunta_alternativa_id_alternativa_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_alternativa
    ADD CONSTRAINT pregunta_alternativa_id_alternativa_fkey FOREIGN KEY (id_alternativa) REFERENCES evaluacion.alternativas(id_alternativa);


--
-- Name: pregunta_alternativa pregunta_alternativa_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_alternativa
    ADD CONSTRAINT pregunta_alternativa_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: pregunta_alternativa pregunta_alternativa_nota_error_autor_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_alternativa
    ADD CONSTRAINT pregunta_alternativa_nota_error_autor_fkey FOREIGN KEY (nota_error_autor) REFERENCES auth.usuarios(id_usuario) ON DELETE SET NULL;


--
-- Name: pregunta_eje pregunta_eje_id_eje_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_eje
    ADD CONSTRAINT pregunta_eje_id_eje_fkey FOREIGN KEY (id_eje) REFERENCES evaluacion.ejes_tematicos(id_eje);


--
-- Name: pregunta_eje pregunta_eje_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_eje
    ADD CONSTRAINT pregunta_eje_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: pregunta_oa pregunta_oa_id_oa_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_oa
    ADD CONSTRAINT pregunta_oa_id_oa_fkey FOREIGN KEY (id_oa) REFERENCES evaluacion.objetivos_aprendizaje(id_oa);


--
-- Name: pregunta_oa pregunta_oa_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.pregunta_oa
    ADD CONSTRAINT pregunta_oa_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: preguntas preguntas_creada_por_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.preguntas
    ADD CONSTRAINT preguntas_creada_por_fkey FOREIGN KEY (creada_por) REFERENCES auth.usuarios(id_usuario);


--
-- Name: resultados_pregunta resultados_pregunta_id_alternativa_final_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.resultados_pregunta
    ADD CONSTRAINT resultados_pregunta_id_alternativa_final_fkey FOREIGN KEY (id_alternativa_final) REFERENCES evaluacion.alternativas(id_alternativa);


--
-- Name: resultados_pregunta resultados_pregunta_id_participacion_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.resultados_pregunta
    ADD CONSTRAINT resultados_pregunta_id_participacion_fkey FOREIGN KEY (id_participacion) REFERENCES evaluacion.participaciones(id_participacion);


--
-- Name: resultados_pregunta resultados_pregunta_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.resultados_pregunta
    ADD CONSTRAINT resultados_pregunta_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: sesiones sesiones_id_actividad_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.sesiones
    ADD CONSTRAINT sesiones_id_actividad_fkey FOREIGN KEY (id_actividad) REFERENCES evaluacion.actividades(id_actividad);


--
-- Name: sesiones sesiones_id_curso_anio_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.sesiones
    ADD CONSTRAINT sesiones_id_curso_anio_fkey FOREIGN KEY (id_curso_anio) REFERENCES academico.cursos_anio(id_curso_anio);


--
-- Name: sesiones sesiones_id_docente_fkey; Type: FK CONSTRAINT; Schema: evaluacion; Owner: -
--

ALTER TABLE ONLY evaluacion.sesiones
    ADD CONSTRAINT sesiones_id_docente_fkey FOREIGN KEY (id_docente) REFERENCES auth.usuarios(id_usuario);


--
-- Name: contextualizaciones contextualizaciones_id_categoria_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizaciones
    ADD CONSTRAINT contextualizaciones_id_categoria_fkey FOREIGN KEY (id_categoria) REFERENCES ia.categorias_interes(id_categoria);


--
-- Name: contextualizaciones contextualizaciones_id_pregunta_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizaciones
    ADD CONSTRAINT contextualizaciones_id_pregunta_fkey FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta);


--
-- Name: contextualizaciones contextualizaciones_id_prompt_usado_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizaciones
    ADD CONSTRAINT contextualizaciones_id_prompt_usado_fkey FOREIGN KEY (id_prompt_usado) REFERENCES ia.prompts_contextualizacion(id_prompt);


--
-- Name: detalles_interes detalles_interes_id_categoria_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.detalles_interes
    ADD CONSTRAINT detalles_interes_id_categoria_fkey FOREIGN KEY (id_categoria) REFERENCES ia.categorias_interes(id_categoria);


--
-- Name: asignaciones_contextualizacion fk_asig_ctx_categoria; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT fk_asig_ctx_categoria FOREIGN KEY (id_categoria) REFERENCES ia.categorias_interes(id_categoria) ON DELETE SET NULL;


--
-- Name: asignaciones_contextualizacion fk_asig_ctx_contextualizacion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT fk_asig_ctx_contextualizacion FOREIGN KEY (id_contextualizacion) REFERENCES ia.contextualizaciones(id_contextualizacion) ON DELETE SET NULL;


--
-- Name: asignaciones_contextualizacion fk_asig_ctx_detalle; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT fk_asig_ctx_detalle FOREIGN KEY (id_detalle) REFERENCES ia.detalles_interes(id_detalle) ON DELETE SET NULL;


--
-- Name: asignaciones_contextualizacion fk_asig_ctx_pregunta; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT fk_asig_ctx_pregunta FOREIGN KEY (id_pregunta) REFERENCES evaluacion.preguntas(id_pregunta) ON DELETE CASCADE;


--
-- Name: asignaciones_contextualizacion fk_asig_ctx_sesion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT fk_asig_ctx_sesion FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: asignaciones_contextualizacion fk_asig_ctx_usuario; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.asignaciones_contextualizacion
    ADD CONSTRAINT fk_asig_ctx_usuario FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE CASCADE;


--
-- Name: contextualizaciones fk_contextualizaciones_actividad; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizaciones
    ADD CONSTRAINT fk_contextualizaciones_actividad FOREIGN KEY (id_actividad) REFERENCES evaluacion.actividades(id_actividad) ON DELETE CASCADE;


--
-- Name: registro_costos_actividad fk_costos_refuerzo; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT fk_costos_refuerzo FOREIGN KEY (id_actividad_refuerzo) REFERENCES refuerzo.actividades(id) ON DELETE SET NULL;


--
-- Name: registro_costos_actividad fk_costos_trabajo_reco; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT fk_costos_trabajo_reco FOREIGN KEY (id_trabajo_recomendaciones) REFERENCES ia.trabajos_recomendaciones(id_trabajo) ON DELETE SET NULL;


--
-- Name: registro_costos_actividad fk_costos_usuario; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT fk_costos_usuario FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE SET NULL;


--
-- Name: contextualizacion_alternativas fk_ctx_alt_alternativa; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizacion_alternativas
    ADD CONSTRAINT fk_ctx_alt_alternativa FOREIGN KEY (id_alternativa) REFERENCES evaluacion.alternativas(id_alternativa) ON DELETE CASCADE;


--
-- Name: contextualizacion_alternativas fk_ctx_alt_contextualizacion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.contextualizacion_alternativas
    ADD CONSTRAINT fk_ctx_alt_contextualizacion FOREIGN KEY (id_contextualizacion) REFERENCES ia.contextualizaciones(id_contextualizacion) ON DELETE CASCADE;


--
-- Name: recomendaciones_ia fk_reco_ia_sesion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.recomendaciones_ia
    ADD CONSTRAINT fk_reco_ia_sesion FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: recomendaciones_ia fk_reco_ia_trabajo; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.recomendaciones_ia
    ADD CONSTRAINT fk_reco_ia_trabajo FOREIGN KEY (id_trabajo) REFERENCES ia.trabajos_recomendaciones(id_trabajo) ON DELETE SET NULL;


--
-- Name: recomendaciones_ia fk_reco_ia_usuario; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.recomendaciones_ia
    ADD CONSTRAINT fk_reco_ia_usuario FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE CASCADE;


--
-- Name: registro_costos_actividad fk_reg_costo_actividad; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT fk_reg_costo_actividad FOREIGN KEY (id_actividad) REFERENCES evaluacion.actividades(id_actividad) ON DELETE CASCADE;


--
-- Name: registro_costos_actividad fk_reg_costo_sesion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT fk_reg_costo_sesion FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: registro_costos_actividad fk_reg_costo_trabajo; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.registro_costos_actividad
    ADD CONSTRAINT fk_reg_costo_trabajo FOREIGN KEY (id_trabajo) REFERENCES ia.trabajos_contextualizacion(id_trabajo) ON DELETE SET NULL;


--
-- Name: trabajos_contextualizacion fk_trabajo_ctx_actividad; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_contextualizacion
    ADD CONSTRAINT fk_trabajo_ctx_actividad FOREIGN KEY (id_actividad) REFERENCES evaluacion.actividades(id_actividad) ON DELETE CASCADE;


--
-- Name: trabajos_contextualizacion fk_trabajo_ctx_sesion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_contextualizacion
    ADD CONSTRAINT fk_trabajo_ctx_sesion FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: trabajos_contextualizacion fk_trabajo_ctx_usuario; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_contextualizacion
    ADD CONSTRAINT fk_trabajo_ctx_usuario FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE SET NULL;


--
-- Name: trabajos_recomendaciones fk_trabajo_reco_sesion; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_recomendaciones
    ADD CONSTRAINT fk_trabajo_reco_sesion FOREIGN KEY (id_sesion) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE CASCADE;


--
-- Name: trabajos_recomendaciones fk_trabajo_reco_usuario; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.trabajos_recomendaciones
    ADD CONSTRAINT fk_trabajo_reco_usuario FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE SET NULL;


--
-- Name: perfil_detalles perfil_detalles_id_detalle_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfil_detalles
    ADD CONSTRAINT perfil_detalles_id_detalle_fkey FOREIGN KEY (id_detalle) REFERENCES ia.detalles_interes(id_detalle);


--
-- Name: perfil_detalles perfil_detalles_id_perfil_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfil_detalles
    ADD CONSTRAINT perfil_detalles_id_perfil_fkey FOREIGN KEY (id_perfil) REFERENCES ia.perfiles_interes(id_perfil);


--
-- Name: perfiles_interes perfiles_interes_id_categoria_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfiles_interes
    ADD CONSTRAINT perfiles_interes_id_categoria_fkey FOREIGN KEY (id_categoria) REFERENCES ia.categorias_interes(id_categoria);


--
-- Name: perfiles_interes perfiles_interes_id_usuario_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.perfiles_interes
    ADD CONSTRAINT perfiles_interes_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario);


--
-- Name: valoraciones_recomendacion valoraciones_recomendacion_id_recomendacion_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.valoraciones_recomendacion
    ADD CONSTRAINT valoraciones_recomendacion_id_recomendacion_fkey FOREIGN KEY (id_recomendacion) REFERENCES ia.recomendaciones_ia(id) ON DELETE CASCADE;


--
-- Name: valoraciones_recomendacion valoraciones_recomendacion_id_usuario_fkey; Type: FK CONSTRAINT; Schema: ia; Owner: -
--

ALTER TABLE ONLY ia.valoraciones_recomendacion
    ADD CONSTRAINT valoraciones_recomendacion_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE CASCADE;


--
-- Name: ejercicios fk_ejercicio_actividad; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.ejercicios
    ADD CONSTRAINT fk_ejercicio_actividad FOREIGN KEY (id_actividad) REFERENCES refuerzo.actividades(id) ON DELETE CASCADE;


--
-- Name: ejercicios fk_ejercicio_oa; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.ejercicios
    ADD CONSTRAINT fk_ejercicio_oa FOREIGN KEY (id_oa) REFERENCES evaluacion.objetivos_aprendizaje(id_oa) ON DELETE SET NULL;


--
-- Name: ejercicios fk_ejercicio_pregunta; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.ejercicios
    ADD CONSTRAINT fk_ejercicio_pregunta FOREIGN KEY (id_pregunta_origen) REFERENCES evaluacion.preguntas(id_pregunta) ON DELETE SET NULL;


--
-- Name: actividades fk_refuerzo_actividad; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.actividades
    ADD CONSTRAINT fk_refuerzo_actividad FOREIGN KEY (id_actividad_origen) REFERENCES evaluacion.actividades(id_actividad) ON DELETE SET NULL;


--
-- Name: actividades fk_refuerzo_participacion; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.actividades
    ADD CONSTRAINT fk_refuerzo_participacion FOREIGN KEY (id_participacion_origen) REFERENCES evaluacion.participaciones(id_participacion) ON DELETE SET NULL;


--
-- Name: actividades fk_refuerzo_sesion; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.actividades
    ADD CONSTRAINT fk_refuerzo_sesion FOREIGN KEY (id_sesion_origen) REFERENCES evaluacion.sesiones(id_sesion) ON DELETE SET NULL;


--
-- Name: actividades fk_refuerzo_usuario; Type: FK CONSTRAINT; Schema: refuerzo; Owner: -
--

ALTER TABLE ONLY refuerzo.actividades
    ADD CONSTRAINT fk_refuerzo_usuario FOREIGN KEY (id_usuario) REFERENCES auth.usuarios(id_usuario) ON DELETE CASCADE;


--
-- Name: historial historial_id_docente_fkey; Type: FK CONSTRAINT; Schema: reportes; Owner: -
--

ALTER TABLE ONLY reportes.historial
    ADD CONSTRAINT historial_id_docente_fkey FOREIGN KEY (id_docente) REFERENCES auth.usuarios(id_usuario) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

