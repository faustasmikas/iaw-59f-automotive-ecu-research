const floor=Math.floor;
function axis(a,x){
 const n=a.length-1;
 if(x<=a[0])return {i:0,j:0,f:0};
 if(x>=a[n])return {i:n,j:n,f:0};
 let i=0;
 while(a[i+1]<=x)i++;
 const f=floor(256*(x-a[i])/(a[i+1]-a[i]));
 return {i,j:i+(f>0),f};
}
const mix=(l,r,f)=>l+floor((r-l)*f/256);
const blend=(arr,point,offset=0)=>mix(arr[offset+point.i],arr[offset+point.j],point.f);
function grid(a,x,y){return mix(blend(a,x,y.i*12),blend(a,x,y.j*12),y.f)}
function parts(a){return a.f?[[a.i,256-a.f],[a.j,a.f]]:[[a.i,256]]}
// MAP and reference in tenths of a kPa, temperatures in degrees Celsius.
function model(rpm,p,iat,ect,ref){
 const [pressureDiv,gain,pivot,c1,c2,c3]=D.coeff;
 const xp=axis(D.map,p),y=axis(D.rpm,rpm);
 const offset=floor(ref*100/pressureDiv),base=floor(Math.max(0,p-offset)*gain/1000);
 const fill=grid(D.fill,xp,y),initial=floor(base*fill/10000);
 const sens=grid(D.slope,xp,y),ig=blend(D.iat,axis(D.air,iat+40));
 const step=floor(initial*floor(sens*ig/1000)/30000);
 const airDelta=step*(pivot-iat-40);
 const cg=grid(D.ect,xp,axis(D.water,ect+40));
 const load=Math.min(30000,floor(Math.max(0,initial+airDelta)*cg/10000));
 const x=axis(D.load,load);
 const scaled=floor(load*c1*c2/10000),rate=Math.min(16000,floor(scaled*rpm*60*c3/10000000));
 const percent=floor(rate*1013*100/(ref*D.obd[0])),pid=Math.min(255,floor(percent*255/100));
 const cells=[];
 for(const [row,wy] of parts(y))for(const [col,wx] of parts(x)){
   const k=row*12+col;
   cells.push({row,col,k,weight:wx*wy/65536,spark:D.spark[k],fuel:D.fuel[k]});
 }
 return {rpm,p,iat,ect,ref,load,x,y,cells,pid,offset,base,fill,initial,airDelta,cg,step,sens,ig};
}
function output(t){
 const cols=[t.rpm,t.p/10,t.iat,t.ect,t.ref/10,t.load,D.load[t.x.i],D.load[t.x.j],t.x.f,D.rpm[t.y.i],D.rpm[t.y.j],t.y.f,t.pid,(t.pid*100/255).toFixed(2)];
 for(const item of t.cells)cols.push(D.rpm[item.row],D.load[item.col],+(item.weight*100).toFixed(5),item.spark,item.fuel);
 while(cols.length<34)cols.push('');
 return cols.join(',');
}
const header=['rpm','selected_MAP_kPa','IAT_C','ECT_C','pressure_ref_kPa','estimated_load','load_left','load_right','fraction_right_of_256','rpm_low','rpm_high','fraction_high_of_256','estimated_PID04_byte','estimated_PID04_pct',...[1,2,3,4].flatMap(k=>['rpm','load','weight_pct','spark_raw','fuel_divisor'].map(s=>'cell'+k+'_'+s))].join(',');
