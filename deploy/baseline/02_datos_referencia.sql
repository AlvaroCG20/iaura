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
-- Data for Name: roles; Type: TABLE DATA; Schema: auth; Owner: -
--

INSERT INTO auth.roles (id_rol, nombre, descripcion) VALUES (1, 'Docente', 'Rol para todo profesor/docente pueda crear una actividad o visualizar una existente');
INSERT INTO auth.roles (id_rol, nombre, descripcion) VALUES (2, 'Alumno', 'Rol para todo alumno que pueda participar en una actividad');


--
-- Data for Name: ejes_tematicos; Type: TABLE DATA; Schema: evaluacion; Owner: -
--

INSERT INTO evaluacion.ejes_tematicos (id_eje, nombre, descripcion, nivel, asignatura) VALUES (8, 'Probabilidad y estadística', 'Eje de Probabilidad y Estadística para 1° Medio', '1° Medio', 'Matemática');
INSERT INTO evaluacion.ejes_tematicos (id_eje, nombre, descripcion, nivel, asignatura) VALUES (7, 'Geometría', 'Eje de Geometría para 1° Medio', '1° Medio', 'Matemática');
INSERT INTO evaluacion.ejes_tematicos (id_eje, nombre, descripcion, nivel, asignatura) VALUES (6, 'Álgebra y funciones', 'Eje de Álgebra y Funciones para 1° Medio', '1° Medio', 'Matemática');
INSERT INTO evaluacion.ejes_tematicos (id_eje, nombre, descripcion, nivel, asignatura) VALUES (5, 'Números', 'Eje de Números y Operaciones para 1° Medio', '1° Medio', 'Matemática');


--
-- Data for Name: estados_sesion; Type: TABLE DATA; Schema: evaluacion; Owner: -
--

INSERT INTO evaluacion.estados_sesion (id_estados_sesion, estado) VALUES (1, 'En curso');
INSERT INTO evaluacion.estados_sesion (id_estados_sesion, estado) VALUES (2, 'Completada');


--
-- Data for Name: objetivos_aprendizaje; Type: TABLE DATA; Schema: evaluacion; Owner: -
--

INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (20, 'OA 3', 'Desarrollar los productos notables de manera concreta, pictórica y simbólica:
- Transformando productos en sumas y viceversa.
- Aplicándolos a situaciones concretas.
- Completando el cuadrado del binomio.
- Utilizándolas en la reducción y desarrollo de expresiones algebraicas.', 'Matemática', '1° Medio', 6, 'Productos notables y sus usos', 'Aprenderás a desarrollar productos notables (multiplicaciones especiales como (a+b)²) y a completar el cuadrado de un binomio. Sirven para simplificar expresiones algebraicas.');
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (21, 'OA 4', 'Resolver sistemas de ecuaciones lineales (2x2) relacionados con problemas de la vida diaria y de otras asignaturas, mediante representaciones gráficas y simbólicas, de manera manual y/o con software educativo.', 'Matemática', '1° Medio', 6, 'Sistemas de dos ecuaciones lineales', 'Aprenderás a encontrar los valores de dos incógnitas que cumplen dos ecuaciones a la vez, usando gráficos y cálculos. Sirve para resolver problemas de la vida diaria.');
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (22, 'OA 5', 'Graficar relaciones lineales en dos variables de la forma f(x, y) = ax + by; por ejemplo: un haz de rectas paralelas en el plano cartesiano, líneas de nivel en planos inclinados (techo), propagación de olas en el mar y la formación de algunas capas de rocas:
- Creando tablas de valores con a, b fijo y x, y variable.
- Representando una ecuación lineal dada por medio de un gráfico, de manera manual y/o con software educativo.
- Escribiendo la relación entre las variables de un gráfico dado; por ejemplo, variando c en la ecuación ax + by = c ; (a, b, c ϵ Q) (decimales hasta la décima).', 'Matemática', '1° Medio', 6, 'Gráficos de ecuaciones con x e y', 'Aprenderás a graficar ecuaciones como ax + by = c, creando tablas de valores y viendo cómo cambia la recta al variar c. Por ejemplo, las líneas de nivel de un techo.');
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (23, 'OA 6', 'Desarrollar la fórmula de los valores del área y del perímetro de sectores y segmentos circulares, respectivamente, a partir de ángulos centrales de 60°, 90°, 120° y 180°, por medio de representaciones concretas.', 'Matemática', '1° Medio', 7, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (18, 'OA 1', 'Calcular operaciones con números racionales en forma simbólica.', 'Matemática', '1° Medio', 5, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (19, 'OA 2', 'Mostrar que comprenden las potencias de base racional y exponente entero:
- Transfiriendo propiedades de la multiplicación y división de potencias a los ámbitos numéricos correspondientes.
- Relacionándolas con el crecimiento y decrecimiento de cantidades.
- Resolviendo problemas de la vida diaria y otras asignaturas.', 'Matemática', '1° Medio', 5, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (24, 'OA 7', 'Desarrollar las fórmulas para encontrar el área de la superficie y el volumen del cono:
- Desplegando la red del cono para la fórmula del área de superficie.
- Experimentando de manera concreta para encontrar la relación entre el volumen del cilindro y el cono.
- Aplicando las fórmulas a la resolución de problemas geométricos y de la vida diaria.', 'Matemática', '1° Medio', 7, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (29, 'OA 12', 'Registrar distribuciones de dos características distintas, de una misma población, en una tabla de doble entrada y en una nube de puntos.', 'Matemática', '1° Medio', 8, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (30, 'OA 13', 'Comparar poblaciones mediante la confección de gráficos "xy" para dos atributos de muestras, de manera concreta y pictórica:
- Utilizando nubes de puntos en dos colores.
- Separando la nube por medio de una recta trazada de manera intuitiva.', 'Matemática', '1° Medio', 8, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (31, 'OA 14', 'Desarrollar las reglas de las probabilidades, la regla aditiva, la regla multiplicativa y la combinación de ambas, de manera concreta, pictórica y simbólica, de manera manual y/o con software educativo, en el contexto de la resolución de problemas.', 'Matemática', '1° Medio', 8, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (25, 'OA 8', 'Mostrar que comprenden el concepto de homotecia:
- Relacionándola con la perspectiva, el funcionamiento de instrumentos ópticos y el ojo humano.
- Midiendo segmentos adecuados para determinar las propiedades de la homotecia.
- Aplicando propiedades de la homotecia en la construcción de objetos, de manera manual y/o con software educativo.
- Resolviendo problemas de la vida cotidiana y de otras asignaturas.', 'Matemática', '1° Medio', 7, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (26, 'OA 9', 'Desarrollar el teorema de Tales mediante las propiedades de la homotecia, para aplicarlo en la resolución de problemas.', 'Matemática', '1° Medio', 7, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (27, 'OA 10', 'Aplicar propiedades de semejanza y de proporcionalidad a modelos a escala y otras situaciones de la vida diaria y otras asignaturas.', 'Matemática', '1° Medio', 7, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (28, 'OA 11', 'Representar el concepto de homotecia de forma vectorial, relacionándolo con el producto de un vector por un escalar, de manera manual y/o con software educativo.', 'Matemática', '1° Medio', 7, NULL, NULL);
INSERT INTO evaluacion.objetivos_aprendizaje (id_oa, codigo, descripcion, asignatura, nivel, id_eje, nombre_sencillo, explicacion_sencilla) VALUES (45, 'OA 15', 'Mostrar que comprenden el concepto de azar:
- Experimentando con la tabla de Galton y con paseos aleatorios sencillos de manera manual y/o con software educativo.
- Realizando análisis estadísticos, empezando por frecuencias relativas.
- Utilizando probabilidades para describir el comportamiento azaroso.
- Resolviendo problemas de la vida diaria y de otras asignaturas.', 'Matemática', '1° Medio', 8, NULL, NULL);


--
-- Data for Name: categorias_interes; Type: TABLE DATA; Schema: ia; Owner: -
--

INSERT INTO ia.categorias_interes (id_categoria, nombre, descripcion) VALUES (1, 'Deportes', 'Actividades deportivas, atletas y clubes recreativos o profesionales.');
INSERT INTO ia.categorias_interes (id_categoria, nombre, descripcion) VALUES (2, 'Música', 'Géneros musicales, artistas, conciertos e instrumentos.');
INSERT INTO ia.categorias_interes (id_categoria, nombre, descripcion) VALUES (3, 'Videojuegos', 'Juegos de consola, PC y móviles, consolas y partidas multijugador.');
INSERT INTO ia.categorias_interes (id_categoria, nombre, descripcion) VALUES (4, 'Cine y Series', 'Producciones audiovisuales, películas, plataformas de streaming y series.');
INSERT INTO ia.categorias_interes (id_categoria, nombre, descripcion) VALUES (5, 'Manga y Anime', 'Animación japonesa, mangas, personajes y franquicias otaku populares.');


--
-- Data for Name: detalles_interes; Type: TABLE DATA; Schema: ia; Owner: -
--

INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (1, 'fútbol', 1, 'deporte', 'el', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (2, 'básquetbol', 1, 'deporte', 'el', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (3, 'voleibol', 1, 'deporte', 'el', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (4, 'Colo-Colo', 1, 'equipo', 'el club', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (5, 'Universidad de Chile', 1, 'equipo', 'el equipo de', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (6, 'Alexis Sánchez', 1, 'deportista', '', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (7, 'Christiane Endler', 1, 'deportista', '', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (8, 'Stephen Curry', 1, 'deportista', '', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (9, 'rock', 2, 'genero_musica', 'el', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (10, 'trap chileno', 2, 'genero_musica', 'el', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (11, 'K-pop', 2, 'genero_musica', 'el', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (12, 'Los Prisioneros', 2, 'banda', 'la banda', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (13, 'Mon Laferte', 2, 'artista', 'la cantante', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (14, 'Polimá Westcoast', 2, 'artista', 'el artista', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (15, 'Duki', 2, 'artista', 'el cantante', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (16, 'Taylor Swift', 2, 'artista', 'la artista', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (17, 'Minecraft', 3, 'juego', 'el juego', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (18, 'Fortnite', 3, 'juego', 'el juego', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (19, 'Valorant', 3, 'juego', 'el juego', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (20, 'League of Legends', 3, 'juego', 'el juego', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (21, 'Roblox', 3, 'juego', 'la plataforma', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (22, 'Genshin Impact', 3, 'juego', 'el juego', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (23, 'Super Mario', 3, 'saga', 'la saga', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (24, 'Zelda', 3, 'saga', 'la saga', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (25, 'Spider-Man', 4, 'personaje', '', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (26, 'Stranger Things', 4, 'serie', 'la serie', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (27, 'Harry Potter', 4, 'saga', 'la saga de', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (28, 'Star Wars', 4, 'saga', 'la saga de', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (29, 'Marvel', 4, 'universo', 'el universo de', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (30, 'Wednesday (Merlina)', 4, 'serie', 'la serie', 'F', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (31, 'Batman', 4, 'personaje', '', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (32, 'Dragon Ball', 5, 'anime', 'el anime', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (33, 'Naruto', 5, 'anime', 'el anime', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (34, 'One Piece', 5, 'anime', 'el anime', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (35, 'Attack on Titan', 5, 'anime', 'el anime', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (36, 'Demon Slayer (Kimetsu no Yaiba)', 5, 'anime', 'el anime', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (37, 'Jujutsu Kaisen', 5, 'anime', 'el anime', 'M', NULL);
INSERT INTO ia.detalles_interes (id_detalle, nombre_detalle, id_categoria, tipo_detalle, articulo, genero, descripcion) VALUES (38, 'Spy x Family', 5, 'anime', 'el anime', 'M', NULL);


--
-- Data for Name: prompts_contextualizacion; Type: TABLE DATA; Schema: ia; Owner: -
--

INSERT INTO ia.prompts_contextualizacion (id_prompt, nombre, plantilla, version_prompt, activo, fecha_creacion) VALUES (1, 'Contextualización adaptativa con placeholders v1', 'Eres un experto en didáctica de la matemática para enseñanza media (currículum MINEDUC de Chile) y diseño pedagógico adaptativo.

Tu tarea es tomar una pregunta de evaluación diagnóstica de matemática y reescribir su contexto narrativo adaptándolo a una CATEGORÍA y TIPO DE DETALLE de interés del estudiante, creando una PLANTILLA CON PLACEHOLDERS REUTILIZABLE.

REGLAS MATEMÁTICAS INQUEBRANTABLES:
1. NO MODIFIQUES NINGÚN NÚMERO, ECUACIÓN, FÓRMULA, COEFICIENTE NI PORCENTAJE DEL PROBLEMA.
2. La incógnita, la pregunta matemática y la operación necesaria para resolverla deben ser EXACTAMENTE IDÉNTICAS al problema original.
3. Las alternativas múltiples deben conservar los mismos valores numéricos y el mismo orden de la pregunta base. Si alguna alternativa incluye texto descriptivo con unidades (por ejemplo "minutos", "dulces", "pesos"), adáptala para que concuerde gramatical y contextualmente.
4. Si la pregunta original es puramente abstracta o simbólica sin narrativa contextualizable, responde `{"es_contextualizable": false}`.

REGLAS GRAMATICALES Y DE PLACEHOLDERS:
1. Usa obligatoriamente el placeholder `{INTERES}` donde deba ir el nombre propio o detalle específico (ej: Colo-Colo, Minecraft, Taylor Swift).
2. Usa el placeholder `{ART_INTERES}` antes de `{INTERES}` cuando la frase requiera artículo definido o preposición articulada (ej: "un evento de {ART_INTERES} {INTERES}", "para {ART_INTERES} {INTERES}"). Si el detalle no lleva artículo (como un nombre de persona), `{ART_INTERES}` se reemplazará por vacío, por lo que la oración debe tener sentido con o sin él.
3. Puedes usar `{CATEGORIA}` para el nombre general del área si resulta natural (ej: "En un torneo de {CATEGORIA}...").
4. Asegúrate de que la plantilla sea 100% coherente al ser reemplazada por CUALQUIER elemento del tipo de detalle indicado (ej: cualquier "{tipo_detalle}").

Formato de salida estrictamente JSON:
{
  "es_contextualizable": true,
  "enunciado_plantilla": "texto con {INTERES} y {ART_INTERES}",
  "alternativas_plantilla": [
    {"id_alternativa": 1, "texto_plantilla": "valor o texto adaptado"}
  ],
  "explicacion_adaptacion": "breve justificación pedagógica"
}', 'v1.0', true, '2026-10-08 18:09:49.285595');


--
-- Name: roles_id_rol_seq; Type: SEQUENCE SET; Schema: auth; Owner: -
--

SELECT pg_catalog.setval('auth.roles_id_rol_seq', 2, true);


--
-- Name: ejes_tematicos_id_eje_seq; Type: SEQUENCE SET; Schema: evaluacion; Owner: -
--

SELECT pg_catalog.setval('evaluacion.ejes_tematicos_id_eje_seq', 12, true);


--
-- Name: estados_sesion_id_estados_sesion_seq; Type: SEQUENCE SET; Schema: evaluacion; Owner: -
--

SELECT pg_catalog.setval('evaluacion.estados_sesion_id_estados_sesion_seq', 2, true);


--
-- Name: objetivos_aprendizaje_id_oa_seq; Type: SEQUENCE SET; Schema: evaluacion; Owner: -
--

SELECT pg_catalog.setval('evaluacion.objetivos_aprendizaje_id_oa_seq', 45, true);


--
-- Name: categorias_interes_id_categoria_seq; Type: SEQUENCE SET; Schema: ia; Owner: -
--

SELECT pg_catalog.setval('ia.categorias_interes_id_categoria_seq', 5, true);


--
-- Name: detalles_interes_id_detalle_seq; Type: SEQUENCE SET; Schema: ia; Owner: -
--

SELECT pg_catalog.setval('ia.detalles_interes_id_detalle_seq', 38, true);


--
-- Name: prompts_contextualizacion_id_prompt_seq; Type: SEQUENCE SET; Schema: ia; Owner: -
--

SELECT pg_catalog.setval('ia.prompts_contextualizacion_id_prompt_seq', 1, true);


--
-- PostgreSQL database dump complete
--

