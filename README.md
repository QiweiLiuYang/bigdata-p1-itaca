# Proyecto 1 - ITACA

## Descripción y objetivo

El objetivo será construir un **dashboard** (cuadro de mandos) de análisis académico usando **Power BI** a partir de datos *"reales"* en formato **XML** extraídos de la plataforma **ITACA** de la **Consellería de Educación**.

## Arquitectura

Usaremos una arquitectura **Batch**.

Tecnologías usadas:
- MongoDB
- Spark
- Airflow
- Power BI 
- MinIO

```mermaid
graph LR
    A[XML ITACA] --> B[Ingesta JSON]
    B --> C[MongoDB]
    B --> D[MinIO -> raw / trusted]
    D --> E[ETL con Spark]
    E --> F[Airflow]
    F --> G[Power BI]
    G --> H[Modelo predictivo]
```

## Fuentes de datos

Cuatro tablas exportadas de ITACA como ficheros XML:
- Alumnos
- Contenidos
- Calificaciones
- Cursos

De los cuales consumiremos las siguientes columnas:
| Tabla | Contenido | Campos Clave |
| --- | --- | --- |
| Alumnos | Un registro por alumno y año académico | NIA, sexo, nacionalidad, provincia, municipio, ensenanza, curso, grupo, turno, linea,modalidad, repite, estado_matricula, tipo_matricula, fecha_matricula, fecha_ingreso_centro |
| Contenidos | Módulos que se imparten en cada curso | codigo, nombre_cas, nombre_val, ensenanza, curso |
| Calificaciones | Nota de cada alumno en cada módulo y evaluación | evaluacion, alumno, ensenanza, curso, contenido,bloque_contenido, nota_numerica, tipo_nota |
| Cursos | Catálogo jerarquico de cursos y ciclos formativos | codigo, nombre_cas, nombre_val, abreviatura, ensenanza, padre |


| Fuente | URL / Origen | Formato | Frecuencia actualización | Licencia | Última ingesta |
| --- | --- | --- | --- | --- | --- |
| AULES | ITACA | XML | Única | SIN LICENCIA | 29/10/2026 |

>[!NOTE]
La tabla de arriba no es definitivo, se irá actualizando a medida que avance el proyecto.

## Estructura del repositorio

Estas son las carpetas del repositorio:

| Carpeta | Contenido |
| --- | --- |
| dashboard/ | Vacía de momento |
| etl | Scripts de carga y transformación en MongoDB |
| docs | Capturas de las prácticas |
| data/curated | Vacía de momento |
| data/processed | Vacía de momento |
| data/raw | Resultados en .json de la ingesta |
| ingesta | Scripts para ingestar |
| datalake | Scripts del datalake |
| nifi | Exportación del Process Group de NiFi |

## Entorno

### Anclar la versión de python del entorno

Usamos pyenv para que siempre use la misma versión:
`pyenv local 3.14.4`

### Crear el entorno

Usaremos un entorno aislado para no tener conflictos con los paquetes.
`python -m venv .venv`

Lo activamos con:
`source .venv/bin/activate`

Lo desactivamos escribiendo `deactivate` en la terminal.

### Requisitos del proyecto

Los requisitos están recogidos en **requirements.txt**. Se instala con:
`pip install -r requirements.txt`

### Como desplegar el entorno

Con el **.env.example** que nos descargaremos, lo copiamos al que utiliza el repositorio y cumplimentamos los datos que sean necesarios.
`cp .env.example .env`

Levantamos los contenedores en modo *detached* con:
`docker compose up -d`

Para mirar que contenedores tenemos:
`docker compose ps`

Para parar el contenedor con:
>[!WARNING]
Perderemos los datos que no estén guardados en volumenes persistidos

`docker compose down`

## Como realizar la ingesta

Para realizar la ingesta, deberás de tener tus datos estructurado en una carpeta general y dentro de ella una/unas carpetas con el curso (por ejemplo 2021-22) y dentro de ella los 4 ficheros xml. Con esta estructura:
```
Carpeta
    2021-22
        alumnos.xml
        ...
    2022-23
        alumnos.xml
        ...
    ...
```

Ejecutas el siguiente comando desde la raíz del proyecto:
`python ingesta/ingesta_itaca_xml.py ruta`
Donde **ruta** es la ruta absoluta/relativa a donde tengas la carpeta con los datos.

