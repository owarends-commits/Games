// node godot_bake.js <type> [out dir]  : bake a creature's approved clips out of the Combat Playground for Godot.
// Each clip is played the way the playground's AI plays it (from the distance it was built for, Norah standing there in god mode),
// stepped at 60 fps and sampled at 30 fps. Out: <type>.glb (the model at rest with one animation per clip: every node it moves) and
// <type>.json (per clip: length, loop, speed for gaits, root motion, the frames its events fire, and when she is held).
// Grabs are baked twice: "<clip>" (she fails the break-free) and "<clip>_free" (she breaks free 1.5 s into the hold).
// Run from this folder with the playground served on port 8765 (python3 -m http.server 8765 in tools/previews).
const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path');
const TYPE=process.argv[2], OUTD=process.argv[3]||path.resolve(__dirname,'../../../assets/playground/creatures');
// per type: the model it wears, its gaits (looped, in place) and its one-shot clips [name, distance she stands, length, grab?]
const SPEC={
  contortionist:{gaits:["crawl","bend","walk"], once:[["fold",6,2.2],["die",3,3.5],["strike",1.6,4.2],["bite",1.5,5.0],["wrap",1.2,8.6,1]]},
  reacher:{gaits:["loom"], once:[["die",3,4],["whip","whip",4.6],["bite","bite",5.2],["coil","coil",5.6,1]]},
  reacher_arm:{gaits:["loom"], once:[["die",3,4],["swipe","reach",4.6],["snatch","reach",5.4,1],["trip","reach",7.6]]},
  brute_club:{gaits:["walk"], once:[["die",3,4],["jab",1.25,3.9],["hammer",2.3,6.9],["rise",3,2.4],["pound",1.5,8.4,1]]},
  brute_onearm:{gaits:["walk"], once:[["die",3,4],["swat",1.1,3.6],["charge",5.3,6.2]]},
  brute2:{gaits:["walk","vault"], once:[["die",4,4],["sweep",2.3,4.6],["slam",3.3,6.3],["lunge",4.4,4.6],["punch",6.4,6.6],["charge",12,9.2],["pin",7.5,8.2,1]]},
  brute2_legless:{gaits:["crawl"], once:[["die",4,4],["wreck",0.9,7.6],["sweep",2.3,4.6],["lunge",4.4,4.6],["punch",6.4,6.6],["pin",7.5,8.2,1]]},
  brute2_split:{gaits:["walk"], once:[["die",4,4],["sweep",2.3,4.6],["slam",3.3,6.3],["lunge",4.4,4.6],["punch",6.4,6.6],["eat",3.4,8.6,1]]},
  brute2_armored:{gaits:["walk"], once:[["die",4,4],["sweep",2.3,4.6],["slam",3.3,6.3],["splinter",4.3,7.0],["lunge",4.4,4.6]]},
};
const OUTSEL={oPin:"pending",oEat:"pending",oCharge:"a",oPunch:"c",oSplinter:"c",oWreck:"a",oPound:"pending",oHammer:"smash",oCoil:"pending",oSnatch:"pending"};
(async()=>{ const S=SPEC[TYPE]; if(!S){ console.log("types:",Object.keys(SPEC).join(" ")); process.exit(1); }
  fs.mkdirSync(OUTD,{recursive:true});
  const b=await chromium.launch({args:['--use-gl=swiftshader']}); const p=await b.newPage({viewport:{width:480,height:300}});
  const errs=[]; p.on('pageerror',e=>errs.push('PAGEERR '+e.message+' | '+(e.stack||'').split('\n').slice(1,3).join(' | ')));
  for(const [re,f] of [[/three\.min\.js/,'three.min.js'],[/GLTFLoader\.js/,'GLTFLoader.js'],[/SkeletonUtils\.js/,'SkeletonUtils.js']]) await p.route(re, r=>r.fulfill({body:fs.readFileSync(path.join(__dirname,f)),contentType:'application/javascript'}));
  await p.route(/fonts\./, r=>r.abort()); await p.goto('http://127.0.0.1:8765/combat_playground.html'); await p.waitForTimeout(2500);
  await p.addScriptTag({content:fs.readFileSync(path.join(__dirname,'GLTFExporter.js'),'utf8')});
  // an empty open floor, big enough for a charge
  await p.evaluate(async()=>{ const doc=sbNormalize({name:"bake",objects:[{type:"floor",x:0,z:0,w:60,d:60}],spawn:{x:0,z:-20,yaw:0}}); ED.doc=doc; $("mm").hidden=true; playMap(null); });
  await p.waitForTimeout(2000); if(await p.isVisible('#helpok').catch(()=>false)) await p.click('#helpok');
  await p.evaluate(()=>{ paused=true; CFG.norah.god=true; clearEnemies(); for(let k=0;k<10;k++) step(1/60,1/60); });
  const model=await p.evaluate(t=>{ const K=PVK[t]; return Object.keys(MODEL_LIB).filter(m=>MODEL_LIB[m].g===K.group&&(!K.only||K.only(m)))[0]; },TYPE);
  console.log(TYPE,"model",model);
  // in the page: record a clip. Frame F0 = where it stands at the start, +z toward her. Every node under its body: local TRS per frame.
  await p.evaluate(()=>{
    window.bkSetup=(type,mdl,d)=>{ clearEnemies(); for(const k in CRASHES) delete CRASHES[k]; player.hp=100; player.grabbed=null; player.dead=false; player.downT=0;
      player.pos.set(0,0,0); player.vel&&player.vel.set(0,0,0); player.yaw=0; CFG.world.freezeAI=true;
      const e=spawn(type,0,d,{mdl}); window.__e=e; return !!e; };
    window.bkReady=()=>__e&&__e.pv&&__e.pv.ready;
    window.bkRun=(clip,len,gait,grab,free,dk)=>{ const e=__e, B=e.pv; for(let i=0;i<20;i++){ step(1/60,1/60); }
      if(typeof dk==="string"&&B.rc){ const Rr=PV_RC.LIVE.reach(rcRec(B)), L=B.rc.L, closeD=Math.max(0.62,Math.min(1.3,0.3*L+0.42)), biteD=0.36*L+0.42, near=Math.min(biteD,closeD+0.1);
        const d={whip:Rr-0.2,bite:near-0.05,coil:closeD-0.05,reach:Rr-0.3}[dk]; e.pos.set(0,0,d); B.ctx.x=0; B.sync&&0; }
      if(!gait) CFG.world.freezeAI=false;
      const V=THREE.Vector3, Q=THREE.Quaternion, M4=THREE.Matrix4;
      const evs=[], heldF=[]; const K=PVK[e.pvType], oe=K.events; let t=0; K.events=(en,list)=>{ for(const x of list) evs.push({t:+t.toFixed(3),kind:x.kind||x.a||String(x)}); return oe&&oe.call(K,en,list); };
      if(clip==="die"){ e.hp=0.01; e.hit(B.hits[0]||{userData:{zone:"torso",enemy:e}},e.pos.clone().setY(1),new V(0,0,1)); }
      else if(gait){ B.play(clip,{anchor:"keep"}); }
      else B.play(clip,{outSel:Object.assign({},window.__OUTSEL)});
      // F0: where it stands, facing her (gaits: facing +z, away from her: she stands behind it, far)
      const fwd=gait?new V(0,0,1):new V(player.pos.x-e.pos.x,0,player.pos.z-e.pos.z).normalize(); const F0=new M4().makeRotationY(Math.atan2(fwd.x,fwd.z)).setPosition(e.pos.x,0,e.pos.z), F0i=F0.clone().invert();
      const root=B.C.group||B.C.root||B.stage; const nodes=[]; const seen=new Set(); let k=0;
      root.traverse(o=>{ if(o.userData&&(o.userData.hitbox||o.userData.zone)) return; if(!(o.isBone||o.isSkinnedMesh||o.isMesh||o.isGroup||o.type==="Object3D")) return; if(!o.name||seen.has(o.name)) o.name=(o.name||o.type)+"_"+(k++); seen.add(o.name); nodes.push(o); });
      // she: the player's own skin, in F0 too
      const pr=player.skin&&(player.skin.model||player.skin.group); const pn=[]; if(pr) pr.traverse(o=>{ if(o.isBone) pn.push(o); });
      const fr=[], pf=[]; const N=Math.round(len*60);
      for(let i=0;i<N;i++){
        if(gait){ B.ctx.wantV=1; B.ctx.wantYaw=Math.PI/2; player.pos.set(e.pos.x,0,e.pos.z+40); }
        if(grab&&player.grabbed&&player.grabbed.by===e){ heldF.push(+t.toFixed(3)); if(free&&heldF.length===90) pushOff(player.grabbed); }
        player.hp=100; step(1/60,1/60); t+=1/60; if(typeof skinSyncAll==="function") skinSyncAll();
        if(i%2) continue; root.updateMatrixWorld(true);
        const rw=new M4().multiplyMatrices(F0i,root.matrixWorld); const rp=new V(), rq=new Q(), rs=new V(); rw.decompose(rp,rq,rs);
        fr.push({r:[rp.x,rp.y,rp.z,rq.x,rq.y,rq.z,rq.w,rs.x,rs.y,rs.z], n:nodes.map(o=>[o.position.x,o.position.y,o.position.z,o.quaternion.x,o.quaternion.y,o.quaternion.z,o.quaternion.w,o.scale.x,o.scale.y,o.scale.z,o.visible?1:0])});
        if(pr){ pr.updateMatrixWorld(true); pf.push(pn.map(o=>{ const w=new M4().multiplyMatrices(F0i,o.matrixWorld); const a=new V(),q=new Q(),s=new V(); w.decompose(a,q,s); return [a.x,a.y,a.z,q.x,q.y,q.z,q.w]; })); }
      }
      K.events=oe; window.__bk={root,nodes,pn};
      return {fr,pf,evs,held:heldF.length?[heldF[0],heldF[heldF.length-1]]:null,names:nodes.map(o=>o.name),pnames:pn.map(o=>o.name),gotHeld:heldF.length>0}; };
  });
  await p.evaluate(o=>{ window.__OUTSEL=o; },OUTSEL);
  const out={type:TYPE,model,fps:30,clips:{}}; const anims=[]; let restDone=false;
  const jobs=[]; for(const g of S.gaits) jobs.push({name:g,d:3,len:9,gait:1}); for(const [n,d,len,grab] of S.once){ jobs.push({name:n,d,len,grab}); if(grab) jobs.push({name:n+"_free",clip:n,d,len,grab,free:1}); }
  const store={};
  for(const j of jobs){
    await p.evaluate(([t,m,d])=>bkSetup(t,m,typeof d==="string"?3:d),[TYPE,model,j.d]);
    await p.waitForFunction(()=>bkReady(),null,{timeout:60000,polling:500});
    if(!restDone){ // the rest pose, recorded before any clip moves it
      await p.evaluate(()=>{ const B=__e.pv, root=B.C.group||B.C.root||B.stage; window.__restRoot=root; }); restDone=true; }
    const r=await p.evaluate(([c,len,g,gr,fr,dk])=>{ try{ return bkRun(c,len,g,gr,fr,dk); }catch(x){ return {err:x.message+" "+(x.stack||"").split("\n")[1]}; } },[j.clip||j.name,j.len,!!j.gait,!!j.grab,!!j.free,j.d]);
    if(r.err){ console.log(j.name,"FAILED",r.err); continue; }
    store[j.name]=r; console.log(j.name,"frames",r.fr.length,"events",r.evs.map(x=>x.kind+"@"+x.t).join(" ")||"-",r.held?"held "+r.held.join("-"):"");
  }
  // gaits: pick one stride that loops; take the travel out (into a speed)
  for(const g of S.gaits){ const r=store[g]; if(!r) continue; const F=r.fr;
    { // turn the frames so its travel is +z
      const A=F[0].r, Z=F[F.length-1].r, ang=Math.atan2(Z[0]-A[0],Z[2]-A[2]), c=Math.cos(-ang), sn=Math.sin(-ang), hq=[0,Math.sin(-ang/2),0,Math.cos(-ang/2)];
      for(const f of F){ const x=f.r[0], z=f.r[2]; f.r=f.r.slice(); f.r[0]=c*x+sn*z; f.r[2]=-sn*x+c*z;
        const [qx,qy,qz,qw]=[f.r[3],f.r[4],f.r[5],f.r[6]], [hx,hy,hz,hw]=hq; f.r[3]=hw*qx+hx*qw+hy*qz-hz*qy; f.r[4]=hw*qy-hx*qz+hy*qw+hz*qx; f.r[5]=hw*qz+hx*qy-hy*qx+hz*qw; f.r[6]=hw*qw-hx*qx-hy*qy-hz*qz; } }
    const s0=Math.min(60,F.length-40); let best=null, bd=1e9;
    for(let e2=s0+30;e2<F.length;e2++){ let d=0; for(let i=0;i<F[s0].n.length;i++){ const a=F[s0].n[i], b2=F[e2].n[i]; d+=Math.abs(a[3]-b2[3])+Math.abs(a[4]-b2[4])+Math.abs(a[5]-b2[5])+Math.abs(a[6]-b2[6]); } d+=Math.abs(F[s0].r[1]-F[e2].r[1])*5+Math.abs(F[s0].r[0]-F[e2].r[0])*5; d*=1+0.15*(e2-s0)/30; if(d<bd){ bd=d; best=e2; } }
    const seg=F.slice(s0,best+1), dur=(seg.length-1)/30, dz=seg[seg.length-1].r[2]-seg[0].r[2]; const z0=seg[0].r[2];
    seg.forEach((f,i)=>{ f.r=f.r.slice(); f.r[2]=f.r[2]-z0-dz*i/(seg.length-1); f.r[0]=f.r[0]-seg[0].r[0]; });
    r.fr=seg; r.loop=true; r.speed=dz/dur; r.loopErr=bd; console.log(g,"loop",seg.length,"frames",dur.toFixed(2),"s, speed",r.speed.toFixed(2),"m/s, err",bd.toFixed(3)); }
  // export: the model at rest + every clip as tracks on its nodes; the root's motion goes to the json (the game moves the body)
  const meta=await p.evaluate(()=>{ const B=__e.pv; return {}; });
  for(const n in store){ const r=store[n]; const F=r.fr; const last=F[F.length-1].r;
    const cnt={}; for(const x of r.evs) cnt[x.kind]=(cnt[x.kind]||0)+1; const evs=r.evs.filter(x=>cnt[x.kind]<=6&&(!r.loop));
    out.clips[n]={len:+((F.length-1)/30).toFixed(3),loop:!!r.loop,speed:r.speed!=null?+r.speed.toFixed(3):undefined,events:evs,held:r.held,
      root:F.map(f=>f.r.slice(0,7).map(v=>+v.toFixed(4))), scale:+F[0].r[7].toFixed(4), end:[+last[0].toFixed(3),+last[2].toFixed(3)]}; }
  const glb=await p.evaluate((store)=>new Promise(done=>{ const {root,nodes}=window.__bk; const tracks=[];
    const anims=[]; for(const n in store){ const r=store[n], F=r.fr, T=F.map((_,i)=>i/30), names=r.names, tr=[];
      for(let ni=1;ni<names.length;ni++){ /* 0 is the body's root: its motion goes to the json */ const P=[],Qa=[],Sc=[]; let mv=false, sv=false;
        for(const f of F){ const v=f.n[ni]; P.push(v[0],v[1],v[2]); Qa.push(v[3],v[4],v[5],v[6]); Sc.push(v[7],v[8],v[9]); }
        for(let i=1;i<F.length;i++){ const a=F[0].n[ni], b=F[i].n[ni]; if(Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])+Math.abs(a[2]-b[2])+Math.abs(a[3]-b[3])+Math.abs(a[4]-b[4])+Math.abs(a[5]-b[5])+Math.abs(a[6]-b[6])>1e-4) mv=true; if(Math.abs(a[7]-b[7])+Math.abs(a[8]-b[8])+Math.abs(a[9]-b[9])>1e-4) sv=true; }
        if(!mv&&!sv&&n!==Object.keys(store)[0]) continue;
        tr.push(new THREE.VectorKeyframeTrack(names[ni]+".position",T,P), new THREE.QuaternionKeyframeTrack(names[ni]+".quaternion",T,Qa)); if(sv) tr.push(new THREE.VectorKeyframeTrack(names[ni]+".scale",T,Sc)); }
      anims.push(new THREE.AnimationClip(n,(F.length-1)/30,tr)); }
    // the first frame of the first clip is the rest pose
    const F0=store[Object.keys(store)[0]].fr[0]; nodes.forEach((o,i)=>{ const v=F0.n[i]; o.position.set(v[0],v[1],v[2]); o.quaternion.set(v[3],v[4],v[5],v[6]); o.scale.set(v[7],v[8],v[9]); });
    const hz=[]; root.traverse(o=>{ if(o.userData&&(o.userData.hitbox||o.userData.zone)) hz.push(o); }); for(const o of hz) o.parent&&o.parent.remove(o);
    const par=root.parent, sc=new THREE.Scene(); const keep={p:root.position.clone(),q:root.quaternion.clone()}; root.position.set(0,0,0); root.quaternion.identity(); sc.add(root); sc.updateMatrixWorld(true);
    new THREE.GLTFExporter().parse(sc,o=>{ const u=new Uint8Array(o); let s=""; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); done(btoa(s)); },{binary:true,animations:anims,onlyVisible:false,embedImages:true,forceIndices:true,truncateDrawRange:false}); }),
    Object.fromEntries(Object.entries(store).map(([k,v])=>[k,{fr:v.fr.map(f=>({n:f.n})),names:v.names}])));
  fs.writeFileSync(path.join(OUTD,TYPE+".glb"),Buffer.from(glb,'base64'));
  // her pose while held, per grab clip (F0 frame; bone names of her player skin)
  const held={}; for(const n in store){ const r=store[n]; if(r.held&&r.pf&&r.pf.length) held[n]={bones:r.pnames,frames:r.pf.map(f=>f.map(v=>v.map(x=>+x.toFixed(4))))}; }
  if(Object.keys(held).length) fs.writeFileSync(path.join(OUTD,TYPE+"_held.json"),JSON.stringify(held));
  fs.writeFileSync(path.join(OUTD,TYPE+".json"),JSON.stringify(out));
  console.log("wrote",TYPE+".glb",(fs.statSync(path.join(OUTD,TYPE+".glb")).size/1024).toFixed(0),"KB; errors:",errs.slice(0,6).join(" || ")||"none");
  await b.close(); })();
