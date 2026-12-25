// Runs the calculators' own code once at build time, so that each page is printed with its worked example complete.
//   node calc_render.js < {"now": "2026-12-25", "X": [...], "runs": [["sip", {...}], ...]}   prints the results as JSON
global.CALC=require('../calc.js');Object.assign(global,require('../tax_engine.js'));const CX=require('./calculators.js');
const q=JSON.parse(require('fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(q.runs.map(([n,v])=>{const r=CX.V[n](v,{X:q.X,now:q.now});delete r.read;return r})));
