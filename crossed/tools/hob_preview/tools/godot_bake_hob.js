// node godot_bake_hob.js [out dir] : bake the Hob's preview animations for the Godot Combat Playground.
// Run with the Hob preview served on port 8766 (cd crossed/tools/hob_preview && python3 -m http.server 8766) and Python 3 + numpy.
// Every clip is stepped at 60 fps and sampled at 30 fps, from the frame F0 where the Hob starts it (+z = the way it faces).
// Out, in assets/playground/creatures/:
//   hob.glb        the Hob at rest, one animation per clip on every node that moves. The torso skin's pulse, swellings and
//                  the bulge of a swallowed Norah are per-vertex moves in the preview: they're squeezed into a few blend shapes
//                  (principal components of the skin's motion) on a split-off "hob_torso" mesh, keyed per frame.
//   hob.json       per clip: length, loop, speed, root motion, phases, Norah's path (where she's held, faded, hidden),
//                  material channels (thin-skin opacity, cross glow), visibility changes, and offsets into hob_frames.bin.
//   hob_frames.bin float32: the mouth arm's tube and its six small arms (centre points + radii) per frame, and every effect
//                  (bile, foam, blood, dust, splats, the puddle) per frame as [kind, pos, quat, scale, opacity].
//   hob_fx.glb     one mesh per effect kind (sprites come as camera-facing quads).
const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path'); const { execFileSync }=require('child_process');
const LIB=path.resolve(__dirname,'../../previews/src'), OUTD=process.argv[2]||path.resolve(__dirname,'../../../assets/playground/creatures');
const TMP=fs.mkdtempSync(path.join(require('os').tmpdir(),'hobbake-'));
const CLIPS=[["crawl",14,1],["fast",7.5,1],["screech",6],["mouth",14.2],["mouthEsc",16],["digest",21],["throne",12]];
(async()=>{ fs.mkdirSync(OUTD,{recursive:true});
  const b=await chromium.launch({args:['--use-gl=swiftshader']}); const p=await b.newPage({viewport:{width:480,height:300}});
  const errs=[]; p.on('pageerror',e=>errs.push('PAGEERR '+e.message));
  for(const [re,f] of [[/three(\.min)?\.js/,'three.min.js'],[/GLTFLoader\.js/,'GLTFLoader.js'],[/SkeletonUtils\.js/,'SkeletonUtils.js']]) await p.route(re, r=>r.fulfill({body:fs.readFileSync(path.join(LIB,f)),contentType:'application/javascript'}));
  await p.route(/fonts\./, r=>r.abort()); await p.addInitScript(()=>{ window.requestAnimationFrame=()=>0; });
  await p.goto('http://127.0.0.1:8766/index.html'); await p.waitForFunction(()=>window.__hp&&window.__hp.H&&document.getElementById('load').hidden,null,{timeout:300000,polling:1000});
  await p.addScriptTag({content:fs.readFileSync(path.join(LIB,'GLTFExporter.js'),'utf8')});
  await p.evaluate(()=>{
    const V=THREE.Vector3, Q=THREE.Quaternion, M4=THREE.Matrix4;
    // names the game looks for
    MA.cheekCross.name="cheek_cross"; crossG.name="arm_cross"; MA.root.name="mouth_arm"; MA.hand.name="ma_hand"; MA.palmEye.g.name="palm_eye";
    MA.armEyes.forEach((e,i)=>e.g.name="arm_eye_"+i); MA.tube.m.name="ma_tube"; MA.kids.forEach((k,i)=>{ k.tb.m.name="ma_kid_"+i; k.cl.name="ma_kidclaw_"+i; });
    faceEye.L.wound.name="eye_wound_L"; faceEye.R.wound.name="eye_wound_R"; H.ins.name="insides";
    // the tubes keep the line they were last built from
    const oset=Tube.prototype.set; Tube.prototype.set=function(pts,rad){ this.lastP=pts.map(v=>v.clone()); this.lastR=rad.slice(0,this.N+1); return oset.call(this,pts,rad); };
    const tubes=[MA.tube,...MA.kids.map(k=>k.tb)];
    // the stable nodes: everything under the Hob's group but the bile drops; plus the arm cross (lives in the scene, kept relative to the group)
    const isDrop=o=>o.geometry===dropGeo;
    const nodes=[]; const seen=new Set(); let k=0;
    const add=o=>{ if(!o.name||seen.has(o.name)) o.name=(o.name||o.type)+"_"+(k++); seen.add(o.name); nodes.push(o); };
    H.group.traverse(o=>{ if(o===H.group) return; if(isDrop(o)) return; if(o.isLight) return; if(!(o.isBone||o.isMesh||o.isGroup||o.type==="Object3D")) return; add(o); });
    crossG.traverse(o=>{ if(o.isLight) return; add(o); });
    window.__nodes=nodes; window.__tubes=tubes;
    const staticKids=new Set(scene.children);
    // the torso verts, in the order of H.bodyIdx
    const P=H.mesh.geometry.attributes.position, idx=H.bodyIdx, D=H.bodyDir, base=H.base;
    const sField=()=>{ const s=new Float32Array(idx.length); for(let k2=0;k2<idx.length;k2++){ const i=idx[k2]; s[k2]=(P.getX(i)-base[3*i])*D[3*k2]+(P.getY(i)-base[3*i+1])*D[3*k2+1]; } return s; };
    const kinds={}, kindList=[]; window.__kinds=kindList;
    const kindOf=o=>{ let key; const m=o.material;
      if(o.isSprite) key="S|"+(m.map?m.map.uuid:"-")+"|"+m.color.getHexString()+"|"+m.blending;
      else { const g=o.geometry; key="M|"+g.type+"|"+JSON.stringify(g.parameters||{})+"|"+m.type+"|"+(m.color?m.color.getHexString():"")+"|"+(m.map?m.map.uuid:"-")+"|"+m.blending+"|"+(m.side||0); }
      if(kinds[key]==null){ kinds[key]=kindList.length; kindList.push({key,o}); } return kinds[key]; };
    const herK=()=>{ let k2=1; nora.group.traverse(m=>{ if(k2!==1||!m.isMesh) return; const mt=[].concat(m.material)[0]; if(mt.userData.o0&&mt.userData.o0.op>0) k2=mt.opacity/mt.userData.o0.op; }); return k2; };
    const POSES=["none","walk","held","backstep","scramble","dragged","fall","stand"];
    window.bkRun=(a)=>{ __hp.start(a); __hp.frame(1/60); H.group.updateMatrixWorld(true);
      const F0=H.group.matrixWorld.clone(), F0i=F0.clone().invert(); const len=A[a].len, N=Math.round(len*60);
      const fr=[], S=[], tubeF=[], fx=[], fxStart=[], her=[], mat=[], phases=[]; let ph=null;
      const rel=(o,inv)=>{ const w=new M4().multiplyMatrices(inv,o.matrixWorld); const pp=new V(),q=new Q(),s=new V(); w.decompose(pp,q,s); return [pp,q,s]; };
      for(let i=0;i<N;i++){
        if(i>0) __hp.frame(1/60); const t=__hp.t; const c=__hp.ctx;
        if(c.phase!==ph){ ph=c.phase; if(ph) phases.push([+t.toFixed(3),ph]); }
        if(i%2) continue;
        scene.updateMatrixWorld(true); const Gi=H.group.matrixWorld.clone().invert();
        const [rp,rq,rs]=rel(H.group,F0i);
        fr.push({r:[rp.x,rp.y,rp.z,rq.x,rq.y,rq.z,rq.w,rs.x,rs.y,rs.z], n:nodes.map(o=>{ let pp=o.position,q=o.quaternion,s=o.scale; if(o===crossG){ [pp,q,s]=rel(o,Gi); } return [pp.x,pp.y,pp.z,q.x,q.y,q.z,q.w,s.x,s.y,s.z,o.visible&&(o!==crossG||true)?1:0]; })});
        S.push(sField());
        const tf=[]; for(const tb of tubes){ for(let j=0;j<=tb.N;j++){ const v=tb.lastP?tb.lastP[j]:null; tf.push(v?v.x:0,v?v.y:0,v?v.z:0,tb.lastR?tb.lastR[j]:0); } } tubeF.push(tf);
        // effects: anything drawn that isn't the Hob, her or the floor
        const list=[]; const take=o=>{ if(!o.visible) return; if((o.isMesh||o.isSprite)&&!(o.isSkinnedMesh)){ const [pp,q,s]=rel(o,F0i); const op=o.material&&o.material.opacity!=null?o.material.opacity:1; list.push(kindOf(o),pp.x,pp.y,pp.z,q.x,q.y,q.z,q.w,s.x,s.y,s.z,op); } for(const ch of o.children) take(ch); };
        for(const o of scene.children){ if(staticKids.has(o)||o===crossG||o===H.group) continue; take(o); }
        for(const d of MA.drops) if(d.m.parent) take(d.m);
        fxStart.push(fx.length); for(const v of list) fx.push(v);
        // her
        const hv=nora.group.visible; if(hv){ const [pp,q,s]=rel(nora.group,F0i); her.push([pp.x,pp.y,pp.z,q.x,q.y,q.z,q.w,s.x,herK(),POSES.indexOf(c.her?c.her.pose:"none")]); } else her.push(null);
        // material channels: the thin skin's opacity, the cheek cross's and the arm cross's glow, the insides' squirm
        const thin=[].concat(H.mesh.material)[1]; const f=H.ins.morphTargetInfluences||[0,0];
        mat.push([thin?thin.opacity:0.6, MA.cheekMat?MA.cheekMat.emissiveIntensity:1, crossLight?crossLight.intensity:0.9, crossHalo?crossHalo.material.opacity:0.5, f[0], f[1]]);
      }
      window.__S=S; window.__frames=fr;
      return {fr,tubeF,fx,fxStart,her,mat,phases,len}; };
    window.sChunk=(i0,n)=>{ const S=window.__S, L=S[0].length, out=new Float32Array(n*L); for(let i=0;i<n;i++) out.set(S[i0+i],i*L); const u=new Uint8Array(out.buffer); let s=""; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
  });
  const store={}; let nTorso=0; const sFiles=[];
  for(const [name,len,gait] of CLIPS){
    const r=await p.evaluate(a=>bkRun(a),name); const NF=r.fr.length;
    const sf=path.join(TMP,name+".s"); const fd=fs.openSync(sf,'w'); for(let i=0;i<NF;i+=60){ const n=Math.min(60,NF-i); fs.writeSync(fd,Buffer.from(await p.evaluate(([a,b2])=>sChunk(a,b2),[i,n]),'base64')); } fs.closeSync(fd);
    nTorso=fs.statSync(sf).size/4/NF; store[name]=Object.assign(r,{gait:!!gait,sFile:sf,NF});
    console.log(name,"frames",NF,"fx",r.fx.length/12,"phases",r.phases.length); }
  // gaits: one stride that loops, the travel taken out into a speed (as godot_bake.js does)
  for(const [name,,gait] of CLIPS){ if(!gait) continue; const r=store[name], F=r.fr;
    const A0=F[0].r, Z=F[F.length-1].r, ang=Math.atan2(Z[0]-A0[0],Z[2]-A0[2]); if(Math.abs(ang)>0.05) console.log(name,"travel is off +z by",ang.toFixed(3));
    const s0=Math.min(60,F.length-40); let best=null, bd=1e9;
    for(let e2=s0+20;e2<F.length;e2++){ let d=0; for(let i=0;i<F[s0].n.length;i++){ const a=F[s0].n[i], b2=F[e2].n[i]; d+=Math.abs(a[3]-b2[3])+Math.abs(a[4]-b2[4])+Math.abs(a[5]-b2[5])+Math.abs(a[6]-b2[6])+Math.abs(a[0]-b2[0])+Math.abs(a[1]-b2[1])+Math.abs(a[2]-b2[2]); } d+=Math.abs(F[s0].r[1]-F[e2].r[1])*5+Math.abs(F[s0].r[0]-F[e2].r[0])*5; d*=1+0.1*(e2-s0)/30; if(d<bd){ bd=d; best=e2; } }
    const seg=F.slice(s0,best+1), dur=(seg.length-1)/30, dz=seg[seg.length-1].r[2]-seg[0].r[2], z0=seg[0].r[2];
    seg.forEach((f,i)=>{ f.r=f.r.slice(); f.r[2]=f.r[2]-z0-dz*i/(seg.length-1); f.r[0]=f.r[0]-seg[0].r[0]; });
    Object.assign(r,{fr:seg,s0,s1:best,loop:true,speed:dz/dur,tubeF:r.tubeF.slice(s0,best+1),her:r.her.slice(s0,best+1),mat:r.mat.slice(s0,best+1),fx:[],fxStart:seg.map(()=>0)});
    console.log(name,"loop",seg.length,"frames",dur.toFixed(2),"s, speed",r.speed.toFixed(2),"m/s, err",bd.toFixed(3)); }
  // the skin: principal components over every clip's frames (python + numpy)
  const pcaIn=path.join(TMP,"pca.json"); fs.writeFileSync(pcaIn,JSON.stringify({n:nTorso,clips:CLIPS.map(([n])=>({name:n,file:store[n].sFile,NF:store[n].NF,s0:store[n].s0??0,s1:store[n].s1??store[n].NF-1}))}));
  execFileSync('python3',[path.join(__dirname,'hob_skin_pca.py'),pcaIn,TMP],{stdio:'inherit'});
  const pca=JSON.parse(fs.readFileSync(path.join(TMP,"pca_out.json"),'utf8')); const basisB64=fs.readFileSync(path.join(TMP,"basis.f32")).toString('base64');
  // the model: split the torso off, give it the blend shapes, key every clip, export
  const glb=await p.evaluate(([store,pca,basisB64])=>new Promise(done=>{ const nodes=__nodes, K=pca.K;
    const bin=atob(basisB64), bu=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) bu[i]=bin.charCodeAt(i); const basis=new Float32Array(bu.buffer);
    __hp.start("crawl"); resetBones(); H.group.updateMatrixWorld(true);
    const mesh=H.mesh, g=mesh.geometry, idx=H.bodyIdx, D=H.bodyDir, n=g.attributes.position.count; g.attributes.position.array.set(H.base); g.attributes.position.needsUpdate=true;
    const tor=new Int32Array(n).fill(-1); for(let k=0;k<idx.length;k++) tor[idx[k]]=k;
    const I=g.index.array, groups=g.groups.length?g.groups:[{start:0,count:I.length,materialIndex:0}];
    const split=(want)=>{ const map=new Int32Array(n).fill(-1), keep=[]; const ng=new THREE.BufferGeometry(); const out=[]; const grp=[];
      for(const gr of groups){ const st=out.length; for(let t=gr.start;t<gr.start+gr.count;t+=3){ const a=I[t],b2=I[t+1],c=I[t+2]; const isT=tor[a]>=0||tor[b2]>=0||tor[c]>=0; if(isT!==want) continue; for(const v of [a,b2,c]){ if(map[v]<0){ map[v]=keep.length; keep.push(v); } out.push(map[v]); } } if(out.length>st) grp.push({start:st,count:out.length-st,materialIndex:gr.materialIndex}); }
      for(const nm in g.attributes){ const at=g.attributes[nm], sz=at.itemSize, arr=new at.array.constructor(keep.length*sz); keep.forEach((v,i)=>{ for(let j=0;j<sz;j++) arr[i*sz+j]=at.array[v*sz+j]; }); ng.setAttribute(nm,new THREE.BufferAttribute(arr,sz,at.normalized)); }
      ng.setIndex(out); for(const gg of grp) ng.addGroup(gg.start,gg.count,gg.materialIndex); return {ng,keep}; };
    const body=split(false), torso=split(true);
    // the torso's blend shapes: component k moves vertex v by D(v) * basis[k][v]
    const tg=torso.ng, tn=torso.keep.length, morphP=[], morphN=[]; tg.computeVertexNormals(); const n0=tg.attributes.normal.array.slice();
    for(let k=0;k<K;k++){ const dp=new Float32Array(tn*3); torso.keep.forEach((v,i)=>{ const j=tor[v]; if(j<0) return; const s=basis[k*idx.length+j]; dp[3*i]=D[3*j]*s; dp[3*i+1]=D[3*j+1]*s; });
      const tmp=tg.clone(); const pa=tmp.attributes.position.array; for(let i=0;i<pa.length;i++) pa[i]+=dp[i]; tmp.computeVertexNormals(); const na=tmp.attributes.normal.array, dn=new Float32Array(tn*3); for(let i=0;i<dn.length;i++) dn[i]=na[i]-n0[i];
      const at=new THREE.BufferAttribute(dp,3); at.name="skin"+k; morphP.push(at); const an=new THREE.BufferAttribute(dn,3); an.name="skin"+k; morphN.push(an); }
    tg.morphAttributes.position=morphP; tg.morphAttributes.normal=morphN; tg.morphTargetsRelative=true;
    const mk=(geo,name)=>{ const m=new THREE.SkinnedMesh(geo,mesh.material); m.name=name; m.bindMode=mesh.bindMode; m.bind(mesh.skeleton,mesh.bindMatrix); m.position.copy(mesh.position); m.quaternion.copy(mesh.quaternion); m.scale.copy(mesh.scale); m.frustumCulled=false; return m; };
    const mb=mk(body.ng,"hob_body"), mt=mk(tg,"hob_torso"); mt.morphTargetInfluences=new Array(K).fill(0); mt.morphTargetDictionary={}; for(let k=0;k<K;k++) mt.morphTargetDictionary["skin"+k]=k;
    const par=mesh.parent; par.add(mb); par.add(mt); par.remove(mesh);
    const ni=nodes.indexOf(mesh); if(ni>=0) nodes[ni]=mb;
    // the arm cross joins the group for the export
    H.group.add(crossG);
    const anims=[]; const T30=F=>F.map((_,i)=>i/30); const first=Object.keys(store)[0];
    for(const nm in store){ const r=store[nm], F=r.fr, T=T30(F), tr=[];
      for(let ni2=0;ni2<nodes.length;ni2++){ const o=nodes[ni2]; const Pp=[],Qa=[],Sc=[]; let mv=false, sv=false;
        for(const f of F){ const v=f.n[ni2]; Pp.push(v[0],v[1],v[2]); Qa.push(v[3],v[4],v[5],v[6]); Sc.push(v[7],v[8],v[9]); }
        for(let i=1;i<F.length;i++){ const a=F[0].n[ni2], b2=F[i].n[ni2]; if(Math.abs(a[0]-b2[0])+Math.abs(a[1]-b2[1])+Math.abs(a[2]-b2[2])+Math.abs(a[3]-b2[3])+Math.abs(a[4]-b2[4])+Math.abs(a[5]-b2[5])+Math.abs(a[6]-b2[6])>1e-4) mv=true; if(Math.abs(a[7]-b2[7])+Math.abs(a[8]-b2[8])+Math.abs(a[9]-b2[9])>1e-4) sv=true; }
        if(!mv&&!sv&&nm!==first) continue;
        tr.push(new THREE.VectorKeyframeTrack(o.name+".position",T,Pp), new THREE.QuaternionKeyframeTrack(o.name+".quaternion",T,Qa)); if(sv||nm===first) tr.push(new THREE.VectorKeyframeTrack(o.name+".scale",T,Sc)); }
      const W=pca.weights[nm]; tr.push(new THREE.NumberKeyframeTrack("hob_torso.morphTargetInfluences",T,W.flat()));
      tr.push(new THREE.NumberKeyframeTrack("insides.morphTargetInfluences",T,r.mat.flatMap(m=>[m[4],m[5]])));
      anims.push(new THREE.AnimationClip(nm,(F.length-1)/30,tr)); }
    const F0=store[first].fr[0]; nodes.forEach((o,i)=>{ const v=F0.n[i]; o.position.set(v[0],v[1],v[2]); o.quaternion.set(v[3],v[4],v[5],v[6]); o.scale.set(v[7],v[8],v[9]); o.visible=true; });
    for(const d of MA.drops) d.m.parent&&d.m.parent.remove(d.m); MA.root.visible=true;
    if(H.shadow&&H.shadow.parent===H.group) H.group.remove(H.shadow);
    const sc=new THREE.Scene(); H.group.position.set(0,0,0); H.group.quaternion.identity(); H.group.name="hob_root"; sc.add(H.group); sc.updateMatrixWorld(true);
    new THREE.GLTFExporter().parse(sc,o=>{ const u=new Uint8Array(o); let s=""; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); done(btoa(s)); },{binary:true,animations:anims,onlyVisible:false,embedImages:true,forceIndices:true,truncateDrawRange:false}); }),
    [Object.fromEntries(Object.entries(store).map(([k,v])=>[k,{fr:v.fr,mat:v.mat}])),pca,basisB64]);
  fs.writeFileSync(path.join(OUTD,"hob.glb"),Buffer.from(glb,'base64'));
  // the effects' shapes: one mesh per kind; sprites as a 1 m quad carrying their texture
  const fxInfo=await p.evaluate(()=>new Promise(done=>{ const sc=new THREE.Scene(); const info=[];
    __kinds.forEach((k,i)=>{ const o=k.o; let m;
      if(o.isSprite){ const mt=new THREE.MeshBasicMaterial({map:o.material.map,color:o.material.color,transparent:true,depthWrite:false,side:THREE.DoubleSide}); m=new THREE.Mesh(new THREE.PlaneGeometry(1,1),mt); info.push({sprite:1,add:o.material.blending===THREE.AdditiveBlending?1:0}); }
      else { m=new THREE.Mesh(o.geometry,o.material); info.push({sprite:0,add:o.material.blending===THREE.AdditiveBlending?1:0,transparent:o.material.transparent?1:0}); }
      m.name="fx_"+i; m.position.set(i*2,0,0); sc.add(m); });
    if(!__kinds.length){ done({info,b64:""}); return; }
    new THREE.GLTFExporter().parse(sc,o=>{ const u=new Uint8Array(o); let s=""; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); done({info,b64:btoa(s)}); },{binary:true,embedImages:true,forceIndices:true}); }));
  if(fxInfo.b64) fs.writeFileSync(path.join(OUTD,"hob_fx.glb"),Buffer.from(fxInfo.b64,'base64'));
  // the frame data
  const tubeLens=await p.evaluate(()=>__tubes.map(t=>t.N+1)); const parts=[]; let off=0; const out={type:"hob",fps:30,torso_shapes:pca.K,tubes:tubeLens,fx:fxInfo.info,poses:["none","walk","held","backstep","scramble","dragged","fall","stand"],clips:{}};
  const r4=v=>+v.toFixed(4);
  for(const [name] of CLIPS){ const r=store[name], F=r.fr; const tubeArr=Float32Array.from(r.tubeF.flat()); const fxArr=Float32Array.from(r.fx); const fxIdx=Float32Array.from(r.fxStart.concat([r.fx.length]));
    const c={len:+((F.length-1)/30).toFixed(3),loop:!!r.loop,speed:r.speed!=null?+r.speed.toFixed(3):undefined,root:F.map(f=>f.r.slice(0,7).map(r4)),phases:r.phases,
      her:r.her.map(h=>h?h.map(r4):null),mat:r.mat.map(m=>m.slice(0,4).map(r4)),
      vis:(()=>{ const ch=[]; const names=null; return ch; })(),
      tube_off:off, tube_len:tubeArr.length}; parts.push(Buffer.from(tubeArr.buffer)); off+=tubeArr.length;
    c.fx_idx_off=off; c.fx_idx_len=fxIdx.length; parts.push(Buffer.from(fxIdx.buffer)); off+=fxIdx.length;
    c.fx_off=off; c.fx_len=fxArr.length; parts.push(Buffer.from(fxArr.buffer)); off+=fxArr.length;
    out.clips[name]=c; }
  // visibility: GLTF can't key it, so the json lists each node's on/off changes per clip
  const names=await p.evaluate(()=>__nodes.map(o=>o.name));
  for(const [name] of CLIPS){ const F=store[name].fr, ch=[]; for(let ni=0;ni<names.length;ni++){ let last=null; F.forEach((f,i)=>{ const v=f.n[ni][10]; if(v!==last){ if(last!==null||v===0) ch.push([+(i/30).toFixed(3),names[ni],v]); last=v; } }); } out.clips[name].vis=ch; }
  fs.writeFileSync(path.join(OUTD,"hob_frames.bin"),Buffer.concat(parts));
  fs.writeFileSync(path.join(OUTD,"hob.json"),JSON.stringify(out));
  for(const f of ["hob.glb","hob_fx.glb","hob_frames.bin","hob.json"]) if(fs.existsSync(path.join(OUTD,f))) console.log("wrote",f,(fs.statSync(path.join(OUTD,f)).size/1048576).toFixed(2),"MB");
  console.log("skin shapes",pca.K,"explaining",pca.explained,"· fx kinds",fxInfo.info.length,"· errors:",errs.slice(0,5).join(" || ")||"none");
  fs.rmSync(TMP,{recursive:true,force:true}); await b.close(); })();
