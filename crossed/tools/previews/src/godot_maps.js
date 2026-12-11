// node godot_maps.js [out dir] : export the playground's maps (Simulations rooms and preset maps) as JSON for the Godot playground,
// with each furniture model's size (its bounds) so Godot can stand a box in for it.
const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path');
const OUTD=process.argv[2]||path.resolve(__dirname,'../../../data/playground/maps');
(async()=>{ fs.mkdirSync(OUTD,{recursive:true}); const b=await chromium.launch({args:['--use-gl=swiftshader']}); const p=await b.newPage();
  for(const [re,f] of [[/three\.min\.js/,'three.min.js'],[/GLTFLoader\.js/,'GLTFLoader.js'],[/SkeletonUtils\.js/,'SkeletonUtils.js']]) await p.route(re, r=>r.fulfill({body:fs.readFileSync(path.join(__dirname,f)),contentType:'application/javascript'}));
  await p.route(/fonts\./, r=>r.abort()); await p.goto('http://127.0.0.1:8765/combat_playground.html'); await p.waitForTimeout(2500);
  const r=await p.evaluate(()=>{ const out=[], assets={};
    const add=(kind,key,name,desc,d)=>{ d=sbNormalize(d); for(const o of d.objects) if(o.asset&&!assets[o.asset]){ try{ const B=sbAssetBounds(o.asset); assets[o.asset]={min:[B.minX,0,B.minZ],max:[B.maxX,B.maxY,B.maxZ],color:(LIB_ASSETS[o.asset]&&LIB_ASSETS[o.asset].color)||null,name:(LIB_ASSETS[o.asset]&&LIB_ASSETS[o.asset].name)||o.asset}; }catch(e){} }
      out.push({kind,key,name,desc,doc:JSON.parse(JSON.stringify(d))}); };
    for(const R of SIM_ROOMS) add("sim",R.key,R.name,R.desc,R.make());
    for(const P of PRESETS){ try{ add("map",P.key,P.name,P.desc||"",P.make()); }catch(e){ out.push({kind:"err",key:P.key,err:e.message}); } }
    return {out,assets,kinds:typeof SIM_KINDS!=="undefined"?SIM_KINDS:null}; });
  for(const m of r.out){ if(m.kind==="err"){ console.log("skip",m.key,m.err); continue; } fs.writeFileSync(path.join(OUTD,m.kind+"_"+m.key+".json"),JSON.stringify(m).replace(/\u00c2\u00b7/g,"\u00b7")); }
  fs.writeFileSync(path.join(OUTD,"_assets.json"),JSON.stringify(r.assets)); fs.writeFileSync(path.join(OUTD,"_sim_kinds.json"),JSON.stringify(r.kinds).replace(/\u00c2\u00b7/g,"\u00b7"));
  console.log(r.out.map(m=>m.kind+":"+m.key).join(" ")); console.log(Object.keys(r.assets).length,"assets"); await b.close(); })();
