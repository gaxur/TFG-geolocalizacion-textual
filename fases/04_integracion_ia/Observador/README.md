# Observador automatizado y aislamiento

## 1. Objetivo

Responder por el testigo en evaluación automatizada sin exponer su evidencia privada al sistema de recuperación.

## 2. Funcionalidad

Validar una pregunta publicada y entregar una respuesta literal permitida o una abstención.

## 3. Modelo, versión y procedencia

El binario instalado de Codex CLI 0.172.0 para ARM64 coincide con la huella de la entrega. El modelo se toma del manifiesto autorizado de cada partición. El manifiesto de custodia debe fijar versión de observador, vigencia y cuota antes de operar.

## 4. Características técnicas

Transporte local entre identidades separadas, autorización por turno y recibo vinculado al sobre inicial.

## 5. Arquitectura

El cliente envía el mínimo necesario por socket. El servicio aislado conserva las evidencias del observador y la revisión queda en custodia.

## 6. Fundamentos

Separar la información disponible para responder de la permitida para recuperar evita filtrar el objetivo al modelo.

## 7. Algoritmos y fórmulas

Para cada turno, verificar sobre, concesión y recibo en orden. Conciliar hasta tres tríos contra la huella independiente.

## 8. Implementación del TFG

La revisión de custodia valida pregunta, sesión, variante, terminal y origen. El cliente compara la identidad efectiva del par. [factorial_observer.py](../../../src/tfg_phase0/factorial_observer.py) · [pgx_observer_session.py](../../../src/tfg_phase0/pgx_observer_session.py) · [observer_custody_review.py](../../../src/tfg_phase0/observer_custody_review.py).

## 9. Entradas y salidas

Entra una pregunta autorizada. Sale respuesta o abstención y su recibo. El canal público excluye fotos testigo, GT, coordenadas privadas y credenciales.

El observador de desarrollo coteja el registro de campo incluso después del arranque. Solo recibe los enunciados literales autorizados, las preguntas y su historial. En el adaptador de Codex, los enunciados se numeran localmente y la correspondencia permanece en custodia. La opción de imágenes autorizadas del observador factorial usa copias JPEG sin los metadatos originales. El adaptador solo acepta una selección de hasta tres enunciados y los apartados sin confirmar. Reconstruye la respuesta en español con esos literales o una abstención. La relevancia de la selección sigue dependiendo de la calidad del expediente y del modelo.

## 10. Integración

Se persiste la respuesta antes de pasarla al intérprete. El revisor automático de preguntas decide su admisión antes de pedir respuesta. El ejecutor presenta la pregunta publicada con la huella de su terminal y conserva el recibo público. El observador asocia la respuesta con el soporte privado. Solo el evaluador posterior puede contrastar las salidas selladas con el GT.

El caso de desarrollo exige un permiso de sesión por pregunta. El archivo registra el intento antes del despacho. Al reabrir, valida la cadena de respuestas y recupera un resultado ya grabado sin invocar de nuevo a Codex. Si solo existe el intento se conserva la interrupción para conciliación. No se repite una llamada de consumo incierto.

La [entrega textual de campaña](../../../scripts/run_factorial_observer.py) comparte con el [servicio de desarrollo](../../../scripts/run_pgx_session_observer.py) el registro privado de cuota por intento y de liberación por operación. La sesión solo coteja los intercambios. El archivo textual conserva enunciados verificados y sus fechas. Los originales con posición de cámara quedan en custodia.

El [emisor de desarrollo](../../../src/tfg_phase0/pgx_observer_dispatch.py) deriva el código de la variante del documento autorizado y coteja su sesión, huella y recibo. V05 sigue siendo el origen de una proyección legítima del diálogo. En las ejecuciones propias, V06, V07 y V08 conservan cada una su identidad.

## 11. Configuración

Limitar el diálogo a tres intercambios y validar cuota y vigencia en cada consumo.

## 12. Dependencias

UID efectivos distintos, conexión local, montajes autorizados, almacén separado y recibos verificables.

## 13. Dispositivo y justificación

CPU para intercambio y cotejo. El observador protegido requiere el entorno admitido por el custodio.

