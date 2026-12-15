# Envío a *Applied Energy* (Elsevier) · lista de comprobación

Applied Energy es Q1 (SJR 2,86; factor de impacto ≈ 11–12 según la fuente). Todo lo de esta carpeta se regenera con `bash paper/make_submission.sh` desde la raíz del repositorio.

| Archivo | Para qué campo del sistema de envío |
|---|---|
| `manuscript.pdf` | Manuscrito (doble espacio, números de línea, referencias numeradas por orden de aparición) |
| `latex_source.zip` | Fuentes LaTeX (`elsarticle`, compila tal cual; incluye `main.bbl`) |
| `highlights.txt` | *Highlights*: 5 viñetas de ≤ 85 caracteres, archivo aparte |
| `graphical_abstract.png` | *Graphical abstract* (2679 × 1056 px; mínimo 1328 × 531): recomendado, no obligatorio |
| `cover_letter.md` | Carta al editor (pegarla en el campo o exportarla a PDF) |
| `suggested_reviewers.md` | Revisores sugeridos (opcional; verificar antes) |
| `preprint.pdf` | Versión a un espacio para arXiv |
| `arxiv_source.zip`, `arxiv_metadata.txt`, `ARXIV.md` | Paquete de arXiv y guía paso a paso |

## Comprobado frente a la guía para autores

* Resumen ≤ 250 palabras (tiene 250); 6 palabras clave (máximo 7).
* *Highlights*: 3–5 viñetas, ≤ 85 caracteres con espacios.
* Referencias numeradas en el orden de citación, con DOI. Las 28 se cotejaron con Crossref y arXiv.
* Declaraciones: CRediT, intereses en conflicto, financiación, disponibilidad de datos y la declaración de IA con el título y la redacción actuales de Elsevier (*Declaration of generative AI and AI-assisted technologies in the manuscript preparation process*), antes de las referencias.
* Nomenclatura al principio, habitual en Applied Energy.
* Figuras vectoriales (PDF), legibles en blanco y negro gracias a las etiquetas.

## Lo que solo puedes hacer tú

1. Añadir correo y afiliación en `paper/main.tex` (`\author`, `\address`, `\ead`) y regenerar.
2. Leer y aceptar la declaración de IA (`paper/sections/ai_statement.tex`).
3. Crear la cuenta en Editorial Manager y enviar; el sistema pide además confirmar originalidad y conflictos.
4. Subir el preprint a arXiv el mismo día del envío o al siguiente, siguiendo [`ARXIV.md`](ARXIV.md).
