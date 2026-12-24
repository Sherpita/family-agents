# Quick Reference — Conjunto completo de reglas (las 10 categorías)

> **Traducción al español** de `quick-reference.md` — fuente upstream verbatim: [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) v2.15.0 (MIT, © 2024 Next Level Builder). La versión EN es la fuente canónica: ante divergencia, manda la versión EN. sha256 de la fuente EN (bytes LF): `96abf9945ed3f0b14a304d45a4d0a1453cce37f8130977caad0940415167eb3c`. Traducción: 2026-12-24 (canon cont. 39). No se traducen: los identificadores de reglas (claves `slug` en backticks, alineadas con data/ux-guidelines.csv), los nombres de tokens/APIs/comandos y las referencias a estándares (WCAG, HIG, MD).

Carga este fichero al hacer una pasada de review/auditoría de UI, o cuando necesites el checklist completo de una categoría más allá de la tabla de prioridades de SKILL.md. Cada regla está también verbatim en `data/ux-guidelines.csv` / `data/app-interface.csv` y es alcanzable vía búsqueda `--domain ux` / `--domain web` — este fichero es un índice estático para escaneo rápido sin ida y vuelta de búsqueda.

## Contenidos

- [1. Accesibilidad (CRITICAL)](#1-accesibilidad-critical)
- [2. Touch e Interacción (CRITICAL)](#2-touch-e-interacción-critical)
- [3. Rendimiento (HIGH)](#3-rendimiento-high)
- [4. Selección de estilo (HIGH)](#4-selección-de-estilo-high)
- [5. Layout y Responsive (HIGH)](#5-layout-y-responsive-high)
- [6. Tipografía y Color (MEDIUM)](#6-tipografía-y-color-medium)
- [7. Animación (MEDIUM)](#7-animación-medium)
- [8. Formularios y Feedback (MEDIUM)](#8-formularios-y-feedback-medium)
- [9. Patrones de Navegación (HIGH)](#9-patrones-de-navegación-high)
- [10. Gráficos y Datos (LOW)](#10-gráficos-y-datos-low)

## Quick Reference

### 1. Accesibilidad (CRITICAL)

- `color-contrast` - Ratio mínimo 4.5:1 para texto normal (texto grande 3:1); Material Design
- `focus-states` - Anillos de focus visibles en elementos interactivos (2–4px; Apple HIG, MD)
- `alt-text` - Alt descriptivo para imágenes significativas
- `aria-labels` - aria-label para botones de solo icono; accessibilityLabel en nativo (Apple HIG)
- `icon-context` - La semántica depende del uso: los iconos decorativos junto a texto visible se ocultan del árbol de accesibilidad; los iconos significativos necesitan alternativa textual; los controles-icono necesitan nombre accesible y estado aplicable
- `keyboard-nav` - El orden de Tab coincide con el orden visual; soporte de teclado completo (Apple HIG)
- `form-labels` - Usa label con atributo for
- `skip-links` - Saltar al contenido principal para usuarios de teclado
- `heading-hierarchy` - h1→h6 secuenciales, sin saltos de nivel
- `color-not-only` - No transmitas información solo por color (añade icono/texto)
- `dynamic-type` - Soporta el escalado de texto del sistema; evita truncamientos cuando el texto crece (Apple Dynamic Type, MD)
- `reduced-motion` - Respeta prefers-reduced-motion; reduce/desactiva animaciones cuando se solicite (Apple Reduced Motion API, MD)
- `voiceover-sr` - accessibilityLabel/accessibilityHint significativos; orden de lectura lógico para VoiceOver/screen readers (Apple HIG, MD)
- `escape-routes` - Ofrece cancelar/volver en modales y flujos multi-paso (Apple HIG)
- `keyboard-shortcuts` - Preserva los atajos del sistema y de accesibilidad; ofrece alternativas de teclado para drag-and-drop (Apple HIG)
- `focus-not-obscured` - La UI sticky, los overlays y los banners no deben ocultar el control con focus de teclado (WCAG 2.2 AA)
- `focus-not-obscured-enhanced` - Mantén visible el componente completo con focus (WCAG 2.2 AAA)
- `focus-appearance` - Verifica el área del indicador de focus y el contraste de estado 3:1; el focus visible por sí solo no basta (WCAG 2.2 AAA)
- `dragging-alternative` - Toda acción de drag controlada por el autor necesita alternativa de un solo puntero y de teclado (WCAG 2.2 AA)
- `web-target-size` - Los targets de puntero en web necesitan 24×24 px CSS o una excepción documentada; no sustituyas por unidades nativas (WCAG 2.2 AA)
- `consistent-help` - Los mecanismos de ayuda repetidos mantienen el mismo orden relativo entre un conjunto de páginas (WCAG 2.2 A)
- `redundant-entry` - Reutiliza la información ya suministrada en el mismo proceso salvo que re-ingresarla sea esencial (WCAG 2.2 A)
- `accessible-authentication` - Permite gestores de contraseñas y pegar; ofrece una vía de autenticación no cognitiva (WCAG 2.2 Minimum, AA). El criterio Enhanced AAA no está representado en el dataset
- `auto-rotation-controls` - Los carruseles y contenido en movimiento necesitan controles de pausa/parada y deben detenerse con focus o reduced motion (WAI)
- `contextual-live-badge-updates` - Anuncia un conteo/estado cambiado como frase contextual completa sin mover el focus; usa una región live/status apropiada y actualizaciones atómicas solo cuando haga falta

### 2. Touch e Interacción (CRITICAL)

- `touch-target-size` - Mín. 44×44pt (Apple) / 48×48dp (Material); extiende el hit area más allá de los límites visuales si es necesario
- `touch-spacing` - Separación mínima de 8px/8dp entre touch targets (Apple HIG, MD)
- `hover-vs-tap` - Usa click/tap para las interacciones primarias; no dependas solo del hover
- `loading-buttons` - Deshabilita el botón durante operaciones asíncronas; muestra spinner o progreso
- `error-feedback` - Mensajes de error claros cerca del problema
- `cursor-pointer` - Añade cursor-pointer a los elementos clicables (Web)
- `gesture-conflicts` - Evita el swipe horizontal en el contenido principal; prefiere scroll vertical
- `tap-delay` - Usa touch-action: manipulation para reducir el retardo de 300ms (Web)
- `standard-gestures` - Usa los gestos estándar de plataforma de forma consistente; no los redefinas (p. ej. swipe-back, pinch-zoom) (Apple HIG)
- `system-gestures` - No bloquees los gestos del sistema (Control Center, swipe-back, etc.) (Apple HIG)
- `press-feedback` - Feedback visual al presionar (ripple/highlight; state layers de MD)
- `haptic-feedback` - Usa háptica para confirmaciones y acciones importantes; evita el abuso (Apple HIG)
- `gesture-alternative` - No dependas de interacciones de solo gesto; ofrece siempre controles visibles para acciones críticas
- `safe-area-awareness` - Mantén los touch targets primarios lejos del notch, Dynamic Island, gesture bar y bordes de pantalla
- `no-precision-required` - Evita exigir taps pixel-perfect sobre iconos pequeños o bordes finos
- `swipe-clarity` - Las acciones de swipe deben mostrar affordance o pista clara (chevron, label, tutorial)
- `drag-threshold` - Usa un umbral de movimiento antes de iniciar el drag para evitar drags accidentales

### 3. Rendimiento (HIGH)

- `image-optimization` - Usa WebP/AVIF, imágenes responsive (srcset/sizes), lazy load de assets no críticos
- `image-dimension` - Declara width/height o usa aspect-ratio para prevenir layout shift (Core Web Vitals: CLS)
- `font-loading` - Usa font-display: swap/optional para evitar texto invisible (FOIT); reserva espacio para reducir layout shift (MD)
- `font-preload` - Precarga solo fuentes críticas; evita abusar del preload en cada variante
- `critical-css` - Prioriza el CSS above-the-fold (inline critical CSS o stylesheet de carga temprana)
- `lazy-loading` - Lazy load de componentes no-hero vía dynamic import / route-level splitting
- `bundle-splitting` - Divide el código por ruta/feature (React Suspense / Next.js dynamic) para reducir la carga inicial y el TTI
- `third-party-scripts` - Carga scripts de terceros async/defer; audita y elimina los innecesarios (MD)
- `reduce-reflows` - Evita lecturas/escrituras de layout frecuentes; agrupa lecturas DOM y luego escrituras
- `content-jumping` - Reserva espacio para contenido asíncrono para evitar saltos de layout (Core Web Vitals: CLS)
- `lazy-load-below-fold` - Usa loading="lazy" para imágenes y media pesado bajo el fold
- `virtualize-lists` - Virtualiza listas con 50+ ítems para mejorar eficiencia de memoria y rendimiento de scroll
- `main-thread-budget` - Mantén el trabajo por frame bajo ~16ms para 60fps; mueve las tareas pesadas fuera del main thread (HIG, MD)
- `progressive-loading` - Usa skeleton screens / shimmer en vez de spinners bloqueantes largos para operaciones >1s (Apple HIG)
- `input-latency` - Mantén la latencia de input bajo ~100ms para taps/scrolls (estándar de responsividad de Material)
- `tap-feedback-speed` - Da feedback visual dentro de los 100ms del tap (Apple HIG)
- `debounce-throttle` - Usa debounce/throttle para eventos de alta frecuencia (scroll, resize, input)
- `offline-support` - Ofrece mensajes de estado offline y fallback básico (PWA / móvil)
- `network-fallback` - Ofrece modos degradados para redes lentas (imágenes de menor resolución, menos animaciones)

### 4. Selección de estilo (HIGH)

- `style-match` - Haz coincidir el estilo con el tipo de producto (usa `--design-system` para recomendaciones)
- `consistency` - Usa el mismo estilo en todas las páginas
- `no-emoji-icons` - Usa iconos SVG (Heroicons, Lucide), no emojis
- `color-palette-from-product` - Elige la paleta desde el producto/industria (busca `--domain color`)
- `effects-match-style` - Sombras, blur y radio alineados con el estilo elegido (glass / flat / clay etc.)
- `platform-adaptive` - Respeta los idiomas de plataforma (iOS HIG vs Material): navegación, controles, tipografía, motion
- `state-clarity` - Haz que los estados hover/pressed/disabled sean visualmente distintos manteniéndose on-style (state layers de Material)
- `elevation-consistent` - Usa una escala de elevación/sombra consistente para cards, sheets y modales; evita valores de sombra aleatorios
- `dark-mode-pairing` - Diseña las variantes claro/oscuro juntas para mantener marca, contraste y estilo consistentes
- `icon-style-consistent` - Usa un solo set de iconos/lenguaje visual (grosor de stroke, radio de esquinas) en todo el producto
- `system-controls` - Prefiere controles nativos/sistema sobre los totalmente personalizados; personaliza solo cuando el branding lo requiera (Apple HIG)
- `blur-purpose` - Usa blur para indicar dismiss del background (modales, sheets), no como decoración (Apple HIG)
- `primary-action` - Cada pantalla debe tener un solo CTA primario; las acciones secundarias visualmente subordinadas (Apple HIG)

### 5. Layout y Responsive (HIGH)

- `viewport-meta` - width=device-width initial-scale=1 (nunca desactives el zoom)
- `mobile-first` - Diseña mobile-first y luego escala a tablet y desktop
- `breakpoint-consistency` - Usa breakpoints sistemáticos (p. ej. 375 / 768 / 1024 / 1440)
- `readable-font-size` - Mín. 16px de texto de cuerpo en móvil (evita el auto-zoom de iOS)
- `line-length-control` - Móvil 35–60 caracteres por línea; desktop 60–75
- `horizontal-scroll` - Sin scroll horizontal en móvil; asegura que el contenido quepa en el ancho del viewport
- `spacing-scale` - Usa sistema de espaciado incremental 4pt/8dp (Material Design)
- `touch-density` - Mantén el espaciado de componentes cómodo para touch: ni apretado ni causante de mis-taps
- `container-width` - Max-width consistente en desktop (max-w-6xl / 7xl)
- `z-index-management` - Define una escala de z-index por capas (p. ej. 0 / 10 / 20 / 40 / 100 / 1000)
- `fixed-element-offset` - La navbar/bottom bar fija debe reservar padding seguro para el contenido subyacente
- `scroll-behavior` - Evita regiones de scroll anidadas que interfieran con la experiencia de scroll principal
- `viewport-units` - Prefiere min-h-dvh sobre 100vh en móvil
- `orientation-support` - Mantén el layout legible y operable en landscape
- `content-priority` - Muestra el contenido core primero en móvil; pliega u oculta el secundario
- `visual-hierarchy` - Establece jerarquía vía tamaño, espaciado, contraste — no solo color
- `compact-label-overflow` - Elige badge, status tag, filter chip o valor removible según su semántica; mantén las etiquetas esenciales disponibles y revela al usuario (puntero y teclado) todo truncamiento inevitable
- `chip-collection-reflow` - Repliega la colección antes de encoger etiquetas; haz que el resumen de overflow `+n` sea un disclosure operable en vez de ocultar valores

### 6. Tipografía y Color (MEDIUM)

- `line-height` - Usa 1.5-1.75 para texto de cuerpo
- `line-length` - Limítalo a 65-75 caracteres por línea
- `font-pairing` - Haz coincidir las personalidades tipográficas de heading/cuerpo
- `font-scale` - Escala tipográfica consistente (p. ej. 12 14 16 18 24 32)
- `contrast-readability` - Texto más oscuro sobre fondos claros (p. ej. slate-900 sobre blanco)
- `text-styles-system` - Usa el sistema tipográfico de plataforma: 11 estilos Dynamic Type de iOS / 5 roles tipográficos de Material (display, headline, title, body, label) (HIG, MD)
- `weight-hierarchy` - Usa font-weight para reforzar la jerarquía: headings Bold (600–700), cuerpo Regular (400), labels Medium (500) (MD)
- `color-semantic` - Define tokens de color semánticos (primary, secondary, error, surface, on-surface), no hex crudos en componentes (sistema de color de Material)
- `color-dark-mode` - El modo oscuro usa variantes tonales desaturadas/más claras, no colores invertidos; prueba el contraste por separado (HIG, MD)
- `color-accessible-pairs` - Los pares foreground/background deben cumplir 4.5:1 (AA) o 7:1 (AAA); verifica con herramientas (WCAG, MD)
- `color-not-decorative-only` - El color funcional (rojo de error, verde de éxito) debe incluir icono/texto; evita el significado solo por color (HIG, MD)
- `truncation-strategy` - Prefiere wrapping sobre truncamiento; cuando trunques usa ellipsis y ofrece el texto completo vía tooltip/expand (Apple HIG)
- `letter-spacing` - Respeta el letter-spacing por defecto de cada plataforma; evita tracking apretado en texto de cuerpo (HIG, MD)
- `number-tabular` - Usa cifras tabulares/monoespaciadas para columnas de datos, precios y timers para prevenir layout shift
- `whitespace-balance` - Usa el espacio en blanco intencionadamente para agrupar ítems relacionados y separar secciones; evita el desorden visual (Apple HIG)
- `heading-line-balance` - Usa wrapping balanceado en headings cortos como heurística progresiva controlada por el user-agent; mantén el wrapping natural legible y nunca fuerces las últimas palabras juntas con nonbreaking spaces indiscriminados
- `long-token-wrapping` - Deja que URLs, IDs y contenido del usuario refluyan con `overflow-wrap: anywhere` y un hijo de texto flex/grid encogible; no apliques `word-break: break-all` a prosa normal

### 7. Animación (MEDIUM)

- `duration-timing` - Elige tokens de motion compartidos por distancia, complejidad, plataforma y contexto del usuario; comprueba que el feedback siga siendo responsivo en vez de tratar un rango de duración como universal
- `transform-performance` - Usa solo transform/opacity; evita animar width/height/top/left
- `loading-states` - Ajusta el feedback a la espera esperada y a la guía de plataforma/componente; evita tanto indicadores parpadeantes para trabajo casi instantáneo como esperas largas sin explicación
- `excessive-motion` - Anima máx. 1-2 elementos clave por vista
- `easing` - Usa desceleración al llegar, aceleración al salir y motion lineal para progreso o rotación genuinamente de tasa constante
- `motion-meaning` - Toda animación debe expresar una relación causa-efecto, no ser solo decorativa (Apple HIG)
- `state-transition` - Los cambios de estado (hover / active / expanded / collapsed / modal) deben animarse suavemente, no de golpe
- `continuity` - Las transiciones de página/pantalla deben mantener continuidad espacial (shared element, slide direccional) (Apple HIG)
- `parallax-subtle` - Usa parallax con moderación; debe respetar reduced-motion y no causar desorientación (Apple HIG)
- `spring-physics` - Prefiere curvas spring/física sobre lineales o cubic-bezier para una sensación natural (animaciones fluidas de Apple HIG)
- `exit-faster-than-enter` - Animaciones de salida más cortas que las de entrada (~60–70% de la duración de entrada) para sentirse responsivo (MD motion)
- `stagger-sequence` - Escalona la entrada de ítems de lista/grid 30–50ms por ítem; evita reveals todo-a-la-vez o demasiado lentos (MD)
- `shared-element-transition` - Usa transiciones shared element / hero para continuidad visual entre pantallas (MD, HIG)
- `interruptible` - Las animaciones deben ser interrumpibles; el tap/gesto del usuario cancela la animación en curso inmediatamente (Apple HIG)
- `no-blocking-animation` - Nunca bloquees el input del usuario durante una animación; la UI debe permanecer interactiva (Apple HIG)
- `fade-crossfade` - Usa crossfade para reemplazo de contenido dentro del mismo contenedor (MD)
- `scale-feedback` - Scale sutil (0.95–1.05) al presionar cards/botones tappable; restaura al soltar (HIG, MD)
- `gesture-feedback` - Drag, swipe y pinch deben dar respuesta visual en tiempo real que siga al dedo (MD Motion)
- `hierarchy-motion` - Usa la dirección de translate/scale para expresar jerarquía: entrar desde abajo = más profundo, salir hacia arriba = volver (MD)
- `motion-consistency` - Unifica los tokens de duración/easing globalmente; todas las animaciones comparten el mismo ritmo y sensación
- `opacity-threshold` - Los elementos que se desvanecen no deben quedarse por debajo de opacidad 0.2; o se desvanecen del todo o permanecen visibles
- `modal-motion` - Los modales/sheets deben animarse desde su origen disparador (scale+fade o slide-in) para dar contexto espacial (HIG, MD)
- `navigation-direction` - La navegación forward anima a la izquierda/arriba; la backward a la derecha/abajo — mantén la dirección lógicamente consistente (HIG)
- `layout-shift-avoid` - Las animaciones no deben causar reflow de layout ni CLS; usa transform para cambios de posición
- `cancellable-state-transitions` - Los cambios de estado rápidos deben cancelar/reemplazar con seguridad las micro-interacciones previas, fijar explícitamente el nuevo estado final y nunca depender de un evento animation-end para la corrección

### 8. Formularios y Feedback (MEDIUM)

- `input-labels` - Label visible por input (no solo placeholder)
- `error-placement` - Muestra un error específico debajo del campo relacionado y conéctalo con aria-describedby
- `submit-feedback` - Estado de loading y luego success/error al enviar
- `ime-composition-enter` - Para atajos Enter personalizados en web, cancela el default del Enter gestionado antes del guard isComposing/229; mantén la confirmación del IME separada del submit, preserva la política de saltos de línea/modificadores y ofrece un botón de submit explícito
- `required-indicators` - Marca los campos requeridos (p. ej. asterisco)
- `empty-states` - Mensaje y acción útiles cuando no hay contenido
- `toast-dismiss` - Auto-dismiss de toasts en 3-5s
- `confirmation-dialogs` - Confirma antes de acciones destructivas
- `input-helper-text` - Ofrece helper text persistente debajo de inputs complejos, no solo placeholder (Material Design)
- `disabled-states` - Los elementos disabled usan opacidad reducida (0.38–0.5) + cambio de cursor + atributo semántico (MD)
- `progressive-disclosure` - Revela opciones complejas progresivamente; no abrumes al usuario desde el principio (Apple HIG)
- `inline-validation` - Valida al blur (no por pulsación); muestra el error solo cuando el usuario termina de escribir (MD)
- `input-type-keyboard` - Usa tipos de input semánticos (email, tel, number) para disparar el teclado móvil correcto (HIG, MD)
- `password-toggle` - Ofrece toggle mostrar/ocultar en campos de contraseña (MD)
- `autofill-support` - Usa atributos autocomplete / textContentType para que el sistema pueda autocompletar (HIG, MD)
- `undo-support` - Permite deshacer acciones destructivas o masivas (p. ej. toast "Undo delete") (Apple HIG)
- `success-feedback` - Confirma las acciones completadas con feedback visual breve (checkmark, toast, destello de color) (MD)
- `error-recovery` - Los mensajes de error deben incluir una vía de recuperación clara (retry, editar, link de ayuda) (HIG, MD)
- `multi-step-progress` - Los flujos multi-paso muestran indicador de paso o barra de progreso; permite volver atrás (MD)
- `form-autosave` - Los formularios largos deben autoguardar borradores para prevenir pérdida de datos al descartar por accidente (Apple HIG)
- `sheet-dismiss-confirm` - Confirma antes de descartar un sheet/modal con cambios sin guardar (Apple HIG)
- `error-clarity` - Los mensajes de error deben indicar causa + cómo arreglarlo (no solo "Invalid input") (HIG, MD)
- `field-grouping` - Agrupa campos relacionados lógicamente (fieldset/legend o agrupación visual) (MD)
- `read-only-distinction` - El estado read-only debe ser visual y semánticamente diferente de disabled (MD)
- `focus-management` - Tras un submit fallido con múltiples errores, da focus al resumen de errores; sin resumen, focus al primer campo inválido
- `error-summary` - Coloca un resumen focusable arriba tras un submit fallido, enlaza cada ítem con su campo inválido y conserva los errores inline por campo
- `touch-friendly-input` - Altura de input en móvil ≥44px para cumplir los requisitos de touch target (Apple HIG)
- `destructive-emphasis` - Las acciones destructivas usan color de peligro semántico (rojo) y están visualmente separadas de las acciones primarias (HIG, MD)
- `toast-accessibility` - Los toasts no deben robar el focus; usa aria-live="polite" para el anuncio del screen reader (WCAG)
- `aria-live-errors` - Los errores de formulario usan región aria-live o role="alert" para notificar a los screen readers (WCAG)
- `contrast-feedback` - Los colores de estado error y success deben cumplir ratio de contraste 4.5:1 (WCAG, MD)
- `timeout-feedback` - El timeout de petición debe mostrar feedback claro con opción de reintento (MD)
- `error-clears-on-fix` - Elimina el mensaje de error, el styling de error y aria-invalid del campo en cuanto el valor sea válido; una vez que un campo mostró error, re-compruébalo al escribir, y descarta ítems obsoletos del resumen al reenviar (Baymard, borrador WCAG 3)
- `no-premature-validation` - No marques un campo antes de que el usuario haya escrito algo y lo haya abandonado; reporta los requeridos vacíos al enviar (Baymard, NN/g, GOV.UK)
- `keep-input-on-error` - Un submit fallido muestra el formulario de nuevo con todos los valores escritos, aprobados y fallidos; nunca lo resetees ni lo limpies (GOV.UK, NN/g)
- `submit-not-pre-disabled` - Mantén el submit habilitado y muestra qué arreglar al hacer click; deshabilítalo solo mientras la petición está en vuelo, con clave de idempotencia (Vercel, GOV.UK)
- `unsaved-changes-guard` - Pregunta antes de salir, cerrar o cancelar con ediciones sin guardar, y nunca cuando no cambió nada (Vercel)
- `forgiving-formats` - Recorta espacios, ignora espacios, guiones y corchetes en números y códigos, y acepta acentos y apóstrofes en nombres (GOV.UK, Vercel)
- `allow-paste` - Nunca bloquees pegar, incluidos campos de contraseña, confirmación y código de un solo uso (Vercel)
- `persistent-errors` - Los errores permanecen hasta arreglarse o descartarse; los toasts con auto-dismiss son solo para confirmaciones no críticas (WCAG)
- `dialog-focus` - Mueve el focus al modal al abrirlo, mantén el Tab dentro, cierra con Escape y devuelve el focus al disparador al cerrar (WAI-ARIA APG)

### 9. Patrones de Navegación (HIGH)

- `bottom-nav-limit` - Navegación inferior máx. 5 ítems; usa labels con iconos (Material Design)
- `drawer-usage` - Usa drawer/sidebar para navegación secundaria, no para acciones primarias (Material Design)
- `back-behavior` - La navegación back debe ser predecible y consistente; preserva scroll/estado (Apple HIG, MD)
- `deep-linking` - Todas las pantallas clave deben ser alcanzables vía deep link / URL para sharing y notificaciones (Apple HIG, MD)
- `tab-bar-ios` - iOS: usa Tab Bar inferior para la navegación de primer nivel (Apple HIG)
- `top-app-bar-android` - Android: usa Top App Bar con icono de navegación para la estructura primaria (Material Design)
- `nav-label-icon` - Los ítems de navegación deben tener icono y label de texto; la nav de solo icono daña la discoverability (MD)
- `nav-state-active` - La ubicación actual debe estar visualmente resaltada (color, peso, indicador) en la navegación (HIG, MD)
- `nav-hierarchy` - La nav primaria (tabs/bottom bar) vs la secundaria (drawer/ajustes) debe estar claramente separada (MD)
- `modal-escape` - Los modales y sheets deben ofrecer una affordance clara de cierre/dismiss; swipe-down para dismiss en móvil (Apple HIG)
- `search-accessible` - La búsqueda debe ser fácilmente alcanzable (barra superior o tab); ofrece queries recientes/sugeridas (MD)
- `breadcrumb-web` - Web: usa breadcrumbs para jerarquías de 3+ niveles para ayudar a la orientación (MD)
- `state-preservation` - Volver atrás debe restaurar la posición de scroll previa, el estado de filtros y el input (HIG, MD)
- `gesture-nav-support` - Soporta la navegación por gestos del sistema (swipe-back de iOS, predictive back de Android) sin conflicto (HIG, MD)
- `tab-badge` - Usa badges en ítems de navegación con moderación para indicar no-leídos/pendientes; límpialos cuando el usuario visite (HIG, MD)
- `overflow-menu` - Cuando las acciones excedan el espacio disponible, usa menú overflow/más en vez de apretar (MD)
- `bottom-nav-top-level` - La bottom nav es solo para pantallas de primer nivel; nunca anides sub-navegación dentro (MD)
- `adaptive-navigation` - Pantallas grandes (≥1024px) prefieren sidebar; las pequeñas usan bottom/top nav (Material Adaptive)
- `back-stack-integrity` - Nunca resetees la pila de navegación en silencio ni saltes inesperadamente a home (HIG, MD)
- `navigation-consistency` - La colocación de la navegación debe mantenerse igual en todas las páginas; no cambie por tipo de página
- `avoid-mixed-patterns` - No mezcles Tab + Sidebar + Bottom Nav en el mismo nivel de jerarquía
- `modal-vs-navigation` - Los modales no deben usarse para flujos de navegación primaria; rompen el camino del usuario (HIG)
- `focus-on-route-change` - Tras la transición de página, mueve el focus a la región de contenido principal para usuarios de screen reader (WCAG)
- `persistent-nav` - La navegación core debe permanecer alcanzable desde páginas profundas; no la escondas del todo en sub-flujos (HIG, MD)
- `destructive-nav-separation` - Las acciones peligrosas (borrar cuenta, logout) deben estar visual y espacialmente separadas de los ítems normales de navegación (HIG, MD)
- `empty-nav-state` - Cuando un destino de navegación no esté disponible, explica por qué en vez de ocultarlo en silencio (MD)

### 10. Gráficos y Datos (LOW)

- `chart-type` - Haz coincidir el tipo de gráfico con el tipo de dato (tendencia → línea, comparación → barra, proporción → pie/donut)
- `color-guidance` - Usa paletas de color accesibles; evita pares solo rojo/verde para usuarios con daltonismo (WCAG, MD)
- `data-table` - Ofrece alternativa en tabla para accesibilidad; los gráficos solos no son amigables con screen readers (WCAG)
- `pattern-texture` - Complementa el color con patrones, texturas o formas para que los datos sean distinguibles sin color (WCAG, MD)
- `legend-visible` - Muestra siempre la leyenda; posiciónala cerca del gráfico, no desprendida bajo el fold de scroll (MD)
- `tooltip-on-interact` - Ofrece tooltips/etiquetas de datos al hover (Web) o tap (móvil) mostrando valores exactos (HIG, MD)
- `axis-labels` - Etiqueta los ejes con unidades y escala legible; evita labels truncados o rotados en móvil
- `responsive-chart` - Los gráficos deben refluir o simplificarse en pantallas pequeñas (p. ej. barra horizontal en vez de vertical, menos ticks)
- `empty-data-state` - Muestra un estado vacío significativo cuando no hay datos ("No data yet" + guía), no un gráfico en blanco (MD)
- `loading-chart` - Usa skeleton o shimmer mientras cargan los datos del gráfico; no muestres un marco de ejes vacío
- `animation-optional` - Las animaciones de entrada del gráfico deben respetar prefers-reduced-motion; los datos deben ser legibles de inmediato (HIG)
- `large-dataset` - Para 1000+ puntos de dato, agrega o muestrea; ofrece drill-down para el detalle en vez de renderizar todo (MD)
- `number-formatting` - Usa formateo consciente del locale para números, fechas y monedas en ejes y labels (HIG, MD)
- `touch-target-chart` - Los elementos interactivos del gráfico (puntos, segmentos) deben tener área de tap ≥44pt o expandirse al touch (Apple HIG)
- `no-pie-overuse` - Evita pie/donut para >5 categorías; cámbiate a barra para claridad
- `contrast-data` - Líneas/barras de dato vs background ≥3:1; labels de texto de dato ≥4.5:1 (WCAG)
- `legend-interactive` - Las leyendas deben ser clicables para alternar la visibilidad de series (MD)
- `direct-labeling` - Para datasets pequeños, etiqueta los valores directamente sobre el gráfico para reducir el movimiento del ojo
- `tooltip-keyboard` - El contenido del tooltip debe ser alcanzable por teclado y no depender solo del hover (WCAG)
- `sortable-table` - Las tablas de datos deben soportar orden con aria-sort indicando el estado de orden actual (WCAG)
- `axis-readability` - Los ticks de los ejes no deben ir apretados; mantén espaciado legible, auto-salta en pantallas pequeñas
- `data-density` - Limita la densidad de información por gráfico para evitar sobrecarga cognitiva; divide en múltiples gráficos si es necesario
- `trend-emphasis` - Enfatiza las tendencias de los datos sobre la decoración; evita degradados/sombras pesadas que obstruyen los datos
- `gridline-subtle` - Las líneas de rejilla deben ser de bajo contraste (p. ej. gray-200) para que no compitan con los datos
- `focusable-elements` - Los elementos interactivos del gráfico (puntos, barras, porciones) deben ser navegables por teclado (WCAG)
- `screen-reader-summary` - Ofrece un resumen textual o aria-label que describa el insight clave del gráfico para screen readers (WCAG)
- `error-state-chart` - Un fallo de carga de datos debe mostrar mensaje de error con acción de reintento, no un gráfico roto/vacío
- `export-option` - Para productos con muchos datos, ofrece exportación CSV/imagen de los datos del gráfico
- `drill-down-consistency` - Las interacciones de drill-down deben mantener un camino de vuelta claro y breadcrumb de jerarquía
- `time-scale-clarity` - Los gráficos de series temporales deben etiquetar claramente la granularidad temporal (día/semana/mes) y permitir cambiarla
- `map-attribution` - Mantén visible la atribución de tiles y datos del mapa web (y el logo de Mapbox con tiles de Mapbox) al cargar; nunca la ocultes con CSS (OSMF, Mapbox)
- `map-text-alternative` - Nombra la región del mapa y añade un resumen textual más una lista de features o tabla que siga los filtros (WCAG)
- `map-keyboard-no-drag` - Flechas para panear, +/- para zoom, markers focusables, botones de zoom y búsqueda o input de coordenadas para que no se requiera drag (WCAG)
- `map-not-color-alone` - El estado y las categorías del mapa necesitan icono, forma, patrón o label además del tono; usa esquemas seguros para daltonismo (WCAG)
- `normalized-choropleth` - Los rellenos de coropletas muestran tasas o densidades, nunca conteos crudos; muestra totales con símbolos proporcionales
- `map-color-ramps` - Rampas secuenciales o perceptualmente uniformes, nada de rainbow; la luminosidad sigue al basemap; basemap apagado, datos más fuertes
- `map-popup-text` - Renderiza los atributos de features en popups como texto (setDOMContent/setText), no como HTML interpolado (XSS)
- `map-clustering` - Agrupa puntos densos con poco zoom con conteos; sirve geodata grande como vector tiles en vez de GeoJSON enorme
- `map-reduced-motion` - Mantén los camera flights como no esenciales y sáltate los loops de animación de mapa personalizados bajo prefers-reduced-motion
