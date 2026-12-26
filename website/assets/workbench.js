// Small animated production studies. This is an illustration of the tools,
// independent of Skyspool's Tato runtime. No graphics dependency or asset fetch.
'use strict';
(() => {
  const canvas = document.querySelector('#workbench canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const items = [...document.querySelectorAll('.disciplines details')];
  const pt = document.documentElement.lang === 'pt-BR';
  const labels = pt ?
    ['Ciclo de corrida','Câmera em órbita','Colisões e caminho','Faíscas e luz','Sons dos passos','Interface e botões'] :
    ['Run cycle','Camera orbit','Collisions & path','Sparks & light','Footstep timing','HUD & input'];
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const pause = document.querySelector('#bench-pause');
  const title = document.querySelector('#bench-title');
  let view = 0, time = .31, last = 0, raf, visible = false, active = !motion.matches;
  const {sin,cos,PI} = Math;
  function rect(x,y,w,h,color,round=0) {
    ctx.fillStyle = color;
    ctx.beginPath();
    if (round && ctx.roundRect) ctx.roundRect(x,y,w,h,round);
    else ctx.rect(x,y,w,h);
    ctx.fill();
  }
  function ellipse(x,y,w,h,color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.ellipse(x,y,w,h,0,0,2*PI);
    ctx.fill();
  }
  function poly(points,color) {
    ctx.fillStyle=color;
    ctx.beginPath();
    for (const [x,y] of points) ctx.lineTo(x,y);
    ctx.closePath();
    ctx.fill();
  }
  function star(x,y,size,c) {
    poly([[x,y-size],[x+size*.24,y-size*.2],[x+size*.84,y],[x+size*.24,y+size*.2],
          [x,y+size],[x-size*.24,y+size*.2],[x-size*.84,y],[x-size*.24,y-size*.2]],c);
  }
  const colors = [
    ['#5152b6','#fa9c9d'],['#156ab7','#86e4df'],['#25437a','#1e8da3'],
    ['#242054','#914ca4'],['#331b63','#eb6b9c'],['#2e72c5','#ffba86']
  ];
  function sky() {
    const g=ctx.createLinearGradient(0,0,0,472);
    g.addColorStop(0,colors[view][0]);
    g.addColorStop(1,colors[view][1]);
    rect(0,0,800,472,g);
    ellipse(619,123,74,74,'#fff8c522');
    ellipse(619,123,57,57,'#ffefbc');
    for(let i=0;i<24;i++) star(i*253%800,i*191%250,2+(i%6)+sin(time*2+i)*2,'#fff7ec');
    for(let n=0;n<2;n++) {
      const y=308+n*62;
      for(let i=0;i<10;i++) {
        const x=i*115-145-24*cos(time*.5+n);
        const h=64+sin(i*9+2*n)*56;
        poly([[x-160,480],[x,y-h],[x+208,480]],n?'#1836659a':'#1d316555');
        poly([[x-43,y-h+65],[x,y-h],[x+53,y-h+62],[x+10,y-h+44],[x,y-h+57]],'#ffe0ea3d');
      }
    }
  }
  // Orthographic camera. Sort only the three faces pointing toward the
  // viewer for each block. Local model space uses Y up and Z toward us.
  const palette={
    rock:['#634888','#49376d','#302c56'],grass:['#bcf68b','#60d477','#2c9671'],
    bark:['#f59755','#915444','#623a49'],pine:['#63dfab','#28a490','#127978'],
    orange:['#ffb44e','#ff6232','#db3546'],white:['#fffce1','#fff3cb','#ffc986'],
    shoe:['#41acfd','#2960af','#193369'],ink:['#353252','#1a2545','#151835'],
    red:['#ff9555','#fa3b4b','#c02247'],gold:['#fffda4','#ffca2a','#f1892c']
  };
  function model(cx,cy,zoom,yaw,pitch) {
    const faces = [];
    const project=([x,y,z])=>{
      const d=z*cos(yaw)+x*sin(yaw);
      return [cx+zoom*(x*cos(yaw)-z*sin(yaw)),cy+zoom*(d*sin(pitch)-y*cos(pitch)),d*cos(pitch)+y*sin(pitch)];
    };
    function box(x,y,z,w,h,l,material) {
      const pts=[];
      for (let i=0;i<8;i++) pts.push(project([x+(i&1?w:-w)/2,y+(i&2?h:-h)/2,z+(i&4?l:-l)/2]));
      const walls=[[2,3,7,6],cos(yaw)>0?[4,5,7,6]:[0,1,3,2],sin(yaw)>0?[1,3,7,5]:[0,2,6,4]];
      walls.forEach((indices,n)=>{
        const p=indices.map(i=>pts[i]);
        const depth=p.reduce((sum,v)=>sum+v[2],0)/4;
        faces.push({depth,p,color:palette[material][n]});
      });
    }
    function paint(){
      faces.sort((a,b)=>a.depth-b.depth);
      faces.forEach(f=>poly(f.p,f.color));
      faces.length=0;
    }
    return {box,paint};
  }
  function runner(scene,t) {
    const {box,paint}=scene;
    const bob=Math.abs(cos(t))*.21;
    // Swing opposite arms and legs. Bend the free leg during recovery.
    for(let side of [-1,1]){
      const lift=Math.max(0,side*sin(t));
      const forward=side*cos(t);
      box(.48*side,.43+lift*.48,forward*.53,.42,.64,.45,'ink');
      box(.48*side,.22+lift*.66,forward*.84+.13,.59,.44,.93,'shoe');
      box(.48*side,.07+lift*.66,forward*.84+.13,.6,.16,.94,'white');
      box(1.18*side,1.15+bob+Math.abs(forward)*.21,-forward*.84,.49,.56,.6,'gold');
    }
    for(let i=0;i<7;i++) box(-.48-i*.19,1.6+bob+.16*sin(t-i*.8),-1-i*.33,.55,.34,.44,'red');
    box(0,1.72+bob,0,2.03,1.92,1.78,'orange');
    paint();
    box(0,2+bob,.91,1.45,.63,.12,'white');
    box(0,1.62+bob,.91,.57,.77,.12,'white');
    // The eyes are applied to the front after painting the face. At
    // grazing angles the far eye's center can be behind the panel center.
    paint();
    for(let i of [-1,1]) box(i*.36,2+bob,1,.17,.31,.12,'ink');
    paint();
  }
  function world(){
    const orbit=view===1;
    const yaw=orbit?sin(time*1.17)*1.35:-.88;
    const pitch=orbit?.45:.23;
    const zoom=orbit?53:62, cy=orbit?280:290;
    const scene=model(400,cy,zoom,yaw,pitch);
    const {box,paint}=scene;
    box(0,-1.12,0,4.9,1.35,3.8,'rock');
    paint();
    box(0,-.58,0,6.35,.8,4.3,'rock');
    paint();
    box(0,-.18,0,6.5,.4,4.4,'grass');
    paint();
    for(const side of [-1,1]){
      const x=2.46*side,z=-1.4;
      box(x,.43,z,.2,.85,.2,'bark');
      for(let i=0;i<3;i++) box(x,.8+i*.43,z,1.12-i*.3,.5,1.12-i*.3,'pine');
    }
    paint();
    ellipse(400,cy,68,15,'#091d4159');
    runner(scene, time*9.3);
    if(view===3 || view===0){
      const count=view===3?85:16;
      ctx.globalCompositeOperation='lighter';
      for(let i=0;i<count;i++){
        const u=(time*1.36+i*.147)%1;
        const x=view===3?400+u*320*cos(i*7.3):330-u*190;
        const y=view===3?260+u*250*sin(i*7.3)-100*u+u*u*140:281-u*(i%9)*11;
        star(x,y,(1-u)*(5+i%13),i%3?'#ffc660':'#4cfff6');
      }
      ctx.globalCompositeOperation='source-over';
    }
    if(view===0) {
      const frame=Math.floor(time*9.3*4/PI)%8;
      for(let i=0;i<8;i++) {
        rect(52+i*88,364,78,85,i===frame?'#ffe063':'#1a1d47e6',10);
        runner(model(90+i*88,432,19,-.72,.16),i*PI/4);
      }
    }
    if(view===4) {
      rect(36,360,728,84,'#171633ed',14);
      for(let i=0;i<116;i++) {
        const t=time*9.3+(i-58)*.093;
        const amp=4+56*Math.pow(Math.abs(sin(t)),12)*(.55+.45*Math.abs(sin(i*25)));
        rect(54+i*6,402-amp/2,4,amp,i<58?'#6aedd1':'#c1bfff');
      }
      rect(401,364,3,76,'#ffca39');
    }
    if(view===5){
      rect(32,28,206,62,'#1c193ebd',16);
      for(let x of [73,135,197]){
        ellipse(x-9,55,12,12,'#ff6570');ellipse(x+9,55,12,12,'#ff6570');
        poly([[x-20,59],[x,79],[x+20,59]],'#ff6570');
      }
      const size=56+4*sin(time*9.3);
      ellipse(697,373,size,size,'#181638df');ellipse(697,370,size-6,size-6,'#ffcf38');
      poly([[697,342],[722,373],[706,373],[706,395],[687,395],[687,373],[671,373]],'#171a33');
    }
  }
  function tiles(){
    const map=['###########','#...#....G#','###.#.###.#','#...#...#.#','#.#####.#.#','#.......#.#','###########'];
    const path=[[1,1],[3,1],[3,3],[1,3],[1,5],[7,5],[7,3],[5,3],[5,1],[9,1]];
    const length=path.slice(1).reduce((sum,[x,y],i)=>sum+Math.abs(x-path[i][0])+Math.abs(y-path[i][1]),0);
    let step=(time*4)%length;
    for(let i=0;i<map.length;i++) for(let j=0;j<map[i].length;j++) {
      const x=86+j*57,y=32+i*57;
      const solid=map[i][j]==='#';
      rect(x,y,55,55,solid?'#16616b':'#18284a',7);
      if(solid)rect(x,y-4,55,48,'#6fe0ac',7);
    }
    for(let i=1;i<path.length;i++){
      const [x,y]=path[i-1],dx=path[i][0]-x,dy=path[i][1]-y;
      const n=Math.abs(dx+dy);
      for(let j=0;j<n;j++)ellipse(114+(x+dx*j/n)*57,60+(y+dy*j/n)*57,5,5,'#f6df91');
      if(step>=0&&step<n)rect(94+(x+dx*step/n)*57,40+(y+dy*step/n)*57,40,40,'#ff673e',9);
      step-=n;
    }
    star(627,117,25,'#ffdd65');
  }
  function draw(){
    sky();
    if(view===2) tiles();
    else world();
  }
  function update(now) {
    if(!visible || !active || document.hidden) return;
    if(!last || now-last>=32){
      time+=last?Math.min((now-last)/1000,.08):0;
      last=now;
      draw();
    }
    raf=requestAnimationFrame(update);
  }
  function sync(){
    cancelAnimationFrame(raf);
    last=0;
    pause.textContent=active?'Ⅱ':'▶';
    pause.setAttribute('aria-label',pt?(active?'Pausar animação':'Reproduzir animação'):(active?'Pause animation':'Play animation'));
    title.textContent=labels[view];
    draw();
    raf=requestAnimationFrame(update);
  }
  items.forEach((item,i)=>item.addEventListener('toggle',()=>{
    if(!item.open) return;
    items.forEach(other=>{ if(other!==item) other.open=false; });
    view=i;
    sync();
  }));
  // On a phone the accordion can sit below the fold. These arrows also
  // select a guide without moving focus away from the illustration.
  function step(direction){
    items[(view+direction+items.length)%items.length].open=true;
  }
  document.querySelector('#bench-prev').onclick=()=>step(-1);
  document.querySelector('#bench-next').onclick=()=>step(1);
  pause.onclick=()=>{ active=!active; sync(); };
  motion.addEventListener('change',()=>{ active=!motion.matches; sync(); });
  document.addEventListener('visibilitychange',sync);
  if('IntersectionObserver' in window) new IntersectionObserver(entries=>{
    visible=entries.at(-1).isIntersecting;
    sync();
  }).observe(canvas);
  else visible=true;
  sync();
})();
