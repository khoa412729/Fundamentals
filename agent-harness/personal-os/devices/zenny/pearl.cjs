// Draw the Zenny icon at 2x and generate the ICO sizes with ImageMagick.
const {execFileSync}=require('child_process');
const {max,min,sqrt,sin,cos,pow,hypot,PI,atan2}=Math;
const size=512, raw=Buffer.alloc(size*size*4);
const colors=[[255,243,205],[255,174,205],[189,174,255],[147,220,255],[135,246,215],[247,246,188]];
for(let y=0;y<size;y++) for(let x=0;x<size;x++){
  let u=x/258-1,v=y/258-1,r=hypot(u,v);
  if(r>=1)continue;
  const z=sqrt(1-r*r), a=atan2(v,u), t=Math.acos(z);
  const ring=Math.floor(t*12), sectors=6+ring*5;
  const p=(a/PI/2+1)*sectors+ring*.44, shard=Math.floor(p);
  const seed=sin((ring+4)*83+shard*3.17);
  const hue=6+(a+PI)/PI*3+sin(t*6+a)*1.1+.35*seed;
  const i=Math.floor(hue), f=hue-i;
  const light=.75*z-.54*v-.31*u;
  const flash=pow(max(0,light),45);
  const rim=pow(1-z,2);
  const shade=.66+.38*light+seed*.08+((p%1)>(t*12%1)?.04:-.04);
  for(let c=0;c<3;c++){
    const tint=colors[i%6][c]*(1-f)+colors[(i+1)%6][c]*f;
    const gleam=pow(max(0,r),6)*max(0,v-u);
    raw[(y*size+x)*4+c]=min(255,max(0,(tint*shade+flash*110+gleam*110)*(1-rim)+245*rim));
  }
  raw[(y*size+x)*4+3]=255;
}
execFileSync('convert',['-size',size+'x'+size,'-depth','8','rgba:-','-gravity','center',
  '-crop','512x512+0+0','-define','icon:auto-resize=256,64,48,32,24,16','Pearl.ico'],{input:raw});