## 14. Optimizaciones

Identificar el prefijo canónico permite recuperar una respuesta ya escrita sin repetir la llamada.

## 15. Problemas encontrados

Una respuesta perdida o una pregunta modificada al reabrir pueden romper la relación entre consumo y efecto.

## 16. Soluciones

Recuperar el efecto confirmado solo si coincide la identidad completa. Mantener pendiente la sesión ante divergencias.

## 17. Experimentos

Ensayar pérdida de respuesta, cambios de identidad, alteración de recibos y reanudación tras una escritura.

## 18. Resultados positivos y negativos

El 16 de diciembre, UID 995 generó [una respuesta visual con Terra Low](../../../docs/EXPERIMENTS.md#activación-de-terra-en-pgx) en 9,392 s. En una imagen sintética eligió el enunciado correcto y se abstuvo sobre el material. La última lectura del servicio de cuenta anterior y posterior a esa llamada indicó un 89 % disponible en la ventana primaria. La resolución de la lectura impide cuantificar el coste de una respuesta.

La [sesión de Centro](../../../docs/PGX_ACTIVACION_OPERATIVA.md#sesión-protegida-de-centro) registró una primera lectura sin verificar. La comprobación de las 12:25:36 CET obtuvo un 85 % disponible en la ventana primaria. El cambio entre ambas mediciones de cuenta no permite imputar consumo a una pregunta de desarrollo. Comprobar la cuota antes de conceder cada respuesta. Mantener el límite original de tres y su vencimiento a las 15:52:11 CET. Una nueva lectura previa sin generación solo procede ante `OBSERVER_BUDGET_UNVERIFIED`.

## 19. Limitaciones

El 91 % semanal y el modo de custodia (evidencia local) corresponden al corte anterior. El [servicio promovido](../../../docs/PGX_ACTIVACION_OPERATIVA.md#activación-del-observador-en-pgx) necesita además una concesión por pregunta. B-11 sigue en 0/3. Faltan el contraste fotográfico y la continuidad de las tres respuestas. El GT sigue reservado al evaluador.

La simulación anterior recuperó tres intercambios, ocho cierres y 22 posiciones lógicas del caso de prueba. `certifies_b11` y `certifies_custody` permanecen a falso. El [ensayo del emisor v3](../../../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) usa otros datos artificiales y verifica la continuidad de los turnos, incluida una abstención. No hay latencia del observador protegido en estas pruebas.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Observador/tests/test_observer_transport_privacy.py tests/test_observer_private_recovery.py tests/test_factorial_observer_receipts.py
```

La prueba con un doble del CLI cubre Q1–Q3, reapertura entre rondas, abstención, aislamiento de los nombres privados y rechazo de herramientas o consumo inválido. La [regresión dirigida del 16 de diciembre](../../../docs/EXPERIMENTS.md#integración-de-atlas-del-16-de-diciembre) incluye el cotejo de recibos entre identidades. Una nueva promoción exige actualizar las huellas del servicio, del código, de la sonda y del prompt que hayan cambiado. Conservar la intención y el recibo de la prueba técnica ya ejecutada.

### Cuenta personal de ChatGPT para el observador Atlas

#### Condiciones para preparar el inicio de sesión

`atlas-observer` existe como UID 995 y su directorio personal es
`/srv/atlas-tfg/atlas-observer`, con modo 0700. El CLI actual de `dataai`
reside bajo su directorio personal. Se identificó el binario nativo ARM64
0.172.0 con SHA-256
`28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9`.
El binario y la sonda de cuota están instalados en
`/opt/atlas-tfg/releases/operational-v2`. El cotejo del 9 de diciembre confirmó
el propietario root, los permisos 0755 y 0644 respectivamente, y las dos
huellas de la entrega. La unidad sigue en custodia. El namespace, el resolutor y el manifiesto se instalaron el 15 de diciembre.
Huellas instaladas (evidencia local) ·
[Aprovisionamiento de red](../../../docs/PGX_ACTIVACION_OPERATIVA.md#entrega-sellada-para-revisión-de-red).

La conexión a ChatGPT usa el flujo de dispositivo del CLI. Activa primero
el inicio de sesión por código de dispositivo desde la configuración de
seguridad de tu cuenta personal. Completa el código solo en el navegador
indicado por el CLI. El entorno del comando fija un directorio de credenciales
propio del UID 995 y selecciona exclusivamente el inicio con ChatGPT.
[Autenticación oficial de Codex](https://learn.chatgpt.com/docs/auth).

#### Intervención agrupada de PGX

**Red instalada el 15 de diciembre a las 17:43 CET.** El titular ejecutó el [aprovisionador](aprovisionar.py) en PGX. La transcripción de resultados (evidencia local) y el cotejo del host (evidencia local) distinguen la comprobación satisfactoria de la red bajo UID 995 del fallo posterior al montar la cuenta. En ese corte el servicio seguía en custodia. El control de sintaxis y montaje (evidencia local) probó dos directorios ficticios en un espacio de nombres privado. El titular confirmó después el arranque corregido, el acceso por dispositivo y la lectura de cuota. Conservar la sesión privada.

El [canal transitorio](egreso_aislado.py) tiene una identidad dinámica sin credenciales. El proceso de cuenta solo ve la interfaz de bucle local dentro de su [espacio de nombres de red](https://man7.org/linux/man-pages/man7/network_namespaces.7.html). Se verificó el mismo inode en los dos puntos de montaje y uno diferente en PGX. No se modificaron el DNS, las rutas ni el cortafuegos del anfitrión.

| Control | Evidencia y límite |
|---|---|
| Conectividad válida | El canal resuelve únicamente `auth.openai.com` y `chatgpt.com` con un DNS existente de PGX. Verifica el nombre TLS solicitado antes de reenviar bytes a TCP 443. La unidad de prueba validó ambos certificados. El canal no descifra HTTP. |
| Acceso directo | El host comprueba antes y después la LAN del propio TFG en 8080 y otra dirección A de un nombre de Codex con certificado válido. La segunda dirección queda fuera de las escuchas locales. El cliente aislado debe obtener `ENETUNREACH` en los dos casos. Un timeout es insuficiente. |
| Destino ajeno | La consulta local de `atlas.invalid` obtiene `REFUSED` y se cierran los dos intentos con ese nombre SNI. Solo existe `lo`, sin ruta IPv4 de salida. Los sockets de gestión están ocultos. |
| Alcance | La dirección adicional prueba el acceso IP directo. La denegación de un nombre ajeno se prueba por separado. Ensayo del operador (evidencia local) y aplicación de sistema con cero llamadas de modelo. Si el DNS ya no ofrece una dirección separable, se detiene el alta. No introducir resolutores o sondas externas. |

Desde la raíz, `bash fases/04_integracion_ia/Observador/comprobar_cuenta.sh --comprobar` verifica en lectura las huellas, la unidad y los montajes. Para instalar tras una reversión o reinicio, la [orden agrupada](intervencion_pgx.sh) permite prever con `--prever --solo-red`. El modo `--aplicar --cuenta` reutiliza la red presente y solo aprovisiona cuando falta. Una discrepancia detiene la intervención. No volver a emitir la sonda de GPU.

**Reversión.** Ante fallo, el aprovisionador intenta retirar en orden inverso únicamente los recursos recién creados. Tras un éxito, mantener el observador en custodia mientras se valida la cuenta. Para retirar el montaje sin sesiones activas, administración coteja las huellas, la propiedad y el origen de cada objeto. Desmontar la referencia de Atlas, parar solo `atlas-tfg-egreso.service` si fue creada por la intervención y desmontar el namespace de origen únicamente si también fue creado por ella. Retirar solo los archivos de red propios verificados. Conservar la cuenta, cualquier namespace previo y todas las evidencias. La unidad y los montajes de `/run` son transitorios. Tras reinicio o pérdida del canal se exige una nueva verificación.

#### Comandos para el titular después del aprovisionamiento autorizado

La primera unidad devolvió `226/NAMESPACE`. El [montaje corregido](comprobar_cuenta.sh) usa un directorio de ejecución privado y enlaza únicamente `.codex`. La segunda intervención del titular con `intervencion_pgx.sh --aplicar --cuenta` tuvo éxito. No repetir el [inicio por dispositivo](https://developers.openai.com/codex/auth/) ni copiar el archivo de sesión.

**Prueba completada.** El titular confirmó el uso incluido, la desactivación del gasto adicional y las recargas. El [resultado técnico](../../../docs/EXPERIMENTS.md#activación-de-terra-en-pgx) corresponde a la prueba visual reconciliada del 16 de diciembre. Conservar ambos estados. No volver a generar para comprobar el arranque.

Para comprobar archivos y dependencias sin credenciales ni llamadas, ejecutar desde la raíz `python3 -IB fases/04_integracion_ia/Observador/validar_generacion.py --prever`. La opción `--cuota` consulta las ventanas en la cuenta aislada con autenticación administrativa personal. `--conciliar` revisa el estado previo. Los modos de generación requieren confirmación real del titular y no forman parte del arranque automático.

**Perfil de desarrollo.** El [servicio](../../../scripts/run_pgx_session_observer.py) fija `gpt-6.1-terra`, `model_reasoning_effort="low"`, `model_provider="openai"` y `forced_login_method="chatgpt"` en el contexto de UID 995. El usuario de desarrollo conserva su configuración. La [sonda](../../../scripts/inspect_codex_observer_quota.py) comprueba cuenta, configuración efectiva, modalidades, esfuerzo y ventanas. Consulta `account/read`, `config/read`, `model/list` y `account/rateLimits/read`. Una ventana agotada o desconocida y el saldo adicional detectado impiden generar. La confirmación del titular cubre el ajuste externo de compra automática. Los porcentajes no indican cuántas preguntas quedan. Véanse [selección de modelos](https://developers.openai.com/codex/models/), [protocolo del servidor](https://developers.openai.com/codex/app-server/) y [uso de créditos](https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-freegopluspro-sora).

La [activación temporal](../../../docs/PGX_ACTIVACION_OPERATIVA.md#activación-del-observador-en-pgx) admite un único expediente con JPEG saneado y enunciados respaldados. No admite consultas de otros UID ni preguntas sin concesión. Antes de generar verifica en vivo el recibo de uso incluido, cuota y concesión. Se guardan intención y resultado por separado. Una intención sin resultado impide repetir el envío. El modo de registro de campo sin imagen permanece separado.

La [revisión exterior instalada a las 10:54 CET](../../../docs/PGX_ACTIVACION_OPERATIVA.md#fuentes-posteriores-a-la-instalación) conserva el permiso temporal hasta las 15:52:11 CET del 16 de diciembre. Registra cuota por intento y, tras validar la respuesta, una constancia de huellas sin texto ni fotografía. Si el tiempo restante no permite otra consulta o el proveedor no entrega la medida posterior, queda registrado el motivo. El cliente debe conservar el recibo para la recuperación. Reabrir una respuesta válida no gasta otra llamada. Ver [condiciones de B-11](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#orden-del-control-protegido-pendiente).

#### Frontera del servicio

La red del observador debe permitir DNS a un resolutor controlado y HTTPS
de ChatGPT y de autenticación por un canal de Atlas. Debe permitir las
conexiones WebSocket a `chatgpt.com` por 443 cuando las necesite el CLI.
Los destinos exactos se fijan en la autorización de egreso tras revisar
la configuración local. La aceptación debe verificar que el observador
no llega a la LAN, a Docker ni a los gestores de unidades, y que un destino
fuera de la lista queda denegado. El proceso de login y el servicio
deben usar esa misma frontera.
[Requisitos de red de OpenAI](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps).

El directorio privado de credenciales debe quedar disponible para que el
CLI renueve la sesión. La entrada de generación es el expediente sanitizado,
el historial permitido y la pregunta DQ autorizada. Mantener fuera de su
montaje el directorio de rankings, el catálogo candidato, el árbol del
runner, las credenciales de `dataai` y la referencia de evaluación.
La aceptación tendrá que probar estas denegaciones desde la unidad efectiva.

## 21. Evidencias

[Protocolo de custodia](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md) · [Diseño pareado y controles](../../05_experimentos/Evaluacion_factorial/README.md).
