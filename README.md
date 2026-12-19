# cooking-log

Aplicación de escritorio para guardar recetas y los ingredientes que hay en casa.

## Instalar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Ejecutar

```bash
.venv/bin/python app.py
```

## Tests

```bash
.venv/bin/python -m unittest
```

## Datos

Están en `data/recetas.json` y `data/despensa.json`. Se pueden editar a mano,
con la app cerrada. Si falta alguno, se crea vacío al arrancar.

- Una receta es una lista de pasos (textos) y una lista de ingredientes.
- Cada ingrediente aparece una sola vez, con cantidad opcional. En el JSON,
  `cantidad` es un número con punto decimal (`0.25`), o `null` si no se mide:
  `{"nombre": "aceite de oliva", "cantidad": null, "unidad": ""}`.
- Los nombres se estandarizan al guardar desde la app: minúsculas, sin paréntesis
  y con la forma ya usada en otras recetas o en la despensa. Al comparar no
  importan las tildes ni el plural («tomate cherry» es «tomates cherry»).
- La despensa es una lista de ingredientes con el mismo formato. También vale
  poner solo el nombre (`"arroz"`) si no importa la cantidad.
- «¿Qué cocino?» compara las cantidades para las raciones originales de la receta
  y convierte entre g/kg y ml/cl/l. Si falta alguna cantidad o las unidades no se
  pueden comparar («1 paquete» y «150 g»), basta con tener el ingrediente.
- «Cocinado» resta de la despensa lo usado para las raciones elegidas, tras
  enseñar un resumen. Lo que se acaba desaparece de la lista; lo que no tiene
  cantidad o no se puede comparar se queda igual.
- Los básicos siempre disponibles (`BASICOS`) y cuántos ingredientes pueden
  faltar en «Casi puedo hacer» (`MAX_FALTAN`) se cambian en `logic.py`.

## Aspecto

Los colores y estilos están en `estilo.py`.
