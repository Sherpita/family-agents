# Reglas comunes para UI profesional + Checklist pre-entrega

> **Traducción al español** de `pro-rules.md` — fuente upstream verbatim: [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) v2.15.0 (MIT, © 2024 Next Level Builder). La versión EN es la fuente canónica: ante divergencia, manda la versión EN. sha256 de la fuente EN (bytes LF): `a70245dd2ddd295d363cb162269aa692fae82ace82f435caf91ef79f5433565f`. Traducción: 2026-12-24 (canon cont. 39). No se traducen: nombres de tokens/APIs/comandos y citas textuales.

Carga este fichero antes de la entrega final de UI de apps nativas/móviles (iOS/Android/React Native/Flutter), o cuando el usuario reporte que la UI «no se ve profesional» y la causa no sea obvia desde la tabla de prioridades de SKILL.md.

**Nota de alcance:** todo lo siguiente apunta a UI de apps nativas/móviles. Para patrones de interacción web/desktop, usa en su lugar el Quick Reference agnóstico de stack enlazado directamente desde `SKILL.md` — estas tablas asumen touch targets, safe areas y convenciones de gestos de plataforma que no aplican 1:1 al web desktop.

Estos son problemas frecuentemente pasados por alto que hacen que una UI parezca poco profesional.

## Contenidos

