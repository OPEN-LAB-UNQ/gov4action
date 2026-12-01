// 1/12/2026: «Qué comparten los prototipos» muestra el código en común con «N de M prototipos» y pliega las listas largas.
const test = require('node:test'), assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const app = fs.readFileSync(path.join(__dirname, '../static/app.js'), 'utf8');
const fuente = app.slice(app.indexOf('const SITIO_PROTOTIPOS ='), app.indexOf('function enlacePrototipoHtml(')) +
  app.slice(app.indexOf('function renderPrototiposConexiones('), app.indexOf('function renderRizomaCasos('));
function contexto() {
  const c = vm.createContext({ escapeHtml: (x) => String(x ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;') });
  vm.runInContext(fuente, c);
  return c;
}
const caso = (id, sitio = 'https://proyectos.entornodepruebas.com.ar') => ({ id, titulo: `Caso ${id}`, url: `${sitio}/c${id}/` });
const casos = (n) => Array.from({ length: n }, (_, i) => caso(i + 1));

test('el código en común dice cuántos prototipos lo usan y avisa que no son datos compartidos', () => {
  const html = contexto().renderPrototiposConexiones({
    aviso: 'Datos ficticios.', aviso_codigo: 'No comparten datos.',
    bases: [], componentes: [{ tipo: 'codigo', clave: 'ia', nombre: 'Propuestas de la IA', texto: 'Texto.', casos: casos(3), cantidad: 3, total: 5 }],
  });
  assert.match(html, /<strong>3 de 5 prototipos<\/strong> usan esta pieza/);
  assert.match(html, /Código en común/);
  assert.match(html, /No comparten datos\./);
  assert.doesNotMatch(html, /<details/); // tres enlaces: no hace falta plegar
});

test('una lista larga de prototipos se pliega y no pierde ningún enlace', () => {
  const html = contexto().renderPrototiposConexiones({
    aviso: 'Datos ficticios.',
    bases: [{ clave: 'documentos', nombre: 'Leer documentos', casos: casos(19) }],
    componentes: [{ tipo: 'codigo', nombre: 'Bases', texto: 'T.', casos: casos(19), cantidad: 19, total: 19 }],
  });
  assert.equal((html.match(/<details class="plegable">/g) || []).length, 2);
  assert.match(html, /Ver los prototipos \(19\)/);
  assert.match(html, /<summary><strong>Leer documentos:<\/strong> 19 prototipos<\/summary>/);
  assert.equal((html.match(/<a href=/g) || []).length, 38);
  assert.match(html, /19 de 19 prototipos/);
});

test('los componentes escritos a mano siguen igual y un enlace ajeno no se muestra', () => {
  const ajeno = { id: 9, titulo: 'Ajeno', url: 'https://otro.example.org/x/' };
  const c = contexto();
  const otroSitio = vm.runInContext(fuente.match(/const (SITIO_PROTOTIPOS_\w+)/)[1], c).replace(/\/$/, ''); // el segundo sitio de prototipos
  const html = c.renderPrototiposConexiones({
    aviso: 'A.', bases: [],
    componentes: [{ nombre: 'Clasificar', texto: 'T.', casos: [caso(1), caso(2, otroSitio), ajeno] }],
  });
  assert.match(html, /<span>2 proyectos<\/span>/);
  assert.match(html, /Componente compartido/);
  assert.doesNotMatch(html, /otro\.example\.org/);
  assert.doesNotMatch(html, /de \d+ prototipos/);
});

test('sin conexiones no dibuja nada y escapa los textos', () => {
  const c = contexto();
  assert.equal(c.renderPrototiposConexiones({ bases: [], componentes: [] }), '');
  const html = c.renderPrototiposConexiones({ aviso: 'A', bases: [{ nombre: '<b>x</b>', casos: [caso(1)] }], componentes: [] });
  assert.doesNotMatch(html, /<b>x/);
});
