// Tablero de seguimiento: filas, filtros y textos escapados.
const {test}=require('node:test'); const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const app=fs.readFileSync(path.join(__dirname,'../static/app.js'),'utf8');
const trozo=(desde,hasta)=>app.slice(app.indexOf(desde),app.indexOf(hasta));
const ctx=vm.createContext({SITIO_PROTOTIPOS:'https://proyectos.entornodepruebas.com.ar/',
  SITIO_PROTOTIPOS_GRUPO_B:'https://proyectos-grupo-b.example.org/',
  escapeHtml:s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'),
  contar:(n,s,p)=>`${n} ${n===1?s:(p||s+'s')}`,monitoreoTipoLabel:t=>({avance:'Avance',riesgo:'Riesgo'}[t]||t),Date,Number,Object,String,Map,Set});
vm.runInContext(trozo('function esDePrototipos(','function enlacePrototipoHtml('),ctx);
vm.runInContext(trozo('function tableroGrupo(','function pintarTableroMonitoreo('),ctx);
const fila=(extra)=>({proyecto_id:66,titulo:'Boletín <b>',grupo:'Grupo B',modo:'prueba',propio:false,entregado:true,retirado:false,
  en_accion:{url:'https://proyectos.entornodepruebas.com.ar/boletin-oficial/',medicion_url:'https://otro.sitio/x',medicion_texto:'Control <diario>',piloto:false},
  registros:2,historial:0,por_tipo:{avance:1,riesgo:1},abiertos:1,ultimo:{tipo:'riesgo',titulo:'Falsas "alarmas"',fecha:'2026-11-04T10:00:00'},...extra});

test('cada fila muestra su prototipo, lo registrado y el último movimiento, escapados',()=>{
  const html=ctx.tableroFilaHtml(fila({}));
  assert.match(html,/Proyecto 66 · Boletín &lt;b&gt;/);
  assert.match(html,/Abrir el prototipo/); assert.doesNotMatch(html,/otro\.sitio/);
  assert.match(html,/<strong>2 registros<\/strong>/); assert.match(html,/Avance: 1 · Riesgo: 1/);
  assert.match(html,/Falsas &quot;alarmas&quot;/); assert.match(html,/Control &lt;diario&gt;/);
  assert.match(html,/href="#\/proyecto-ia\/66"[^>]*>Ver seguimiento/);
});

test('el piloto enlaza su aplicación sólo con https',()=>{
  const piloto=(url)=>ctx.tableroFilaHtml(fila({modo:'piloto',en_accion:{url,piloto:true,medicion_texto:'Alertas'}}));
  assert.match(piloto('https://aplicacion.ejemplo.org/'),/Abrir la aplicación/);
  assert.match(piloto('https://aplicacion.ejemplo.org/'),/Cómo se propone medirlo/);
  assert.doesNotMatch(piloto('javascript:alert(1)'),/Abrir la aplicación|href="javascript/);
});

test('se agrupa y se filtra sin reordenar',()=>{
  const filas=[fila({proyecto_id:6,modo:'piloto',registros:0,ultimo:null}),fila({proyecto_id:66}),fila({proyecto_id:90,registros:0,ultimo:null}),
    fila({proyecto_id:7,modo:'cartera',registros:0,historial:1,en_accion:null})];
  const todo=ctx.tableroListaHtml(filas,'',false);
  assert.ok(todo.indexOf('Piloto y seguimiento propio')<todo.indexOf('Proyecto 66')&&todo.indexOf('Proyecto 66')<todo.indexOf('Proyecto 90'));
  assert.match(todo,/Historial \(en cartera\)/);
  const conRegistros=ctx.tableroListaHtml(filas,'',true);
  assert.doesNotMatch(conRegistros,/Proyecto 90|Proyecto 6 /); assert.match(conRegistros,/Proyecto 7 /);
  assert.doesNotMatch(ctx.tableroListaHtml(filas,'Grupo B',false),/Proyecto 7 /);
  assert.match(ctx.tableroListaHtml([], '', false),/No hay proyectos para ese filtro/);
});
