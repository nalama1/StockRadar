# Stock Radar 📦

> **Todos los datos son sintéticos.** No se incluyen personas reales, clientes ni empresas.
>
> 📖 [Read in English](README.md)

---

## ¿Qué es?

**Stock Radar** es un dashboard estático para gestión de inventario de supermercado. Un script Python genera tres archivos CSV sintéticos, los une por `product_id`, calcula las métricas y escribe `web/data.json`. El navegador lee ese archivo y muestra al gerente qué productos no tienen movimiento, cuáles están en riesgo de quiebre, cuánto capital está inmovilizado y qué debe hacer con cada producto.

## Pregunta de negocio

> "¿Qué productos no se venden, cuánto capital tengo inmovilizado en inventario y qué debería hacer el gerente?"

## El problema que resuelve

Los datos de ventas, inventario y productos viven en sistemas separados, por lo que responder una pregunta sencilla puede llevar días. Esto genera capital inmovilizado en productos que no rotan y quiebres de stock en los que sí se venden.

## Flujo del gerente

1. Abre la URL pública (sin login).
2. Ve las **tarjetas resumen**: sin ventas, riesgo quiebre, sobrestock y capital inmovilizado.
3. Revisa la **tabla de productos** ordenada por prioridad con un color de estado para cada producto.
4. Filtra por categoría o estado.
5. Hace clic en un producto para ver su **recomendación** y el **gráfico de ventas 2025 vs 2026**.

## Arquitectura

```mermaid
flowchart LR
    subgraph Local["Máquina local"]
        A["products.csv\nsales.csv\ninventory.csv"] -->|join por product_id| B["generate_data.py\npandas + numpy"]
        B -->|escribe| C["web/data.json"]
    end
    subgraph AWS["AWS us-east-1"]
        D["AWS Amplify Hosting\nsitio estático"]
    end
    subgraph Browser["Navegador"]
        E["index.html\nChart.js 4.4.1"]
    end
    C -->|commit + push| D
    D -->|HTTPS| E
    B -.->|opcional --bedrock| F["Amazon Bedrock\nNova Micro"]
    F -.->|texto de recomendación| B
```

Arquitectura estática: **sin backend en tiempo de ejecución**. Sin Lambda, sin API Gateway, sin base de datos. El script Python corre una vez en la máquina local. El navegador solo lee el archivo generado.

## Fuentes de datos

Tres archivos CSV sintéticos, unidos por `product_id` en `generate_data.py`. La fecha de referencia está fijada en `2026-12-12` para que los resultados sean reproducibles.

| Archivo | Descripción | Columnas |
|---|---|---|
| `data/products.csv` | Catálogo de productos (30 productos) | `product_id`, `name`, `category`, `cost` |
| `data/sales.csv` | Ventas diarias 2025–2026 (una fila por producto y día con ventas) | `date`, `product_id`, `units` |
| `data/inventory.csv` | Stock actual | `product_id`, `stock` |

## Cómo se genera `data.json`

`data.json` lo genera el script `generate_data.py` cuando se ejecuta
`python generate_data.py` en la máquina local. No lo crea Amplify ni el navegador.

1. **Datos de entrada (sintéticos).** El script genera 3 CSV en `data/`:
   `products.csv`, `sales.csv` e `inventory.csv`. Se generan con números
   aleatorios con semilla fija, así que son reproducibles. No son datos reales.
2. **Unión.** Los 3 CSV se unen por `product_id`.
3. **Métricas por producto.** El script calcula, con fórmulas, el promedio diario,
   los días de cobertura, los días sin ventas, la variación vs 2025, el stock
   ideal, el capital inmovilizado, la compra sugerida y el estado.
4. **Resumen (`summary`).** Son los totales generales, calculados sobre las
   métricas de todos los productos: cuántos productos hay en cada estado y la
   suma del capital inmovilizado.
5. **Escritura.** El script guarda todo en `web/data.json` con esta estructura:

   - `summary`: totales generales (alimentan las tarjetas del panel).
   - `products`: métricas, recomendación y ventas mensuales de cada producto
     (alimentan la tabla, la dona y los gráficos).

La página `index.html` no calcula nada: solo lee `data.json` y lo dibuja.
Los cálculos son reales y verificables; los datos de entrada son sintéticos.
Cada vez que se ejecuta el script, `data.json` se sobrescribe, y hay que hacer
commit y push para que Amplify publique la versión nueva.

## Métricas

| Métrica | Definición |
|---|---|
| **Promedio diario** | Unidades vendidas en los últimos 30 días ÷ 30. |
| **Días de cobertura** | `stock ÷ promedio_diario`. Cuántos días durará el stock al ritmo actual de ventas. |
| **Días sin ventas** | Días transcurridos desde la última venta registrada del producto. |
| **Cambio interanual (YoY)** | Ventas de los últimos 30 días vs los mismos 30 días del año anterior, en porcentaje. |
| **Stock ideal** | `promedio_diario × 30` (30 días de cobertura). |
| **Capital inmovilizado** | `max(0, stock − stock_ideal) × cost`. Coste del stock que supera 30 días de cobertura. |
| **Compra sugerida** | `max(0, stock_ideal − stock)`. Unidades necesarias para alcanzar 30 días de cobertura. |

