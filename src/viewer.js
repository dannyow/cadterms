import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {toCreasedNormals} from 'three/addons/utils/BufferGeometryUtils.js'
const {root,colors,ui,labels}=window.catalog
const $=s=>document.querySelector(s), dialog=$('dialog'),stage=$('#stage'),svg=$('#notes')
let bounds,widest,middle,scale,running,last,moved=0,held=false,drift=0
const turn={x:0,y:0}, calm=matchMedia('(prefers-reduced-motion:reduce)')
let current, floor, rim,renderer,controls,scene,camera,mesh,notes,span,script,opening
function free(){
 if(renderer)renderer.domElement.hidden=true
 current=null
 if(floor){
  scene.remove(floor)
  floor.geometry.dispose()
  floor.material.map.dispose()
  floor.material.dispose()
  floor=null
 }
 if(rim){
  scene.remove(rim)
  rim.geometry.dispose()
  rim.material.dispose()
  rim=null
 }
 if(mesh){mesh.geometry.dispose();mesh.material.forEach(m=>m.dispose());scene.remove(mesh);mesh=null}
 svg.replaceChildren()
 if(script)script.remove()
 opening=null
 turn.x=turn.y=0
}
// Project only triangles near the support plane. Higher parts of assemblies
// should not cast a second, floating silhouette below the model.
function contact(vertices, indices, bounds) {
 const size=512, span=bounds.getSize(new T.Vector3()).length()*1.25
 const center=bounds.getCenter(new T.Vector3()), z=bounds.min.z
 const canvas=document.createElement('canvas')
 canvas.width=canvas.height=size
 const ctx=canvas.getContext('2d')
 const sx=i=>size*(.5+(vertices[i]-center.x)/span)
 const sy=i=>size*(.5-(vertices[i+1]-center.y)/span)
 for(let j=0;j<indices.length;j+=3){
  const a=indices[j]*3,b=indices[j+1]*3,c=indices[j+2]*3
  if(Math.min(vertices[a+2],vertices[b+2],vertices[c+2])>z+.018*span)continue
  ctx.beginPath()
  ctx.moveTo(sx(a),sy(a));ctx.lineTo(sx(b),sy(b));ctx.lineTo(sx(c),sy(c))
  ctx.fill()
 }
 const soft=canvas.cloneNode()
 const paint=soft.getContext('2d')
 paint.filter='blur(10px)'
 paint.drawImage(canvas,0,0)
 const mat=new T.MeshBasicMaterial({map:new T.CanvasTexture(soft),transparent:true,opacity:.18,depthWrite:false})
 const plane=new T.Mesh(new T.PlaneGeometry(span,span),mat)
 plane.position.set(center.x,center.y,z-.04)
 return plane
}
// One closed path for an arrow on screen, with a second head for a dimension.
// A head never takes more than its share of the length, so end-on arrows shrink to nothing.
// Where the arrow ends a curve of lines, that length (run) includes the lines before it.
function arrow(x,y,u,v,both,run){
 const length=Math.hypot(u-x,v-y)
 if(length<.1)return ''
 const head=Math.min(13.2,both?length*.4:run),wide=head/2.4,thin=Math.min(1.1,wide),neck=length-head,start=Math.min(0,neck)
 const e=(u-x)/length,f=(v-y)/length
 const front=[[neck,thin],[neck,wide],[length,0],[neck,-wide],[neck,-thin]]
 const tail=both?[[head,-thin],[head,-wide],[0,0],[head,wide],[head,thin]]:[[start,-thin],[start,thin]]
 return 'M'+[...front,...tail].map(([a,b])=>(x+a*e-b*f)+' '+(y+a*f+b*e)).join('L')+'Z'
}
function repaint(){
 if(!mesh||!dialog.open)return
 renderer.render(scene,camera)
 const w=stage.clientWidth,h=stage.clientHeight
 const project=a=>{let v=new T.Vector3(...a).project(camera);return [(1+v.x)*w/2,(1-v.y)*h/2]}
 // All outlines go below all lines, or they would notch the joints of a circle.
 let edges='',run=0,end
 const marks=notes.map(([a,b,label,type])=>{
 let [x,y]=project(a),[u,v]=project(b)
 run=Math.hypot(u-x,v-y)+(end==a.join()?run:0);end=b.join()
 const at='x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'" '+(type=='dash'?'stroke-dasharray="6 4" ':'')
 const shape=type=='text'?'':type=='line'||type=='dash'?'line '+at:'path d="'+arrow(x,y,u,v,type=='dim',run)+'"'
 if(shape)edges+='<'+shape+' class="edge"/>'
 return (shape&&'<'+shape+'/>')+(label?'<text x="'+(x+u)/2+'" y="'+((y+v)/2+(type=='text'?5:-9))+'" text-anchor="middle" font-weight="bold" stroke-width="5" paint-order="stroke">'+label.replaceAll('&','&amp;').replaceAll('<','&lt;')+'</text>':'')
 }).join('')
 svg.innerHTML=edges+marks
}
// Label sizes in CSS pixels, measured once per part and stage size.
function measure(){
 const ctx=document.createElement('canvas').getContext('2d'),style=getComputedStyle(svg)
 ctx.font='bold '+style.fontSize+' '+style.fontFamily
 return notes.map(([,,label,type])=>{
  if(!label)return null
  const m=ctx.measureText(label),dy=type=='text'?5:-9
  return [m.width/2+4,m.actualBoundingBoxDescent+dy+4,m.actualBoundingBoxAscent-dy+4]
 })
}
// The size of the part with its marks on screen, as seen from the present side.
function outline(vertices,center,labels,pose){
 const e=new T.Matrix4().makeRotationFromQuaternion(pose.clone().invert()).elements
 const local=(a,b,c)=>[e[0]*(a-center.x)+e[4]*(b-center.y)+e[8]*(c-center.z),e[1]*(a-center.x)+e[5]*(b-center.y)+e[9]*(c-center.z)]
 let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9
 for(let i=0;i<vertices.length;i+=3){
  const a=vertices[i]-center.x,b=vertices[i+1]-center.y,c=vertices[i+2]-center.z
  const x=e[0]*a+e[4]*b+e[8]*c,y=e[1]*a+e[5]*b+e[9]*c
  if(x<x0)x0=x
  if(x>x1)x1=x
  if(y<y0)y0=y
  if(y>y1)y1=y
 }
 const marks=[]
 notes.forEach(([a,b,,type],i)=>{
  const p=local(...a),q=local(...b)
  if(type!='text'){
   const pad=type=='dim'||type=='arrow'?7:2
   for(const v of [p,q])marks.push([v[0],v[1],pad,pad,pad])
  }
  if(labels[i])marks.push([(p[0]+q[0])/2,(p[1]+q[1])/2,...labels[i]])
 })
 return s=>{
  let l=x0*s,r=x1*s,b=y0*s,t=y1*s
  for(const [x,y,half,below,above] of marks){
   l=Math.min(l,x*s-half);r=Math.max(r,x*s+half)
   b=Math.min(b,y*s-below);t=Math.max(t,y*s+above)
  }
  return {l,r,b,t}
 }
}
// The largest scale at which an outline fits the stage around a fixed middle point.
// Without one the outline is centred by itself.
function fit(size,point){
 const w=stage.clientWidth,h=stage.clientHeight,margin=(w<500?.055:.10)*Math.min(w,h)
 // Text and arrowheads stay in CSS pixels while the geometry scales.
 let low=0,high=Math.max(w,h)
 for(let i=0;i<22;i++){
  const s=(low+high)/2,{l,r,b,t}=size(s)
  const wide=point?2*Math.max(r-point.x*s,point.x*s-l):r-l
  const tall=point?2*Math.max(t-point.y*s,point.y*s-b):t-b
  if(wide<=w-2*margin&&tall<=h-2*margin)low=s
  else high=s
 }
 return low
}
function draw(){
 const w=stage.clientWidth/(2*scale),h=stage.clientHeight/(2*scale)
 Object.assign(camera,{left:middle.x-w,right:middle.x+w,top:middle.y+h,bottom:middle.y-h})
 camera.updateProjectionMatrix();repaint()
}
const ready=()=>mesh&&dialog.open&&opening&&stage.clientWidth&&stage.clientHeight
// One step per screen refresh. The part turns around a point that stays put on the
// stage. While it moves the view only steps back, so it never pulses. Once the part
// rests, the view eases to the best size for that side, up to the opening size.
function tick(now){
 if(!ready()){running=false;return}
 const dt=Math.min(50,now-last)
 last=now
 const before=camera.quaternion.clone()
 const ease=time=>calm.matches?1:1-Math.exp(-dt/time)
 if(Math.abs(turn.x)+Math.abs(turn.y)>.0005){
  const part=ease(70),v=camera.position.sub(controls.target)
  v.applyAxisAngle(camera.up,turn.x*part).applyAxisAngle(new T.Vector3(1,0,0).applyQuaternion(camera.quaternion),turn.y*part)
  v.add(controls.target)
  turn.x-=turn.x*part;turn.y-=turn.y*part
 }
 const gliding=controls.update()
 // The last, invisible part of the glide counts as rest.
 if(before.angleTo(camera.quaternion)>.004)moved=now
 const resting=!held&&now-moved>120
 let goal=Math.min(widest,fit(bounds(),middle))
 if(!resting){
  // The spring lags a little, so make room for where the part is heading.
  const step=camera.quaternion.clone().multiply(before.invert()),half=Math.hypot(step.x,step.y,step.z)
  if(half>1e-5){
   const axis=new T.Vector3(step.x,step.y,step.z).multiplyScalar(Math.sign(step.w||1)/half)
   const ahead=Math.min(1.2,2*Math.asin(Math.min(1,half))*110/Math.max(dt,4))
   for(const part of [.5,1])goal=Math.min(goal,fit(bounds(new T.Quaternion().setFromAxisAngle(axis,ahead*part).multiply(camera.quaternion)),middle))
  }
 }
 const aim=resting?goal:Math.min(scale,goal)
 // A critically damped spring on the size: no sudden start, no overshoot.
 if(calm.matches)scale=aim
 else{
  const w=2/(resting?300:80),x=w*dt,off=Math.log(scale/aim),step=(drift+w*off)*dt,fade=1/(1+x+.48*x*x+.235*x*x*x)
  drift=(drift-w*step)*fade
  scale=aim*Math.exp((off+step)*fade)
 }
 draw()
 if(gliding||!resting||Math.abs(goal/scale-1)>.001)requestAnimationFrame(tick)
 else running=false
}
function wake(){
 if(running||!ready())return
 running=true;last=performance.now()
 requestAnimationFrame(tick)
}
// Show the best size at once, for a new part, a new stage size or a reset.
function settle(){
 drift=0
 scale=Math.min(widest,fit(bounds(),middle))
 draw()
}
function resize(){
 if(!ready())return
 renderer.setSize(stage.clientWidth,stage.clientHeight)
 const {center,vertices}=opening
 const labels=measure()
 bounds=(pose=camera.quaternion)=>outline(vertices,center,labels,pose)
 const first=bounds(opening.pose)
 widest=fit(first)
 const {l,r,b,t}=first(widest)
 middle={x:(l+r)/(2*widest),y:(b+t)/(2*widest)}
 settle()
}
new ResizeObserver(resize).observe(stage)
function fallback(){
 $('#guide').textContent=ui.still
 $('#reset').hidden=true
}
window.showPart=(k,[nv,nf,str,n])=>{
 if(!dialog.open||current!==k||mesh)return
 const bytes=new Uint8Array(str.length/2)
 for(let i=0;i<bytes.length;i++)bytes[i]=parseInt(str.slice(i*2,i*2+2),16)
 const buf=bytes.buffer
 let v=new Float32Array(buf,0,nv*3),f=new Uint16Array(buf,nv*12,nf*3),c=new Uint8Array(buf,nv*12+nf*6)
 let geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(v,3));geo.setIndex(new T.BufferAttribute(f,1))
 geo=toCreasedNormals(geo,Math.PI/6)
 let mats=colors.map(color=>new T.MeshStandardMaterial({color,roughness:.57,metalness:.08}))
 if([63,64,65].includes(+k)){
  let cv=document.createElement('canvas');cv.width=512;cv.height=256
  let ctx=cv.getContext('2d');ctx.fillStyle='#8096ae';ctx.fillRect(0,0,512,256)
  for(let j=0;j<512;j+=110){ctx.fillStyle='#fff';ctx.fillRect(j,12,48,215);ctx.fillStyle='#253445';ctx.fillRect(j+50,0,22,256)}
  let map=new T.CanvasTexture(cv);map.mapping=T.EquirectangularReflectionMapping
  mats[1].envMap=map;mats[1].roughness=({63:.02,64:1,65:.19})[+k];mats[1].metalness=+k==63?1:.08
  if(+k==63)mats[1].color.set('#ffffff')
  mats[1].addEventListener('dispose',()=>map.dispose())
  // Finite strip lights reflected across the sample, including at orthographic zoom.
  if(+k!==64)mats[1].onBeforeCompile=shader=>{
   shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
     vec3 r=reflect(vec3(0.,0.,-1.),normal);
     float p=0.024*(vViewPosition.x+0.65*vViewPosition.y)+0.49*r.x-0.18*r.y;
     ${+k===63?`
       float lights=step(0.10,p)-step(.16,p)+step(.19,p)-step(.39,p);
       float dark=step(.02,p)-step(.10,p);
       outgoingLight=mix(vec3(.25,.34,.44)+.12*sin(7.*p),vec3(.99),lights)-.15*dark;
     `:`
       outgoingLight=mix(outgoingLight*.82,vec3(1.),.92*exp(-120.*p*p));
     `}
     #include <opaque_fragment>
   `)
  }
 }
 for(let a=0,b;a<nf;a=b){b=a+1;while(b<nf&&c[b]==c[a])b++;geo.addGroup(a*3,3*(b-a),c[a])}
 mesh=new T.Mesh(geo,mats);mesh.castShadow=true;mesh.receiveShadow=true
 scene.add(mesh)
 notes=n.map(([a,b,label,type])=>[a,b,label?labels[k]:'',type])
 geo.computeBoundingSphere()
 let box=new T.Box3().setFromBufferAttribute(geo.attributes.position)
 floor=contact(v,f,box)
 scene.add(floor)
 if(nf<12000){
  rim=new T.LineSegments(new T.EdgesGeometry(geo,46),
   new T.LineBasicMaterial({color:0xffffff,opacity:.22,transparent:true,depthWrite:false}))
  scene.add(rim)
 }
 for(const [a,b] of notes){box.expandByPoint(new T.Vector3(...a));box.expandByPoint(new T.Vector3(...b))}
 let center=box.getCenter(new T.Vector3())
 let rad=geo.boundingSphere.radius+center.distanceTo(geo.boundingSphere.center)
 span=2*rad
 controls.target.copy(center);camera.position.copy(center).add(new T.Vector3(.397,-.779,.485).multiplyScalar(180))
 camera.zoom=1;controls.update();controls.saveState()
 opening={center,vertices:v,pose:camera.quaternion.clone()}
 renderer.shadowMap.needsUpdate=true
 if(!dialog.open)return;$('#still').hidden=true;renderer.domElement.hidden=false;resize()
}
function open(k){
 current=k
 if(!renderer){
 try{
 renderer=new T.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(2,devicePixelRatio))
 renderer.shadowMap.enabled=true
 renderer.shadowMap.type=T.PCFShadowMap
 // Light and part stay still, only the camera moves.
 renderer.shadowMap.autoUpdate=false
 stage.insertBefore(renderer.domElement,svg)
 camera=new T.OrthographicCamera(-1,1,1,-1,.1,600);camera.up.set(0,0,1)
 scene=new T.Scene();scene.add(new T.HemisphereLight(0xfffefd,0xcdd8ec,1.77))
 const key=new T.DirectionalLight(0xffffff,1.65)
 key.position.set(-22,-29,135)
 key.castShadow=true
 Object.assign(key.shadow.camera,{left:-88,right:88,top:88,bottom:-88,near:1,far:300})
 key.shadow.camera.updateProjectionMatrix()
 key.shadow.mapSize.set(1024,1024)
 key.shadow.radius=4
 key.shadow.bias=-.0002
 key.shadow.normalBias=.22
 const fill=new T.DirectionalLight(0xeaf0ff,.56)
 fill.position.set(-6,-4,1)
 scene.add(key,fill)
 controls=new OrbitControls(camera,renderer.domElement);controls.minZoom=.25;controls.maxZoom=14;controls.enableDamping=!calm.matches;controls.dampingFactor=.14
 controls.addEventListener('change',wake)
 controls.addEventListener('start',()=>{held=true;turn.x=turn.y=0;wake()})
 controls.addEventListener('end',()=>{held=false;moved=performance.now();wake()})
 }catch{return fallback()}
 }
 renderer.domElement.hidden=true;$('#guide').textContent=''
 $('#reset').hidden=false;script=document.createElement('script');script.src=root+'data/'+k+'.js';script.onerror=()=>{if(current===k)fallback()};document.body.append(script)
}
$('#reset').onclick=()=>{
 turn.x=turn.y=0
 controls?.reset()
 if(ready())settle()
}
window.viewer={open,free}
stage.addEventListener('keydown',e=>{
 if(mesh&&['+','=','-','w','a','s','d','W','A','S','D'].includes(e.key)){
  e.preventDefault()
  const key=e.key.toLowerCase()
  if(e.shiftKey&&'wasd'.includes(key)){
   const shift=new T.Vector3('ad'.includes(key)?(key==='a'?-1:1):0,'ws'.includes(key)?(key==='s'?-1:1):0,0).applyQuaternion(camera.quaternion).multiplyScalar(span*.05/camera.zoom)
   controls.target.add(shift);camera.position.add(shift)
  }else if('ad'.includes(key))turn.x+=key==='d'?.14:-.14
  else if('ws'.includes(key))turn.y+=key==='w'?.14:-.14
  else camera.zoom=T.MathUtils.clamp(camera.zoom*(e.key=='-'?.8:1.25),.25,14)
  moved=performance.now();wake()
 }
})