El resultado quedará en la carpeta **data/raw**

## Como cargar los datos en MongoDB

Con los contenedores levantados (`docker compose up -d`), ejecutamos desde la raíz del proyecto **en este orden**:

```bash
python etl/cargar_mongodb.py       # carga los 4 JSON de data/raw y crea los índices
python etl/aplanar_cursos.py       # aplana los cursos -> cursos_planos
python etl/modulos_con_curso.py    # mete el curso aplanado en cada módulo -> modulos
```

Se puede repetir la carga sin duplicar datos, porque cada colección se borra antes de insertarla.

Para comprobar los datos:
- Mongo Express en http://localhost:8081
- mongosh con `docker exec -it bigdata-mongo mongosh -u admin -p admin --authenticationDatabase admin itaca`

## Como subir los datos al Data Lake

Con los contenedores levantados (`docker compose up -d`), creamos el bucket la primera vez:

```bash
docker exec -it bigdata-minio sh -c 'mc alias set local http://localhost:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" && mc mb local/datalake'
```

Y ejecutamos desde la raíz del proyecto en este orden:

```bash
python datalake/subir_raw.py        # sube los 4 JSON de data/raw a raw/itaca particionados por anyo
python datalake/generar_trusted.py  # convierte la última versión de raw/itaca a Parquet en trusted/itaca
```

Si un fichero ya existe en `raw` no se sobrescribe. Para comprobar el resultado:
- Consola web de MinIO (Silo) en `http://localhost:9001`
- Árbol del bucket con `docker exec -it bigdata-minio mc tree local/datalake`

## Bitácora de prácticas

> Cumplimentar al finalizar la práctica

### Bloque 0 - Entorno

- Objetivo: Crear la estructura básica del proyecto
- Pasos realizados: 
  - Creación del repositorio
  - Creación de las carpetas
  - Creación del README.md
  - Creación del docker-compose.yml
  - Creación del entorno con pyenv y venv