## Clasificación de estados

Evaluados en este orden de prioridad:

| Estado | Criterio |
|---|---|
| `no_sales` | ≥ 30 días sin ventas |
| `stockout_risk` | Cobertura < 7 días |
| `overstock` | Cobertura > 45 días |
| `ok` | El resto |

Los umbrales son constantes al inicio de `generate_data.py`.

## Recomendaciones

Cada producto recibe una recomendación breve en español. Por defecto es basada en reglas (números exactos garantizados). Opcionalmente, Amazon Bedrock la redacta. **La IA nunca calcula números**: solo reformula los hechos que el código ya calculó. Si una llamada a Bedrock falla, ese producto regresa automáticamente al texto basado en reglas.

## Cómo ejecutar localmente

**Requisitos:** Python 3.9+, pandas, numpy.

```bash
# 1. Instalar dependencias
pip install pandas numpy

# 2. Generar los datos (crea data/*.csv y web/data.json)
python generate_data.py

# 3. Servir el dashboard localmente
python -m http.server 8080 --directory web
# Abrir http://localhost:8080
```

No abras `index.html` haciendo doble clic: el navegador bloquea la lectura de `data.json` desde una ruta de archivo local.

**Con recomendaciones de Amazon Bedrock (opcional):**

```bash
# Requisito adicional: boto3 y credenciales AWS con permiso bedrock:InvokeModel
pip install boto3

python generate_data.py --bedrock
# Modelo por defecto: us.amazon.nova-micro-v1:0 en us-east-1
# Verifica el ID exacto del modelo en tu consola de Bedrock
```

El flag `--bedrock` llama a **Amazon Nova Micro** en us-east-1 una vez por producto (30 llamadas). Solo corre en la máquina local, nunca desde el navegador.

## Cómo desplegar en AWS Amplify Hosting

1. Hacer push del repositorio a GitHub (rama `main`), incluyendo `web/data.json`.
2. Consola AWS → **Amplify** → *Create new app* → *Host web app*.
3. Conectar el repositorio GitHub y seleccionar la rama `main`.
4. Confirmar que `amplify.yml` está en la raíz del repositorio (sitio estático, `baseDirectory: web`, sin paso de build).
5. Desplegar. Amplify sirve la carpeta `web/` automáticamente.
6. La URL pública tiene el formato `https://<branch>.<app-id>.amplifyapp.com`.

Cada `git push` redespliega el sitio automáticamente. Después de regenerar los datos, haz commit y push del nuevo `web/data.json`.

> ⚠️ **`amplify.yml` debe estar siempre en la raíz del repositorio.**
>
> Amplify Hosting busca ese archivo en la raíz. Si lo mueves a `infra/` u otra carpeta,
> Amplify no lo encuentra, activa su detección automática y puede publicar la carpeta
> equivocada o exigir un paso de build que no existe — el sitio se despliega vacío o falla.
>
> La carpeta `infra/` es para plantillas de CloudFormation, que están fuera del alcance
> de este MVP. `amplify.yml` va en la raíz, siempre.

## Costo mensual estimado

| Servicio | Uso estimado | Costo aprox. |
|---|---|---|
| AWS Amplify Hosting | Sitio estático pequeño, tráfico bajo | Pocos centavos |
| Amazon Bedrock (opcional) | 30 llamadas a Nova Micro, corridas una vez | < $0.01 |
| **Total** | | **Menos de ~$2 por mes** |

Mantén una **alerta de AWS Budget de $20** como medida de seguridad. Verifica los precios actuales en la página de precios de cada servicio.

## Seguridad

- Sin credenciales en el repositorio ni en el navegador.
- Credenciales AWS solo en la máquina local que ejecuta el script.
- Datos 100% sintéticos. Sin datos personales en los prompts de Bedrock, solo métricas de productos.
- Solo HTTPS (garantizado por Amplify).
- IAM con privilegio mínimo: `bedrock:InvokeModel` sobre el modelo elegido únicamente.
- La página escapa todo el texto de `data.json` antes de renderizarlo.
- Sin login en esta versión (ver trabajo futuro).

## Trabajo futuro

- **Autenticación:** Amazon Cognito (login de gerentes).
- **Capa de datos:** Amazon S3 + AWS Glue Crawler + Amazon Athena (escala a millones de filas).
- **Analytics avanzado:** Amazon QuickSight.
- **Validación con datos reales:** [Corporación Favorita en Kaggle](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting) (solo enlace; no descargar al repositorio).
- **Monitoreo de costos:** gráfica de AWS Cost Explorer consultada offline por el script.

---

*Hackathon: AWS desde Cero (Código Facilito + AWS), Challenge 2: Data Intelligence. Fecha límite: 14 de diciembre de 2026, 23:59 (UTC−6).*