- [Iconos y Elementos Visuales](#iconos-y-elementos-visuales)
- [Interacción (App)](#interacción-app)
- [Contraste Claro/Oscuro](#contraste-clarooscuro)
- [Layout y Espaciado](#layout-y-espaciado)
- [Checklist Pre-entrega (canónico — el único)](#checklist-pre-entrega-canónico--el-único)

## Iconos y Elementos Visuales

| Regla | Estándar | Evitar | Por qué importa |
|------|----------|--------|----------------|
| **Nada de emojis como iconos estructurales** | Usa iconos vectoriales (p. ej., Lucide, react-native-vector-icons, @expo/vector-icons). | Usar emojis (🎨 🚀 ⚙️) para navegación, ajustes o controles del sistema. | Los emojis dependen de la fuente, son inconsistentes entre plataformas y no se pueden controlar vía design tokens. |
| **Assets solo vectoriales** | Usa SVG o iconos vectoriales de plataforma que escalan limpiamente y soportan theming. | Iconos PNG rasterizados que se ven borrosos o pixelados. | Garantiza escalabilidad, renderizado nítido y adaptabilidad a modo claro/oscuro. |
| **Semántica contextual** | Elige la semántica desde el uso, no desde el glifo: oculta los iconos decorativos junto a texto visible del árbol de accesibilidad; da alternativa textual a los iconos significativos autónomos; da nombre accesible a los controles-icono y expone el estado selected/pressed/expanded cuando aplique. | Tratar un nombre de icono como permanentemente decorativo, significativo o interactivo. | El mismo glifo puede servir a propósitos distintos en distintos componentes. |
| **Estados de interacción estables** | Usa transiciones de color, opacidad o elevación para los estados de press sin cambiar los límites del layout. | Transforms que desplazan el layout y mueven el contenido circundante o provocan jitter visual. | Previene interacciones inestables y preserva el movimiento fluido y la calidad percibida en móvil. |
| **Logos de marca correctos** | Usa assets de marca oficiales y sigue sus guías de uso (espaciado, color, área de respeto). | Adivinar paths de logos, recolorearlos sin autorización o modificar proporciones. | Previene el mal uso de marca y asegura el cumplimiento legal/de plataforma. |
| **Tamaños de icono consistentes** | Define los tamaños de icono como design tokens (p. ej., icon-sm, icon-md = 24pt, icon-lg). | Mezclar valores arbitrarios como 20pt / 24pt / 28pt al azar. | Mantiene el ritmo y la jerarquía visual en toda la interfaz. |
| **Consistencia de stroke** | Usa un grosor de stroke consistente dentro de la misma capa visual (p. ej., 1.5px o 2px). | Mezclar estilos de stroke grueso y fino arbitrariamente. | Los strokes inconsistentes reducen el pulido y la cohesión percibidos. |
| **Disciplina filled vs outline** | Usa un solo estilo de icono por nivel de jerarquía. | Mezclar iconos filled y outline en el mismo nivel de jerarquía. | Mantiene la claridad semántica y la coherencia estilística. |
| **Mínimo de touch target** | Usa al menos 44pt en iOS y 48dp en Android; expande el área de hit cuando el icono visual sea menor. | Iconos pequeños sin área de tap expandida, o una sola unidad reutilizada entre plataformas. | Alineado con la guía de targets específica de cada plataforma. |
| **Alineación de iconos** | Alinea los iconos a la baseline del texto y mantiene un padding consistente. | Iconos desalineados o espaciado inconsistente a su alrededor. | Previene desequilibrios visuales sutiles que reducen la calidad percibida. |
| **Contraste de iconos** | Los iconos significativos y los límites de control necesitan al menos 3:1 contra los colores adyacentes; los iconos decorativos no deben llevar información. | Iconos de bajo contraste que llevan significado o estado. | Aplica el rol de contraste no textual en vez de una regla de tamaño de texto. |

## Interacción (App)

| Regla | Hacer | No hacer |
|------|----|----- |
| **Feedback de tap** | Da feedback de pressed claro (ripple/opacidad/elevación) en 80-150ms | Sin respuesta visual al tap |
| **Timing de animación** | Usa tokens compartidos elegidos por distancia, complejidad, plataforma y contexto del usuario | Una duración/easing copiada a todas las transiciones |
| **Focus de accesibilidad** | Asegura que el orden de focus del screen reader coincida con el orden visual y que las etiquetas sean descriptivas | Controles sin etiqueta o recorrido de focus confuso |
| **Claridad del estado disabled** | Usa semántica disabled (`disabled`/props nativas de disabled), énfasis reducido y sin acción de tap | Controles que parecen tappable pero no hacen nada |
| **Mínimo de touch target** | Mantén áreas de tap >=44x44pt (iOS) o >=48x48dp (Android); expande el hit area cuando el icono sea menor | Targets de tap diminutos o hit areas de solo icono sin padding |
| **Prevención de conflictos de gestos** | Mantén un gesto primario por región y evita conflictos tap/drag anidados | Gestos superpuestos que causan acciones accidentales |
| **Controles nativos semánticos** | Prefiere primitivas interactivas nativas (`Button`, `Pressable`, equivalentes de plataforma) con roles de accesibilidad adecuados | Contenedores genéricos usados como controles primarios sin semántica |

## Contraste Claro/Oscuro

| Regla | Hacer | No hacer |
|------|----|----- |
| **Legibilidad de superficies (claro)** | Mantén las cards/superficies claramente separadas del background con opacidad/elevación suficiente | Superficies demasiado transparentes que difuminan la jerarquía |
| **Contraste de texto (claro)** | Mantén el contraste del texto de cuerpo >=4.5:1 contra superficies claras | Texto de cuerpo gris de bajo contraste |
| **Contraste de texto (oscuro)** | Mantén el contraste del texto normal >=4.5:1 sobre superficies oscuras; 3:1 solo para texto grande o UI no textual | Texto normal atenuado que queda por debajo del umbral de texto |
| **Visibilidad de bordes y divisores** | Asegura que los separadores sean visibles en ambos temas (no solo en modo claro) | Bordes específicos de un tema que desaparecen en uno de los modos |
| **Paridad de contraste de estados** | Mantén los estados pressed/focused/disabled igualmente distinguibles en tema claro y oscuro | Definir estados de interacción solo para un tema |
| **Theming dirigido por tokens** | Usa tokens de color semánticos mapeados por tema en superficies/textos/iconos de la app | Valores hex hardcodeados por pantalla |
| **Legibilidad de scrim y modales** | Mide el resultado compuesto y usa un scrim lo bastante fuerte para aislar el contenido en primer plano | Reutilizar una opacidad sin comprobar el background real |

## Layout y Espaciado

| Regla | Hacer | No hacer |
|------|----|----- |
| **Cumplimiento de safe areas** | Respeta las safe areas superior/inferior en todos los headers fijos, tab bars y barras CTA | Colocar UI fija bajo el notch, la status bar o el área de gestos |
| **Despeje de barras del sistema** | Añade espaciado para status/navigation bars y el gesture home indicator | Dejar que el contenido tappable colisione con el chrome del OS |
| **Ancho de contenido consistente** | Mantén un ancho de contenido predecible por clase de dispositivo (teléfono/tablet) | Mezclar anchos arbitrarios entre pantallas |
| **Ritmo de espaciado 8dp** | Usa un sistema de espaciado 4/8dp consistente para padding/gaps/espaciado de secciones | Incrementos de espaciado aleatorios sin ritmo |
| **Medida de texto legible** | Mantén el texto largo legible en dispositivos grandes (evita párrafos de borde a borde en tablets) | Texto largo a ancho completo que daña la legibilidad |
| **Jerarquía de espaciado entre secciones** | Define niveles de ritmo vertical claros (p. ej., 16/24/32/48) por jerarquía | Niveles de UI similares con espaciado inconsistente |
| **Gutters adaptativos por breakpoint** | Aumenta los insets horizontales en anchos mayores y en landscape | El mismo gutter estrecho en todos los tamaños/orientaciones de dispositivo |
| **Coexistencia de scroll y elementos fijos** | Añade insets de contenido inferior/superior para que las listas no queden ocultas tras barras fijas | Contenido de scroll obstruido por headers/footers sticky |

---

## Checklist Pre-entrega (canónico — el único)

Antes de entregar código de UI de app, verifica cada ítem de abajo. Empieza por los pasos de proceso y luego los checkboxes por área.

### Proceso
- [ ] Ejecutaste solo búsquedas relevantes para la interfaz, como `"keyboard focus modal" --domain ux` para el comportamiento de teclado en modales
- [ ] Repasaste el Quick Reference §1–§3 (CRITICAL + HIGH, enlazado en `SKILL.md`) como pasada final
- [ ] Probaste en 375px (teléfono pequeño) y en orientación landscape
- [ ] Verificaste el comportamiento con **reduced-motion** activado y con **Dynamic Type**/el tamaño de texto del sistema más grande
- [ ] Comprobaste el contraste del modo oscuro de forma independiente (nunca asumas que los valores del modo claro se trasladan)
- [ ] Confirmaste que todos los touch targets son ≥44pt y que no hay contenido oculto tras las safe areas

### Calidad Visual
- [ ] No hay emojis usados como iconos (usa SVG)
- [ ] Todos los iconos provienen de una familia y un estilo de iconos consistentes
- [ ] Los assets de marca oficiales se usan con las proporciones correctas y su área de respeto
- [ ] Los visuales del estado pressed no desplazan los límites del layout ni causan jitter
- [ ] Los tokens de tema semánticos se usan de forma consistente (sin colores hardcodeados ad-hoc por pantalla)

### Interacción
- [ ] Todos los elementos tappable dan feedback de pressed claro (ripple/opacidad/elevación)
- [ ] Los touch targets cumplen el tamaño mínimo (>=44x44pt iOS, >=48x48dp Android)
- [ ] El timing de micro-interacciones usa tokens compartidos apropiados para la plataforma y se mantiene responsivo en contexto
- [ ] Los estados disabled son visualmente claros y no interactivos
- [ ] El orden de focus del screen reader coincide con el orden visual y las etiquetas interactivas son descriptivas
- [ ] Las regiones de gesto evitan interacciones anidas/en conflicto (conflictos tap/drag/swipe-back)

### Modo Claro/Oscuro
- [ ] Contraste del texto primario >=4.5:1 tanto en modo claro como en oscuro
- [ ] Contraste del texto primario y secundario normal >=4.5:1 en ambos modos
- [ ] Divisores/bordes y estados de interacción distinguibles en ambos modos
- [ ] El scrim de modal/drawer se mide contra el background real y preserva la legibilidad del primer plano
- [ ] Ambos temas se prueban antes de la entrega (no se infieren desde un único tema)

### Layout
- [ ] Las safe areas se respetan en headers, tab bars y barras CTA inferiores
- [ ] El contenido de scroll no queda oculto tras barras fijas/sticky
- [ ] Verificado en teléfono pequeño, teléfono grande y tablet (portrait + landscape)
- [ ] Los insets/gutters horizontales se adaptan correctamente por tamaño de dispositivo y orientación
- [ ] Se mantiene el ritmo de espaciado 4/8dp en los niveles de componente, sección y página
- [ ] La medida del texto largo sigue siendo legible en dispositivos grandes (sin párrafos de borde a borde)

### Accesibilidad
- [ ] Los iconos decorativos junto a texto visible están ocultos del árbol de accesibilidad (`aria-hidden="true"` en web o el equivalente nativo)
- [ ] Las imágenes/iconos significativos sin texto equivalente visible tienen alternativa textual
- [ ] Los controles-icono tienen nombre accesible y anuncian el estado selected/pressed/expanded aplicable
- [ ] Los campos de formulario tienen labels, hints y mensajes de error claros
- [ ] El color no es el único indicador
- [ ] Reduced motion y tamaño de texto dinámico soportados sin romper el layout
- [ ] La UI sticky y los overlays no ocultan el focus del teclado
- [ ] Las interacciones de drag y solo-swipe tienen alternativas con botón/teclado
- [ ] La autenticación permite gestores de contraseñas y pegar, con una alternativa no cognitiva
- [ ] El contenido con rotación automática tiene controles de pausa/parada y se detiene con focus o reduced motion
- [ ] Los formularios fallidos conservan los errores inline por campo; los multi-error también dan focus a un resumen de errores enlazado tras el submit