- Problemas encontrados y solución: Ningún problema encontrado
- Resultado: Este mismo [repositorio](https://github.com/QiweiLiuYang/bigdata-p1-itaca). ![Foto repositorio](<resources/img/Captura repositorio.png>)

### Bloque 1 - Ingesta batch

- Objetivo: Ingestar los distintos archivos xml para transformarlos a JSON
- Pasos realizados:
    1. Descargarse los datos
    2. Crear el script ingesta_itaca_xml.py
    3. Lectura de atributos con el paquete **xml.etree.ElementTree**
    4. Uso de comodines especiales en la búsqueda de ficheros con el paquete **glob**
    5. Anonimización de NIA con el paquete **hashlib**
    6. Registrar logs con el paquete **logging**
    7. Probar si funciona
- Problemas encontrados y solución: 
    1. **findtext** devolvía **None** porque los datos están en los atributos, usé **get()** para acceder a los atributos
    2. **e.msg** no existe en **OSError** y se solucionó conviertiendolo a texto con **str(e)**
- Resultado: ![Código python](<resources/img/Resultados bloque 1.png>)

### Bloque 2 - Bases de datos NoSQL

- Objetivo: Cargar en **MongoDB** los datos ingestados en el Bloque 1
- Pasos realizados:
    1. Añadir **mongo** y **mongo-express** al docker-compose.yml con usuario admin
    2. Crear **cargar_mongodb.py** que carga los 4 JSON, pasa la nota a número y crea los índices
    3. Crear **aplanar_cursos.py** que aplana la jerarquía de cursos con **$lookup** y lo guarda en cursos_planos
    4. Crear **modulos_con_curso.py** que mete el curso aplanado en cada módulo y lo guarda en modulos
    5. Crear **numero_registros.py** para comparar los registros de los JSON con MongoDB
    6. Verificar la carga con mongosh
- Problemas encontrados y solución: en [Incidencias resueltas](#incidencias-resueltas)
- Resultado: en [Verificación de la carga](#verificación-de-la-carga)

#### Índices

- **calificaciones** por curso, anyo y evaluacion, que es el filtro que más se usa
- **calificaciones** por nia, para buscar las notas de un alumno
- **alumnos** por nia y anyo, no único porque hay alumnos repetidos el mismo año (bajas y nuevas matrículas)
- **contenidos** y **modulos** por modulo, anyo y curso, único porque el mismo módulo sale en varios cursos

Con índice la consulta mira 666 documentos y sin índice los 106814.

![Uso de índices](docs/imagenes_bloque2/uso_de_indices_mongosh.png)

#### Verificación de la carga

1. El número de documentos coincide con los JSON

![Documentos por colección](docs/imagenes_bloque2/documentos_coleccion_coincide_con_ingestados.png)

2. Consulta de las notas de un curso. Las notas van de 0 a 10 y los módulos son de ese curso

![Consultas](docs/imagenes_bloque2/consultas_mongosh.png)

3. Nota media por grupo en la 2ª evaluación, se ejecuta sin errores

![Nota media por grupo](docs/imagenes_bloque2/nota_media_mongosh.png)

4. Módulos con el curso embebido en Mongo Express

![Módulos en Mongo Express](docs/imagenes_bloque2/modulos_mongo_express.png)

#### Decisiones sobre los datos

- La nota pasa a número porque si no la media salía null. Las notas en blanco se quedan en null
- En **modulos_con_curso.py** solo uno por curso_codigo porque la condición de grado con ensenanza de la teoría nunca se cumple
- En la nota media uso **$limit 1** en el $lookup para no contar dos veces a los alumnos repetidos
- En la nota media quito los alumnos sin grupo
- Las notas sin alumno se quedan fuera por el $unwind
- Las colecciones se borran antes de cargarlas para no duplicar datos

### Bloque 3 - Data Lake

- Objetivo: Desplegar **MinIO (Silo)** en Docker y organizar los datos de ITACA en las zonas **raw** (JSON) y **trusted** (Parquet) particionados por `anyo`.
- Pasos realizados:
    1. Añadir el servicio `MinIO (pgsty/silo:latest)` al `docker-compose.yml` y levantar el contenedor
    2. Configurar el alias de `mc` y crear el bucket `datalake`
    3. Instalar `boto3`, `python-dotenv` y `pyarrow` y probar la conexión con `verificar_conexion.py`
    4. Crear `subir_raw.py` para repartir los 4 JSON de `data/raw` por `anyo` y subirlos a `raw/itaca` sin sobrescribir si ya existen
    5. Crear `generar_trusted.py` para leer el último JSON de cada partición en `raw/itaca`, pasarlo a Parquet sin limpiar todavía y subirlo a `trusted/itaca`
    6. Comprobar el árbol del bucket y los tamaños con `mc tree` y `mc du`
- Problemas encontrados y solución: en [Incidendias resueltas](#incidencias-resueltas)
- Resultado: Bucket `datalake` con 20 objetos en `raw/itaca` y 20 en `trusted/itaca` (4 tablas x 5 años), pasando de **27,8MB** a **0,6MB** (**97,7%** menos).
  Conexión y despliegue de MinIO:
  Resultado del script `verificar_conexion.py`: ![Resultado del script](docs/imagenes_bloque3/veificar_conexion.png)
  Consola de mc: ![Consola mc](docs/imagenes_bloque3/consola_mc.png)
  Web de minio: ![Web minio](docs/imagenes_bloque3/web_minio.png)

#### Árbol de zonas y particiones

1. Estructura completa en MinIO (`mc tree local/datalake`)
![Árbol final](docs/imagenes_bloque3/arbol_final.png)
2. Segunda ejecución de `subir_raw.py`, comprobando que `raw` no se sobrescribe
![Segunda ejecución subir_raw](docs/imagenes_bloque3/ejecutar_segunda_vez_subir_raw.png)

#### Particionado (`anyo` vs `fecha`)

- Se particiona por **`anyo`** (`anyo=2021` a `anyo=2025`) porque los análisis de ITACA filtran por curso académico. Se descarta **`fecha`** (usada en el Proyecto 4 por ser capturas diarias) para evitar ficheros pequeños y particiones desiguales.
- La fecha de ingesta va en el nombre del JSON en `raw` (`<tabla>_2026-10-29.json`) para que una ingesta nueva no pise la anterior.

#### Comparativa raw (JSON) vs trusted (Parquet)

Solo se convierte el formato, la limpieza queda para Spark en el Bloque 4.

| Tabla | Registros | raw (JSON) | trusted (Parquet) | Reducción |
| --- | --- | --- | --- | --- |
| alumnos | 7193 | 3026 KB | 168 KB | 94,4% |
| calificaciones | 106814 | 24989 KB | 390 KB | 98,4% |
| contenidos | 1688 | 346 KB | 62 KB | 82,1% |
| cursos | 413 | 85 KB | 36 KB | 58,0% |
| **Total** | **116108** | **27,8 MB** | **0,6 MB** | **97,7%** |

- **calificaciones** es la que más reduce (98,4%) porque tiene muchas filas y valores muy repetidos (`anyo`, `evaluacion`, `curso`, `tipo_nota`).
- **cursos**Pe es la que menos reduce (58,0%) porque tiene pocas filas y textos distintos en cada una

![Ejecución generar_trusted](docs/imagenes_bloque3/ejecutar_generar_trusted.png)

### Bloque 4 - Procesamiento con Spark

- Objetivo: Hacer el ETL del Proyecto 1 con **NiFi** (práctica 14, variante A en JSON), de la zona raw de MinIO a refined y MongoDB
- Pasos realizados:
    1. Añadir **NiFi** al docker-compose.yml
    2. Crear el Process Group **ETL-ITACA-P1** con los parámetros en **itaca** y los Controller Services
    3. Crear el grupo **1 · Cursos aplanados** que deja el CSV para el lookup
    4. Crear el grupo **2 · Módulos con curso** que añade el curso a cada módulo con **LookupRecord**
    5. Crear el grupo **3 · Alumnos** que deja una fila por alumno y año
    6. Crear el grupo **4 · Calificaciones** que limpia las notas
    7. Programar los ListS3 con CRON (cursos a las 2:55 y el resto a las 3:00, en UTC)
    8. Exportar el flujo a [nifi/ETL-ITACA-P1.json](nifi/ETL-ITACA-P1.json)
- Problemas encontrados y solución: en [Incidencias resueltas](#incidencias-resueltas)
- Resultado: 513 módulos, 1470 alumnos y 24124 calificaciones en refined y MongoDB. Se puede repetir sin duplicar datos porque MongoDB hace upsert por `id_modulo`, `id_alumno` e `id_calificacion`, y en refined el fichero se sobrescribe. Los `failure` van a un **LogAttribute** para no perder errores.
  ![Colecciones en MongoDB](docs/imagenes_bloque4/colecciones_mongo.png)

#### Process Groups

1. Cursos aplanados
![Grupo 1](docs/imagenes_bloque4/grupo1_cursos.png)
2. Módulos con curso, y un módulo antes y después del LookupRecord
![Grupo 2](docs/imagenes_bloque4/grupo2_modulos.png)
![Provenance antes](docs/imagenes_bloque4/provenance_antes.png)
![Provenance después](docs/imagenes_bloque4/provenance_despues.png)
3. Alumnos
![Grupo 3](docs/imagenes_bloque4/grupo3_alumnos.png)
4. Calificaciones
![Grupo 4](docs/imagenes_bloque4/grupo4_calificaciones.png)

#### Aplanado de cursos

Hace lo mismo que **aplanar_cursos.py** del Bloque 2. Los 3 `$lookup` por `padre` pasan a 3 `JOIN` y el `$match` a un `WHERE`. En NiFi también se une por `anyo` y se saca la `clave` para el lookup.

#### Limpieza de calificaciones

| Regla | Filas que quita |
| --- | --- |
| Solo evaluaciones 01, 02, FI y EX | 225 |
| Nota entre 0 y 10 | 0 |
| Quitar los 0 de EX, porque casi todos son no presentados | 1349 |
| Una nota por alumno, curso, módulo y evaluación, la más alta | 246 |

De 25944 calificaciones quedan 24124.

#### Alumnos

- Me quedo con una fila por alumno y año. Gana la matrícula vigente sobre la baja y después la más reciente. Quita 61 filas (de 1531 a 1470)
- Quito nacionalidad, provincia, municipio, ensenanza, linea, modalidad, tipo_matricula y fecha_ingreso_centro porque el dashboard no las usa (minimización del RGPD)

#### Modelo dimensional

```mermaid
erDiagram
    alumnos_limpios ||--o{ calificaciones_limpias : "anyo + nia"
    modulos_con_curso ||--o{ calificaciones_limpias : "anyo + curso + contenido"
```

- **calificaciones_limpias** son los hechos y **alumnos_limpios** y **modulos_con_curso** las dimensiones
- Las calificaciones no se enriquecen porque los datos del curso y del alumno ya están en las dimensiones
- Las claves de las dimensiones son únicas y no hay calificaciones huérfanas

#### Comparativa NiFi vs Spark

| | NiFi | Spark |
| --- | --- | --- |
| Desarrollo | Procesadores y SQL en QueryRecord, sin código | Código en PySpark |
| Depurar | Data Provenance enseña cada paso | Hay que hacer `show()` |
| Programar | CRON en el propio ListS3 | Necesita Airflow |
| Volumen | Cada fichero se carga en memoria | Reparte el trabajo y aguanta mucho más |

<!--
### Bloque 5 - Streaming con Kafka

- Objetivo: [ ]
- Pasos realizados: [ ]
- Problemas encontrados y solución: [ ]
- Resultado: [ ]
-->

<!--
### Bloque 6 - FIWARE e IoT

- Objetivo: [ ]
- Pasos realizados: [ ]
- Problemas encontrados y solución: [ ]
- Resultado: [ ]
-->

### Bloque 7 - Orquestación, calidad y gobierno

- Objetivo: [ ]
- Pasos realizados: [ ]
- Problemas encontrados y solución: [ ]
- Resultado: [ ]

| Nombre | Ubicación | Descripción | Esquema | Frecuencia | Responsable | Sensibilidad |
| --- | --- | --- | --- | --- | --- | --- |
| [tabla] | [ruta / colección] | [] | [] | [] | [] | [baja / media / alta] |

### Bloque 8 - Visualización

- Objetivo: [ ]
- Pasos realizados: [ ]
- Problemas encontrados y solución: [ ]
- Resultado: [ ]

### Bloque 9 - Inteligencia Artificial

- Objetivo: [ ]
- Pasos realizados: [ ]
- Problemas encontrados y solución: [ ]
- Resultado: [tabla de métricas]

<!--
### Bloque 10 - Nube

- Objetivo: [ ]
- Pasos realizados: [ ]
- Problemas encontrados y solución: [ ]
- Resultado: [ ]
-->

### Decisiones técnicas

Las 2–3 decisiones de diseño más importantes, con la alternativa descartada. Te servirán para la defensa (Bloque 11, apartado 3).

| Decisión | Alternativa descartada | Motivo |
| --- | --- | --- |
| Obtener y añadir anyo desde el nodo raíz **centro** y su atributo **curso** en el XML | No incluirlo | Si no se incluye, los 5 años se mezclarían dentro del mismo fichero |
| Índice `alumnos(nia, anyo)` no único | Índice único, como propone la práctica | Hay alumnos repetidos el mismo año por bajas y nuevas matrículas, así que no se puede crear |
| Particionar `raw` y `trusted` por `anyo` | Particionar por `fecha` o no particionar | Las consultas de ITACA filtran por curso escolar, evita ficheros pequeños y permite a Spark leer solo los años necesarios |
| NiFi solo lee `anyo=2025/` | Leer todos los años como el enunciado | Con los 5 ficheros de cursos el CSV del lookup se quedaba con el último año que llegaba |
| NiFi lee las calificaciones del JSON de raw | La tabla Iceberg | Los procesadores Iceberg de NiFi solo van con catálogo REST, así que las correcciones de Iceberg no se ven |

### Incidencias resueltas

| Problema | Causa | Solución |
| --- | --- | --- |
| Los módulos no recibían los datos del curso | La condición `grado == ensenanza` nunca se cumple | Unir solo por `curso_codigo` |
| `DuplicateKeyError` al crear el índice único de `alumnos` | Alumnos repetidos el mismo año | Índice no único |
| La nota media salía `null` | `nota` se guardaba como texto | Pasar a `float` y dejar en `null` las notas en blanco, porque `float(" ")` falla |
| `mc alias set` fallaba con `${MINIO_PASSWORD}` | Esa variable no existe dentro del contenedor de Silo | Usar las variables reales del contenedor: `"$MINIO_ROOT_USER"` y `"$MINIO_ROOT_PASSWORD"` |
| PutFile de NiFi daba `Permission denied` | `/opt/nifi/lookup` es de root y NiFi corre como nifi | `docker exec -u root bigdata-nifi-p1 chown nifi:nifi /opt/nifi/lookup` |

## Resultado final

> Capturas del dashboard y del modelo, y enlace al vídeo o a la demo si la hay.