const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const script = fs.readFileSync(path.join(__dirname,'../static/portal/portal-entry.js'),'utf8');
const tick = () => new Promise(setImmediate);
function fixture(responses) {
  const fields = ['informes','proyectos','proyectos_entregados'].map((key,i)=>({dataset:{uso:key},textContent:['193','99','56'][i]}));
  const note = {dataset:{},textContent:'Último corte disponible: 29/11/2026.'};
  const count = {dataset:{},textContent:'51'};
  const catalogNote = {dataset:{},textContent:'Último corte disponible: 28/11/2026.'};
  let refresh;
  vm.runInNewContext(script,{
    window:{location:{hash:''}},
    document:{querySelector:()=>null,querySelectorAll:s=>({'[data-uso]':fields,'[data-uso-fecha]':[note],'[data-prototipos-total]':[count],'[data-prototipos-fecha]':[catalogNote]}[s]||[])},
    AbortSignal:{timeout:()=>undefined},
    fetch:async()=>{const next=responses.shift();if(next instanceof Error)throw next;return {ok:true,json:async()=>next};},
    setInterval:fn=>{refresh=fn;},Date,Number,String,Array
  });
  return {fields,note,count,catalogNote,refresh:()=>refresh()};
}
function data(n=100,estado='actualizado',fecha='30/11/2026') {
  return {uso:{estado,consultado_en:'2026-11-30T10:00:00Z',datos:{informes:194,proyectos:n,proyectos_entregados:57,fecha}},prototipos:{estado:'actualizado',consultado_en:'2026-11-30T10:00:00Z',datos:[{slug:'uno'},{slug:'dos'}]}};
}
test('actualiza desde la fuente común y conserva el corte declarado, no la fecha del navegador',async()=>{
 const f=fixture([data()]);await tick();
 assert.deepEqual(f.fields.map(e=>e.textContent),['194','100','57']);assert.equal(f.count.textContent,'2');
 assert.match(f.note.textContent,/30\/11\/2026/);assert.match(f.note.textContent,/Fuente consultada/);
});
test('una respuesta incompleta no reemplaza parcialmente las cifras ni inventa ceros',async()=>{
 const d=data();delete d.uso.datos.proyectos_entregados;const f=fixture([d]);await tick();
 assert.deepEqual(f.fields.map(e=>e.textContent),['193','99','56']);assert.match(f.note.textContent,/No se pudo actualizar/);
});
test('última copia se identifica como tal y mantiene su fecha',async()=>{
 const f=fixture([data(91,'ultima_copia','20/11/2026')]);await tick();
 assert.equal(f.fields[1].textContent,'91');assert.match(f.note.textContent,/Fuente sin respuesta/);assert.match(f.note.textContent,/20\/11\/2026/);
});
test('fallo, recuperación y nuevo fallo conservan el último corte exitoso sin acumular avisos',async()=>{
 const f=fixture([new Error('offline'),data(102,'actualizado','01/12/2026'),new Error('offline'),new Error('offline')]);await tick();
 assert.match(f.note.textContent,/29\/11\/2026/);await f.refresh();await f.refresh();const once=f.note.textContent;await f.refresh();
 assert.equal(f.fields[1].textContent,'102');assert.match(f.note.textContent,/01\/12\/2026/);assert.equal(f.note.textContent,once);
});
test('un catálogo caído no se convierte en cero prototipos',async()=>{
 const d=data();d.prototipos={estado:'sin_datos',datos:null};const f=fixture([d]);await tick();
 assert.equal(f.count.textContent,'51');assert.match(f.catalogNote.textContent,/sin respuesta/);
});
