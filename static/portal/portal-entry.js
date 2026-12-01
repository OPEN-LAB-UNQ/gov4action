// Los enlaces a informes y pantallas conservan su ruta dentro de Gov4Action.
if (window.location.hash.startsWith('#/')) {
  window.location.replace('/index.html' + window.location.search + window.location.hash);
}

// Cerrar el menú al navegar, sin cambiar el comportamiento del enlace.
const mobileMenu = document.querySelector('.mobile-menu');
if (mobileMenu) {
  mobileMenu.addEventListener('click', (event) => {
    if (event.target.closest('a')) mobileMenu.open = false;
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && mobileMenu.open) {
      mobileMenu.open = false;
      mobileMenu.querySelector('summary').focus();
    }
  });
  document.addEventListener('click', (event) => {
    if (mobileMenu.open && !mobileMenu.contains(event.target)) mobileMenu.open = false;
  });
}


// Cifras de la portada y de Incubadora: misma fuente y fecha que /estado.
(() => {
  const fields = [...document.querySelectorAll('[data-uso]')];
  const notes = [...document.querySelectorAll('[data-uso-fecha]')];
  const catalogFields = [...document.querySelectorAll('[data-prototipos-total]')];
  const catalogNotes = [...document.querySelectorAll('[data-prototipos-fecha]')];
  if (!fields.length && !catalogFields.length) return;
  let busy = false;
  const stamp = value => {
    const d = new Date(value);
    return value && !Number.isNaN(d.getTime()) ? d.toLocaleString('es-AR', {timeZone:'America/Argentina/Buenos_Aires',hour12:false}) : 'sin fecha disponible';
  };
  const status = source => source.estado === 'actualizado' ? 'Fuente consultada' : 'Fuente sin respuesta; última copia disponible';
  async function refresh() {
    if (busy) return;
    busy = true;
    try {
      const r = await fetch('/api/publico/estado', {cache:'no-store',signal:AbortSignal.timeout(12000)});
      if (!r.ok) throw new Error('sin respuesta');
      const data = await r.json();
      const source = data.uso;
      if (!source || !['actualizado','ultima_copia'].includes(source.estado) || !source.datos ||
          fields.some(el => !Number.isInteger(source.datos[el.dataset.uso]) || source.datos[el.dataset.uso] < 0)) throw new Error('datos incompletos');
      for (const el of fields) el.textContent = String(source.datos[el.dataset.uso]);
      for (const el of notes) { el.textContent = `${status(source)}. Corte de uso: ${source.datos.fecha || 'sin fecha disponible'}. Consulta: ${stamp(source.consultado_en)}. Son conteos de actividad, no indicadores de impacto.`; el.dataset.ultimaFecha = el.textContent; }
      const catalog = data.prototipos;
      if (catalog && ['actualizado','ultima_copia'].includes(catalog.estado) && Array.isArray(catalog.datos)) {
        for (const el of catalogFields) el.textContent = String(catalog.datos.length);
        for (const el of catalogNotes) { el.textContent = `${status(catalog)}. Consulta: ${stamp(catalog.consultado_en)}`; el.dataset.ultimaFecha = el.textContent; }
      } else {
        for (const el of catalogNotes) el.textContent = `Catálogo sin respuesta; se conserva el último corte mostrado. ${el.dataset.ultimaFecha || 'Corte de respaldo: 01/12/2026.'}`;
      }
    } catch (_) {
      for (const el of notes) {
        if (!el.dataset.ultimaFecha) el.dataset.ultimaFecha = el.textContent;
        el.textContent = `No se pudo actualizar. ${el.dataset.ultimaFecha} Se conserva la última información disponible.`;
      }
      for (const el of catalogNotes) {
        if (!el.dataset.ultimaFecha) el.dataset.ultimaFecha = el.textContent;
        el.textContent = `No se pudo actualizar el catálogo. ${el.dataset.ultimaFecha}`;
      }
    } finally { busy = false; }
  }
  refresh(); setInterval(refresh,300000);
})();
